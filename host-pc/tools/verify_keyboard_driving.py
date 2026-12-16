"""键盘驾驶端到端：用虚拟键盘驱动真实的交互循环（ui.run_loop + 音频流 + 车辆模型 + 声音核心），
逐个验证每个按键的处理，以及模型时间是否跟得上真实时间。

真实按键事件没法在测试里注入；这里替换的是"某个键现在是否按着"的查询函数
（vehsound_host.input._key_held），键名到虚拟键码的映射另行核对。
运行时会出声（约 30 秒）。

用法：python host-pc/tools/verify_keyboard_driving.py
"""
import io
import sys
import threading
import time
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from sim_harness import Checker  # noqa: E402
from vehsound_host import input as inp  # noqa: E402
from vehsound_host.audio import AudioOutput  # noqa: E402
from vehsound_host.binding import (  # noqa: E402
    VehModelCore, VehSoundCore, default_preset,
)
from vehsound_host.input import ModelInput  # noqa: E402
from vehsound_host.main import load_skid_sample, model_config, model_preset  # noqa: E402
from vehsound_host.ui import run_loop  # noqa: E402

SOUND_DLL = ROOT / "build" / "synth-core" / "Release" / "veh_sound.dll"
MODEL_DLL = ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll"
SAMPLE = ROOT / "assets" / "tires_squal_loop.wav"

# 时间轴（秒）：(时刻, "按下"/"松开", 键)，按时间升序。
# 油门和刹车是"保持量"：W/S 增减油门、X/Z 增减刹车，松手后停在当前值上，所以刹车前要先收油。
TIMELINE = [
    (1.0, "按下", "r"), (1.1, "松开", "r"),
    (3.0, "按下", "w"), (4.5, "松开", "w"),      # 油门 0 → 0.82
    (5.5, "按下", "s"), (6.5, "松开", "s"),      # 油门 0.82 → 0.27
    (7.0, "按下", "t"), (7.1, "松开", "t"),
    (7.6, "按下", "e"), (7.8, "松开", "e"),      # 按住 0.2 s：比常人敲一下还久，也只能换一次挡
    (8.4, "按下", "q"), (8.6, "松开", "q"),
    (9.2, "按下", "t"), (9.3, "松开", "t"),
    (9.6, "按下", "s"), (10.2, "松开", "s"),     # 油门收到 0
    (10.5, "按下", "x"), (12.0, "松开", "x"),    # 刹车 0 → 1.0，停住
    (13.4, "按下", "z"), (14.9, "松开", "z"),    # 刹车 1.0 → 0
    (15.2, "按下", "w"), (16.7, "松开", "w"),    # 再加速
    (17.0, "按下", "d"), (17.6, "松开", "d"),    # 右转后松手回正
    (18.3, "按下", "a"), (18.7, "松开", "a"),    # 左转后松手回正
    (19.3, "按下", "s"),                    # 收油到 0
    (20.5, "按下", "x"),                    # 停住（右脚还没完全离开油门就开始踩刹车）
    (20.9, "松开", "s"),
    (22.0, "松开", "x"),
    (22.8, "按下", "z"), (24.3, "松开", "z"),
    (24.7, "按下", "g"), (24.8, "松开", "g"),
    (25.2, "按下", "g"), (25.3, "松开", "g"),
    (25.7, "按下", "g"), (25.8, "松开", "g"),
    (26.4, "按下", "b"), (26.5, "松开", "b"),
    (26.9, "按下", "b"), (27.0, "松开", "b"),
    (27.6, "按下", "r"), (27.7, "松开", "r"),    # 熄火
    (29.4, "按下", "esc"),
]


def timeline_is_consistent():
    """时间轴自洽：按时间升序（播放线程照列表顺序走，乱序会让按键时刻全错）；
    每个键 按下/松开 交替；结束时除 Esc 外都松开。"""
    if any(TIMELINE[i][0] > TIMELINE[i + 1][0] for i in range(len(TIMELINE) - 1)):
        return False
    down = set()
    for _, action, key in TIMELINE:
        if (action == "按下") == (key in down):
            return False
        (down.add if action == "按下" else down.discard)(key)
    return down == {"esc"}


class VirtualKeys:
    def __init__(self):
        self.held = set()
        self._lock = threading.Lock()

    def is_held(self, vk):
        with self._lock:
            return vk in self.held

    def set(self, vk, down):
        with self._lock:
            (self.held.add if down else self.held.discard)(vk)


def main():
    c = Checker("键盘驾驶")
    vk = ModelInput._VK

    # 键名 → 虚拟键码：字母键 = 大写 ASCII，方向键与 Esc 是 Windows 固定值
    letters = {"w": 0x57, "s": 0x53, "x": 0x58, "z": 0x5A, "a": 0x41, "d": 0x44,
               "q": 0x51, "e": 0x45, "t": 0x54, "g": 0x47, "r": 0x52, "b": 0x42}
    fixed = {"esc": 0x1B, "left": 0x25, "right": 0x27}
    c.check(vk == {**letters, **fixed}, f"键名到虚拟键码的映射正确（{len(vk)} 个键）")
    c.check(timeline_is_consistent(), "按键时间轴自洽（升序、按下/松开成对）")
    if c.fails:
        return c.finish()  # 时间轴乱序时后面的断言没有意义

    keys = VirtualKeys()
    real_held = inp._key_held
    inp._key_held = keys.is_held

    # preset 与车辆模型参数的组装同 --input model
    base = default_preset()
    sound = VehSoundCore(SOUND_DLL)
    assert sound.set_preset(model_preset(base)) == 0
    sound.set_skid_sample(load_skid_sample(SAMPLE))
    model = VehModelCore(MODEL_DLL)
    if model.init(model_config(base)) != 0:
        raise RuntimeError("车辆模型初始化失败")
    source = ModelInput(model)
    audio = AudioOutput(sound, source, blocksize=256)

    model_time = [0.0]
    orig_read = source.read

    def counting_read(dt):
        model_time[0] += max(0.0, dt)
        return orig_read(dt)

    source.read = counting_read

    samples, stop = [], threading.Event()

    def sampler():
        while not stop.wait(0.02):
            samples.append((time.perf_counter() - t0, source.throttle, source.brake, source.steer,
                            source.rpm, source.speed_kmh, source.gear, source.surface, source.running,
                            source.cranking, source.auto_gearbox))

    t0 = time.perf_counter()

    def player():
        for t, action, key in TIMELINE:
            delay = t0 + t - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            keys.set(vk[key], action == "按下")

    audio.start()
    threads = [threading.Thread(target=fn, daemon=True) for fn in (sampler, player)]
    for th in threads:
        th.start()
    with redirect_stdout(io.StringIO()):  # 状态行用 \r 原地刷新，不放进测试输出
        run_loop(audio, source, sound)
    wall = time.perf_counter() - t0
    stop.set()
    audio.stop()
    inp._key_held = real_held

    def at(t):
        """时刻 t（含）之前的最后一个采样。"""
        return max((s for s in samples if s[0] <= t), key=lambda s: s[0], default=samples[0])

    def window(t1, t2):
        return [s for s in samples if t1 <= s[0] <= t2]

    (T, THR, BRK, STR, RPM, SPD, GEAR, SURF, RUN, CRANK, AUTO) = range(11)

    idle_held = [name for name, code in vk.items() if real_held(code)]
    print(f"INFO: 此刻真实键盘上按着的受控按键：{idle_held or '无'}")

    c.check(at(1.4)[RUN] and 850 <= at(2.8)[RPM] <= 950,
            f"R 着火：1.4 s 时运转中，怠速转速 {at(2.8)[RPM]:.0f} rpm")
    c.check(0.80 <= at(4.5)[THR] <= 0.85 and at(4.3)[GEAR] == 1 and at(5.0)[SPD] > 8.0,
            f"W 按住 1.5 s：油门升到 {at(4.5)[THR]:.2f}（应≈0.82，0.55/s）、挂入 1 挡、5.0 s 时车速 {at(5.0)[SPD]:.1f} km/h")
    c.check(0.24 <= at(6.5)[THR] <= 0.30, f"S 按住 1 s：油门降到 {at(6.5)[THR]:.2f}（应≈0.27）")
    c.check(not at(7.3)[AUTO], "T：切到手动模式")
    gear_before, gear_after = at(7.5)[GEAR], at(8.2)[GEAR]
    c.check(gear_after == gear_before + 1, f"E 按住 0.2 s：只升一挡（{gear_before} → {gear_after} 挡）")
    gear_after_q = at(9.0)[GEAR]
    c.check(gear_after_q == gear_after - 1, f"Q：降一挡（{gear_after} → {gear_after_q} 挡）")
    c.check(at(9.5)[AUTO], "T：切回自动模式")
    c.check(at(10.4)[THR] <= 0.01, f"S 再按 0.6 s：油门收到 {at(10.4)[THR]:.2f}")
    c.check(at(12.0)[BRK] >= 0.99 and at(13.2)[SPD] < 3.0,
            f"X 按住 1.5 s：刹车踩到 {at(12.0)[BRK]:.2f}，13.2 s 时车速 {at(13.2)[SPD]:.1f} km/h（停住）")
    c.check(at(15.0)[BRK] <= 0.01, f"Z 按住 1.5 s：刹车松到 {at(15.0)[BRK]:.2f}")
    c.check(at(16.7)[THR] >= 0.80, f"W 再按 1.5 s：油门回到 {at(16.7)[THR]:.2f}")
    v_steer = at(17.0)[SPD]
    d_peak = max(s[STR] for s in window(17.0, 17.7))
    a_peak = min(s[STR] for s in window(18.3, 18.8))
    c.check(0.75 <= d_peak <= 0.90 and abs(at(18.1)[STR]) < 0.05,
            f"D 按住 0.6 s（车速 {v_steer:.0f} km/h）：转向到 {d_peak:+.2f}（应≈+0.84，1.4/s），"
            f"松手 0.5 s 内回正到 {at(18.1)[STR]:+.3f}")
    c.check(-0.62 <= a_peak <= -0.50 and abs(at(19.1)[STR]) < 0.05,
            f"A 按住 0.4 s：转向到 {a_peak:+.2f}（应≈−0.56），松手后回正到 {at(19.1)[STR]:+.3f}")
    c.check(at(20.9)[THR] <= 0.01 and at(22.0)[BRK] >= 0.99 and at(22.6)[SPD] < 3.0,
            f"收油后再刹停：20.9 s 油门 {at(20.9)[THR]:.2f}，22.0 s 刹车 {at(22.0)[BRK]:.2f}，"
            f"22.6 s 车速 {at(22.6)[SPD]:.1f} km/h")
    c.check(at(24.4)[BRK] <= 0.01, f"Z：刹车松到 {at(24.4)[BRK]:.2f}")
    c.check([at(t)[SURF] for t in (25.0, 25.5, 26.0)] == [1, 2, 3], "G 按三下：路面 asphalt → asphalt_wet → cobble → ice")
    c.check(at(26.7)[CRANK] and not at(27.2)[CRANK], "B：起动机开关开、关")
    c.check(not at(27.9)[RUN] and at(29.2)[RPM] < 50, f"R：熄火，转速降到 {at(29.2)[RPM]:.0f} rpm")
    c.check(29.4 <= wall <= 31.5, f"Esc：退出交互循环（共运行 {wall:.1f} s）")
    c.check(abs(model_time[0] - wall) / wall < 0.03,
            f"模型时间跟得上真实时间（音频回调累计 {model_time[0]:.2f} s，实际 {wall:.2f} s）")
    c.check(audio.underruns == 0 and audio.render_errors == 0,
            f"全程音频流 underrun={audio.underruns}、渲染错误={audio.render_errors}")
    return c.finish()


if __name__ == "__main__":
    sys.exit(main())
