---
title: 整个项目的架构与目录重整（PC 与 ESP32 复用核心与框架）
summary: 定下"核心—框架—宿主"三层和目录，把现在写在 Python 里的组装逻辑下沉为可移植 C 框架 veh_sim，车型参数文件化并给出编进固件的生成器，让 PC 调试与 ESP32 固件跑同一份代码
status: Draft          # Idea / Draft / Locked / Done
class: L               # S / M / L
type:                  # research（研究类，走 gsw-research）或留空（实现类）
language: zh
packages: [core, hosts/pc, config, tools, doc]
requirements: []
tracker: pending
mr:                   # gsw-ship 开完 MR/PR 后填链接
---

## Why

原话（2026-12-16，ZCode 桌面会话，点名 gsw-plan）：

"整个项目的架构设计以及文件夹规整，本项目的总的目标是能够实现在 ESP32 上进行车辆动力学的模拟以及能够先在 PC 上进行调试，所以尽可能让一些框架和核心的东西能复用"

触发背景：仓库是按交付先后长出来的——声音核心（计划 [`vehicle_sound_sim`](20261213_vehicle_sound_sim.md)，Done）、
车辆模型（计划 [`vehicle_model`](20261215_vehicle_model.md)，Done）、PC 端 GUI（计划
[`pc_gui_dashboard`](20261216_pc_gui_dashboard.md)，Draft，未锁定）。两份已完成的计划都写明"核心按可移植约束
写，PC 先行调试，ESP32 实机另开计划"。现在回头按总目标检查，复用上的缺口有这些：

- **组装逻辑在 Python 里**：输入 → 模型 → 声音的串联（1 ms 定步长推进、模型输出映射成声音输入）在
  `host-pc/vehsound_host/input.py:253-288`；模型驱动时的音量档（headroom 0.55、路面增益上限 1.5）和"红线跟随
  preset"在 `host-pc/vehsound_host/main.py:71-87`。ESP32 上没有 Python，这一层到时要重写一遍。
- **缺省参数靠手抄**：整车参数在 `host-pc/vehsound_host/binding.py:187`（Python）和
  `vehicle-model/test/veh_model_test.c:23`（C 测试）各一份，目前数值相同但没有任何检查；声音缺省值有三处，
  而且**不一致**——核心内部兜底的 `rpm_limit` 是 8000（`synth-core/src/veh_synth.c:84`），Python 与 JSON 里是 6300。
  整车参数没有文件形式，换车型只能改代码。
- **目录不体现层次**：`synth-core/`、`vehicle-model/`、`host-pc/`（preset 和验证脚本也塞在里面）、`assets/` 平铺在根上；
  16 个验证脚本里有 14 个、外加入口 `main.py`，各自写死 `build/synth-core/Release/…`、`sys.path.insert(…, "host-pc")` 这类路径。
- **与板子工程的关系没定**：姊妹工程 `D:\Programs\202612131650_veh_sim_board_dev` 的已锁定计划
  `esp32_veh_sim_board`（ESP32-S3-WROOM-1-N16R8、ESP-IDF v6.1.1、I2S 接 MAX98357A、4.6 寸长条屏）把车辆模型和
  声音合成放在板子仓库的固件里（`firmware/components/vehicle`、`components/audio`、`host_test/`），与本仓库的
  两个核心重叠；模型步长那边定 10 ms，本仓库的模型是 1 ms 定步长。
- **两个核心本身是可移植的**（本次 grep 核实）：只依赖 `<math.h>`、`<string.h>`、`<stdint.h>`、`<stdbool.h>`，
  无堆分配、无全局可变状态、无 IO、无 `double`，浮点字面量都带 `f` 后缀。可移植性检查只在上一份计划里做过
  一次性的 grep，没有留下来。

## Ideas and options

使用者点名的：

- **整个项目的架构设计**
- **文件夹规整**
- **总目标：在 ESP32 上进行车辆动力学的模拟；先在 PC 上进行调试**
- **尽可能让一些框架和核心的东西能复用**

成稿问答（2026-12-16，AskUserQuestion 问"本计划做到哪一步"）没有得到回答，三项都按建议答案写入，
在下面的 Decision 表里标"待确认"：

- 本计划范围：重整 + 框架下沉 C + 参数文件化（备选：再加 ESP-IDF 试编译；只重整目录 + 架构文档）
- 固件与核心的归属：固件留在板子工程，本仓库 `core/` 被 ESP-IDF 当组件引用（备选：固件搬进本仓库；核心抽成第三个仓库）
- 目录方案：`core/`、`hosts/pc/`、`config/`、`tools/`、`doc/`（备选：`lib/` + `pc/` + `firmware/`；保留现名只做最小搬家）

## Decision

| 编号 | 决策 | 状态 |
|---|---|---|
| D1 | **三层，依赖只向下**：**核心**（`core/veh_model`、`core/veh_sound`：纯计算，互不知道对方存在）→ **框架**（`core/veh_sim`：把两个核心和车型参数装起来）→ **宿主**（PC：`hosts/pc` 的 Python；ESP32：板子工程里的固件）。核心与框架不 include 任何平台头文件，无堆、无锁、无 IO、全单精度、确定性 | 待确认 |
| D2 | **本计划范围**：目录重整 + 框架下沉 C + 车型参数文件化与生成器 + C 回放程序 + 可移植检查脚本 + 架构文档；**PC 上的听感和所有测试不变**。不装 ESP-IDF、不写固件，核心怎么被固件引用只写约定 | 待确认 |
| D3 | **固件与核心的归属**：固件留在板子工程（其计划的 D2、D8 不变）；本仓库 `core/` 由 ESP-IDF 组件管理器按 `git` + `path` 引用（官方文档已核实支持指向仓库内子目录）；板子计划里的 vehicle、audio、profile 三个组件改为"引用本仓库"，在那边另走修订流程，不在本计划 | 待确认 |
| D4 | **目录方案**：`core/`、`hosts/pc/`、`config/`、`assets/`（不动）、`tools/`、`doc/`；PC 构建合成一个入口 `cmake -S core -B build`，DLL 统一在 `build/Release/`；一键构建脚本 `tools/build_pc.bat` 进仓库（替代不进 git 的 `_build.bat`，待确认） | 待确认 |
| D5 | **框架 `veh_sim` 的内容**：车型装配与同步（红线跟随声音 preset）、产品缺省车型（唯一来源）、1 ms 子步推进（外部节拍任意，10 ms 一拍也行）、模型输出 → 声音输入映射、音量档、`VehSimFrame` 快照（模型侧到声音、仪表、遥测的唯一契约）、音频块渲染（float32 与 int16）。驾驶和声音拆成两半，可分开给 FreeRTOS 的两个任务用 | 待确认 |
| D6 | **车型 = 整车参数 + 声音参数**，`config/profiles/*.json`，支持 `extends` 继承（sporty 只写声音的改动）；现 `presets/` 并入。`tools/gen_embedded.py` 把 JSON 和采样变成 C 数组，这是 ESP32 编进固件的路子；PC 端继续读 JSON | 待确认 |
| D7 | **行为不变是验收条件**：重整前后，同一段驾驶输入渲染出的音频一致；现有 12 套不出声脚本、3 项实时、5 种入口模式照常通过 | 验收要求 |
| D8 | **可移植红线并留成脚本**：`tools/check_portability.py` 查 `core/`——include 白名单、禁止堆/IO/OS 调用/全局可变状态/`double`/不带 `f` 的浮点字面量；带自检 | 待确认 |
| D9 | **与板子计划对齐**：板卡的 10 ms 节拍是框架的外部一拍、内部 10 个 1 ms 子步；44.1 kHz 在 MAX98357A 支持的采样率里；固件侧沿用板子计划的"序号快照"在任务间传 `VehSimFrame` | 待确认 |
| D10 | **GUI 计划（Draft）在本计划之后修订**：目录改成新布局，`TelemetrySample` 改从 `VehSimFrame` 取，场景仍留在 Python；修订后再锁定 | 待确认 |
| D11 | **后续计划（不在本计划）**：① 装 ESP-IDF、`core/` 做成组件并在 esp32s3 上试编译、固件骨架；② PC ↔ ESP32 调试链路（遥测帧走 USB、驾驶输入序列在板子上回放）；③ 声音核心扩展（喇叭、转向灯咔嗒、提示音、气缸参数化）；④ 板子工程计划按 D3 修订 | — |

## Detailed design

### Tech stack

版本与事实核实日期 2026-12-16。没有引入新的第三方依赖。

| 层面 | 选型 | 版本 | 用途 | 理由 |
|---|---|---|---|---|
| 核心与框架 | C17，MSVC（cl.exe，经 vcvars64） | 14.51.36231（已有） | `core/` 下三个库 | 沿用；全部单精度、无堆、无 IO |
| PC 构建 | CMake（Visual Studio 生成器）+ CTest | 4.5.0-rc1（已有） | 一个入口构建三个库、C 测试和回放程序 | 现在每个库各建一个 build 目录；合成 `cmake -S core -B build` |
| PC 宿主 | Python（`.venv`）+ ctypes + numpy / sounddevice / soundfile | 3.11.15 / 2.4.6 / 0.5.6 / 0.14.0（已有） | 声卡、键盘、界面、验证脚本 | 不动，只变薄：组装逻辑挪进 C |
| 车型参数 | JSON 文件 | — | 整车参数 + 声音参数 | 声音 preset 已经是 JSON；整车参数现在没有文件形式 |
| 生成器 | `tools/gen_embedded.py`（Python，用 `.venv`） | 新增 | 车型 JSON + 采样 → C 数组 | ESP32 上编进固件最稳，不依赖文件系统和 JSON 解析。C 数组在 PC 上也被回放程序用，所以这条路现在就能验证。备选：固件里放 JSON、用 cJSON 解析——多一个依赖，断电保持的"当前车型"照样得存二进制块 |
| 回放程序 | C 可执行 `veh_sim_demo` | 新增 | 不靠 Python 跑"输入 → 模型 → 声音" | 证明框架离开 Python 也能用；也是将来固件自检的雏形。备选：继续只用 Python 回放（已有）——证明不了离开 Python 能跑 |
| 可移植检查 | `tools/check_portability.py` | 新增 | 核心的红线检查 | 上一份计划的 AC6 是一次性 grep，没有留下来。备选：编译期用 `-nostdinc` 限制头文件——只能查 include，查不了 `double` 和全局状态 |
| ESP32 侧 | ESP-IDF v6.1.1、esp32s3（板子工程计划 D1、D2） | **本机未安装** | 固件引用 `core/` 的方式只写约定 | 试编译留给后续计划 |

本次核实到的事实：

- 两个核心共 1486 行 C，`#include` 只有 `<math.h>`、`<string.h>`、`<stdint.h>`、`<stdbool.h>` 和自己的头文件；
  没有 `double`，浮点字面量都带 `f`（ESP32-S3 的浮点单元只有单精度，`double` 走软件模拟）。
- 滑胎采样是 96 kHz、24 bit、3 s；重采样到 44.1 kHz 后 132300 个采样，float32 占 529 KB。
  板子的模组有 16 MB Flash，放得下。
- ESP-IDF 组件管理器的官方文档给出的写法是 `dependencies: 名字: {git: 仓库, path: 仓库内目录}`，
  可以把本仓库 `core/` 下的目录当组件。怎么固定到某个标签或提交，文档这一页没写，留到装 ESP-IDF 时核实。
- 本机没有 ESP-IDF，也没有任何 GCC 或 clang（Visual Studio 里只有 clang-format 和 clang-tidy），
  所以 esp32s3 试编译现在做不了。

给没接触过的人：**核心**是只管计算、不知道外界的那部分（模型怎么算、声音怎么合成）；**框架**是把核心装起来、
规定"输入怎么进来、结果怎么出去"的那一层；**宿主**是某个平台自己的程序，负责声卡、键盘、屏幕这些核心
不认识的东西。**生成器**是一个小脚本，把 JSON 和 WAV 变成 C 源码里的常量数组，编译时直接进固件。
**基准**是改动前录下来的输出，改完再跑一遍逐点比对，用来证明"行为没变"。

### Architecture

三层与数据流向。实线是调用或数据流，虚线是读文件、生成物或检查；标"规划"的是不在本计划实现的部分：

```mermaid
flowchart TB
    subgraph HOSTS["宿主：平台相关，核心不知道它们存在"]
        PC["PC 宿主 hosts/pc<br/>Python：声卡、键盘、界面、验证脚本"]
        DEMO["core/veh_sim/demo<br/>veh_sim_demo：不靠 Python 回放"]
        FW["ESP32 固件<br/>板子工程 veh_sim_board_dev/firmware<br/>ADC 霍尔、排挡、长条屏、I2S（规划）"]
    end
    subgraph FRAME["框架 core/veh_sim：纯 C，两端同一份"]
        DRIVE["驾驶半边<br/>车型装配与同步、子步推进、模型到声音的映射"]
        VOICE["声音半边<br/>音量档、音频块渲染"]
    end
    subgraph CORES["核心：纯计算，互不知道对方"]
        MODEL["core/veh_model<br/>车辆动力学，1 ms 子步"]
        SOUND["core/veh_sound<br/>声音合成，44.1 kHz"]
    end
    DATA[("config/profiles/*.json<br/>assets/*.wav")]
    GEN["tools/gen_embedded.py<br/>JSON + 采样 → C 数组"]
    EMB[("生成的 C 数组<br/>build/generated，不进 git")]
    CHK["tools/check_portability.py<br/>核心红线检查"]
    DRV([驾驶输入]) -->|"键盘，经 ctypes"| PC
    DRV -->|"控制序列 CSV"| DEMO
    DRV -->|"霍尔与排挡，每 10 ms"| FW
    PC --> DRIVE
    DEMO --> DRIVE
    FW --> DRIVE
    PC --> VOICE
    DEMO --> VOICE
    FW --> VOICE
    DRIVE -->|"VehModelPedals / VehModelOut"| MODEL
    DRIVE -->|"VehSimFrame"| VOICE
    DRIVE -->|"VehSimFrame"| PC
    DRIVE -->|"VehSimFrame"| FW
    VOICE -->|"VehSoundInput"| SOUND
    PC -->|"float32 块"| SPK([声卡 / WAV])
    DEMO -->|"WAV + 遥测 CSV"| OUT[("output/，不进 git")]
    FW -->|"int16 块"| AMP([I2S → 功放 → 喇叭])
    DATA -.->|"Python 读 JSON、重采样采样"| PC
    DATA -.-> GEN
    GEN -.-> EMB
    EMB -.->|"编进回放程序"| DEMO
    EMB -.->|"编进固件"| FW
    CHK -.->|"检查"| CORES
    CHK -.->|"检查"| FRAME
```

PC 上的主流程（音频回调里，行为与现在逐点一致，只是换了执行的语言）：

```mermaid
sequenceDiagram
    participant SD as sounddevice 回调
    participant MI as ModelInput（变薄：只管键盘到踏板）
    participant D as veh_sim_advance
    participant M as veh_model_step
    participant V as veh_sim_render
    participant S as veh_sound
    SD->>MI: read(dt)，每 5.8 ms 一次
    MI->>D: 控制输入 VehModelPedals + dt
    loop 累加器每满 1 ms 推进一步，最多 40 步
        D->>M: set_pedals、step
    end
    M-->>D: VehModelOut
    D->>D: 映射成 VehSoundInput，组装 VehSimFrame
    D-->>MI: VehSimFrame
    SD->>V: render(块长)
    V->>S: veh_synth_render(frame.sound)
    alt 这一帧的输入有 NaN 或越界
        S->>S: 沿用上次有效输入，置故障位，不中断出声
    end
    S-->>SD: float32 块
```

ESP32 一侧的规划（沿用板子计划的任务划分：模型任务 10 ms 在 CPU1，声音任务 10 ms 在 CPU0，
界面任务 33 ms；任务之间只传"序号快照"）。不在本计划实现，画出来是为了确认框架的两半能分开用：

```mermaid
flowchart LR
    IN["input<br/>霍尔、排挡（板子工程）"] -->|"VehModelPedals"| T1["模型任务 CPU1，10 ms"]
    T1 -->|"veh_sim_drive_advance(dt=0.01)<br/>内部 10 个 1 ms 子步"| D["驾驶半边"]
    D -->|"VehSimFrame"| SNAP[("序号快照<br/>发布前奇数、发布后偶数")]
    SNAP -->|"读到偶数且前后一致才采用"| T2["声音任务 CPU0，10 ms"]
    SNAP -->|"同左"| T3["界面任务 CPU0，33 ms"]
    T2 -->|"veh_sim_voice_render_i16"| V["声音半边"]
    V -->|"int16"| I2S["I2S → MAX98357A"]
    T3 --> LVGL["LVGL 仪表盘"]
```

数据与构建流向（同一份车型参数，两条路进去）：

```mermaid
flowchart LR
    J[("config/profiles/default.json<br/>sporty.json（extends default）")] -->|"binding 读 JSON、校验"| PY["PC：ctypes 结构体"]
    J --> GEN2["tools/gen_embedded.py"]
    W[("assets/tires_squal_loop.wav<br/>96 kHz")] -->|"assets.load_skid_sample 重采样"| PY
    W -->|"同一个函数"| GEN2
    GEN2 --> C["build/generated/veh_sim_data.c<br/>const 数组"]
    C -->|"编进 veh_sim_demo"| DEMO2["PC 上的 C 回放程序"]
    C -.->|"将来编进固件"| FW2["ESP32 固件"]
    PY -->|"veh_sim_init(profile, skid, count)"| SIM["veh_sim"]
    DEMO2 --> SIM
```

失败与边界处理：

- **旧 DLL 配新代码**（拉了代码没重新构建）：沿用 GUI 计划 D4 的结构大小核对；本计划再给 `veh_sim` 加格式版本，
  `veh_sim_init` 对 `format_version` 不符的车型直接拒绝。
- **车型 JSON 有问题**：缺字段、越界、版本不符 → 生成器报出字段名并以非 0 退出，不生成半截文件（AC5b）；
  PC 端读 JSON 时抛 `ValueError`，调用方决定是否回退到产品缺省车型。
- **采样与核心采样率不一致**：生成器写出的数组带采样率与点数，C 测试核对 `点数 = 3 s × 44100`；
  采样率改了要同时重跑生成器。
- **回调抖动**：累加器单次最多推进 40 步、`dt` 钳在 [0.1 ms, 100 ms]，与现在 Python 的做法相同。
- **内存**：所有状态由宿主分配（`veh_sim_state_bytes()`）；采样由宿主持有，核心只存指针。
- **ESP32 算力**：模型每步的三角/指数调用次数有限，但 ESP32-S3 上一步要多久、44.1 kHz 合成占多少 CPU，
  **没有实测**，要等后续计划上板回答（板子计划的 AC10、AC11）。本计划不对此做任何承诺。

### Directory structure

只列新增与改动的部分（"现"表示原样搬入）：

```
（仓库根）
  core/                      纯 C：PC 与 ESP32 共用，同一份代码；依赖只能向下
    CMakeLists.txt           新增：PC 构建入口（cmake -S core -B build），三个库 + C 测试 + 回放程序
    veh_model/               现 vehicle-model/，内部结构不变；新增导出 veh_model_default_config()
    veh_sound/               现 synth-core/，内部结构不变（含 third_party/gj26）
    veh_sim/                 新增：模拟框架
      include/veh_sim/veh_sim.h
      src/veh_sim.c          驾驶半边：车型装配与同步、推进、映射、VehSimFrame、缺省车型
      src/veh_sim_voice.c    声音半边：音量档、float32 / int16 渲染
      test/veh_sim_test.c    C 测试
      demo/veh_sim_demo.c    回放程序；文件读写（WAV、CSV）只在这里
  hosts/pc/                  PC 宿主
    requirements.txt         主机依赖
    vehsound_host/           现 host-pc/vehsound_host/：binding、input、audio、ui、main；GUI 计划的 gui/
      paths.py               新增：唯一一处路径常量（仓库根、build、config、assets、output）
      assets.py              新增：采样加载与重采样（从 main.py 挪出，生成器共用）
    tools/                   现 host-pc/tools/：验证与渲染脚本；新增 render_replay.py（按控制序列渲染，出基准）
  config/
    profiles/                车型 = 整车参数 + 声音参数
      default.json           现 host-pc/presets/default.json 扩成"整车 + 声音"
      sporty.json            现 sporty.json，改成 extends default、只写声音的改动
  assets/                    采样素材与许可，不动
  tools/                     跨平台工具，不属于某个宿主
    gen_embedded.py          新增：车型 JSON + 采样 → C 数组
    check_portability.py     新增：核心红线检查（带自检）
    build_pc.bat             新增（待确认）：一键构建，自动找 vcvars64；替代不进 git 的 _build.bat
  doc/
    design/architecture.md   新增：架构（三层与规则、目录地图、数据、PC 怎么跑、ESP32 怎么接、后续计划）
    plans/ research/         已有
  .venv/                     Python 环境，不进 git
  build/                     生成物，不进 git：DLL 与测试在 build/Release/，生成的 C 数组在 build/generated/
  output/                    生成物，不进 git：试听、基准音频、截图
```

搬动对照（全部用 `git mv`，保留历史）：

| 现在 | 之后 |
|---|---|
| `synth-core/` | `core/veh_sound/` |
| `vehicle-model/` | `core/veh_model/` |
| `host-pc/vehsound_host/` | `hosts/pc/vehsound_host/` |
| `host-pc/tools/` | `hosts/pc/tools/` |
| `host-pc/presets/default.json`、`sporty.json` | `config/profiles/`（内容扩成车型） |
| `build/synth-core/`、`build/vehicle-model/` | `build/`（一个构建目录） |

路径写死的处理：14 个脚本和 `main.py` 里的 `ROOT / "build" / "synth-core" / "Release"`、`sys.path.insert(…, "host-pc")`
改为两行引导加 `from vehsound_host.paths import …`；以后再搬目录只改 `paths.py`。ctest 的用例名改成
`veh_model_test`、`veh_synth_test`（现在是 `model_smoke`、`smoke`），加上 `veh_sim_test`。

### Modules and data

| 模块 | 职责 | 对外接口 | 依赖谁 |
|---|---|---|---|
| core/veh_model | 车辆动力学（不变）；多导出一份缺省整车参数 | 现有接口 + `veh_model_default_config()` | C math |
| core/veh_sound | 声音合成（不变） | 现有接口 | gj26、C math |
| core/veh_sim（驾驶半边） | 车型校验与同步；累加器按 1 ms 子步推进模型；把模型输出映射成声音输入并组装 `VehSimFrame`；产品缺省车型 | `veh_sim_drive_state_bytes/init/reset`、`veh_sim_drive_set(controls)`、`veh_sim_drive_advance(state, dt, *frame)`、`veh_sim_drive_frame`、`veh_sim_default_profile`、`veh_sim_profile_sync` | veh_model |
| core/veh_sim（声音半边） | 按车型设置 preset（含音量档）与采样；用一帧渲染音频块 | `veh_sim_voice_state_bytes/init(profile, skid, count)`、`veh_sim_voice_render(frame, out, frames)`、`veh_sim_voice_render_i16(...)`、`veh_sim_sound_preset_for_model` | veh_sound |
| core/veh_sim（合并接口） | 单线程宿主一步到位：驱动 + 声音 | `veh_sim_state_bytes/init/set/advance/render/frame` | 以上两半 |
| core/veh_sim/demo | 回放程序：读控制序列 CSV，按块推进与渲染，写 WAV 和遥测 CSV；`--dump-data` 把编进去的车型与采样导出成文本供比对 | 命令行 `veh_sim_demo` | veh_sim、生成的数据 |
| tools/gen_embedded.py | 车型 JSON（含 `extends`）与采样 → `veh_sim_data.c`；生成前用 DLL 校验车型 | 命令行 | hosts/pc 的 binding 与 assets、build 产物 |
| tools/check_portability.py | 扫 `core/`（测试与 demo 除外）：include 白名单、禁止项、`double`、无 `f` 字面量、全局可变状态；`--selftest` 用内嵌的违规样例验证自己能报错 | 命令行，违规退出码 1 | — |
| hosts/pc/vehsound_host/binding | 多镜像 `VehSimProfile`、`VehSimFrame`，多封装 `VehSimCore`；`profile_from_file` 取代 `preset_from_file`；删掉自带的缺省值 | `VehSimCore`、`profile_from_file`、`vehicle_model_default_config`（改为转调 C） | 三个 DLL |
| hosts/pc/vehsound_host/input | `ModelInput` 变薄：只做键盘 → 踏板值；步进与映射交给 `veh_sim` | `poll_keys(dt)`、`read(dt)` | binding |
| hosts/pc/vehsound_host/paths、assets | 路径常量；采样加载与重采样 | `DLL_DIR`、`CONFIG_DIR`、`ASSETS`、`OUTPUT_DIR`、`load_skid_sample` | — |
| hosts/pc/vehsound_host/main、audio、ui | 入口改用 `veh_sim`；`--preset` 改名 `--profile`；声音流、终端界面不变 | `main(argv)` | 以上 |
| hosts/pc/tools | 验证与渲染脚本：路径走 `paths`；模型驱动的几套改经 `veh_sim`；新增 `render_replay.py` | 命令行 | vehsound_host |

关键数据结构（前三个是 C 结构体，由 ctypes 镜像；全部有确定的版本号）：

- **`VehSimProfile`**（车型，`veh_sim.h`）：`format_version`、`vehicle`（`VehModelConfig`）、`sound`（`VehSoundPreset`，
  原始值，音量档在 `init` 里做）。文件形式 `config/profiles/*.json`：

  ```json
  { "format_version": 1, "name": "default",
    "vehicle": { "mass_sprung": 1150.0, "...": "VehModelConfig 的每个字段" },
    "sound":   { "rpm_limit": 6300, "engine_gain": 1.0, "...": "现有 preset 的字段" } }
  ```

  `sporty.json` 写 `"extends": "default"`，只列要改的字段。标识是文件名（`default`、`sporty`）；
  `format_version` 与程序不一致即失效，回退到产品缺省车型。
- **`VehSimFrame`**（一帧，模型侧到其它一切的唯一契约）：`tick`（自 init 起的子步数，×1 ms 即模拟时间；
  重置或重启后从头开始，不能当时间用）、`controls`（这一帧用的 `VehModelPedals`，仪表显示用）、`model`（`VehModelOut` 全部字段，GUI 计划追加的
  遥测字段自动带出来）、`sound`（已映射的 `VehSoundInput`）。映射规则原样搬 `input.py:277-288`：
  `speed = |speed_kmh|`、`grass = 路面属于 dirt/gravel/grass`、`cranking = 起动机在转且转速 < 900`、`stall = 0`；
  路面枚举在两个核心里的顺序一致，用 `_Static_assert` 钉死。
- **驾驶输入序列 CSV**（回放用，`hosts/pc/tools/render_replay.py` 与 `veh_sim_demo` 共读）：
  表头 `t,throttle,brake,steer,gear_request,auto_gearbox,surface,running,cranking`，`t` 单调递增，
  一行管到下一行的时刻为止。它是"同一段驾驶"在 PC 与 ESP32、Python 与 C 之间传递的形式。
- **音量档与同步**（原样搬 `main.py:71-87`）：引擎与轮胎增益同乘 0.55、上限 2；路面增益上限 1.5；
  `vehicle.rpm_limit = max(sound.rpm_limit, 1.05 × shift_up_rpm)`。
- **生成的 C 数组**（`build/generated/veh_sim_data.c`，不进 git）：车型表 `const VehSimProfile g_profiles[]`、
  `const float g_skid_sample[]` 及其点数与采样率。每次构建重新生成，不手工改。
- **产品缺省车型**：`veh_sim_default_profile()` 是唯一来源，数值等于 `config/profiles/default.json`
  （Python 逐字段比对，AC6）。核心内部的兜底 preset 不是产品缺省值，不对外。

与板子工程计划的对应（写进架构文档；在那边的修订不在本计划）：

| 板子计划里的条目 | 本计划之后 |
|---|---|
| `components/vehicle`：模型接口 + 使用者的模型，`vehicle_step(u, s, dt)` | 引用 `core/veh_model` 与 `veh_sim` 驾驶半边；`vehicle_step` 对应 `veh_sim_drive_advance(state, dt, &frame)`；10 ms 一拍 = 10 个子步 |
| `components/vehicle_simple`：占位模型 | 不再需要 |
| `components/audio`：12 次谐波合成、`audio_params_t` | 引用 `core/veh_sound` 与 `veh_sim` 声音半边，参数用 `VehSoundPreset`；谐波方案被本仓库的合成核心取代，喇叭、咔嗒、提示音另行扩展 |
| `components/profile`：车型 = 动力学参数 + 皮肤 + 声音 | 动力学与声音用 `VehSimProfile`（生成器出 C 数组）；皮肤编号、标定值仍由板子工程的 profile 管 |
| `host_test/`：模型与声音的主机测试 | 不需要，测试都在本仓库 |

## Acceptance checks

| ID | 检查 | 期望结果 |
|---|---|---|
| AC1 | 新布局构建：`cmake -S core -B build && cmake --build build --config Release && ctest --test-dir build -C Release` | 0 错误 0 警告；三个库、`veh_model_test`、`veh_synth_test`、`veh_sim_test`、`veh_sim_demo.exe` 都生成；ctest 全过 |
| AC2 | 行为不变（音频）：改代码前用旧代码按三段驾驶输入序列（起步升挡、80 km/h 刹死、定速转向，共约 40 s）渲染基准；改完用新路径渲染同样的序列 | 逐采样最大差 ≤ 1e-5；16 bit 量化后不同的采样不超过 0.01% |
| AC3 | 既有测试回归：现有 12 套不出声脚本、3 项实时、5 种入口模式（路径已切到新布局） | 全部通过 |
| AC4 | 框架（`veh_sim_test.c` + Python）：`dt=10 ms` 推进 10 个子步、不足 1 ms 先累积、单次上限 40；倒车 `speed` 取绝对值、松软路面的 `grass`、`cranking` 门控；音量档与红线同步的数值；两半分开用与合并用对同一序列逐位相同；`veh_sim_default_profile` 能通过 `init` | 全部断言通过 |
| AC5 | 预期走失败路径：(a) `check_portability.py --selftest`（内嵌一个 include 了 `<stdio.h>`、带函数内 static 计数的样例）；(b) 缺 `mass_sprung` 的车型 JSON 喂给生成器；(c) `mass_sprung=0` 的车型喂给 `veh_sim_init` | (a) 报出两处违规、退出码 1；(b) 报出字段名、退出码非 0、不留下生成文件；(c) 返回 <0、状态不推进。实现前 (a)(b) 均 FAIL |
| AC6 | 参数单一来源：`veh_model_default_config()`、`veh_sim_default_profile()` 与 `config/profiles/default.json` 逐字段相等；`veh_sim_demo --dump-data` 导出编进去的车型与采样（逐字段、点数、校验和），Python 脚本解析后与 JSON、与 `load_skid_sample` 逐项比对；`hosts/` 与 `core/*/test` 里不再有手抄的缺省值 | 全部相等 |
| AC7 | 回放程序：`veh_sim_demo --controls 序列.csv` 输出 WAV（float32）与遥测 CSV；同序列用 `render_replay.py` 走 Python 路径 | 两边的 WAV 逐采样相同；非静音、无渲染错误；遥测 CSV 的行数等于音频块数 |
| AC8 | 可移植检查：`tools/check_portability.py` 扫 `core/` | 0 违规，退出码 0 |
| AC9 | 文档与历史：`doc/design/architecture.md`、README（结构、快速开始、测试清单）与实际目录一致；`git log --follow core/veh_model/src/veh_model.c` 能追到搬动前的提交 | 一致、能追到 |
| AC10 | 手工：使用者按 README 的快速开始构建并试玩（终端模式） | 命令照抄能跑，听感与重整前一致 |

AC2 的基准在实现的第 0 步、动任何代码之前生成，放 `output/arch_golden/`（不进 git）。AC3 的实时项出声。
AC10 由使用者做。

## Steps

0. 基准：动代码前，写 `render_replay.py`（用现有 `ModelInput` 的公开属性）按三段驾驶输入序列渲染基准音频与遥测。→ AC2
1. 纯搬家，不改行为：`git mv`；`paths.py`；`core/CMakeLists.txt` 合并构建；脚本改路径；全量回归。→ AC1、AC3、AC9
2. 架构文档 `doc/design/architecture.md`。→ AC9
3. 参数单一来源：`veh_model_default_config()`；车型 JSON 与 `extends`；`binding.profile_from_file`；删手抄的缺省值；比对测试。→ AC6
4. 框架 `veh_sim`：驾驶半边、声音半边、合并接口、`VehSimFrame`、缺省车型；C 测试。→ AC4、AC5(c)
5. 生成器 `gen_embedded.py` 与回放程序 `veh_sim_demo`。→ AC5(b)、AC6、AC7
6. PC 宿主切到 `veh_sim`：`binding`、`ModelInput`、`main`、模型驱动的几套工具；`check_portability.py`。→ AC2、AC5(a)、AC8
7. 全量回归；`hosts/pc/requirements.txt`（把 README 里手写的包名挪进去）；README；GUI 计划退回 Draft、按新目录修订。→ AC3、AC9、AC10

## Result
