"""主入口：把 模型DLL + 声音DLL + 采样 + preset + 输入 + 音频流 + 界面 串起来。

用法（在 host-pc 目录下）：
    .venv 的 python -m vehsound_host                # 键盘驾驶（默认，车辆模型驱动）
    python -m vehsound_host --seconds 60           # 脚本化跑 60 秒（AC5 用）
    python -m vehsound_host --input replay --replay-file x.csv
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf

from .audio import AudioOutput
from .binding import (
    VehSoundCore, preset_from_file, default_preset, preset_with_headroom, VEH_SOUND_FORMAT_VERSION,
    VehModelCore, vehicle_model_default_config,
)
from .input import SliderInput, ReplayInput, ScriptedInput, ModelInput

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DLL = REPO_ROOT / "build" / "synth-core" / "Release" / "veh_sound.dll"
DEFAULT_MODEL_DLL = REPO_ROOT / "build" / "vehicle-model" / "Release" / "veh_model.dll"
DEFAULT_PRESET = Path(__file__).resolve().parent.parent / "presets" / "default.json"
DEFAULT_SAMPLE = REPO_ROOT / "assets" / "tires_squal_loop.wav"
TARGET_RATE = 44100
# 模型驱动的输入会把"高转引擎 + 滑胎 + 路面噪声"叠到一起，preset 原增益下核心的硬限幅会削波。
# 把 AC5 的 60 s 驾驶脚本离线走一遍管线实测：增益 1.0 有 455 个块削波，0.7 剩 12 个，0.6 剩 1 个，
# 0.55 时峰值 0.96、无削波。只作用于模型驱动路径；滑条/回放/脚本路径保持原响度。
MODEL_HEADROOM = 0.55


def load_skid_sample(path) -> np.ndarray:
    """读采样并重采样到 44100 Hz 单声道 float32；循环接缝用圆形插值保持连续。"""
    data, sr = sf.read(path, dtype="float32", always_2d=True)
    mono = data.mean(axis=1)
    if sr == TARGET_RATE:
        return np.ascontiguousarray(mono)
    n_out = int(round(len(mono) * TARGET_RATE / sr))
    pos = np.arange(n_out) * (len(mono) / n_out)  # 均匀映射
    i0 = np.floor(pos).astype(np.int64) % len(mono)
    i1 = (i0 + 1) % len(mono)
    frac = (pos - np.floor(pos)).astype(np.float32)
    resampled = mono[i0] * (1.0 - frac) + mono[i1] * frac
    return np.ascontiguousarray(resampled)


def load_preset(path):
    """加载 preset；无效时回退缺省并告警（AC8 的回退路径）。"""
    try:
        return preset_from_file(path)
    except (OSError, ValueError, KeyError, json_error()) as exc:
        print(f"[警告] preset 加载失败（{exc}），回退缺省 preset", file=sys.stderr)
        return default_preset()


def json_error():
    import json

    return json.JSONDecodeError


def build_argument_parser():
    parser = argparse.ArgumentParser(description="车辆声音模拟 PC 主机")
    parser.add_argument("--dll", type=Path, default=DEFAULT_DLL, help="veh_sound.dll 路径")
    parser.add_argument("--model-dll", type=Path, default=DEFAULT_MODEL_DLL, help="veh_model.dll 路径")
    parser.add_argument("--preset", type=Path, default=DEFAULT_PRESET, help="preset JSON 路径")
    parser.add_argument("--sample", type=Path, default=DEFAULT_SAMPLE, help="滑胎采样路径")
    parser.add_argument("--input", choices=["model", "slider", "replay", "scripted"], default="model")
    parser.add_argument("--replay-file", type=Path, default=None)
    parser.add_argument("--seconds", type=float, default=0.0, help=">0 时跑固定秒数后退出")
    parser.add_argument("--blocksize", type=int, default=256)
    return parser


def main(argv=None):
    args = build_argument_parser().parse_args(argv)
    if not args.dll.exists():
        print(f"找不到 {args.dll}；先构建 synth-core（项目根 _build.bat 或 cmake 命令）", file=sys.stderr)
        return 2
    if args.input == "model" and not args.model_dll.exists():
        print(f"找不到 {args.model_dll}；先构建 vehicle-model（同上）", file=sys.stderr)
        return 2

    sound = VehSoundCore(args.dll)
    sound.set_skid_sample(load_skid_sample(args.sample))

    preset = load_preset(args.preset)
    if args.input == "model":
        preset = preset_with_headroom(preset, MODEL_HEADROOM)
    rc = sound.set_preset(preset)
    if rc != 0:
        print(f"[警告] preset 被核心拒绝（rc={rc}），回退缺省 preset", file=sys.stderr)
        sound.set_preset(default_preset())

    if args.input == "model":
        model = VehModelCore(args.model_dll)
        if model.init(vehicle_model_default_config()) != 0:
            print("车辆模型初始化失败", file=sys.stderr)
            return 2
        source = ModelInput(model, max_rpm=preset.rpm_limit)
        help_text = "W/S 油门  X/Z 刹车  A/D 转向  Q/E 挡位  T 自动/手动  G 路面  R 着火  B 起动机  Esc 退出"
    elif args.input == "slider":
        source = SliderInput(rpm_limit=preset.rpm_limit)
        help_text = "W/S 油门  X/Z 滑移  G 路面  R 着火  B 起动机  Q 退出"
    elif args.input == "replay":
        if args.replay_file is None:
            print("--input replay 需要 --replay-file", file=sys.stderr)
            return 2
        source = ReplayInput(args.replay_file)
        help_text = "回放中……"
    else:
        source = ScriptedInput()
        help_text = "脚本化输入运行中……"

    audio = AudioOutput(sound, source, blocksize=args.blocksize)
    audio.start()
    print(f"已启动：{args.dll.name} + {args.model_dll.name} | preset {args.preset.name} | "
          f"输入 {args.input} | 采样率 {TARGET_RATE} | 块 {args.blocksize}")
    print(help_text)
    try:
        if args.seconds > 0:
            deadline = time.perf_counter() + args.seconds
            while time.perf_counter() < deadline:
                if sys.platform == "win32" and hasattr(source, "poll_keys"):
                    source.poll_keys(0.05)
                if getattr(source, "quit_requested", False):
                    break
                time.sleep(0.05)
        else:
            from .ui import run_loop

            run_loop(audio, source, sound, help_text=help_text)
    finally:
        audio.stop()
    print(
        f"结束：underrun {audio.underruns} | 渲染错误 {audio.render_errors} | "
        f"流延迟约 {audio.latency_seconds() * 1000:.1f} ms"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
