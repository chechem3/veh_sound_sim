"""AC8：preset 热切换。同一输入在两份 preset 下输出应明显不同；
坏 preset 被核心拒绝、宿主回退缺省。

用法：python host-pc/tools/verify_preset_swap.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import (  # noqa: E402
    VehSoundCore, default_preset, preset_from_file, VehSoundInput,
)
from vehsound_host.main import load_preset, load_skid_sample  # noqa: E402

SR = 44100
BLOCK = 441


def rms(x):
    return float(np.sqrt(np.mean(x.astype(np.float64) ** 2)))


def render_second(core, inp):
    total = SR
    buf = np.zeros(total, dtype=np.float32)
    for i in range(0, total, BLOCK):
        core.render_into(inp, buf[i : i + BLOCK])
    return buf


def main():
    presets_dir = ROOT / "host-pc" / "presets"
    preset_a = preset_from_file(presets_dir / "default.json")
    preset_b = preset_from_file(presets_dir / "sporty.json")
    core = VehSoundCore(ROOT / "build" / "Release" / "veh_sound.dll")
    core.set_skid_sample(load_skid_sample(ROOT / "assets" / "tires_squal_loop.wav"))

    inp = VehSoundInput(
        rpm=7000.0, throttle=1.0, speed=120.0, slip=0.6, slip_angle=0.0,
        surface=0, grass=False, running=True, cranking=False, stall=0.0,
    )
    core.set_preset(preset_a)
    rms_a = rms(render_second(core, inp))
    core.set_preset(preset_b)
    rms_b = rms(render_second(core, inp))
    print(f"default RMS={rms_a:.5f} | sporty RMS={rms_b:.5f}")
    diff = abs(rms_a - rms_b) / max(rms_a, rms_b, 1e-9)
    ok = diff > 0.05

    bad = preset_a
    bad.format_version = 999
    rc = core.set_preset(bad)
    print(f"坏版本号 preset: 核心 rc={rc}（期望 <0）")
    ok = ok and rc < 0

    fallback = load_preset(presets_dir / "does_not_exist.json")
    ok = ok and fallback.format_version == default_preset().format_version
    print("无效 preset 文件回退缺省: OK" if ok else "无效 preset 文件回退缺省: FAIL")

    if ok:
        print("AC8 PASS")
        return 0
    print("AC8 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
