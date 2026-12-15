"""AC5：集成——车辆模型驱动声音核心（与 --input model 同管线）连续跑 60 秒真实音频流。

踏板脚本覆盖冷启动/挠胎起步/升挡/重刹/转向/路面循环/巡航，underrun=0、渲染错误=0 为过。
运行时会通过默认输出设备出声（约 60 秒）。
用法：python host-pc/tools/run_stability.py [秒数]
"""
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "host-pc"))

from vehsound_host.audio import AudioOutput  # noqa: E402
from vehsound_host.binding import (  # noqa: E402
    VehSoundCore, VehModelCore, vehicle_model_default_config,
    default_preset, preset_with_headroom, SURFACES,
)
from vehsound_host.input import ModelInput  # noqa: E402
from vehsound_host.main import (  # noqa: E402
    load_skid_sample, MODEL_HEADROOM, DEFAULT_DLL, DEFAULT_MODEL_DLL, DEFAULT_PRESET,
)

SOUND_DLL = ROOT / "build" / "synth-core" / "Release" / "veh_sound.dll"
MODEL_DLL = ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll"


def apply_script(source, t):
    """把时间轴脚本写到 ModelInput 的踏板字段上（音频回调每块读取）。"""
    if t < 1.2:
        source.cranking, source.running, source.throttle = True, False, 0.0
    elif t < 2.5:  # 着火回怠速
        source.cranking, source.running, source.throttle = False, True, 0.0
    elif t < 5.5:  # 全油门起步挠胎
        source.throttle = 1.0
    elif t < 17.0:  # 0.65 油门连续升挡（换挡锯齿）
        source.throttle = 0.65
    elif t < 20.0:  # 弯前重刹（抱死）
        source.throttle = 0.0
        source.brake = 0.9
    elif t < 27.0:  # 转向脉冲（侧滑啸叫）
        source.brake = 0.0
        source.throttle = 0.5
        source.steer = 0.4 * math.sin((t - 20.0) * 1.2)
    elif t < 43.0:  # 七种路面循环，各 2 s
        source.steer = 0.0
        source.throttle = 0.4
        source.surface = int((t - 27.0) / 2.0) % len(SURFACES)
    elif t < 54.0:  # 巡航
        source.throttle = 0.7
    else:  # 收油滑行到怠速
        source.throttle = 0.0


def main():
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
    sound = VehSoundCore(SOUND_DLL if SOUND_DLL.exists() else DEFAULT_DLL)
    sound.set_preset(preset_with_headroom(default_preset(), MODEL_HEADROOM))  # 与 --input model 同样的 headroom
    sound.set_skid_sample(load_skid_sample(ROOT / "assets" / "tires_squal_loop.wav"))

    model = VehModelCore(MODEL_DLL if MODEL_DLL.exists() else DEFAULT_MODEL_DLL)
    if model.init(vehicle_model_default_config()) != 0:
        print("车辆模型初始化失败", file=sys.stderr)
        return 2
    source = ModelInput(model, max_rpm=default_preset().rpm_limit)

    audio = AudioOutput(sound, source, blocksize=256)
    audio.start()
    print(f"模型驱动连续运行 {seconds:.0f} 秒（会出声）…")
    t0 = time.perf_counter()
    try:
        while True:
            t = time.perf_counter() - t0
            if t >= seconds:
                break
            apply_script(source, t)
            time.sleep(0.02)
    finally:
        audio.stop()
    print(
        f"underrun={audio.underruns} 渲染错误={audio.render_errors} "
        f"流延迟≈{audio.latency_seconds() * 1000:.1f} ms"
    )
    if audio.underruns == 0 and audio.render_errors == 0:
        print("AC5 PASS")
        return 0
    print("AC5 FAIL")
    return 1


if __name__ == "__main__":
    sys.exit(main())
