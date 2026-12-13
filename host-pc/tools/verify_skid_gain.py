"""AC3：滑胎增益曲线。引擎静音（engine_gain=0）下扫滑移量，检验：
阈值（缺省 0.4）以下 RMS≈0；超过阈值后 RMS 单调不降；满滑移明显可闻。

用法：python host-pc/tools/verify_skid_gain.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import VehSoundCore, default_preset, VehSoundInput  # noqa: E402
from vehsound_host.main import load_skid_sample  # noqa: E402

SR = 44100
BLOCK = 441
STEP_SECONDS = 1.0
SETTLE_SECONDS = 0.5


def main():
    core = VehSoundCore(ROOT / "build" / "Release" / "veh_sound.dll")
    preset = default_preset()
    preset.engine_gain = 0.0  # 只听滑胎层
    core.set_preset(preset)
    core.set_skid_sample(load_skid_sample(ROOT / "assets" / "tires_squal_loop.wav"))

    sweep = [round(x * 0.1, 1) for x in range(11)]
    step = int(STEP_SECONDS * SR)
    settle = int(SETTLE_SECONDS * SR)
    rms_values = {}
    for slip in sweep:
        inp = VehSoundInput(
            rpm=1500.0, throttle=0.2, speed=60.0, slip=slip, slip_angle=0.0,
            surface=0, grass=False, running=True, cranking=False, stall=0.0,
        )
        buf = np.zeros(step, dtype=np.float32)
        for i in range(0, step, BLOCK):
            core.render_into(inp, buf[i : i + BLOCK])
        steady = buf[settle:]
        rms_values[slip] = float(np.sqrt(np.mean(steady.astype(np.float64) ** 2)))

    print("slip   RMS")
    for slip in sweep:
        print(f"{slip:.1f}  {rms_values[slip]:.6f}")

    ok = True
    for slip in (0.0, 0.1, 0.2, 0.3):
        if rms_values[slip] > 1e-5:
            print(f"FAIL: 阈值以下 slip={slip} 仍有输出 RMS={rms_values[slip]}")
            ok = False
    above = [s for s in sweep if s >= 0.5]
    for a, b in zip(above, above[1:]):
        if rms_values[b] < rms_values[a] - 1e-6:
            print(f"FAIL: 非单调 {a}->{b}: {rms_values[a]}->{rms_values[b]}")
            ok = False
    if rms_values[1.0] < 0.01:
        print(f"FAIL: 满滑移输出太小 RMS={rms_values[1.0]}")
        ok = False
    if ok:
        print("AC3 PASS")
        return 0
    print("AC3 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
