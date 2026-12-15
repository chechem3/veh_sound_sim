"""AC7：车辆模型驱动渲染工况 WAV 试听文件（无头，不出声），写到 output/audio/。

踏板脚本 → veh_model 1 ms 步进 → VehSoundInput → veh_sound 渲染。
滑移、转速、挡位全部来自模型：换挡锯齿与转弯侧滑啸叫是自然涌现的，不是脚本曲线。
末尾自检：文件非静音、全油门工况有换挡锯齿、转弯段 slip 上升。
用法：python host-pc/tools/render_scenarios.py [工况编号 ...]   # 不带参数渲染全部
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402
    VehSoundCore, VehModelCore, vehicle_model_default_config, VehModelPedals,
    VehSoundInput, VEH_MODEL_DT, SURFACES, default_preset, preset_from_file,
)
from vehsound_host.main import load_skid_sample  # noqa: E402

SR = 44100
BLOCK = 441  # 10 ms
OUT = ROOT / "output" / "audio"
SOUND_DLL = ROOT / "build" / "synth-core" / "Release" / "veh_sound.dll"
MODEL_DLL = ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll"
SKID_SAMPLE = ROOT / "assets" / "tires_squal_loop.wav"


class ModelRunner:
    """踏板脚本 → 模型 1 ms 步进 → 声音输入；记录 (t, rpm, speed, slip, gear) 轨迹供自检。"""

    def __init__(self):
        self.m = VehModelCore(MODEL_DLL)
        if self.m.init(vehicle_model_default_config()) != 0:
            raise RuntimeError("车辆模型初始化失败")
        self._ped = VehModelPedals()
        self.trace = []

    def block_input(self, t0, dur, pedal_fn):
        """推进 dur 秒模型时间，返回块边界时刻的 VehSoundInput。"""
        steps = int(round(dur / VEH_MODEL_DT))
        for i in range(steps):
            t = t0 + i * VEH_MODEL_DT
            th, br, st, surf, running, cranking = pedal_fn(t)
            self._ped.throttle = th
            self._ped.brake = br
            self._ped.steer = st
            self._ped.gear_request = 0
            self._ped.auto_gearbox = True
            self._ped.surface = surf
            self._ped.running = running
            self._ped.cranking = cranking
            self.m.set_pedals(self._ped)
            self.m.step()
        out = self.m.read_out()
        t_end = t0 + dur
        self.trace.append((t_end, out.rpm, out.speed_kmh, out.slip, out.gear))
        return VehSoundInput(
            rpm=out.rpm,
            throttle=th,
            speed=out.speed_kmh,
            slip=out.slip,
            slip_angle=0.0,
            surface=surf,
            grass=SURFACES[surf] in ("dirt", "gravel", "grass"),
            running=out.running,
            cranking=cranking,
            stall=0.0,
        )


def piecewise(t, points):
    """分段线性插值：points = [(t0, v0), ...]；t 在首点前取首值，末点后取末值。"""
    if t <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return points[-1][1]


# ---- 工况踏板脚本：func(t) -> (throttle, brake, steer, surface, running, cranking) ----

def cold_start(t):
    """冷启动：起动机带动约 1 秒，随后着火回怠速（起动机啸叫与着火瞬间来自模型）。"""
    return (0.0, 0.0, 0.0, 0, t >= 1.0, t < 1.0)


def launch_shifts(t):
    """起步挠胎 + 连升挡：全油门挠胎起步，随后 0.65 油门咬地连续升挡，收油滑行。"""
    if t < 1.0:
        th = 0.0
    elif t < 3.5:
        th = 1.0
    elif t < 10.0:
        th = 0.65
    else:
        th = 0.0
    return (th, 0.0, 0.0, 0, True, False)


def brake_lockup(t):
    """弯前重刹：加速到 ~90 km/h 后踩死刹车抱死，收滑跑再滑行。"""
    if t < 5.0:
        th = 0.7
    else:
        th = 0.0
    br = piecewise(t, [(4.5, 0.0), (5.0, 1.0), (7.0, 1.0), (7.4, 0.0)])
    return (th, br, 0.0, 0, True, False)


def corner_skid(t):
    """转弯侧滑：加速后大转向，前轴侧向滑移饱和 → 啸叫自然出现。"""
    steer = piecewise(t, [(3.5, 0.0), (4.0, 0.35), (8.0, 0.35), (8.5, 0.0)])
    return (0.45, 0.0, steer, 0, True, False)


def corner_wet(t):
    """湿沥青转弯：附着更低（μ0.75），同幅度转向更早饱和。"""
    steer = piecewise(t, [(2.5, 0.0), (3.0, 0.3), (6.0, 0.3), (6.5, 0.0)])
    return (0.4, 0.0, steer, 1, True, False)


def loose_surfaces(t):
    """碎石 → 草皮：油门脉冲在低附着地面打滑，对比地面噪声与更闷的滑胎音色。"""
    th = piecewise(t, [(0.0, 0.0), (1.0, 0.55), (3.0, 0.55), (3.6, 0.1),
                       (5.0, 0.1), (5.6, 0.55), (7.6, 0.55), (8.2, 0.0)])
    surf = 5 if t < 5.0 else 6
    return (th, 0.0, 0.0, surf, True, False)


SCENARIOS = [
    ("01_冷启动_怠速", 8.0, None, cold_start),
    ("02_起步挠胎_连升挡", 12.0, None, launch_shifts),
    ("03_弯前重刹_抱死", 10.0, None, brake_lockup),
    ("04_转弯侧滑", 10.0, None, corner_skid),
    ("05_湿滑转弯", 8.0, None, corner_wet),
    ("06_碎石与草皮", 10.0, None, loose_surfaces),
    ("07_sporty对比_起步挠胎", 12.0,
     ROOT / "host-pc" / "presets" / "sporty.json", launch_shifts),
]


def render(name, dur, preset_path, pedal_fn):
    """渲染一个工况，返回 (数据, 轨迹)。"""
    core = VehSoundCore(SOUND_DLL)
    preset = preset_from_file(preset_path) if preset_path else default_preset()
    core.set_preset(preset)
    core.set_skid_sample(load_skid_sample(SKID_SAMPLE))
    runner = ModelRunner()

    total = int(dur * SR)
    buf = np.zeros(total, dtype=np.float32)
    for i in range(0, total, BLOCK):
        inp = runner.block_input(i / SR, BLOCK / SR, pedal_fn)
        core.render_into(inp, buf[i : i + BLOCK])
    fade = int(0.01 * SR)  # 首尾 10 ms 淡入淡出，避免文件边缘咔哒
    buf[:fade] *= np.linspace(0.0, 1.0, fade)
    buf[-fade:] *= np.linspace(1.0, 0.0, fade)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.wav"
    sf.write(path, buf, SR, subtype="PCM_16")
    print(f"{path.name}  {dur:.0f}s  {path.stat().st_size // 1024} KB")
    return buf, runner.trace


def verify(results):
    """AC7 自检：非静音 / 换挡锯齿 / 转弯滑移上升。"""
    fails = []

    def check(cond, msg):
        print(("PASS: " if cond else "FAIL: ") + msg)
        if not cond:
            fails.append(msg)

    for name, buf, trace in results:
        rms = float(np.sqrt(np.mean(buf.astype(np.float64) ** 2)))
        check(rms > 1e-3, f"{name} 非静音（RMS {rms:.4f}）")

    by_name = {name: trace for name, _, trace in results}
    for name in by_name:
        gears = [row[4] for row in by_name[name]]
        ups = sum(1 for a, b in zip(gears, gears[1:]) if b > a)
        if "升挡" in name:
            check(ups >= 2, f"{name} 换挡锯齿（升挡 {ups} 次 ≥2）")

    corner = by_name["04_转弯侧滑"]
    turn_slip = [row[3] for row in corner if 4.0 <= row[0] <= 8.0]
    check(len(turn_slip) > 0 and max(turn_slip) >= 0.4,
          f"转弯段滑移上升（峰值 {max(turn_slip) if turn_slip else 0:.2f} ≥0.4）")

    if fails:
        print("AC7 FAIL")
        return 1
    print("AC7 PASS")
    return 0


def main(argv):
    picks = {int(a) for a in argv} if argv else set(range(1, len(SCENARIOS) + 1))
    results = []
    for idx, (name, dur, preset_path, pedal_fn) in enumerate(SCENARIOS, start=1):
        if idx not in picks:
            continue
        buf, trace = render(name, dur, preset_path, pedal_fn)
        results.append((name, buf, trace))
    print(f"完成。文件在 {OUT}")
    return verify(results) if len(results) == len(SCENARIOS) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
