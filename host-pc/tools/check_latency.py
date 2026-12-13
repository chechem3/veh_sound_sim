"""AC5：延迟上限检查。打开真实输出流，读设备报告的延迟；超过 100 ms 判 FAIL。
滑条动作到可闻变化的主观复核由使用者在试听时确认（报告里记录配置）。

用法：python host-pc/tools/check_latency.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.audio import AudioOutput  # noqa: E402
from vehsound_host.binding import VehSoundCore, default_preset  # noqa: E402
from vehsound_host.input import ScriptedInput  # noqa: E402
from vehsound_host.main import load_skid_sample  # noqa: E402


def main():
    core = VehSoundCore(ROOT / "build" / "Release" / "veh_sound.dll")
    core.set_preset(default_preset())
    core.set_skid_sample(load_skid_sample(ROOT / "assets" / "tires_squal_loop.wav"))
    audio = AudioOutput(core, ScriptedInput(), blocksize=256)
    audio.start()
    try:
        reported = audio.latency_seconds()
    finally:
        audio.stop()
    block_ms = 256 / 44100 * 1000
    # 设备报告为 0（宿主不支持）时退回保守估算：4 块缓冲
    effective = reported if reported > 0 else (256 * 4) / 44100
    print(
        f"设备报告延迟 {reported * 1000:.1f} ms | 保守估算 {effective * 1000:.1f} ms | "
        f"单块 {block_ms:.1f} ms"
    )
    if effective < 0.1:
        print("AC5 PASS（数值部分；听感复核见实现报告）")
        return 0
    print("AC5 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
