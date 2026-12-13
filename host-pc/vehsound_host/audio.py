"""sounddevice 输出流：音频回调里完成"取输入 → 渲染 → 写块"，统计 underrun。

设备适配：默认输出常落在 MME 上（延迟 100~200 ms），这里优先选 WASAPI；
这台机器的扬声器在 WASAPI 下是 48k 原生，而核心按计划固定 44100（gj26 编译期宏），
所以回调里做 44100→48000 的流式线性重采样（仅 PC 端适配，ESP32 端 I2S 直出 44.1k）。
"""
import numpy as np
import sounddevice as sd

_PREFERRED_HOSTAPIS = ("Windows WASAPI", "Windows DirectSound")
SCRATCH_FRAMES = 4096  # 预分配的渲染暂存（44.1k 速率）


def pick_output_device():
    """返回 (device, hostapi 名)。找不到首选 API 时返回 (None, None)（PortAudio 默认）。"""
    apis = sd.query_hostapis()
    for name in _PREFERRED_HOSTAPIS:
        for i, api in enumerate(apis):
            if api["name"] == name and api["default_output_device"] >= 0:
                return api["default_output_device"], name
    return None, None


class RateConverter:
    """44.1k → 48k 的流式线性重采样；跨回调保持相位连续、无重采样咔哒。"""

    def __init__(self, in_rate=44100, out_rate=48000):
        self.step = in_rate / out_rate  # 每个输出样本对应的输入样本增量（<1）
        self.pos = 0.0                  # 当前块内起始读位置的小数部分，0 ≤ pos < 1
        self.last = 0.0                 # 上一块最后一个输入采样（跨块插值）

    def needed_input(self, frames):
        return int((frames - 1) * self.step + self.pos) + 2

    def convert(self, inp, out):
        """inp: 核心渲染出的输入样本（len ≥ needed_input）；out: 设备块，就地写。"""
        frames = out.size
        s = np.empty(len(inp) + 1, dtype=np.float32)
        s[0] = self.last
        s[1:] = inp[: len(inp)]
        for j in range(frames):
            x = self.pos + 1.0 + j * self.step  # s 的下标（s[1] 对齐 inp[0]）
            i = int(x)
            frac = x - i
            out[j] = s[i] + (s[i + 1] - s[i]) * frac
        self.pos = (self.pos + frames * self.step) % 1.0
        self.last = float(inp[len(inp) - 1])


class AudioOutput:
    def __init__(self, core, input_source, sample_rate=44100, blocksize=256, latency="low"):
        self.core = core
        self.input_source = input_source
        self.core_rate = sample_rate  # 核心与计划的采样率（44100，不随设备变）
        self.blocksize = blocksize
        self.underruns = 0
        self.render_errors = 0
        device, hostapi = pick_output_device()
        self.hostapi = hostapi
        device_rate = int(round(sd.query_devices(device)["default_samplerate"])) if device is not None else sample_rate
        self.device_rate = device_rate
        self._converter = None if device_rate == sample_rate else RateConverter(sample_rate, device_rate)
        self._scratch = np.zeros(SCRATCH_FRAMES, dtype=np.float32)
        self._stream = sd.OutputStream(
            samplerate=device_rate,
            blocksize=blocksize,
            channels=1,
            dtype="float32",
            latency=latency,  # 默认 'high' 会到 200 ms 量级（AC5 教训），必须用低延迟
            device=device,
            callback=self._callback,
        )

    def _callback(self, out, frames, time_info, status):
        if status is not None and getattr(status, "output_underflow", False):
            self.underruns += 1
        dt = frames / self.device_rate  # 输入动力学按设备时间推进
        inp = self.input_source.read(dt)
        if self._converter is None:
            rc = self.core.render_into(inp, out)
        else:
            n_in = self._converter.needed_input(frames)
            if n_in > self._scratch.size:
                self._scratch = np.zeros(n_in + 64, dtype=np.float32)
            scratch = self._scratch[:n_in]
            rc = self.core.render_into(inp, scratch)
            if rc == 0:
                self._converter.convert(scratch, out)
            else:
                out.fill(0.0)
        if rc != 0:
            self.render_errors += 1  # 核心已钳位到上次有效值，输出不中断

    def start(self):
        self._stream.start()

    def stop(self):
        self._stream.stop()
        self._stream.close()

    def latency_seconds(self) -> float:
        return float(self._stream.latency)
