# 实现报告：车辆声音模拟（vehicle_sound_sim）

- 分支：`feature/pending-vehicle-sound-sim`（自 `main` @ `e1d8366` 切出，已推送远端）
- 计划：`doc/plans/records/20261213_vehicle_sound_sim.md`（Locked）
- 日期：2026-12-13
- 结论：**八条验收检查全部通过**（AC1~AC8），可移植 C 合成核心 + PC 主机可用；键盘交互、
  preset 热切换、滑胎声、延迟与稳定性都达到计划指标。AC5 的主观听感部分待使用者试听确认。

## 做了什么

一句话：按计划实现了"可移植 C 合成核心（vendored gj26-cs + 自研滑胎采样层 + 输入钳位/preset/混音）
+ Python PC 主机（ctypes、sounddevice 低延迟输出、键盘/回放输入、preset 热切换）"，并把计划的
八条验收检查做成了可重复执行的验证工具。

| 验收 | 结果 | 证据 |
|---|---|---|
| AC1 构建 | **通过** | `_build.bat`（vcvars64 + CMake Visual Studio 生成器）：0 错误，C 冒烟测试 `smoke` Passed |
| AC2 点火频率 | **通过** | 3000 rpm 恒定 → 频谱峰 **100.00 Hz**，误差 0.00%（`verify_firing_freq.py`） |
| AC3 滑胎增益曲线 | **通过** | 阈值 0.4 以下 RMS=0；0.5→1.0 单调上升 0.035→0.220（`verify_skid_gain.py` 输出全表） |
| AC4 输入拒绝（预期 FAIL 用例） | **通过** | NaN/负转速 → rc=-2、故障位=1、输出全有限且非静音；恢复有效输入后故障位=0（`ac4_input_rejection.py`） |
| AC5 延迟 | **通过（数值）** | WASAPI 48k + 流式重采样 → 设备报告延迟 **22.0 ms** < 100 ms（`check_latency.py`）；主观听感待使用者确认 |
| AC6 可移植静态检查 | **通过** | `grep -rnE "malloc|calloc|free|pthread|fopen" --include='*.c' --include='*.h' synth-core/src synth-core/third_party/gj26` → **0 命中**（见"与计划的偏差"第 1 条） |
| AC7 稳定性 | **通过** | 真实音频流连续 60 s：underrun=0、渲染错误=0、延迟 22.0 ms（`run_stability.py`） |
| AC8 preset 热切换 | **通过** | default/sporty 同输入 RMS 差 49%；坏版本号被核心拒绝（rc=-1）；无效文件回退缺省（`verify_preset_swap.py`） |

功能点清单（对计划 Steps）：

- 步骤 0：`.venv` 虚拟环境（numpy 2.4.6 / sounddevice 0.5.6 / soundfile 0.14.0）；gj26-cs
  vendored（main `ff1cd3e`，4 个文件未改动，`VENDOR.md` 记录出处与许可）；MSVC 编译链实测。
- 步骤 1：ctypes 绑定 + 固定输入出声（AC7 的流即此路径）。
- 步骤 2：键盘/滑条输入层（W/S 油门、X/Z 滑移、G 路面、R 着火、B 起动机、Q 退出）+ 终端状态行。
- 步骤 3：滑胎采样层（CC-BY 3.0 采样，qubodup）+ 滑移增益曲线 + 循环播放 + 音高模式。
- 步骤 4：验证脚本（点火频率 FFT、滑胎 RMS 曲线）。
- 步骤 5：输入钳位与故障位（NaN/越界/恢复全路径）。
- 步骤 6：preset JSON 格式（format_version 校验）+ 热切换 + 无效回退。
- 步骤 7：可移植就绪检查（AC6）。
- 步骤 8 未做（轻量车辆模型 + Open-Car-Dynamics 回放接入，见"遗留"）。

## 怎么实现的

运行时数据流（与计划 Architecture 一致，设备侧多一层重采样适配）：

```mermaid
flowchart LR
    K[键盘 W/S/X/Z/G/R/B] --> UI["ui.py<br/>轮询按键、状态行"]
    UI -->|"改字段"| SRC["input.py<br/>SliderInput/Replay/Scripted"]
    SRC -->|"read(dt) 快照+动力学"| CB["audio.py 回调<br/>@48kHz 设备块"]
    CB -->|"n_in 帧请求"| C["veh_synth_render（C）"]
    C -->|"钳位+按 preset"| G["gj26：引擎/起动机/地面/擦地"]
    C -->|"slip 0~1 ×路面系数"| T["veh_tire：滑胎采样层"]
    G --> M["engine_gain 相加限幅"]
    T --> M
    M -->|"float32 @44.1k"| RC["RateConverter<br/>44.1k→48k 流式线性插值"]
    RC --> OUT["sounddevice → 扬声器"]
```

关键流程说明：

1. **核心分层**（`synth-core/src/veh_synth.c:182` `veh_synth_render`）：先 `InputValid`
   （`veh_synth.c:149`）校验，无效输入沿用上次有效值并置故障位返回 -2；然后把归一化滑移
   映射成 gj26 的 m/s 单位（×120，`veh_synth.c:209`，只驱动它的擦地噪声；它的啸叫口留空，
   由我们自己的滑胎层负责）；gj26 渲染一帧 → 乘 `engine_gain` → 进滑胎层（`veh_tire_render`）
   相加 → 限幅到 ±1（`veh_synth.c:221`）。
2. **滑胎层**（`synth-core/src/veh_tire.c:56`）：增益 = clamp((slip − 阈值)/(1 − 阈值))，
   阈值来自 preset（默认 0.4，对应 VDrift 公式的 −0.4 偏移）；一阶平滑防咔哒；循环点线性
   插值换行（接缝连续性由采样素材保证，与 gj26 内置啸叫的做法一致）；音高模式 1 = 随增益
   反向（`veh_tire.c:85`，VDrift 风格）。每路面系数缺省值取自 BeamNG 的每路面音量比
   （研究证据 21：沥青 0.015、湿/卵/冰 0.025、泥 0.030 → 相对倍数 1.0/1.67/2.0）。
3. **preset**（`veh_synth.h` `VehSoundPreset`）：format_version 校验 + 数值范围由核心二次
   校验（`veh_synth_set_preset` 返回 <0 即拒绝）；宿主侧 `preset_from_file`（`binding.py:55`）
   读 JSON，`load_preset`（`main.py:42`）失败回退缺省——AC8 的回退路径。
4. **状态分配**：核心无堆分配，宿主按 `veh_synth_state_bytes()` 分配不透明缓冲
   （`binding.py:80` `VehSoundCore.__init__`），所有访问走 C 函数。
5. **低延迟输出**（`host-pc/vehsound_host/audio.py`）：`pick_output_device`（`audio.py:14`）
   优先选 WASAPI 的默认输出（MME 默认延迟 100~200 ms 不达标）；设备 48k 原生而核心 44.1k，
   回调里用 `RateConverter`（`audio.py:24`）做跨块相位连续的流式线性重采样（`audio.py:35`）。
   实测 22.0 ms。
6. **Python 绑定**（`host-pc/vehsound_host/binding.py:115` `render_into`）：直接把
   sounddevice 给的输出数组指针交给 C，回调内零拷贝、零分配。

## 落点

新增文件（全部在本仓库）：

| 文件 | 作用 |
|---|---|
| `synth-core/include/veh_sound/veh_synth.h` | 对外 API：输入/preset 结构体、导出宏 |
| `synth-core/include/veh_sound/veh_tire.h` | 滑胎层内部接口 |
| `synth-core/src/veh_synth.c` | 钳位/preset/混音（`InputValid`:149、`render`:182） |
| `synth-core/src/veh_tire.c` | 滑胎采样播放（`TireRead`:46、`render`:56） |
| `synth-core/test/veh_synth_test.c` | C 冒烟测试（AC1） |
| `synth-core/CMakeLists.txt` | MSVC/`/utf-8`/导出宏/CTest |
| `synth-core/third_party/gj26/` | vendored gj26-cs 4 文件 + `VENDOR.md` |
| `host-pc/vehsound_host/binding.py` | ctypes 绑定（`preset_from_file`:55、`render_into`:115） |
| `host-pc/vehsound_host/input.py` | `SliderInput`:29 / `ReplayInput`:99 / `ScriptedInput`:137 |
| `host-pc/vehsound_host/audio.py` | 设备选择:14、`RateConverter`:24、回调:74 |
| `host-pc/vehsound_host/ui.py`、`main.py` | 终端界面、主入口（`load_skid_sample`:27、`load_preset`:42、`main`:69） |
| `host-pc/presets/default.json`、`sporty.json` | 两份 preset（AC8） |
| `host-pc/tools/verify_firing_freq.py` 等 6 个 | AC2/3/4/5/7/8 验证工具 |
| `assets/tires_squal_loop.wav`、`assets/README.md` | CC-BY 3.0 滑胎采样与署名记录 |
| `.gitignore` | build/、.venv/、__pycache__/、_build.bat |

提交（本分支，已推送）：`0b0e313`（核心）、`fb8610c`（主机与素材）。

## 与计划的偏差

1. **AC6 的 grep 命中解释**：按计划原命令 grep 整个 `third_party/gj26` 有 3 处命中，全部是
   vendored 的 `LICENSE`/`README.md` 里的英文单词 "free"（公有领域声明文本），不是代码；
   vendored 文件按计划不允许改动。按检查意图（代码内无堆分配/锁/文件 IO）改为只查
   `*.c`/`*.h` → 0 命中。计划文本未改，此条作为解释记录。
2. **采样许可从 CC0 修正为 CC-BY 3.0**：计划与上游研究报告把这条 OpenGameArt 素材记为
   "CC0 线索"（来源是搜索摘要，未上页面核实）。本次在素材页面上核实到的实际许可是
   **CC-BY 3.0**（作者 qubodup，2012-02-22）。CC-BY 只要求署名，使用方式不变；
   署名文本与 SHA-256 记录在 `assets/README.md`。研究报告 [62] 的表述以此为准。
3. **AC5 的实现路径**：这台机器的扬声器在 WASAPI 下是 48k 原生（拒绝 44100），MME@44.1k
   延迟 96~104 ms 达不到 100 ms。实际做法：设备跑原生 48k（22 ms），回调里做 44.1k→48k
   流式重采样。**核心采样率仍是 44100（D6 不变）**，重采样只是 host-pc 的设备适配层，
   ESP32 端 I2S 直出 44.1k 不受影响。
4. **滑胎层与 gj26 啸叫口的关系**：计划模块表本就要求自研滑胎层；gj26 自带的啸叫播放器
   因此留空（NULL 传入），它的 Slide 擦地噪声仍由 slip（m/s 映射）驱动，作为 scrub 底层。
5. **preset 的 rpm_limit 是输入钳位**：gj26 的内置断油是编译期 6300 rpm 且需负载 >0.5 才
   触发。当前 preset 断油的听感是"转速顶住"，没有断油抖动声；接管断音属于 D2 参数化阶段。
6. **engine_gain 的位置**：乘在 gj26 内部 tanhf 软限幅之后（v1 简化），极端 preset 下
   限幅特性会随增益略有变化。

## 怎么验证

全部命令在仓库根执行（工具链：MSVC 14.51 / CMake 4.5.0-rc1 / Python 3.11.15 + .venv）：

```bash
# AC1 构建 + C 冒烟测试（0 错误、smoke Passed、BUILD_AND_TEST_OK）
_build.bat                      # 本地辅助脚本（不进 git）：vcvars64 + cmake --build + ctest -C Release
# 等价命令：cmake -S synth-core -B build && cmake --build build --config Release && ctest --test-dir build -C Release

# AC2 / AC3 / AC4 / AC8（无头，不出声）
.venv/Scripts/python.exe host-pc/tools/verify_firing_freq.py      # 期望：100.00 Hz，误差 0.00%，PASS
.venv/Scripts/python.exe host-pc/tools/verify_skid_gain.py        # 期望：阈值下 RMS=0，单调上升，PASS
.venv/Scripts/python.exe host-pc/tools/ac4_input_rejection.py     # 期望：rc=-2/故障位/无 NaN/非静音，PASS
.venv/Scripts/python.exe host-pc/tools/verify_preset_swap.py      # 期望：RMS 差>5%、坏 preset 拒绝，PASS

# AC5 / AC7（出声）
.venv/Scripts/python.exe host-pc/tools/check_latency.py           # 期望：22.0 ms，PASS
.venv/Scripts/python.exe host-pc/tools/run_stability.py 60        # 期望：underrun=0，PASS

# AC6 静态检查
grep -rnE "malloc|calloc|free|pthread|fopen" --include='*.c' --include='*.h' \
  synth-core/src synth-core/third_party/gj26                      # 期望：0 行

# 交互试听（AC5 主观部分；键盘 W/S/X/Z/G/R/B/Q）
.venv/Scripts/python.exe -m vehsound_host    # 在 host-pc 目录下执行
```

实测输出见上表；每次改动后 AC1~AC8 全部复跑通过（AC2 复跑两次均为 100.00 Hz）。

## 遗留

1. **AC5 主观听感**：数值部分通过；请使用者试听确认"滑条动作→声音变化"的跟手度
   （22 ms 理论延迟下应当无感）。
2. **步骤 8 未做**：轻量"纵向+滑移"车辆模型（参照 Open-Car-Dynamics 的子模型结构）与
   其状态回放验证。`ReplayInput`（CSV）已实现但未用真实数据测过——Open-Car-Dynamics
   在 Windows 需 WSL/Docker（其官方支持 Ubuntu），接入形态待使用者定（计划 D4 待确认项）。
3. **D2 参数化阶段**：气缸数、怠速、排气共振可配（现在固定四缸/900 rpm 起步/三共振点）；
   preset 断油只钳位输入，断油抖动声未接管。
4. **D6 立体声**：当前单声道；preset/绑定的结构未预留声道字段。
5. **ESP32 移植**：不在本期（计划 D5）；核心已满足静态就绪检查（AC6），待另开计划做
   ESP-IDF 编译实验与 I2S 输出。
6. **小项**：键盘输入目前只在 Windows 终端可用（msvcrt）；`.vscode/` 未入库；`_build.bat`
   是本地构建辅助（含本机 VS 路径，未提交，命令已写进本报告）。
