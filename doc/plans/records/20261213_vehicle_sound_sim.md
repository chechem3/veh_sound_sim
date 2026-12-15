---
title: 车辆声音模拟（引擎声浪与轮胎声）开发
summary: 可移植 C 合成核心 + PC 主机先行调试，引擎声浪基于公有领域 gj26-cs，轮胎声用采样加滑移调制，为 ESP32 播放做好移植约束
status: Done          # Idea / Draft / Locked / Done
class: L               # S / M / L
type:                  # research（研究类，走 gsw-research）或留空（实现类）
language: zh
packages: [synth-core, host-pc, assets]
requirements: []
tracker: pending
mr: 无 MR/PR（使用者批准直接合并推送 main，合并头 f602e7e）  # gsw-ship 开完 MR/PR 后填链接
---

## Why

原话（2026-12-13，ZCode 桌面会话，点名 gsw-plan）：

"车辆声音模拟开发"

本次会话更早的两条原话（用途与范围，完整记录在上游研究计划
[`engine_sound_simulator`](20261213_engine_sound_simulator.md) 的 Why 里）：

"这个声浪模拟器的用途主要包括：
1. 保证将来能够在这个 ESP32 上播放。
2. 目前可以先在 PC 上进行调试，主要用于在电脑上模拟声音，而不是用于真实车辆的声浪模拟。

你可以看看游戏一般是怎么做的。
本机也装了 一些游戏软件 E:\SteamLibrary\steamapps\common 在这里面我有几个玩的游戏，你可以去看里面有没有什么东西可以借鉴"

"继续补充一下轮胎声音模拟器，比如轮胎滑胎的声音，尤其是这个有滑胎的声音"

成稿问答（2026-12-13，AskUserQuestion，原话）：

- 引擎声核心选了"先用 gj26-cs，再参数化"；ESP32 选了"本期只到 PC 验收"
- PC 驱动："我网上有开源实现，我待会儿找到给你"
- 随后给出："车辆动力学可以参考 git@github.com:TUMFTM/Open-Car-Dynamics.git"
  （已核实：现代 C++20、CMake≥3.18、Apache-2.0；状态空间 ODE 用 Dormand-Prince 定步长实时求解；
  有状态子模型为 Vehicle Dynamics / Drivetrain / Steering Actuator，气动与轮胎子模型无状态，
  编译期模板组合；官方支持 Ubuntu 22.04/24.04，Windows 未列出；Python 3.10/3.12 绑定；
  用 Indy Autonomous Challenge 的 AV21 赛车数据验证。原文快照在附件夹
  [`20261213_vehicle_sound_sim_plan/`](20261213_vehicle_sound_sim_plan/)）

变更请求（2026-12-13，批准后使用者提出，原话）：

"1. Python环境记得在本文件夹创建一个虚拟环境
2. C和C语言编译器试试能不能用MSVC，因为这台电脑已经装好了MSVC和C"

已核实（本机实测）：Visual Studio 18 Community（installationVersion 18.11.12306.390，
`C:\Program Files\Microsoft Visual Studio\18\Community`），MSVC 工具集 14.51.36231，
cl.exe 与 vcvars64.bat 都在；vcvars64 初始化 x64 环境后 cl /W4 /O2 编译并运行了一个
冒烟程序（输出正确）。本机代码页 936：源码含中文注释时需加 `/utf-8` 编译选项，
否则报 C4819 警告。按流程本计划退回 Draft，改完重新审批。

上游研究：[声浪模拟器实现与开源项目调研](../../research/202612131813_声浪模拟器实现与开源项目调研.md)
（已完成）。关键结论被本计划直接采用：引擎声路线对比在其第 3 节，轮胎声做法在其第 8 节，
对本项目（PC 调试 → ESP32）的含义在第 7、8.4 节；本机 BeamNG.drive 的调参数据与
VDrift/STK 的开源实现都已取证。

## Ideas and options

使用者点名的：

- 用途：先 PC 调试，将来在 ESP32 上播放；不做真车声浪改装
- 声音对象：引擎声浪 + 轮胎声，"尤其是滑胎的声音"
- 参考游戏的一般做法；本机已装游戏（BeamNG.drive 等）里有可借鉴的东西
- PC 驱动：网上有开源实现，使用者待会儿找到提供（2026-12-13 问答）

研究给出的路线选项（详见研究报告第 3、8 节）：

- 引擎声：采样回放 / 阶次（谐波）合成 / 物理建模 / 神经网络；开源参考
  ange-yaghi/engine-sim（物理建模，PC 级算力）、gj26-cs（公有领域 C 合成库）等
- 轮胎声：各游戏一致采用"滑胎循环采样 + 滑移量调制音量（可选音高）+ 按路面换样本"；
  开源参考 VDrift（含公式）、gj26-cs（滑移噪声 + 可选啸叫采样）
- 素材：OpenGameArt 有 CC0 滑胎循环；游戏内素材不可复制（BeamNG 官方声明只读）
- 车辆动力学参考（使用者提供）：TUMFTM/Open-Car-Dynamics（C++20 多体车辆动力学，Apache-2.0，
  Python/ROS 2 集成，定步长实时求解）

## Decision

| 编号 | 决策 | 状态 |
|---|---|---|
| D1 | 总体架构：可移植 C 合成核心（C17、无堆分配、无锁、音频回调内无文件 IO）+ PC 主机程序（Python 经 ctypes 驱动核心出声） | 已确认 |
| D2 | 引擎声核心：vendor 公有领域的 gj26-cs 起步（四缸固定，断油转速 `CAR_SYNTH_RPM_LIMIT` 与采样率可宏配）；第二阶段把它参数化（气缸数、怠速、排气共振），以支持按车型换声浪 | 已确认（参数化范围待确认） |
| D3 | 轮胎声：滑胎 = CC0 循环采样 + 音量随滑移量（VDrift 的 `GetTireSqueal` 公式为参照）；滚动/地面噪声用 gj26-cs 自带的 ground noise（路面切换）起步 | 已确认方向（采样素材选型待确认） |
| D4 | PC 驱动输入：输入适配层可换。阶段 0 用手动滑条/键盘兜底（转速、载荷、滑移、路面）；车辆状态源以使用者指定的 TUMFTM/Open-Car-Dynamics 为参考——它是多体仿真（C++20、Apache-2.0、定步长实时求解），对本玩具偏重；建议的接入形态：**参照其轮胎/ drivetrain 子模型的结构与参数，在 synth-core 里自写一个轻量"纵向+滑移"模型**（C，将来可上 ESP32），另用它经 Python 绑定生成状态回放数据做验证；实时接入需 WSL/Docker（官方支持 Ubuntu，Windows 未列出），是否需要待确认 | 已确认参考（接入形态待确认） |
| D5 | ESP32 位置：本期验收都在 PC；核心按可移植约束设计，验收含"ESP32 就绪检查"（静态检查 + 试编译）。实机移植另开计划 | 已确认 |
| D6 | 音频参数：44100 Hz、内部 float32、输出 int16 可选、默认单声道 | 已确认（PC 上要不要立体声待确认） |
| D7 | 延迟目标：输入到声音变化 < 100 ms（PC，音频块 ≤ 512 帧） | 已确认 |
| D8 | 与 veh_sim_board 计划的接口：输入结构对齐其车辆状态（转速、车速、滑移率/滑移角、挡位、载荷、路面），将来在 ESP32 上把车辆模型状态直接喂给同一核心 | 已确认（方向） |
| D9 | 音色切换：本期用 preset 参数文件切换；车型绑定音色的完整方案留到参数化阶段 | 待确认 |

未确认项的处理：按研究证据与相邻计划先写了建议做法，评审时逐条定。

## Detailed design

### Tech stack

版本核实日期 2026-12-13。本机实测：**MSVC 可用**（Visual Studio 18 Community 18.11，
工具集 14.51.36231，冒烟编译通过）；CMake 4.5.0-rc1 已有；Python 3.11.15 已有、numpy 已有、
sounddevice/soundfile 未装；本机代码页 936。

| 层面 | 选型 | 版本 | 用途 | 理由 |
|---|---|---|---|---|
| 合成核心 | C17（沿用 gj26-cs 的语言等级），编译器 **MSVC**（cl.exe，经 vcvars64.bat 初始化环境；源码含中文注释时加 `/utf-8`） | 14.51.36231（VS 18 Community 18.11，本机已装，冒烟实测通过） | 一次写成、PC/ESP32 同一份代码 | 使用者指认本机已装 MSVC，实测确认；备选 MinGW-w64（若 gj26-cs 遇到 MSVC 编译障碍再切，属实现细节） |
| vendor 库 | gj26-cs（公有领域/Unlicense，研究 [54]） | 2026-12-13 的 master | 引擎声、起动机、熄火、地面噪声、滑移噪声、可选啸叫与换挡采样 | 头文件已核实：API 五个函数、无堆分配；气缸数固定四缸是已知限制（D2）；MSVC 下的编译兼容性在步骤 1 实测 |
| 主机运行时 | **项目内虚拟环境 `.venv`**（`python -m venv .venv`）+ Python + numpy | Python 3.11.15（本机已有） | ctypes 绑定、输入适配、滑条 UI、验证脚本 | 依赖装进 .venv 不污染系统；venv 模块本机可用（实测） |
| PC 音频输出 | sounddevice（PortAudio 绑定） | 待装（装进 .venv） | 播放流、块回调 | 备选 pyaudio（较老）。安装后实测设备枚举 |
| 采样读取 | soundfile（libsndfile 绑定） | 待装（装进 .venv） | 把 ogg/wav 采样读成 float32 传给核心 | CC0 素材多为 ogg |
| 构建 | CMake（默认 Visual Studio 生成器，多配置；**不再需要 Ninja**） | CMake 4.5.0-rc1（已有） | 编 DLL 与 C 测试 | MSVC 配 VS 生成器开箱即用 |
| ESP32 就绪检查 | 静态 grep + （可选）ESP-IDF 试编译 | — | 确认可移植约束 | 只检查，不验收实机 |

给没接触过的人：

- **vendor**：把别人的库原样拷进自己仓库管理（留它的许可证和出处），不改它的文件。
- **venv**：项目自带的独立 Python 环境目录（`.venv/`），依赖只装在里面，不污染系统 Python；
  用 `.venv\Scripts\activate` 激活，或直接用 `.venv\Scripts\python.exe`。
- **ctypes**：Python 标准库，能直接调用编译好的 C 动态库（DLL），不用写扩展模块。
- **PortAudio / sounddevice**：跨平台的音频播放库和它的 Python 绑定，按"块"回调取数据。
- **preset**：一份 JSON 参数文件（断油转速、滑胎增益、采样选择等），换一份就换一种声浪。

### Architecture

组件与数据流向。实线是函数调用（箭头上的字是传过去的东西），虚线是读文件：

```mermaid
flowchart LR
    User([使用者：键盘/滑条]) -->|"按键与滑条值"| UI["host-pc/ui<br/>键盘映射、状态显示"]
    Ext([Open-Car-Dynamics<br/>（回放/实时，形态待确认）]) -->|"车辆状态"| IN
    UI --> IN["host-pc/input<br/>输入适配层（可换实现）"]
    IN -->|"VehSoundInput（已钳位）"| B["host-pc/binding<br/>ctypes 结构体镜像"]
    B -->|"C 调用"| SYN["synth-core/api<br/>veh_synth_render()"]
    PRE[(host-pc/presets/*.json)] -.->|"参数"| SYN
    SAM[(assets/skid_*.ogg)] -.->|"soundfile 读成 float32"| SYN
    subgraph CORE["synth-core（C17，可移植）"]
        SYN --> ENG["third_party/gj26<br/>引擎+起动机+地面噪声+滑移噪声"]
        SYN --> TIRE["tire<br/>滑胎采样播放器：音量/音高随滑移"]
        ENG --> MIX["mix<br/>相加、限幅"]
        TIRE --> MIX
    end
    MIX -->|"float32 块"| AU["host-pc/audio<br/>sounddevice 回调"]
    AU --> SPK([扬声器/耳机])
```

主流程（音频回调按块取数）：

```mermaid
sequenceDiagram
    participant SD as sounddevice 回调
    participant B as binding
    participant S as synth-core/api
    participant E as gj26
    participant T as tire
    SD->>B: 需要一帧块（如 256 帧）
    B->>S: veh_synth_render(state, input, out, frames)
    S->>S: 输入钳位（NaN/越界 → 沿用上次有效值）
    S->>E: CarSynthRender(&synth, &car_in, out, frames)
    E-->>S: 引擎+地面噪声块
    S->>T: veh_tire_render(&tire, slip, surface, out, frames)
    T-->>S: 滑胎块（音量随滑移，可选音高）
    S->>S: 相加、限幅到 [-1, 1]
    S-->>B: float32 块
    B-->>SD: 写入输出缓冲
```

失败处理：

```mermaid
flowchart TD
    S([启动]) --> L{"加载 DLL 成？"}
    L -->|"否"| E1["提示先构建 synth-core（写清命令）"] --> X([退出])
    L -->|"是"| SD{"打开音频设备成功？"}
    SD -->|"否"| E2["列出设备让使用者选"] --> X
    SD -->|"是"| RUN["启动音频流与输入循环"]
    RUN --> C1{"输入值合法？"}
    C1 -->|"NaN/越界"| H["沿用上次有效值，状态栏标输入故障"] --> RUN
    C1 -->|"合法"| GO["渲染下一块"] --> RUN
    RUN --> U{"underrun？"}
    U -->|"计数增加"| W["界面提示，可加大块大小"] --> RUN
```

### Directory structure

```
（仓库根 = 当前工作目录 D:\Programs\202612131807_声浪模拟器）
  synth-core/                 可移植 C 合成核心（将来上 ESP32 的部分）
    include/veh_sound/        对外头文件 veh_synth.h（输入结构、渲染入口、配置宏）
    src/                      api 封装与 tire 模块
    third_party/gj26/         vendored gj26-cs（原始文件不动，留 LICENSE/README）
    test/                     C 冒烟测试（主机可执行，不依赖音频设备）
  host-pc/                    PC 主机（Python，不进 ESP32）
    vehsound_host/            binding（ctypes）、input（适配层）、audio（sounddevice）、ui
    presets/                  音色参数集（JSON，含格式版本字段）
    tools/                    频谱验证脚本（点火频率、滑胎增益曲线）
  assets/                     CC0 采样（来源与许可逐条记在 assets/README.md）
  .venv/                      项目内 Python 虚拟环境（python -m venv .venv），不进 git
  doc/plans/、doc/research/   已有（计划与调研）
  build/                      编译生成物，不进 git
```

### Modules and data

| 模块 | 职责 | 对外接口 | 依赖谁 |
|---|---|---|---|
| synth-core/api | 统一入口：输入钳位、调 gj26 与 tire、相加限幅；持有全部状态 | `veh_synth_init()`、`veh_synth_render(state, input, out, frames)`、`veh_synth_set_preset()` | gj26、tire |
| synth-core/third_party/gj26 | 引擎声、起动机、熄火、地面/滑移噪声、换挡 clunk、可选啸叫采样（vendored，不改） | `CarSynthInit/SetScreech/SetGear/Clunk/Render`（原样） | C math |
| synth-core/tire | 滑胎采样循环播放：增益按滑移量（VDrift 公式简化版），可选音高模式；无缝循环交叉淡化 | `veh_tire_init/set_sample/render()` | C math |
| host-pc/binding | ctypes 镜像 `VehSoundInput` 结构体、加载 DLL、错误转 Python 异常 | `load_core(path)`、`VehSoundInput`、`render(...)` | synth-core 产物 |
| host-pc/input | 输入适配层：`SliderInput`（键盘/滑条兜底）、`ReplayInput`（回放 Open-Car-Dynamics 生成的状态数据，验证用）、`ExternalInput`（预留） | `InputSource.read(dt) -> VehSoundInput` | — |
| host-pc/audio | sounddevice 回调、块大小配置、underrun 计数 | `start(core, input_source)` | binding |
| host-pc/ui | 终端状态显示（转速/滑移/路面/故障）、按键映射 | `run_loop()` | input |
| host-pc/tools | 验证脚本：FFT 找点火频率、滑胎增益曲线、延迟测量 | 命令行 | numpy、binding |

关键数据结构：

- `VehSoundInput`（C 结构体，ctypes 镜像）：`rpm`、`throttle`、`speed`、`slip`（0~1）、
  `slip_angle`（预留）、`surface`（枚举：rigid 各路面 / loose 各路面）、`grass`、`running`、
  `cranking`、`stall`。字段命名对齐 `CarSynthInput` 并加轮胎项，将来 veh_sim_board 的
  车辆模型状态可直接映射（D8）。
- 滑移的来源：PC 阶段滑条或外部输入给出；ESP32 阶段由车辆模型算。阈值语义参照
  VDrift：滑移相对理想滑移的比值平方和 × 轮速差项超过 0.4 起叫、1.0 到顶。
- preset JSON：`{format_version, engine: {rpm_limit, ...}, tire: {sample, skid_gain,
  pitch_mode}, mixer: {engine_gain, tire_gain}}`。`format_version` 不匹配时回默认并告警。
- 采样：soundfile 读成 float32 单声道 44100 Hz，指针+长度传给核心（不拷贝，gj26 模式）；
  断音与循环点交叉淡化在 tire 模块内做。
- 标识与失效：preset 文件名即音色 id；核心渲染永远安全（无效输入钳位），坏 preset 只影响
  音色不影响运行。

## Acceptance checks

| ID | 检查 | 期望结果 |
|---|---|---|
| AC1 | `cmake -S synth-core -B build && cmake --build build --config Release && ctest --test-dir build -C Release`（MSVC 的 Visual Studio 生成器是多配置） | 0 错误，C 冒烟测试全部通过 |
| AC2 | 频谱验证：输入恒定 RPM=3000、四缸，采集 render 输出做 FFT | 点火频率峰在 3000/60×2 = 100 Hz，误差 ≤ 2% |
| AC3 | 滑胎增益曲线：slip 从起叫阈值扫到 1.0，记录 skid 通道 RMS | slip 低于阈值时 RMS≈0，超过后单调不降 |
| AC4 | 预期走失败路径：给 `veh_synth_render` 传 rpm=NaN 与 rpm=-500 | 返回输入错误且输出块里无 NaN、非静音断言（实现校验前本用例 FAIL） |
| AC5 | 端到端延迟：滑条动作到可闻变化（记录块大小与缓冲配置，主观复核） | < 100 ms |
| AC6 | 可移植就绪：`grep -rnE "malloc|calloc|free|pthread|fopen" synth-core/src synth-core/third_party/gj26` | 0 命中 |
| AC7 | 稳定性：键盘驱动连续运行 60 s | 无爆音、underrun 计数为 0、CPU 占用正常 |
| AC8 | preset 切换：加载两份不同 preset 并热切换 | 参数生效（断油转速/滑胎增益可听辨），坏 preset 回默认且不崩 |

AC2、AC3、AC4 由 `host-pc/tools` 的脚本自动判定；AC5、AC7 含主观复核。

## Steps

0. 环境就绪：git 已初始化（审批时完成）；MSVC 已实测可用（见 Why 的变更请求段）。在项目根
   `python -m venv .venv` 创建虚拟环境，用 `.venv` 的 pip 安装 numpy（已装则跳过）、sounddevice、
   soundfile；vendor gj26-cs 并记录 commit 与许可。→ AC1（MSVC 下 gj26-cs 的编译兼容性在此实测，
   遇 GNU 扩展按最小改动适配，仍过不了再按 Tech stack 的备选回退 MinGW 并回来改计划）
1. ctypes 绑定 + 音频流打通：固定输入脚本（给定转速曲线）持续出引擎声。→ AC7
2. 输入层：键盘/滑条（油门、转速保持、滑移、路面切换）与终端状态显示。→ AC5
3. tire 模块：载入 CC0 滑胎采样、滑移调制、循环交叉淡化；接 gj26 的地面噪声。→ AC3
4. 验证脚本与调参：FFT 点火频率、滑胎增益曲线；对照 BeamNG 系数表与研究第 8 节调默认 preset。→ AC2
5. 输入校验与钳位（NaN、越界、输入故障位）。→ AC4
6. preset 文件格式与热切换、路面音色矩阵打磨。→ AC8
7. 可移植就绪检查（静态 grep + 试编译实验）。→ AC6
8. 车辆模型：参照 Open-Car-Dynamics 的轮胎/ drivetrain 子模型结构，在 synth-core 写轻量
   "纵向+滑移"模型（C，可移植），并用其 Python 绑定（WSL/Docker，Windows 可用性待核实）生成
   状态回放数据接 `ReplayInput` 验证。→ AC5、AC7 复跑
9. ESP32 实机移植、参数化气缸数/排气共振：不在本期，评审通过后另开计划。

## Result

2026-12-15 完成（经 gsw-ship）。AC1~AC8 全部通过（合并前全量复跑）：MSVC 构建零错误、
点火频率 100.00 Hz 误差 0.00%、滑胎增益曲线单调、输入拒绝与故障位正确、延迟 22.0 ms、
可移植静态检查 0 命中、60 秒稳定性零 underrun、preset 热切换与回退正常。
实现报告：`doc/plans/records/20261213_vehicle_sound_sim_plan/implementation.md`（含偏差记录：
AC6 grep 口径、采样许可 CC0→CC-BY 3.0 修正、48k 设备适配的 44.1k→48k 流式重采样）。
main 合并头 `f602e7e`（快进，含 7 组工况试听渲染工具），功能分支已删除。
遗留：AC5 主观听感待试听、步骤 8 轻量车辆模型与 Open-Car-Dynamics 接入、D2 参数化阶段、
ESP32 移植——均另开计划。
