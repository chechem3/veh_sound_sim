"""AC7：车辆模型驱动渲染工况 WAV 试听文件（无头，不出声），写到 output/audio/。

踏板脚本 → veh_model 1 ms 步进 → VehSoundInput → veh_sound 渲染。
滑移、转速、挡位全部来自模型：换挡锯齿与转弯侧滑啸叫是自然涌现的，不是脚本曲线。
末尾自检：文件非静音且不削波、全油门工况有换挡锯齿、转弯段 slip 上升。
用法：python host-pc/tools/render_scenarios.py [工况编号 ...]   # 不带参数渲染全部
"""
import ctypes
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402
    SURFACES, VEH_MODEL_DT, VehModelCore, VehModelOut, VehModelPedals, VehSoundCore,
    VehSoundInput, default_preset, preset_from_file,
)
from vehsound_host.main import model_config, model_preset, load_skid_sample  # noqa: E402

SR = 44100
BLOCK = 441  # 10 ms
OUT = ROOT / "output" / "audio"
SOUND_DLL = ROOT / "build" / "synth-core" / "Release" / "veh_sound.dll"
MODEL_DLL = ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll"
SKID_SAMPLE = ROOT / "assets" / "tires_squal_loop.wav"


class ModelRunner:
    """踏板脚本 → 模型 1 ms 步进 → 声音输入；按块记录 (t, rpm, 速度, slip, 挡位) 轨迹供自检。"""

    def __init__(self, preset):
        """preset 决定车辆模型的红线（与应用一致：转速表与声音在同一个转速断油）。"""
        self.m = VehModelCore(MODEL_DLL)
        if self.m.init(model_config(preset)) != 0:
            raise RuntimeError("车辆模型初始化失败")
        self._ped = VehModelPedals(auto_gearbox=True)
        self._out = VehModelOut()
        self.trace = []
        self.render_errors = 0

    def block_input(self, t0, dur, pedal_fn):
        """推进 dur 秒模型时间，返回块末时刻的 VehSoundInput。pedal_fn(t) -> (油门, 刹车, 转向, 路面, 运转, 起动)."""
        th = br = st = surf = 0
        running = cranking = False
        for i in range(int(round(dur / VEH_MODEL_DT))):
            th, br, st, surf, running, cranking = pedal_fn(t0 + i * VEH_MODEL_DT)
            p = self._ped
            p.throttle, p.brake, p.steer = th, br, st
            p.surface, p.running, p.cranking = surf, running, cranking
            self.m.set_pedals(p)
            self.m.step()
        self.m.dll.veh_model_out(self.m._ptr, ctypes.byref(self._out))
        out = self._out
        t_end = t0 + dur
        self.trace.append((t_end, out.rpm, out.speed_kmh, out.slip, out.gear))
        return VehSoundInput(
            rpm=out.rpm,
            throttle=th,
            speed=abs(out.speed_kmh),  # 模型给的是车身系纵向速度（带符号），声音核心要求非负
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


# ---- 工况踏板脚本：func(t) -> (油门, 刹车, 转向, 路面, 运转, 起动) ----

def cold_start(t):
    """冷启动：起动机带动约 1 秒，随后着火回怠速（起动机啸叫与着火瞬间来自模型）。"""
    return (0.0, 0.0, 0.0, 0, t >= 1.0, t < 1.0)


def launch_shifts(t):
    """烧胎起步 + 连升挡：全油门烧胎起步，车速追上后升挡咬地，收一点油门连续升挡，最后滑行。"""
    if t < 2.5:
        th = 1.0
    elif t < 10.0:
        th = 0.65
    else:
        th = 0.0
    return (th, 0.0, 0.0, 0, True, False)


def brake_lockup(t):
    """弯前重刹：全油门加速后踩死刹车，前轮先抱死、后轮随后，停住后松开。"""
    th = 1.0 if t < 6.0 else 0.0
    br = piecewise(t, [(5.8, 0.0), (6.0, 1.0), (8.6, 1.0), (9.0, 0.0)])
    return (th, br, 0.0, 0, True, False)


def corner_understeer(t):
    """收油入弯推头：以不烧胎的 0.5 油门加速到约 55 km/h，收油打方向 2 秒，
    前轴到达附着极限啸叫，回正后消失。"""
    if 6.0 <= t < 8.0:
        return (0.15, 0.0, 0.35, 0, True, False)
    return (0.5, 0.0, 0.0, 0, True, False)


def corner_wet(t):
    """湿沥青收油入弯：附着 0.75，用不烧胎的 0.25 油门加速到约 48 km/h 再打方向，比干地更早到极限。"""
    if 6.5 <= t < 8.5:
        return (0.1, 0.0, 0.3, 1, True, False)
    return (0.25, 0.0, 0.0, 1, True, False)


def power_slide(t):
    """动力甩尾：加速后带油门大方向，内侧后轮失去载荷被开放差速器空转，车尾滑出。"""
    if 4.5 <= t < 8.0:
        return (0.45, 0.0, 0.35, 0, True, False)
    return (0.7, 0.0, 0.0, 0, True, False)


def loose_surfaces(t):
    """碎石 → 草皮：油门脉冲在低附着地面打滑，对比地面噪声与更闷的滑胎音色。"""
    th = piecewise(t, [(0.0, 0.0), (1.0, 0.55), (3.0, 0.55), (3.6, 0.1),
                       (5.0, 0.1), (5.6, 0.55), (7.6, 0.55), (8.2, 0.0)])
    surf = 5 if t < 5.0 else 6
    return (th, 0.0, 0.0, surf, True, False)


SPORTY = ROOT / "host-pc" / "presets" / "sporty.json"
SCENARIOS = [
    ("01_冷启动_怠速", 8.0, None, cold_start),
    ("02_烧胎起步_连升挡", 12.0, None, launch_shifts),
    ("03_弯前重刹_抱死", 10.0, None, brake_lockup),
    ("04_收油入弯_推头啸叫", 10.0, None, corner_understeer),
    ("05_湿沥青入弯", 10.0, None, corner_wet),
    ("06_动力甩尾", 9.0, None, power_slide),
    ("07_碎石与草皮", 10.0, None, loose_surfaces),
    ("08_sporty对比_烧胎起步", 12.0, SPORTY, launch_shifts),
]
# 自检窗口：(工况名关键字, 起止秒)
TURN_WINDOW = ("收油入弯", 6.0, 8.0)
WET_WINDOW = ("湿沥青", 6.5, 8.5)
SHIFT_KEYWORD = "升挡"


def render(name, dur, preset_path, pedal_fn):
    """渲染一个工况，返回 (数据, 轨迹)。preset 的处理与 --input model 一致。"""
    core = VehSoundCore(SOUND_DLL)
    preset = preset_from_file(preset_path) if preset_path else default_preset()
    assert core.set_preset(model_preset(preset)) == 0
    core.set_skid_sample(load_skid_sample(SKID_SAMPLE))
    runner = ModelRunner(preset)

    total = int(dur * SR)
    buf = np.zeros(total, dtype=np.float32)
    for i in range(0, total, BLOCK):
        inp = runner.block_input(i / SR, BLOCK / SR, pedal_fn)
        if core.render_into(inp, buf[i : i + BLOCK]) != 0:
            runner.render_errors += 1  # 核心沿用上次有效值继续出声，但这是输入映射有问题的信号
    fade = int(0.01 * SR)  # 首尾 10 ms 淡入淡出，避免文件边缘咔哒
    buf[:fade] *= np.linspace(0.0, 1.0, fade)
    buf[-fade:] *= np.linspace(1.0, 0.0, fade)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.wav"
    sf.write(path, buf, SR, subtype="PCM_16")
    print(f"{path.name}  {dur:.0f}s  {path.stat().st_size // 1024} KB  渲染错误 {runner.render_errors}")
    return buf, runner.trace, runner.render_errors


def verify(results):
    """AC7 自检：非静音且不削波 / 换挡锯齿 / 转弯段滑移上升。"""
    fails = []

    def check(cond, msg):
        print(("PASS: " if cond else "FAIL: ") + msg)
        if not cond:
            fails.append(msg)

    by_name = {name: (buf, trace, errs) for name, buf, trace, errs in results}
    for name, (buf, _, errs) in by_name.items():
        check(errs == 0, f"{name} 声音核心无渲染错误（{errs} 个块）")
        f64 = buf.astype(np.float64)
        rms = float(np.sqrt(np.mean(f64 ** 2)))
        peak = float(np.max(np.abs(f64)))
        check(rms > 1e-3, f"{name} 非静音（RMS {rms:.4f}）")
        check(peak < 0.999, f"{name} 不削波（峰值 {peak:.3f}）")

    for name, (_, trace, _) in by_name.items():
        if SHIFT_KEYWORD not in name:
            continue
        # 每次升挡：升挡前 0.5 s 内的最高转速 → 升挡后 0.6 s 内的最低转速，回落应超过 15%
        teeth = []
        for (_, _, _, _, g0), (t1, _, _, _, g1) in zip(trace, trace[1:]):
            if g1 > g0:
                before = max(r for tb, r, _, _, _ in trace if t1 - 0.5 <= tb <= t1)
                after = min(r for ta, r, _, _, _ in trace if t1 <= ta <= t1 + 0.6)
                teeth.append((before, after))
        ok = len(teeth) >= 2 and all(a <= 0.85 * b for b, a in teeth)
        check(ok, f"{name} rpm 曲线含换挡锯齿（升挡 {len(teeth)} 次："
              + "，".join(f"{b:.0f}→{a:.0f} rpm" for b, a in teeth) + "）")

    for keyword, t0, t1 in (TURN_WINDOW, WET_WINDOW):
        name = next(n for n in by_name if keyword in n)
        trace = by_name[name][1]
        before = [row[3] for row in trace if t0 - 1.5 <= row[0] < t0]
        turn = [row[3] for row in trace if t0 <= row[0] <= t1]
        base = max(before) if before else 0.0
        check(max(turn) >= 0.4 and max(turn) > base + 0.3,
              f"{name} 转弯段 slip 上升（入弯前 {base:.2f} → 弯中 {max(turn):.2f}）")

    if fails:
        print(f"AC7 FAIL（{len(fails)} 条未过）")
        return 1
    print("AC7 PASS")
    return 0


def main(argv):
    picks = {int(a) for a in argv} if argv else set(range(1, len(SCENARIOS) + 1))
    results = []
    for idx, (name, dur, preset_path, pedal_fn) in enumerate(SCENARIOS, start=1):
        if idx not in picks:
            continue
        results.append((name, *render(name, dur, preset_path, pedal_fn)))
    print(f"完成。文件在 {OUT}")
    return verify(results) if len(results) == len(SCENARIOS) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
