"""AC2：点火频率验证。恒定 RPM=3000（四缸）→ 期望 3000/60×2 = 100 Hz ±2%。

用法（仓库根）：host-pc/.venv 用法 python host-pc/tools/verify_firing_freq.py
依赖 build/synth-core/Release/veh_sound.dll（先跑 _build.bat）。
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.binding import VehSoundCore, default_preset, VehSoundInput  # noqa: E402
from vehsound_host.main import DEFAULT_DLL  # noqa: E402

SR = 44100
SECONDS = 3.0
BLOCK = 441
RPM = 3000.0
EXPECTED_HZ = RPM / 60.0 * 2.0  # 四缸四冲程：每转两次点火


def main():
    core = VehSoundCore(DEFAULT_DLL)
    core.set_preset(default_preset())

    inp = VehSoundInput(
        rpm=RPM, throttle=0.3, speed=60.0, slip=0.0, slip_angle=0.0,
        surface=0, grass=False, running=True, cranking=False, stall=0.0,
    )
    total = int(SECONDS * SR)
    buf = np.zeros(total, dtype=np.float32)
    for i in range(0, total, BLOCK):
        core.render_into(inp, buf[i : i + BLOCK])

    steady = buf[int(SR * 1.0):]  # 跳过前 1 秒的平滑过渡
    spec = np.abs(np.fft.rfft(steady * np.hanning(len(steady))))
    freqs = np.fft.rfftfreq(len(steady), 1.0 / SR)
    band = (freqs >= EXPECTED_HZ * 0.9) & (freqs <= EXPECTED_HZ * 1.15)
    peak = float(freqs[band][int(np.argmax(spec[band]))])
    err = abs(peak - EXPECTED_HZ) / EXPECTED_HZ
    print(f"点火频率峰: {peak:.2f} Hz（期望 {EXPECTED_HZ:.0f} Hz，误差 {err * 100:.2f}%）")
    if err <= 0.02:
        print("AC2 PASS")
        return 0
    print("AC2 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
