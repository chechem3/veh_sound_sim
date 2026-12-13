"""AC7：稳定性。真实音频流 + 脚本化输入连续跑 60 秒，要求 underrun=0、无异常。

运行时会通过默认输出设备出声（约 60 秒）。
用法：python host-pc/tools/run_stability.py [秒数]
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.audio import AudioOutput  # noqa: E402
from vehsound_host.binding import VehSoundCore, default_preset  # noqa: E402
from vehsound_host.input import ScriptedInput  # noqa: E402
from vehsound_host.main import load_skid_sample  # noqa: E402


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
    core = VehSoundCore(ROOT / "build" / "Release" / "veh_sound.dll")
    core.set_preset(default_preset())
    core.set_skid_sample(load_skid_sample(ROOT / "assets" / "tires_squal_loop.wav"))

    audio = AudioOutput(core, ScriptedInput(), blocksize=256)
    audio.start()
    print(f"连续运行 {seconds:.0f} 秒（会出声）…")
    try:
        time.sleep(seconds)
    finally:
        audio.stop()
    print(
        f"underrun={audio.underruns} 渲染错误={audio.render_errors} "
        f"流延迟≈{audio.latency_seconds() * 1000:.1f} ms"
    )
    if audio.underruns == 0 and audio.render_errors == 0:
        print("AC7 PASS")
        return 0
    print("AC7 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
