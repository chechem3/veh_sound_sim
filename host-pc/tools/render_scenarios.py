"""渲染若干工况的 WAV 试听文件（无头，不出声），写到 output/audio/（不进 git）。

用法：python host-pc/tools/render_scenarios.py [工况编号 ...]   # 不带参数渲染全部
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402
    VehSoundCore, default_preset, preset_from_file, VehSoundInput,
)
from vehsound_host.main import load_skid_sample  # noqa: E402

SR = 44100
BLOCK = 441  # 10 ms
OUT = ROOT / "output" / "audio"


def piecewise(t, points):
    """分段线性插值：points = [(t0, v0), ...]；t 在首点前取首值，末点后取末值。"""
    if t <= points[0][0]:
        return points[0][1]
    for (t0, v0), (t1, v1) in zip(points, points[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return points[-1][1]


def const(v):
    return lambda t: v


def run(name, dur, preset, func):
    core = VehSoundCore(ROOT / "build" / "Release" / "veh_sound.dll")
    core.set_preset(preset)
    core.set_skid_sample(load_skid_sample(ROOT / "assets" / "tires_squal_loop.wav"))
    total = int(dur * SR)
    buf = np.zeros(total, dtype=np.float32)
    inp = VehSoundInput(
        rpm=0.0, throttle=0.0, speed=0.0, slip=0.0, slip_angle=0.0,
        surface=0, grass=False, running=False, cranking=False, stall=0.0,
    )
    for i in range(0, total, BLOCK):
        t = i / SR
        p = func(t)
        inp.rpm = p.get("rpm", 0.0)
        inp.throttle = p.get("throttle", 0.0)
        inp.speed = p.get("speed", 0.0)
        inp.slip = p.get("slip", 0.0)
        inp.surface = p.get("surface", 0)
        inp.grass = bool(p.get("grass", False))
        inp.running = bool(p.get("running", True))
        inp.cranking = bool(p.get("cranking", False))
        inp.stall = p.get("stall", 0.0)
        core.render_into(inp, buf[i : i + BLOCK])
    fade = int(0.01 * SR)  # 首尾 10 ms 淡入淡出，避免文件边缘咔哒
    buf[:fade] *= np.linspace(0.0, 1.0, fade)
    buf[-fade:] *= np.linspace(1.0, 0.0, fade)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.wav"
    sf.write(path, buf, SR, subtype="PCM_16")
    print(f"{path.name}  {dur:.0f}s  {path.stat().st_size // 1024} KB")


# ---- 工况定义：func(t) -> 输入参数字典 ----

def cold_start(t):
    """冷启动：起动机带动约 1 秒，随后着火回怠速（能听到起动机啸叫与着火瞬间）。"""
    cranking = t < 1.0
    rpm = piecewise(t, [(0.0, 250.0), (1.0, 250.0), (1.35, 900.0)]) if t >= 1.0 else 250.0
    return dict(rpm=rpm, throttle=0.0, speed=0.0, running=t >= 1.0, cranking=cranking)


def throttle_rise(t):
    """油门起落：怠速 → 踩到 ~3000 → 松回怠速（听引擎随油门的音色变化与怠速不稳）。"""
    throttle = piecewise(t, [(0.0, 0.0), (1.2, 0.4), (5.0, 0.4), (6.5, 0.12), (9.2, 0.12), (9.7, 0.0)])
    return dict(rpm=900.0 + throttle * 5400.0, throttle=throttle, speed=60.0 * min(1.0, throttle * 3))


def wot_default(t):
    """全油门两连升挡：三次拉到 6300 断油区（听断油节奏），收油滑行。"""
    rpm = piecewise(t, [
        (0.3, 900.0), (2.2, 6300.0), (2.5, 3200.0),
        (4.4, 6300.0), (4.7, 3200.0),
        (6.6, 6300.0),
        (7.3, 6300.0), (11.0, 1100.0),
    ])
    throttle = piecewise(t, [(0.0, 0.0), (0.3, 1.0), (7.0, 1.0), (7.6, 0.0)])
    speed = piecewise(t, [(0.3, 30.0), (7.3, 180.0), (11.0, 120.0)])
    return dict(rpm=rpm, throttle=throttle, speed=speed)


def skid_asphalt(t):
    """沥青滑胎：两次进弯打滑（0.9 深滑 + 一次短促修正）。"""
    rpm = piecewise(t, [(0.0, 3100.0), (3.0, 3400.0), (6.0, 3200.0)])
    slip = piecewise(t, [
        (0.0, 0.0), (2.0, 0.0), (2.6, 0.9), (4.8, 0.9),
        (5.4, 0.15), (6.5, 0.15), (7.0, 0.8), (8.5, 0.8), (9.4, 0.0),
    ])
    return dict(rpm=rpm, throttle=0.45, speed=90.0, slip=slip, surface=0)


def skid_wet(t):
    """湿沥青滑胎：滑移更浅、路面系数更高（1.67），听湿滑路面的音色差。"""
    slip = piecewise(t, [(0.0, 0.0), (1.5, 0.0), (2.1, 0.7), (4.0, 0.7), (4.6, 0.1), (6.5, 0.1)])
    return dict(rpm=3000.0, throttle=0.4, speed=80.0, slip=slip, surface=1)


def loose_surfaces(t):
    """碎石 → 草皮：同一组滑移动作，对比松软路面的地面噪声与更闷的滑胎。"""
    slip = piecewise(t, [(0.0, 0.0), (1.5, 0.0), (2.2, 0.55), (4.2, 0.55), (5.0, 0.3),
                         (6.0, 0.3), (6.6, 0.45), (8.5, 0.45), (9.4, 0.0)])
    gravel = t < 5.0
    return dict(rpm=2600.0, throttle=0.35, speed=60.0, slip=slip,
                surface=5 if gravel else 6, grass=not gravel and False or (t >= 5.0))


def wot_sporty(t):
    """sporty preset 对比：断油上限 7200、滑移阈值 0.25、音高模式 1。"""
    rpm = piecewise(t, [
        (0.3, 900.0), (2.5, 7200.0), (2.8, 3400.0),
        (5.0, 7200.0), (5.3, 3400.0),
        (7.4, 7200.0),
        (8.0, 7200.0), (11.5, 1100.0),
    ])
    throttle = piecewise(t, [(0.0, 0.0), (0.3, 1.0), (7.8, 1.0), (8.4, 0.0)])
    speed = piecewise(t, [(0.3, 30.0), (8.0, 190.0), (11.5, 120.0)])
    return dict(rpm=rpm, throttle=throttle, speed=speed)


SCENARIOS = [
    ("01_冷启动_怠速", 8.0, default_preset(), cold_start),
    ("02_油门起落", 10.0, default_preset(), throttle_rise),
    ("03_全油门_断油_升挡", 12.0, default_preset(), wot_default),
    ("04_沥青滑胎", 10.0, default_preset(), skid_asphalt),
    ("05_湿沥青滑胎", 8.0, default_preset(), skid_wet),
    ("06_碎石与草皮", 10.0, default_preset(), loose_surfaces),
    ("07_sporty对比_全油门", 12.0, preset_from_file(ROOT / "host-pc" / "presets" / "sporty.json"), wot_sporty),
]


def main(argv):
    picks = {int(a) for a in argv} if argv else set(range(1, len(SCENARIOS) + 1))
    for idx, (name, dur, preset, func) in enumerate(SCENARIOS, start=1):
        if idx not in picks:
            continue
        run(name, dur, preset, func)
    print(f"完成。文件在 {OUT}")


if __name__ == "__main__":
    main(sys.argv[1:])
