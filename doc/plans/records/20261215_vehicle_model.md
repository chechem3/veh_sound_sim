---
title: 车辆声音模拟的车辆模型（完备车辆动力学）
summary: 为声音模拟补一个可移植 C 完备车辆动力学模型——10 自由度整车 + Pacejka 联合滑移轮胎 + 发动机/离合/变速/差速动力链，油门/刹车/转向/挡位到转速与滑移由物理推导
status: Done          # Idea / Draft / Locked / Done
class: M               # S / M / L
type:                  # research（研究类，走 gsw-research）或留空（实现类）
language: zh
packages: [vehicle-model, host-pc]
requirements: []
tracker: pending
mr: https://github.com/chechem3/veh_sound_sim/pull/1  # gsw-ship 开完 MR/PR 后填链接
---

## Why

原话（2026-12-15，ZCode 桌面会话，点名 gsw-plan）：

"车辆模型实现"

成稿后使用者追加范围指令（同日原话）：

"物理范围要完备车辆动力学"

触发背景：上一份计划 [`vehicle_sound_sim`](20261213_vehicle_sound_sim.md)（Done）的实现里
没有真正的车辆模型——PC 输入层是占位模型（转速=油门×上限的一阶滞后、滑移靠键盘手动给值，
`host-pc/vehsound_host/input.py:76-83`），试听文件里的"升挡"是脚本手写的转速曲线。该计划的
步骤 8 与遗留项已定下方案方向：参照 Open-Car-Dynamics 的轮胎/传动子模型结构写轻量
"纵向+滑移"C 模型，并用 `ReplayInput` 回放验证。

本计划初稿按"玩具级简化"成稿；使用者随即把物理范围提高到**完备车辆动力学**（见上）。
本计划承接上一计划的步骤 8，范围按新指令执行。

## Ideas and options

使用者点名的：

- **物理范围要完备车辆动力学**（初稿的"玩具级简化"作废）
- **模型放独立库**（2026-12-15 拍板，确认 D1）

其余选项（问答未获回答，按建议答案标"待确认"）：

- 挡位：自动挡 + 可切手动（推荐）vs 纯手动 vs CVT
- Open-Car-Dynamics 回放对比：不纳入本期、留接口（推荐）vs 纳入本期（需 WSL/Docker）
- 轮胎模型：Pacejka 魔术公式（联合滑移，推荐）vs 简化摩擦圆
- 关联计划：`veh_sim_board_dev` 目录的 ESP32 板计划（其车辆模型为 2-DOF、1 kHz）——本计划
  的 PC 端模型更完备，将来板卡侧可复用或裁剪；声音接口 D8 保持对齐

## Decision

| 编号 | 决策 | 状态 |
|---|---|---|
| D1 | **独立 `vehicle-model/` C 库**（自己的 DLL/测试/CMake），synth-core 保持纯音频；模型经 ctypes 由 host 驱动，输出组装成 `VehSoundInput` 喂给声音核心 | **已确认**（使用者 2026-12-15 拍板："独立库"） |
| D2 | **自动挡 + 可切手动**：按转速阈值自动升降挡，离合用"转矩容量"模型（起步/换挡自然打滑）；键盘 Q/E 手动升降挡、T 切自动/手动 | **待确认** |
| D3 | **Open-Car-Dynamics 回放对比不纳入本期**：`ReplayInput` 用随仓库的合成示例 CSV 冒烟；真实对比待 WSL/Docker 环境就绪后另开小项 | **待确认** |
| D4 | **键位改造**：W/S 油门、X/Z 刹车、**A/D 或 ←/→ 转向**（新增，前轮转角带速率限制）、Q/E 挡位、T 自动/手动、G 路面循环、R 着火、B 起动机 | **待确认** |
| D5 | **完备车辆动力学：10 自由度整车模型**——车身平面 3 自由度（纵 x、侧 y、横摆 ψ）+ 簧载质量垂向 3 自由度（heave/pitch/roll，四角弹簧+阻尼 → 各轮垂向载荷动态化）+ 四轮旋转 4 自由度（滑移率由轮速与车速推导）。**不做**非簧载质量垂向 4 自由度（平路假设下准静态处理，簧载载荷已含转移） | 已确认（范围），自由度清单数值待评审确认 |
| D6 | **轮胎：Pacejka 魔术公式（联合滑移）**，每轮独立：纵/侧滑移合成（摩擦椭圆）、载荷敏感（D = μ×Fz）、路面以 μ 比例缩放（沥青 1.0、湿 0.75、卵石 0.85、冰 0.3、泥 0.6、碎石 0.55、草 0.45）。MF 系数（B/C/E 及形状项）为玩具级假设值，标待确认 | 联合滑移方向已确认，系数**待确认** |
| D7 | **定步长 1 ms、确定性、无堆分配、无锁**（轮胎纵向刚度大，5 ms 不够稳；与 veh_sim_board 计划的 1 kHz 同款） | 已确认 |
| D8 | 声音核心（veh_sound）与 `VehSoundInput` 接口**不动**。模型到声音的映射：`slip` = 四轮联合滑移利用率的最大值（0~1）；`rpm` 取发动机转速；转向/横摆不进声音接口（听感经由轮胎滑移体现） | 已确认 |
| D9 | **动力链**：发动机（转矩曲线 + 怠速调速器 + 断油钳位）→ 离合（转矩容量模型，起步/换挡打滑自然涌现）→ 变速箱（5 挡 + 倒挡）→ 主减速 → **开放差速器**（驱动轴转速 = 两驱动轮均值）；发动机惯量积分（不用初稿的一阶收敛近似） | 已确认方向；离合容量参数待确认 |
| D10 | **制动**：前/后制动力分配（默认 60/40），各轮独立进入轮胎模型（可抱死，无 ABS——抱死滑移是滑胎声的来源之一） | 已确认方向 |
| D11 | **环境力**：空气阻力（Cd×A 折算系数）+ 滚动阻力 + 可选道路坡度（config，默认 0）；平路假设 | 已确认方向 |

## Detailed design

### Tech stack

版本核实日期 2026-12-15。工具链沿用已实测环境（MSVC 14.51、CMake 4.5.0-rc1、
.venv Python 3.11.15），无新增依赖；数学全部手写（三角/指数/钳位），不引入线性代数库。

| 层面 | 选型 | 版本 | 用途 | 理由 |
|---|---|---|---|---|
| 模型本体 | C17，MSVC（经 vcvars64） | 14.51.36231（已实测） | 车辆模型 DLL | 与 synth-core 同工具链；1 ms 定步长、确定性、无堆分配 |
| 构建 | CMake（Visual Studio 生成器） | 4.5.0-rc1（已有） | veh_model.dll + C 测试 | 同 synth-core 模式 |
| 绑定 | ctypes | .venv Python 3.11（已有） | `ModelInput` 输入源驱动模型 | 同 synth-core 绑定模式 |
| 轮胎公式 | Pacejka 魔术公式（MF 联合滑移简化版） | 系数为假设值 | 每轮纵/侧向力 | 完备车辆动力学的标准做法；参照 Open-Car-Dynamics（Pacejka 风格）与 Pacejka《Tire and Vehicle Dynamics》的结构，系数待实测校准 |
| 测试 | C 断言 + Python 验证脚本 | 已有 | 确定性/物理合理性/实时性 | 同 synth-core 模式 |

给没接触过的人：**自由度**是模型里独立积分的状态（这里 10 个：车身平面 3 + 簧载垂向 3 +
四轮旋转 4）；**Pacejka 魔术公式**是轮胎力的标准经验公式，输入滑移率/侧偏角/垂向载荷，
输出纵/侧向力；**联合滑移**指刹车/驱动（纵向）和转弯（侧向）同时发生时按摩擦椭圆分配；
**簧载质量**是悬架弹簧"托着"的那部分车重，它的 heave/pitch/roll 决定四个轮子各压多少地。

### Architecture

组件与数据流向。模型在输入侧，声音核心不动（D8）：

```mermaid
flowchart LR
    Keys([键盘 W/S/X/Z/A/D/Q/E/T/G/R/B]) --> UI["ui.py<br/>轮询按键"]
    UI -->|"踏板/转向/挡位/路面"| MI["input.py: ModelInput<br/>1 ms 步进累加器"]
    MI -->|"veh_model_pedals"| M["veh_model.dll"]
    subgraph M["veh_model（10 自由度）"]
        ENG["engine<br/>转矩曲线+调速器+惯量"] --> CLU["clutch<br/>转矩容量"]
        CLU --> GBX["gearbox+final+差速<br/>5 挡+倒挡"]
        GBX --> WHL["4×车轮旋转<br/>滑移率"]
        STE["steering<br/>前轮转角+速率限制"] --> TIR
        BRK["brakes 60/40"] --> TIR
        TIR["4×Pacejka 联合滑移<br/>Fz 来自悬架"] -->|"Fx,Fy"| BODY
        SUS["heave/pitch/roll<br/>四角弹簧+阻尼"] -->|"Fz(i)"| TIR
        BODY["车身平面 3DOF<br/>x,y,ψ 积分"] --> SUS
        BODY -->|"v,横摆"| WHL
        AERO["气动阻力+滚阻+坡度"] --> BODY
    end
    M -->|"veh_model_out（rpm/车速/slip=max/挡位）"| MI
    MI -->|"组装 VehSoundInput"| CORE["veh_sound.dll<br/>（本计划不动）"]
    CSV[(示例回放 CSV)] --> RP["ReplayInput（已有）"] --> CORE
    CORE --> SPK([扬声器])
```

主流程（音频回调 read(dt) 内的模型步进）：

```mermaid
sequenceDiagram
    participant SD as 音频回调（每 5.8 ms 一块）
    participant MI as ModelInput.read(dt)
    participant M as veh_model_step（1 ms 定步长）
    SD->>MI: read(dt≈0.0058)
    MI->>MI: 累加器 += dt；while 累加器 ≥ 1 ms
    loop 每个模型步
        MI->>M: 传踏板（油门/刹车/转向/挡位请求/路面）
        M->>M: 悬架 Fz(i)（heave/pitch/roll 状态 → 四角载荷）
        M->>M: 轮胎滑移率/侧偏角（轮速 vs 车速、横摆 vs 车速）
        M->>M: Pacejka 联合滑移 → 各轮 Fx/Fy
        M->>M: 车身积分（x,y,ψ）+ 簧载垂向积分
        M->>M: 动力链：发动机惯量 vs 离合容量 vs 差速
        M-->>MI: veh_model_out（rpm/车速/slip=max/挡位）
    end
    MI->>C: 组装 VehSoundInput（slip/路面来自模型）
    C-->>SD: 音频块（渲染不变）
```

失败与边界处理：`veh_model_init` 校验 config（质量/齿比/附着系数/悬架刚度范围），非法直接
拒绝（AC4 预期 FAIL 路径）；踏板 NaN 由宿主 clamp01 后传入；累加器上限 20 ms 防回调抖动
螺旋；模型输出对 rpm/speed/slip 全部钳位；积分器用半隐式欧拉（轮胎刚度下稳定，且确定性）。

### Directory structure

```
（仓库根）
  vehicle-model/               新增：完备车辆动力学模型（C17，独立库）
    include/veh_model/veh_model.h   对外 API：config/pedals/out 结构体与入口
    src/veh_model.c                 整车积分与动力链
    src/veh_tire_mf.c               Pacejka 联合滑移轮胎（每轮）
    test/veh_model_test.c           C 单元测试（参数校验、确定性、物理断言）
    CMakeLists.txt                  生成 veh_model.dll + 测试（同 synth-core 模式）
  host-pc/
    vehsound_host/input.py     +ModelInput（新默认输入源）；SliderInput 保留为回退
    vehsound_host/main.py      --input 增加 model（默认改为 model）
    vehsound_host/binding.py   +VehModel 结构体镜像与函数绑定
  host-pc/tools/
    verify_model_physics.py         AC2：物理断言（起步/换挡/锁死/转弯/载荷转移）
    verify_model_determinism.py     AC3：同序列两遍逐位一致
    verify_model_realtime.py        AC6：步进耗时
    render_scenarios.py             改为由模型驱动重渲工况（AC7，含转弯工况）
    run_stability.py                AC5：ModelInput 60 秒真实流
  build/                       生成物，不进 git
```

### Modules and data

| 模块 | 职责 | 对外接口 | 依赖谁 |
|---|---|---|---|
| vehicle-model/veh_model | 整车积分（10 自由度）、动力链、制动、转向、环境力 | `veh_model_state_bytes/init(state,cfg)/set_pedals/step/out/last_fault` | veh_tire_mf、C math |
| vehicle-model/veh_tire_mf | 每轮 Pacejka 联合滑移轮胎（Fz→Fx/Fy） | `veh_tire_mf_forces(...)`（内部接口） | C math |
| vehicle-model/test | C 单元测试：config 校验、确定性、物理断言 | ctest `model_smoke` | veh_model |
| host-pc/binding | VehModel 结构体镜像、DLL 加载 | `VehModelCore` | veh_model.dll |
| host-pc/input.py +ModelInput | 键盘踏板/转向 → 固定 1 ms 步进 → 组装 VehSoundInput | `InputSource.read(dt)` | binding |

关键数据结构（C 结构体由 ctypes 镜像，全部只在内存）：

- `VehModelConfig`：整车（`mass_sprung`、`mass_unsprung_per_wheel`、`a/b`（质心到前后轴）、
  `track_width`、`cg_height`、`wheel_radius`、`Iz`（横摆惯量）、`Iw`（车轮惯量））、动力链
  （`gear_ratios[5]`、`reverse_ratio`、`final_drive`、`Ie`（发动机惯量）、`clutch_capacity`、
  `max_torque`、`idle_rpm`、`shift_up_rpm`、`shift_down_rpm`）、轮胎（`pacejka_b/c/e`、
  `mu_scale[7]`、`peak_slip_ratio`、`peak_slip_angle`）、悬架（`k_spring[4]`、`c_damper[4]`、
  `roll_stiffness`）、制动（`brake_bias`、`max_brake_torque`）、环境（`cd_a`、`rolling_res`、
  `road_grade`）、`format_version`。`format_version` 不匹配即拒绝，回退缺省 config。
- `VehModelPedals`：`throttle`、`brake`、`steer`（−1~1，宿主做速率限制）、`gear_request`
  （+1/−1/0）、`auto_gearbox`、`surface`、`running`、`cranking`。
- `VehModelOut`：`rpm`、`speed_kmh`、`slip`（四轮联合滑移利用率最大值，0~1）、`gear`、
  `clutch_engaged`、`running`、`lateral_g`（预留，声音接口不用）。
- 状态（10 自由度，内部）：`vx, vy, ψ`（车身平面）、`heave, pitch, roll`（簧载垂向）、
  `ω[4]`（车轮旋转）；派生量：四轮 `Fz`（静载 ± 悬架弹力/阻尼力）、滑移率
  `κ = (ω×r − v_wheel)/max(|v_wheel|, ε)`、侧偏角 `α`（含横摆与转向角）。
- 动力链：发动机惯量积分 `dω_e = (Te − T_clutch)/Ie`；离合按转矩容量
  `T_clutch = clamp(k_c×(ω_e − ω_gb), ±capacity)`，容量随油门/接合度渐变；开放差速：
  驱动轴转速 = 两驱动轮均值（转矩均分）；倒挡独立齿比。
- 与声音核心的映射：`slip` = max(每轮 |κ|/峰值κ 与 |tanα|/峰值角的较大者)——转弯到极限、
  深踩打滑、抱死都会自然推高它，滑胎声随物理出现；`surface` 仍由键盘选并作为 μ 缩放。

## Acceptance checks

| ID | 检查 | 期望结果 |
|---|---|---|
| AC1 | `cmake -S vehicle-model -B build && cmake --build build --config Release && ctest --test-dir build -C Release` | 0 错误，`model_smoke` 通过 |
| AC2 | 物理合理性（`verify_model_physics.py` 断言）：全油门起步前轮载荷减小、后轮载荷增大（载荷转移）；驱动超出附着 → 驱动轮滑移率上升、slip 输出>0 后随抓地收敛；自动升挡 rpm 呈锯齿；刹车到底前轮抱死（前轮 κ→−1）、slip→1 且制动距离比不抱死短到合理量级；稳态转向出现侧偏角与横摆角速度，方向正确；冰面（μ 0.3）比沥青先打滑 | 全部断言通过 |
| AC3 | 确定性：同一段踏板/转向序列步进两遍 | 两次输出逐位相同 |
| AC4 | 预期走失败路径：`mass_sprung=0` 的 config 传给 `veh_model_init` | 返回 <0（实现校验前本用例 FAIL），状态不被推进 |
| AC5 | 集成：`--input model` 连续跑 60 s 真实音频流 | underrun=0、渲染错误=0 |
| AC6 | 实时性：Python 侧连续 1000 个模型步（1 s 模拟时间 @1 ms） | 总耗时 < 20 ms |
| AC7 | 试听重渲：`render_scenarios.py` 改为模型驱动后生成 WAV；**转弯工况的侧向滑移啸叫自动出现**（非脚本曲线） | 文件生成且非静音，rpm 曲线含换挡锯齿，转弯段 slip 上升 |

AC4 由 C 测试与 Python 脚本共同断言；AC5 出声 60 s。

## Steps

0. 环境就绪（沿用：MSVC/CMake/.venv 已实测）。
1. `vehicle-model` 骨架：config 校验、init 拒绝、确定性测试。→ AC1、AC3、AC4
2. 悬架 ride（heave/pitch/roll → 四轮 Fz）+ 车身平面积分。→ AC2 载荷转移断言
3. Pacejka 联合滑移轮胎（每轮）+ 车轮旋转自由度。→ AC2 滑移/抱死断言
4. 动力链：发动机惯量、离合容量、变速箱/差速、自动换挡；转向与制动分配。→ AC2 换挡/转向断言
5. ctypes 绑定 + `ModelInput` + 键位改造（X/Z 刹车、A/D 转向、Q/E 挡位、T 模式）。→ AC5
6. 实时性检查 + `render_scenarios.py` 改模型驱动重渲试听（新增转弯工况）。→ AC6、AC7
7. （遗留，不阻塞）Open-Car-Dynamics 在 WSL/Docker 下生成真实状态 CSV，接 `ReplayInput`
   与自研模型对比——环境就绪后另开小项。→ D3

## Result

2026-12-16 完成（经 gsw-ship）。AC1~AC7 全部通过（合并前逐个独立进程全量复跑）：删掉两个构建目录后重建
0 错误 0 警告、AC2 35 条断言、确定性逐位相同、非法 config 全部拒绝、60 s 真实音频流 underrun=0、
1000 个模型步 1.28 ms、8 个试听 WAV 非静音不削波且转弯啸叫自动出现；另加的键盘端到端、音频耦合、
稳健性、参考解对照、ABI 布局五套测试也全部通过。
PR：https://github.com/chechem3/veh_sound_sim/pull/1（使用者手工创建并合并，main 合并头 `9e57546`）。
实现报告：`doc/plans/records/20261215_vehicle_model_plan/implementation.md`（含与已确认决策 D5、D2/D9、D3
的偏差，需使用者拍板）。遗留：声音核心的软限幅、断油阈值跟随 preset、换挡音效；听感未验证。
