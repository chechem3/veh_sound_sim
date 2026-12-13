"""AC4（预期走失败路径）：无效输入被拒绝——返回负错误码、故障位置位、
输出保持无 NaN 且非静音；恢复有效输入后故障位清零。

用法：python host-pc/tools/ac4_input_rejection.py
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


def render_block(core, inp, frames=BLOCK):
    out = np.zeros(frames, dtype=np.float32)
    rc = core.render_into(inp, out)
    return rc, out


def rms(x):
    return float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))


def main():
    core = VehSoundCore(ROOT / "build" / "Release" / "veh_sound.dll")
    core.set_preset(default_preset())
    core.set_skid_sample(load_skid_sample(ROOT / "assets" / "tires_squal_loop.wav"))

    good = VehSoundInput(
        rpm=3000.0, throttle=0.4, speed=60.0, slip=0.0, slip_angle=0.0,
        surface=0, grass=False, running=True, cranking=False, stall=0.0,
    )
    rc, out = render_block(core, good)
    ok = rc == 0 and core.last_fault() == 0
    print(f"有效输入: rc={rc}, fault={core.last_fault()}, RMS={rms(out):.5f}")
    ok = ok and rms(out) > 0.001

    bad = VehSoundInput(
        rpm=float("nan"), throttle=0.4, speed=60.0, slip=0.0, slip_angle=0.0,
        surface=0, grass=False, running=True, cranking=False, stall=0.0,
    )
    rc, out = render_block(core, bad)
    finite = bool(np.all(np.isfinite(out)))
    audible = rms(out) > 0.001
    print(f"NaN 转速: rc={rc}, fault={core.last_fault()}, 全有限={finite}, RMS={rms(out):.5f}")
    ok = ok and rc < 0 and core.last_fault() == 1 and finite and audible

    bad.rpm = -500.0
    rc, out = render_block(core, bad)
    print(f"负转速:   rc={rc}, fault={core.last_fault()}")
    ok = ok and rc < 0 and core.last_fault() == 1

    rc, out = render_block(core, good)
    print(f"恢复有效: rc={rc}, fault={core.last_fault()}")
    ok = ok and rc == 0 and core.last_fault() == 0

    if ok:
        print("AC4 PASS")
        return 0
    print("AC4 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
