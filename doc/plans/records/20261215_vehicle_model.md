---
title: 车辆声音模拟的轻量车辆模型（纵向+滑移）
summary: 为声音模拟补一个可移植 C 车辆模型——油门/刹车/挡位到转速与滑移由物理推导，换挡掉转与打滑自动出现
status: Draft          # Idea / Draft / Locked / Done
class: M               # S / M / L
type:                  # research（研究类，走 gsw-research）或留空（实现类）
language: zh
packages: [vehicle-model, host-pc]
requirements: []
tracker: pending
mr:                   # gsw-ship 开完 MR/PR 后填链接
---

## Why

原话（2026-12-15，ZCode 桌面会话，点名 gsw-plan）：

"车辆模型实现"

触发背景：上一份计划 [`vehicle_sound_sim`](20261213_vehicle_sound_sim.md)（Done）的实现里
没有真正的车辆模型——PC 输入层是占位模型（转速=油门×上限的一阶滞后、滑移靠键盘手动给值，
`host-pc/vehsound_host/input.py:76-83`），试听文件里的"升挡"是脚本手写的转速曲线。该计划的
步骤 8 与遗留项已定下方案方向：参照 Open-Car-Dynamics 的轮胎/传动子模型结构写轻量
"纵向+滑移"C 模型，并用 `ReplayInput` 回放验证。本计划承接该步骤。

使用者问"现在的demo实现有车辆模型吗"得到上述回答后，随即发起本计划。
成稿问答（AskUserQuestion：模型形态/挡位/OCD 回放）未获回答，按建议答案先写并标"待确认"。

## Ideas and options

使用者没有点名具体方案；方向承接上一份计划步骤 8 与本次问答的建议选项：

- 模型形态：独立 `vehicle-model/` C 库（推荐）vs 编进 synth-core（上一计划字面）
- 挡位：自动挡 + 可切手动（推荐）vs 纯手动 vs CVT
- Open-Car-Dynamics 回放对比：不纳入本期、留接口（推荐）vs 纳入本期（需 WSL/Docker）
- 保真度：上一计划已定调"玩具级简化"——不做整车动力学仿真（那是 `veh_sim_board_dev`
  目录里 ESP32 板计划的范围，其车辆模型为 2-DOF、1 kHz、纯 C）

## Decision

| 编号 | 决策 | 状态 |
|---|---|---|
| D1 | **独立 `vehicle-model/` C 库**（自己的 DLL/测试/CMake），synth-core 保持纯音频；模型通过 ctypes 由 host 驱动，输出组装成 `VehSoundInput` 喂给声音核心 | **待确认**（建议答案；上一计划字面是编进 synth-core，评审时定） |
| D2 | **自动挡 + 可切手动**：按转速阈值自动升降挡（换挡瞬间离合分离 150 ms，转速回落可闻）；键盘 Q/E 手动升降挡、T 切自动/手动 | **待确认** |
| D3 | **Open-Car-Dynamics 回放对比不纳入本期**：`ReplayInput` 用随仓库的合成示例 CSV 冒烟；真实对比待 WSL/Docker 环境就绪后另开小项 | **待确认** |
| D4 | **键位改造**：W/S 油门、**X/Z 改为刹车**（原滑移滑条弃用——滑移由模型产生）、**Q/E 挡位**、**T 自动/手动**、G 路面循环、R 着火、B 起动机 | **待确认** |
| D5 | **保真度：玩具级简化**——5 ms 定步长；转速用一阶收敛跟随传动比决定的理想转速（不积分曲轴惯量）；滑移 = 驱动/制动力超出附着力的比例；无转向/横摆/载荷转移。明确不做整车动力学仿真 | 已确认（上一计划步骤 8 方向） |
| D6 | **路面-附着耦合**：surface → 附着系数表（沥青 1.0、湿沥青 0.75、卵石 0.85、冰 0.3、泥 0.6、碎石 0.55、草 0.45），打滑随路面变化；数值为玩具级假设，标待确认 | **待确认**（耦合方向已确认） |
| D7 | **确定性、无堆分配、无锁**：模型无随机量，同输入序列逐位可复现（与声音核心同款约束） | 已确认 |
| D8 | 声音核心（veh_sound）与 `VehSoundInput` 接口**不动**——模型只出现在输入侧 | 已确认 |

未确认项按建议答案先写，评审时逐条定。

## Detailed design

### Tech stack

版本核实日期 2026-12-15。工具链全部沿用已实测的环境（MSVC 14.51、CMake 4.5.0-rc1、
.venv Python 3.11.15），无新增依赖。

| 层面 | 选型 | 版本 | 用途 | 理由 |
|---|---|---|---|---|
| 模型本体 | C17，MSVC（经 vcvars64） | 14.51.36231（已实测） | 车辆模型 DLL | 与 synth-core 同工具链；无堆分配、定步长、确定性，将来可上 ESP32 |
| 构建 | CMake（Visual Studio 生成器） | 4.5.0-rc1（已有） | veh_model.dll + C 测试 | 与 synth-core 同款模式 |
| 绑定 | ctypes | .venv Python 3.11（已有） | `ModelInput` 输入源驱动模型 | 同 synth-core 绑定模式 |
| 参照 | TUMFTM/Open-Car-Dynamics（Apache-2.0） | main（快照在上一计划附件夹） | 轮胎/传动子模型的结构与参数参照 | 只参照结构与量级，不引入代码 |
| 测试 | C 断言 + Python 验证脚本 | 已有 | 确定性/物理合理性/实时性 | 同 synth-core 模式 |

给没接触过的人：**定步长**指模型每 5 毫秒走一步、步长固定，声音核心也是这种节奏；
**附着系数（mu）**是轮胎能提供的最大摩擦倍率，冰面小、沥青大，超出就打滑；
**传动比**把发动机转速放大到车轮（或反过来由车速反推转速）。

### Architecture

组件与数据流向。模型在输入侧，声音核心不动（D8）：

```mermaid
flowchart LR
    Keys([键盘 W/S/X/Z/Q/E/T/G/R/B]) --> UI["ui.py<br/>轮询按键"]
    UI -->|"改踏板/挡位/路面字段"| MI["input.py: ModelInput<br/>5 ms 步进累加器"]
    MI -->|"veh_model_pedals"| M["veh_model.dll<br/>veh_model_step()"]
    M -->|"veh_model_out"| MI
    MI -->|"组装 VehSoundInput（slip 来自模型）"| CORE["veh_sound.dll<br/>（本计划不动）"]
    CSV[(示例回放 CSV)] --> RP["ReplayInput（已有）"] --> CORE
    CORE --> SPK([扬声器])
```

主流程（音频回调 read(dt) 内的模型步进）：

```mermaid
sequenceDiagram
    participant SD as 音频回调（每 5.8 ms 一块）
    participant MI as ModelInput.read(dt)
    participant M as veh_model_step（5 ms 定步长）
    participant C as veh_synth_render（不变）
    SD->>MI: read(dt=0.0058)
    MI->>MI: 累加器 += dt；while 累加器 ≥ 5 ms
    loop 每个模型步
        MI->>M: 传踏板（油门/刹车/挡位请求/路面）
        M->>M: 自动换挡判定 → 离合/转矩
        M->>M: 纵向积分（牵引力 vs 附着 vs 阻力）→ v
        M->>M: 滑移 = 力超出附着比例 → slip
        M-->>MI: veh_model_out（rpm/车速/slip/挡位）
    end
    MI->>C: 组装 VehSoundInput（slip/路面来自模型）
    C-->>SD: 音频块（渲染不变）
```

失败与边界处理：`veh_model_init` 校验 config（质量/齿比/附着系数范围），非法直接拒绝
（AC4 的预期 FAIL 路径）；踏板 NaN 由宿主 clamp01 后再传入；累加器上限 20 ms 防止
回调抖动导致步数螺旋；模型输出对 rpm/speed/slip 全部钳位到合法区间。

### Directory structure

```
（仓库根）
  vehicle-model/               新增：轻量车辆模型（C17，独立库）
    include/veh_model/veh_model.h   对外 API：config/pedals/out 结构体与入口
    src/veh_model.c                 模型本体
    test/veh_model_test.c           C 单元测试（参数校验、确定性、物理断言）
    CMakeLists.txt                  生成 veh_model.dll + 测试（同 synth-core 模式）
  host-pc/
    vehsound_host/input.py     +ModelInput（新输入源）；SliderInput 保留为无模型回退
    vehsound_host/main.py      --input 增加 model（默认改为 model）
    vehsound_host/binding.py   +VehModel 结构体镜像与函数绑定
  host-pc/tools/
    verify_model_physics.py         AC2：起步打滑/断油/换挡/锁死断言
    verify_model_determinism.py     AC3：同序列两遍逐位一致
    verify_model_realtime.py        AC6：步进耗时
    render_scenarios.py             改为由模型驱动重渲工况（AC7）
    run_stability.py                AC5：ModelInput 60 秒真实流
  build/                       生成物，不进 git
```

### Modules and data

| 模块 | 职责 | 对外接口 | 依赖谁 |
|---|---|---|---|
| vehicle-model/veh_model | 纵向动力学 + 自动/手动换挡 + 附着与滑移；5 ms 定步长、确定性 | `veh_model_state_bytes/init(state,cfg)/set_pedals/step/out/last_fault` | C math |
| vehicle-model/test | C 单元测试：config 校验、确定性、物理断言 | ctest `model_smoke` | veh_model |
| host-pc/binding | VehModel 结构体镜像、DLL 加载 | `VehModelCore` | veh_model.dll |
| host-pc/input.py +ModelInput | 键盘踏板 → 固定 5 ms 步进模型 → 组装 VehSoundInput | `InputSource.read(dt)` | binding |
| host-pc/tools | AC2/AC3/AC6/AC7 验证脚本；render_scenarios 改模型驱动 | 命令行 | binding |

关键数据结构（全部只在内存，C 结构体由 ctypes 镜像）：

- `VehModelConfig`：`mass`、`wheel_radius`、`gear_ratios[5]`、`final_drive`、`reverse_ratio`、
  `mu_scale[7]`（路面附着系数）、`drive_axle_ratio`（驱动轴载荷占比）、`max_brake_force`、
  `road_load_f0`、`road_load_k`、`idle_rpm`、`shift_up_rpm`、`shift_down_rpm`、
  `max_torque`、`format_version`。标识：`format_version` 不匹配即拒绝，回退缺省 config。
- `VehModelPedals`：`throttle`（0~1）、`brake`（0~1）、`gear_request`（+1 升挡 / −1 降挡 /
  0 无）、`auto_gearbox`（bool）、`surface`（int）、`running`、`cranking`。NaN 由宿主钳位。
- `VehModelOut`：`rpm`、`speed_kmh`、`slip`（0~1）、`gear`、`clutch_engaged`、`running`。
- 内部状态：`v`（m/s）、`rpm`、`gear`、`clutch_timer`（换挡分离计时）、`slip_smooth`、
  累加器由宿主持有。换挡逻辑：rpm > `shift_up_rpm` 且非最高挡 → 离合分离 150 ms（转矩 0、
  转速向油门目标衰减）→ 挡位 +1 → 接合；rpm < `shift_down_rpm` 且非 1 挡同理降挡。
- 与声音核心的映射：`VehSoundInput.slip` 首次由模型产生；`surface/grass` 仍由键盘选、
  同时作为模型的 mu 输入；`rpm_limit` 的断油钳位仍由声音核心 preset 负责。

物理量级（玩具级假设，待试听校准）：m=1300 kg、r=0.31 m、5 挡齿比 [3.4, 2.0, 1.4, 1.0,
0.8]、主减速 3.9、最大转矩 220 N·m、max_brake 8000 N、f0=180 N、k=0.45、怠速 900、
换挡点 5600/1800。滑移映射：超出附着 0~50% 线性映射到 slip 0~1（超出 50% 封顶）。

## Acceptance checks

| ID | 检查 | 期望结果 |
|---|---|---|
| AC1 | `cmake -S vehicle-model -B build && cmake --build build --config Release && ctest --test-dir build -C Release` | 0 错误，`model_smoke` 通过 |
| AC2 | 物理合理性（`verify_model_physics.py` 断言）：全油门起步 slip>0 后随车速收敛到 0；自动升挡 rpm 呈锯齿（同一油门下出现 ≥2 次掉转）；刹车到底 slip→1 且车速下降；冰面（mu 0.3）比沥青先打滑 | 全部断言通过 |
| AC3 | 确定性：同一段踏板序列步进两遍 | 两次输出逐位相同 |
| AC4 | 预期走失败路径：`mass=0` 的 config 传给 `veh_model_init` | 返回 <0（实现校验前本用例 FAIL），状态不被推进 |
| AC5 | 集成：`--input model` 连续跑 60 s 真实音频流 | underrun=0、渲染错误=0 |
| AC6 | 实时性：Python 侧连续 200 个模型步（1 s 模拟时间） | 总耗时 < 10 ms |
| AC7 | 试听重渲：`render_scenarios.py` 改为模型驱动后生成 WAV，升挡掉转自动出现（非脚本曲线） | 文件生成且非静音，rpm 曲线含换挡锯齿 |

AC4 由 C 测试与 Python 脚本共同断言；AC5 出声 60 s。

## Steps

0. 环境就绪（沿用：MSVC/CMake/.venv 已实测）。
1. `vehicle-model` 骨架：config 校验、init 拒绝、确定性测试。→ AC1、AC3、AC4
2. 纵向动力学：转矩/传动/道路阻力/积分 + 自动换挡与离合。→ AC2 前半
3. 附着与滑移：驱动力超出→打滑、刹车锁死、路面 mu 表。→ AC2 后半
4. ctypes 绑定 + `ModelInput` + 键位改造（X/Z 刹车、Q/E 挡位、T 模式）。→ AC5
5. 实时性检查 + `render_scenarios.py` 改模型驱动重渲试听。→ AC6、AC7
6. （遗留，不阻塞）Open-Car-Dynamics 在 WSL/Docker 下生成真实状态 CSV，接 `ReplayInput`
   与自研模型对比——环境就绪后另开小项。→ D3

## Result
