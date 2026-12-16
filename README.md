# 车辆声音模拟（veh_sound_sim）

模拟一辆车的声音——引擎声浪、起动机、地面/擦地噪声、滑胎啸叫——**先在 PC 上调试听声，
合成核心按可移植约束写成 C，将来原样搬上 ESP32**。不做真车声浪改装。

方案来源（Why）：
- 声音核心与 PC 主机：计划 [`doc/plans/records/20261213_vehicle_sound_sim.md`](doc/plans/records/20261213_vehicle_sound_sim.md)
  （Done，含详细设计与验收检查）；上游调研
  [`doc/research/202612131813_声浪模拟器实现与开源项目调研.md`](doc/research/202612131813_声浪模拟器实现与开源项目调研.md)。
- 车辆模型（`vehicle-model/`）：计划 [`doc/plans/records/20261215_vehicle_model.md`](doc/plans/records/20261215_vehicle_model.md)
  （含详细设计与验收检查）；实现报告
  [`doc/plans/records/20261215_vehicle_model_plan/implementation.md`](doc/plans/records/20261215_vehicle_model_plan/implementation.md)
  （测试清单、实测数字、与计划的偏差、遗留）。

## 结构

```
synth-core/    可移植 C17 合成核心（将来上 ESP32 的部分）
               ├─ include/veh_sound/    对外头文件
               ├─ src/                  输入钳位/preset/混音 + 滑胎采样层
               ├─ third_party/gj26/     vendored 公有领域引擎合成库（不改动）
               └─ test/                 C 冒烟测试
vehicle-model/ 可移植 C 车辆动力学库（10 自由度整车 + Pacejka 轮胎 + 动力链），驱动声音核心
               ├─ include/veh_model/    对外头文件
               ├─ src/                  模型与魔术公式轮胎
               └─ test/                 C 单元测试
host-pc/       PC 主机（Python，不进 ESP32）
               ├─ vehsound_host/        ctypes 绑定、音频流、输入适配、终端界面
               ├─ presets/              音色参数（JSON）
               └─ tools/                验收检查与试听渲染脚本
assets/        采样素材（许可与署名见 assets/README.md）
```

## 快速开始

前提：Visual Studio（MSVC，本项目实测 14.51 工具集）、CMake ≥3.18、Python 3.11 + `.venv`
（`python -m venv .venv` 后装 numpy/sounddevice/soundfile）。

```bat
:: 1. 构建两个 C 库（在 "x64 Native Tools 命令提示符" 里，或先 call vcvars64.bat）
cmake -S synth-core -B build/synth-core
cmake --build build/synth-core --config Release
cmake -S vehicle-model -B build/vehicle-model
cmake --build build/vehicle-model --config Release
ctest --test-dir build/synth-core -C Release
ctest --test-dir build/vehicle-model -C Release
```

```bash
# 2. 试玩（在 host-pc 目录下；默认由车辆模型驱动）
#    W/S 油门  X/Z 刹车  A/D 或 ←/→ 转向  Q/E 挡位  T 自动/手动
#    G 路面  R 着火  B 起动机  Esc 退出
..\.venv\Scripts\python.exe -m vehsound_host

# 3. 验收检查（在仓库根目录）
.venv\Scripts\python.exe host-pc\tools\verify_firing_freq.py      # 声音核心：点火频率 100 Hz @ 3000 rpm
.venv\Scripts\python.exe host-pc\tools\verify_model_physics.py     # 车辆模型：起步/升挡/抱死/转弯/载荷转移
.venv\Scripts\python.exe host-pc\tools\run_stability.py 60         # 模型驱动连续 60 s（出声）
python host-pc\tools\render_scenarios.py                           # 渲染 8 组模型驱动的工况试听 → output/audio/
```

音频输出默认走 WASAPI（48k 原生设备），回调内做 44.1k→48k 流式重采样，
实测端到端延迟约 22 ms。合成核心本身固定 44100 Hz 单声道。

## 许可

- 本项目代码：MIT（见 [LICENSE](LICENSE)）
- `synth-core/third_party/gj26/`：公有领域（上游 gj26-cs，出处见该目录 `VENDOR.md`）
- 滑胎采样：CC-BY 3.0（qubodup / OpenGameArt，署名要求见 `assets/README.md`）
