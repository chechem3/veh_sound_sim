---
title: PC 端 GUI：车辆动力学模拟与仪表盘可视化
summary: 给 PC 主机加图形界面（PySide6）——车辆模型实时跑，仪表盘（转速/车速/挡位/踏板/转向/G 值）+ 俯视车辆与轨迹 + 四轮状态 + 曲线；键盘驾驶、按钮操作、演示场景，声音照常
status: Draft          # Idea / Draft / Locked / Done
class: L               # S / M / L
type:                  # research（研究类，走 gsw-research）或留空（实现类）
language: zh
packages: [vehicle-model, host-pc]
requirements: []
tracker: pending
mr:                   # gsw-ship 开完 MR/PR 后填链接
---

## Why

原话（2026-12-16，ZCode 桌面会话，点名 gsw-plan）：

"实现 PC 上 GUI 的车辆动力学模拟和仪表盘可视化"

触发背景：上一份计划 [`vehicle_model`](20261215_vehicle_model.md)（Done）交付了完备车辆动力学模型，
PC 主机默认用它驱动声音，但主机只有终端界面——`host-pc/vehsound_host/ui.py` 以 20 fps 打印一行文字
状态（转速、车速、挡位、三个踏板值、滑移、路面）。使用者能用键盘驾驶、能听声，却**看不到**车在怎么动：
模型算出来的位置、朝向、加速度、前轮转角、每个轮子的滑移率与侧偏角、俯仰与侧倾都没有对外输出，
载荷与轮速虽然输出了但界面上不显示。本计划给 PC 端补一个图形界面，把"车辆动力学模拟"和"仪表盘"可视化出来。

## Ideas and options

使用者点名的：

- **PC 上 GUI**
- **车辆动力学模拟**
- **仪表盘可视化**

成稿问答确认的（2026-12-16，三个问题都选了推荐项）：

- **界面范围：仪表盘 + 俯视图（车辆、轨迹、四轮打滑）+ 曲线**（备选：只做仪表盘；仪表盘 + 3D 场景）
- **界面技术栈：PySide6 + QPainter 自绘**（备选：tkinter 零依赖、Dear PyGui、网页）
- **启动与操作：`--gui` 入口，终端模式不变；键盘为主 + 界面按钮 + 4 个演示场景；`--no-audio` 无声模式**
  （备选：GUI 成为默认入口；只要键盘）

其余选项没有单独提问，按建议答案写进下面的 Decision 表并标"待确认"：模型遥测怎么给、线程怎么分、
驾驶来源怎么切换、帧率与余量、依赖清单放哪、俯视图的方向。

## Decision

| 编号 | 决策 | 状态 |
|---|---|---|
| D1 | **范围**：仪表盘（转速表、车速表、挡位、油门/刹车/转向、G 值圆、发动机状态）+ 俯视图（车辆、前轮转角、轨迹、打滑的车轮变色）+ 四轮载荷/滑移面板 + 最近 15 s 的车速/转速/滑移/侧向 G 曲线 | **已确认**（使用者 2026-12-16 问答） |
| D2 | **技术栈：PySide6-Essentials + QPainter 自绘**，按钮和下拉用 Qt 现成控件；主机依赖写进 `host-pc/requirements.txt` | 技术栈**已确认**（同上）；依赖清单文件**待确认** |
| D3 | **入口与操作**：`python -m vehsound_host --gui` 开窗口，不带参数仍是终端模式；键位不变；界面按钮：点火/熄火、起动机、自动/手动、升挡、降挡、路面、重置；4 个演示场景：全油门起步、定圆转弯、急刹抱死、冰面起步；`--no-audio` 无声模式 | **已确认**（同上） |
| D4 | **模型遥测**：`VehModelOut` **只在末尾追加**字段——`vx/vy`、`ax/ay`、`yaw`、`pos_x/pos_y`、`steer_deg`、`pitch/roll`、`kappa[4]`、`alpha[4]`、`wheel_slip[4]`、`clutch_eng`，已有字段一个不动；新增 `veh_model_out_bytes()`，主机构造 `VehModelCore` 时核对结构大小，不一致就拒绝启动 | 待确认（字段清单） |
| D5 | **线程模型不动声音路径**：模型仍在音频回调里按 1 ms 步进（与现在一致），回调每块发布一个只读快照 `sample`（整体替换引用）；界面线程 60 Hz 只读快照，不碰模型。无声模式没有音频流，改由界面节拍自己调 `read(dt)` | 待确认 |
| D6 | **驾驶来源**：键盘（默认）或演示场景（场景进行中按下任一驾驶键即交还键盘）；窗口不是活动窗口时不轮询键盘，失焦那一刻把三个踏板清零——免得切到别的程序打字时车自己跑起来 | 待确认 |
| D7 | **余量**：默认 60 fps、`--gui-fps` 可调；表盘刻度等静态内容缓存成图片，每帧只画指针和数值；数值没变就不重画 | 待确认 |
| D8 | **截图测试走"真平台 + 窗口不上屏"**，不用 `QT_QPA_PLATFORM=offscreen`（实测 offscreen 下文字全是方框） | 已实测（见 Tech stack） |
| D9 | **俯视图**：北朝上、车居中，随车速自动缩小比例；不做"车头朝上" | 待确认 |

## Detailed design

### Tech stack

版本与数据核实日期 2026-12-16。实测在仓库 `.venv` 之外另建的临时环境里做（Python 3.11.15 +
PySide6-Essentials 6.12.1 + numpy/sounddevice/soundfile），只量数据，没有动项目环境。
脚本、原始数据和复跑命令见附件 [`20261216_pc_gui_dashboard_plan/probes/`](20261216_pc_gui_dashboard_plan/probes/README.md)。

| 层面 | 选型 | 版本 | 用途 | 理由 |
|---|---|---|---|---|
| 运行时 | Python（`.venv`） | 3.11.15（已有） | 整个 PC 主机 | 沿用；终端模式和全部测试脚本都在这个环境里 |
| 界面框架 | PySide6-Essentials（Qt for Python，LGPLv3） | 6.12.1（本机实测装得上、跑得起来，占 214 MB） | 窗口、按钮/下拉、QPainter 自绘 | 备选 tkinter：零依赖，实测每帧 8.6 ms 够 60 fps，但画布没有抗锯齿、控件老旧、没有图表；备选 Dear PyGui、网页：未实测，前者布局与排版弱于 Qt，后者要多一套前端代码和一个本地端口。只装 Essentials（核心模块），不装 Addons |
| 绘制 | QPainter（Qt 自带，抗锯齿） | 随 PySide6 | 表盘、俯视图、曲线、G 值圆 | 自己画几十个图元就够，不需要图表库；Qt Charts 不是 LGPL 授权，不用 |
| 音频与采样 | sounddevice / soundfile / numpy | 0.5.6 / 0.14.0 / 2.4.6（已有） | 不动 | 界面只"旁听"模型输出，不碰音频路径 |
| 车辆模型 | `veh_model.dll`（C17，MSVC 14.51） | 已有 | `veh_model_out` 多输出一批遥测字段 | 位置、朝向、加速度这些状态模型里本来就有，只是没往外给 |
| 截图测试 | 真平台窗口 + `WA_DontShowOnScreen`（不上屏） | 随 PySide6 | 自动化逐像素核对，并存截图给人看 | 实测 `QT_QPA_PLATFORM=offscreen` 下所有文字都是方框（Qt 不再自带字体），不能用 |
| 依赖清单 | `host-pc/requirements.txt` | 新增 | 把"装哪些包、什么版本"写进仓库 | 现在是 README 里手写三个包名，再加一个就该进文件 |
| 测试 | 现有 `host-pc/tools` 脚本写法 + 新 `verify_gui.py` | 已有 | 纯函数断言、截图核对、真实音频 54 s | 与现有验证脚本同一模式（Checker + 退出码） |

实测结论（i7-13650HX，1280×720，屏幕缩放 100%）：

- 画一块与真仪表盘同量级的界面（两个表、三根踏板条、俯视车与轨迹、三条曲线、G 值圆、12 行文字），
  **全部每帧重画**：paintEvent p50 6.1 ms、p99 7.5 ms。60 fps 的每帧预算是 16.7 ms，有余量。
- 界面线程 60 fps 全量重画，同时跑真实声音流和真实模型（发动机不着火，输出静音，回调工作量与真实一致）
  20 s：**underrun=0、渲染错误=0**；音频回调耗时 p50 0.44 ms、p99 4.6 ms（不重画时 0.39 / 0.75 ms；
  块长 5.3 ms，流延迟 22 ms）。
- 把界面线程压到极限（124 帧/s）仍是 underrun=0，但回调 p99 升到 6.1 ms，已经贴着块长——
  不能指望"机器够快"，设计里必须留余量（D7）。
- 调小 Python 线程切换间隔（5 ms → 1 ms）没有明显效果（p99 4.6 → 4.2 ms），不采用。

给没接触过的人：PySide6 是 Qt 界面库的 Python 版；QPainter 是 Qt 里"拿画笔画线、画弧、写字"的接口；
**underrun** 是声音流没及时拿到下一块数据，听感上是咔哒或断音；**快照**是把某一时刻的一组读数整体抄下来，
读的人拿到的一份要么是旧的要么是新的，不会新旧混在一起。

### Architecture

组件与数据流向。声音核心、音频流、模型步进方式都不动，界面在旁边"看"：

```mermaid
flowchart LR
    KB([键盘]) -->|"按住哪些键"| TICK["gui/app.py<br/>DashboardWindow 节拍 60 Hz"]
    BTN["gui/controls.py<br/>按钮、路面下拉"] -->|"set_pedals / request_gear / reset"| MI["input.py<br/>ModelInput"]
    SCN["gui/scenarios.py<br/>4 个演示场景"] -->|"油门 / 刹车 / 转向"| MI
    TICK -->|"poll_keys(dt)"| MI
    TICK -->|"场景进行中取 inputs"| SCN
    TICK -.->|"无声模式 read(dt)"| MI
    AUD["audio.py<br/>（不动）"] -->|"音频回调 read(dt)"| MI
    MI -->|"veh_model_pedals"| M["veh_model.dll<br/>VehModelOut 追加遥测字段"]
    M -->|"veh_model_out"| MI
    MI -->|"sample：只读快照，整体替换"| HIST["gui/telemetry.py<br/>History：曲线缓冲、轨迹"]
    TICK -->|"每帧 push"| HIST
    HIST -->|"窗口内的数据"| WID["gui/widgets.py<br/>表盘、俯视图、曲线、四轮、G 值"]
    MI -->|"VehSoundInput"| CORE["veh_sound.dll<br/>（不动）"]
    CORE --> AUD
    AUD --> SPK([扬声器])
```

主流程：

```mermaid
sequenceDiagram
    participant U as 使用者
    participant W as DashboardWindow（界面线程）
    participant I as ModelInput
    participant A as 音频回调线程
    participant M as veh_model.dll
    U->>W: python -m vehsound_host --gui
    W->>I: 构造 VehModelCore：核对 VehModelOut 大小
    alt DLL 与主机的结构大小不一致
        W-->>U: 一行提示"重新构建 vehicle-model"，退出码 2
    else 一致
        A->>I: read(dt)，每 5.3 ms 一次
        I->>M: set_pedals，step × n
        M-->>I: VehModelOut（含位置、朝向、加速度…）
        I->>I: sample = 快照（整体替换）
        I-->>A: VehSoundInput，出声
        loop 每 16 ms
            W->>I: poll_keys(dt)（场景进行中改取场景给的踏板）
            W->>W: sample = inp.sample，history.push
            W->>W: 各控件 set_sample，按需重画
        end
        U->>W: Esc 或关窗
        W-->>U: 停音频流，打印 underrun 汇总
    end
```

两个线程怎么错开，以及重置：

```mermaid
sequenceDiagram
    participant G as 界面线程
    participant I as ModelInput
    participant A as 音频回调线程
    loop 每 16 ms
        G->>I: poll_keys(dt) 或 set_pedals
        G->>G: 读 inp.sample 的引用，history.push
    end
    loop 每 5.3 ms，与左边并发
        A->>I: read(dt)
        I->>I: 拿模型锁：step × n、read_out
        I->>I: sample = 新快照（整体替换引用）
    end
    G->>I: reset()：拿模型锁，init 回到原点
    G->>G: 清空轨迹和曲线
    Note over G,A: 踏板值只在界面线程写、回调只读；界面线程平时不碰模型，模型锁只在回调的 read 和重置之间互斥，平时没人竞争
```

驾驶来源（同一个节拍里三选一）：

```mermaid
flowchart TD
    SRC{驾驶来源} -->|默认| K["poll_keys(dt)：真实按键 → 踏板"]
    SRC -->|点了开始场景| S["scenarios.inputs(t, sample) → set_pedals<br/>按任一驾驶键即回到键盘"]
    SRC -->|无声模式| N["节拍自己调 read(dt) 步进模型"]
    K --> P["ModelInput 的踏板值"]
    S --> P
    P --> Q{有没有音频流}
    Q -->|有| A["音频回调里步进模型 → sample"]
    Q -->|没有| N
    A --> V["控件每帧读 sample"]
    N --> V
```

失败与边界处理：

- **DLL 与主机的 `VehModelOut` 不一致**（拉了新代码没重新构建）：`VehModelCore` 构造时抛错，`main` 打印
  "请重新构建 vehicle-model"，退出码 2。不做这个核对的话，旧 DLL 只写前半截，位置永远是 0，车"不动"却没有任何报错（AC4a）。
- **没装 PySide6**：`--gui` 打印安装命令，退出码 2；终端模式和其它测试脚本不依赖 PySide6（AC4b）。
- **音频流打不开**：打印一行提示并建议 `--no-audio`，退出码 2（终端模式也从 traceback 变成这一行提示）。
- **快照里有 NaN/inf**：对应读数显示 `--`，表针停在上一有效位置（AC4c）。
- **界面线程卡顿**：音频回调不依赖界面线程，声音不中断；`--gui-fps 30` 可把界面负载减半。
- **长时间驾驶**：轨迹只留最近 2000 点、曲线只留 15 s，内存有界。位置是 float32，开到上千公里后精度约 0.1 m，俯视图上看不出来。
- **`--gui` 只支持 `--input model`**（默认值）：滑条、回放、脚本输入没有模型遥测，传了直接报参数错误。

### Directory structure

```
（仓库根）
  vehicle-model/
    include/veh_model/veh_model.h     VehModelOut 末尾追加遥测字段；新增 veh_model_out_bytes()
    src/veh_model.c                   veh_model_out 填充新字段；veh_model_out_bytes
    test/veh_model_test.c             +遥测输出断言（静止、左转、制动、抱死、大小一致）
  host-pc/
    requirements.txt                  新增：主机依赖与版本（numpy、sounddevice、soundfile、PySide6-Essentials）
    vehsound_host/
      gui/                            新增：图形界面包
        __init__.py                   只有说明，不导入子模块
        app.py                        DashboardWindow：布局、60 Hz 节拍、失焦处理、退出清理
        widgets.py                    Gauge / PedalBar / SteerWheel / GMeter / CarView / WheelPanel / StripChart
        draw.py                       纯函数：值→角度、滑移→颜色、视野比例、挡位与路面文字、主题色
        telemetry.py                  History：曲线环形缓冲、轨迹抽稀
        controls.py                   ControlBar：按钮与下拉 ↔ ModelInput 状态
        scenarios.py                  4 个演示场景（时间 + 当前状态的闭环函数）
      input.py                        ModelInput：+sample 快照、+set_pedals/request_gear/reset、+模型锁、+步数
      binding.py                      VehModelOut 镜像补字段；VehModelCore 核对结构大小
      main.py                         +--gui / --no-audio / --scenario / --gui-fps；缺 PySide6、打不开音频流的提示
    tools/
      verify_gui.py                   新增：AC3~AC7
      （其余验证脚本不动）
  output/gui/                         生成物：验收截图，不进 git
  build/                              生成物，不进 git
```

### Modules and data

| 模块 | 职责 | 对外接口 | 依赖谁 |
|---|---|---|---|
| vehicle-model/veh_model（C） | 多输出遥测字段；`veh_model_out_bytes` | `veh_model_out`、`veh_model_out_bytes()` | — |
| host-pc/binding | `VehModelOut` 镜像补字段；构造 `VehModelCore` 时核对 `sizeof(VehModelOut)` 与 DLL 的 `veh_model_out_bytes()` | `VehModelCore`（不一致时抛 RuntimeError） | veh_model.dll |
| host-pc/input.py: ModelInput | 回调里步进模型并发布只读快照；键盘或外部设置踏板；`reset()` | `poll_keys(dt)`、`read(dt)`、`sample`、`steps`、`set_pedals(t, b, s)`、`request_gear(±1)`、`reset()` | binding |
| gui/draw | 数值到画面的换算与文字格式，不依赖 Qt | `gauge_angle()`、`slip_color()`、`view_scale()`、`fmt_gear()`、`fmt_surface()`、主题色 | — |
| gui/telemetry | 历史数据：曲线环形缓冲（15 s × 60 Hz）、轨迹抽稀（≥ 0.5 m 记一点，上限 2000 点） | `History.push(sample)`、`series(name, n)`、`trail()`、`clear()` | — |
| gui/scenarios | 4 个演示场景：给定时间与当前快照，给出油门/刹车/转向和初始设置 | `SCENARIOS`、`Scenario.setup`、`Scenario.inputs(t, sample)`、`Scenario.duration` | — |
| gui/widgets | 表盘、踏板条、方向盘、G 值圆、俯视图、四轮面板、曲线；每个控件 `set_sample(sample, history)` + `paintEvent` | 各控件类；供测试的几何（如 `Gauge.needle_tip()`） | draw、telemetry、PySide6 |
| gui/controls | 按钮与下拉，和 ModelInput 的状态双向同步 | `ControlBar.bind(inp, on_reset)`、`ControlBar.sync(inp)` | scenarios、PySide6 |
| gui/app | 窗口布局；60 Hz 节拍（poll_keys / 场景 / 无声 read → push → set_sample）；帧率与 underrun 显示；Esc、关窗退出 | `DashboardWindow`、`refresh(dt)`、`run_gui(...) -> int` | 以上 gui 模块、input、audio |
| host-pc/main | `--gui` 等参数；缺 PySide6、打不开音频流时给一行提示并退出码 2 | `main(argv)` | gui/app（仅 `--gui` 时导入）、input、audio |
| host-pc/tools/verify_gui | AC3~AC7 | 脚本 | gui 各模块、sim_harness |

`gui/draw.py`、`gui/telemetry.py`、`gui/scenarios.py` 不依赖 PySide6，所以换算、历史、场景都能脱离窗口单独测。

关键数据结构（全部只在内存里，不落盘）：

- **`VehModelOut` 追加字段**（`veh_model.h`，只追加）：

  | 字段 | 含义 |
  |---|---|
  | `vx`, `vy` | 车身系纵向 / 侧向速度 m/s（前为正、左为正） |
  | `ax`, `ay` | 车身系纵向 / 侧向比力 m/s²，带符号，就是模型给载荷转移用的那两个 200 ms 低通值 |
  | `yaw` | 航向角 rad，卷绕到 (−π, π]；正 = 向左偏 |
  | `pos_x`, `pos_y` | 位置 m，世界系，起步点为原点 |
  | `steer_deg` | 前轮转角 deg，正 = 左转 |
  | `pitch`, `roll` | 簧载俯仰（正 = 点头）、侧倾（正 = 向右倾）rad |
  | `kappa[4]`, `alpha[4]` | 各轮纵向滑移率、侧偏角（现有内部状态 `kappa_f` / `alpha_f`） |
  | `wheel_slip[4]` | 各轮联合滑移利用率 0~1：`max(|κ|/κ峰, |α|/α峰)` 钳到 1；已有的 `slip` 是四轮最大值 |
  | `clutch_eng` | 离合接合度 0~1 |

- **`TelemetrySample`**（NamedTuple，`input.py`）：`VehModelOut` 的全部数值，加一个发布时刻 `t`（`time.perf_counter()`）。
  音频回调每块构造一次并整体替换 `ModelInput.sample`；界面线程只读这个引用，所以不需要锁，用 `t` 能判断快照有多旧
  （AC6）。一个 `ModelInput` 一辆车、一份快照；`reset()` 后从下一块起回到零值。
- **`History`**（`gui/telemetry.py`）：四条曲线各一个 `deque(maxlen=900)`，横轴是采样序号（60 Hz），换成秒除以 60；
  轨迹是 `(x, y)` 列表，新点离上一点 ≥ 0.5 m 才记。窗口关闭即丢。
- **`Scenario`**（`gui/scenarios.py`）：键名（ASCII，给 `--scenario` 用）、显示名（中文）、初始设置（路面、着火、
  自动/手动）、时长、`inputs(t, sample)`。四个场景——`launch` 全油门起步 12 s（沥青、油门 1.0）；
  `circle` 定圆转弯 25 s（先把车速拉到 50 km/h，转向缓慢加到 0.15 后保持，油门按 50 km/h 巡航）；
  `brake` 急刹抱死 15 s（拉到 80 km/h 后刹车 1.0）；`ice` 冰面起步 12 s（冰面、油门 0.6）。
- **截图**（生成物）：`output/gui/<场景名>.png`，不进 git。

## Acceptance checks

| ID | 检查 | 期望结果 |
|---|---|---|
| AC1 | 重建两个工程并全量回归：`_build.bat`；现有 12 套不出声脚本、3 项实时、5 种入口模式 | 0 错误 0 警告，全部通过；`verify_abi_layout.py` 自动覆盖到新字段（结构体数不变，字段数增加） |
| AC2 | 模型遥测（`veh_model_test.c` + `verify_gui.py`）：静止时位置、加速度、转角全为 0；直线加速 `ax > 0`、`pitch < 0`；左转时 `yaw` 增加、`pos_y > 0`、`steer_deg > 0`、`ay > 0`、`roll > 0`；制动 `ax < 0`、`pitch > 0`；刹车到底时抱死的车轮 `kappa ≈ −1`、`wheel_slip = 1`；`veh_model_out_bytes() == sizeof(VehModelOut)` | 全部断言通过 |
| AC3 | 画面换算的纯函数：表盘角度随值单调、超出量程钳在两端；滑移 < 0.4 / 0.4~0.8 / > 0.8 三档颜色；挡位 −1 / 0 / 3 → R / N / D3；视野比例随车速变小且在上下限内；轨迹抽稀（离上一点 0.3 m 的点不记、0.6 m 的记） | 全部断言通过 |
| AC4 | 预期走失败路径：(a) ctypes 镜像故意多一个字段时构造 `VehModelCore`；(b) 屏蔽 PySide6 后跑 `--gui`；(c) 给控件喂一个含 NaN 的快照 | (a) 抛出带"不一致"字样的错误，不带着全 0 的位置继续跑；(b) 打印安装命令、退出码 2；(c) 对应读数显示 `--`，不崩溃。实现前 (a)(b) 均 FAIL |
| AC5 | 截图核对（真平台、窗口不上屏）：真实模型依次跑 4 个场景，在指定时刻 `grab()` | 每个场景一张图存到 `output/gui/`；转速表、车速表的指针尖端像素落在按模型值算出的角度上（±3°），偏 20° 处不是指针色；挡位文字与模型一致；起步前俯视图里轨迹色像素为 0，定圆后 > 0；急刹抱死时至少两个车轮显示为抱死色 |
| AC6 | 实时（真实音频流，窗口不上屏，60 fps）：连跑 4 个场景共 54 s | underrun=0、渲染错误=0；界面平均 ≥ 50 帧/s，paintEvent p99 < 12 ms；每个快照的全部字段有限；每次节拍读到的快照距上次发布 < 100 ms |
| AC7 | 无声模式：`--gui --no-audio --scenario circle --seconds 20`（不开音频流） | 跑满 20 s 正常退出；模型推进时间（`steps × 1 ms`）与真实时间相差 < 2%；退出时照常打印汇总行 |
| AC8 | 手工：使用者运行 `python -m vehsound_host --gui`，键盘驾驶并点按钮、跑场景 | 表针顺滑、读数与终端模式一致、声音与终端模式听不出差别、按钮和场景可用 |

AC5、AC6 需要桌面会话（窗口不上屏，但走真平台才有字体）。AC6 出声 54 s。AC8 由使用者做。

## Steps

0. 装依赖：写 `host-pc/requirements.txt`，在 `.venv` 里装 PySide6-Essentials。
1. 模型遥测（C）：`VehModelOut` 追加字段、`veh_model_out_bytes`、C 测试。→ AC1、AC2
2. 主机数据通路：binding 镜像与大小核对；`ModelInput` 的 `sample`、`set_pedals/request_gear/reset`、步数；
   `--gui / --no-audio / --scenario / --gui-fps` 入口与缺依赖提示。→ AC4 (a)(b)
3. 纯函数、历史、场景：`draw.py`、`telemetry.py`、`scenarios.py`。→ AC3
4. 界面骨架：窗口、节拍、两个表、挡位、踏板条、方向盘、G 值圆。→ AC5（截图：全油门起步）
5. 俯视图、四轮面板、曲线。→ AC5（截图：定圆转弯、急刹抱死、冰面起步）
6. 按钮栏、场景接入、无声模式、重置、失焦归零。→ AC7
7. `verify_gui.py` 全量 + 既有测试回归 + README（快速开始、结构、键位、测试清单）。→ AC1、AC6
8. 使用者手工看与听。→ AC8

## Result
