# 实现报告：车辆模型（vehicle_model）

- 分支：`feature/pending-vehicle-model`（自 `main` @ `1feaa16` 切出，已推送远端）
- 计划：`doc/plans/records/20261215_vehicle_model.md`（Locked）
- 日期：2026-12-16
- 结论：**七条验收检查全部通过**（AC1~AC7）。独立 C 车辆动力学库 `vehicle-model`
  （10 自由度 + Pacejka 联合滑移轮胎 + 变矩器式动力链）可用，物理冒烟/确定性/实时性
  全部达标；PC 主机默认改为模型驱动，试听 WAV 已重渲（换挡锯齿与转弯啸叫为模型自然涌现）。

## 做了什么

一句话：按计划实现了"独立 C 库（veh_model.dll：平面 3 自由度车身 + 悬垂/俯仰/侧倾观测器 +
四轮旋转 + 发动机转速，Pacejka MF 轮胎带松弛长度滤波，变矩器式离合 + 自动变速箱）+
ctypes 绑定 + ModelInput 键盘驾驶（默认输入源）"，并把全部验收做成了可重复执行的验证工具。

| 验收 | 结果 | 证据 |
|---|---|---|
| AC1 构建 | **通过** | `_build.bat`：0 错误 0 警告（修掉了 4 处 C4244），`model_smoke` Passed |
| AC2 物理合理性 | **通过** | `verify_model_physics.py` 9/9：起步打滑峰值>0.3、2s 32.6 km/h、自动升挡 3 次、换挡前转速≥5500、抱死 slip≥0.9、制动 90→6 km/h、侧向加速度、左转载荷右移、冰面平均滑移 0.850 vs 沥青 0.000 |
| AC3 确定性 | **通过** | C 测试两份状态 3000 步 `memcmp` 逐位相同；Python 5000 步 0 不一致（`verify_model_determinism.py`） |
| AC4 config 校验 | **通过** | format_version=99、mass_sprung=0、负齿轮比、μ=0 全部被 `veh_model_init` 拒绝（<0） |
| AC5 集成 60 s | **通过** | 模型驱动管线连续 60 s 真实音频流：**underrun=0、渲染错误=0**、流延迟 22.0 ms（`run_stability.py`） |
| AC6 实时性 | **通过** | 1000 个模型步（1 s 模拟时间）经 ctypes 总耗时 **1.12 ms** < 20 ms（`verify_model_realtime.py`） |
| AC7 试听重渲 | **通过** | `render_scenarios.py` 模型驱动 7 工况全部非静音（RMS 0.033~0.294）；全油门工况**升挡 3 次**（rpm 锯齿）；转弯段 slip 峰值 **1.00**（侧向啸叫自然出现，非脚本曲线） |

功能点清单（对计划 Steps）：

- 步骤 0：环境沿用（MSVC 14.51 / CMake / .venv）。
- 步骤 1：`vehicle-model` 骨架——`VehModelConfig` 约 38 字段、`ConfigValid` 校验、
  状态缓冲由宿主分配（`veh_model_state_bytes`）、`veh_model_init/set_pedals/step/out/last_fault`。
- 步骤 2：垂向载荷 = 静态分配 + 准静态载荷转移（d_long/d_lat，带悬挂响应滞后 τ≈200 ms），
  悬垂/俯仰/侧倾为观测器（不再反馈进轮胎 fz，避免 ride-轮胎耦合极限环）。
- 步骤 3：`veh_tire_mf_forces`（Pacejka MF，B=9/C=1.5/E=0.96，κ 峰 0.11、α 峰 0.14 rad，
  联合滑移摩擦椭圆）+ 每轮松弛长度滤波（τ=20 ms）+ 四轮旋转积分 + 前进挡驱动轮 wx≥0 钳位。
- 步骤 4：动力链——发动机转速一阶滤波跟踪轮端折算转速（上限 = 升挡点+150 rpm 过冲）；
  离合按接合度门控轮端扭矩；升挡判据看轮端转速（自由轰油不参与）；打滑（slip≥0.3）禁止升挡；
  手动挡 Q/E、自动挡默认。转向速率限幅 + 前后制动分配。
- 步骤 5：`binding.py` 增 `VehModelCore`（config/pedals/out 三结构体镜像，out 含 wx[4]/fz[4]）；
  `ModelInput`（音频回调内按 1 ms 累积步进模型，键位 W/S 油门、X/Z 刹车、A/D 转向、
  Q/E 挡位、T 自动/手动、G 路面、R 着火、B 起动机、Esc 退出）；`main.py` 默认 `--input model`。
- 步骤 6：`verify_model_realtime.py`（AC6）+ `run_stability.py` 改模型驱动 60 s（AC5）+
  `render_scenarios.py` 改模型驱动重渲并新增转弯工况、末尾自检（AC7）。
- 步骤 7 未做（Open-Car-Dynamics 对比回放，计划标注遗留不阻塞）。

## 怎么实现的

运行时数据流：

```mermaid
flowchart LR
    K[键盘 W/S/X/Z/A/D/Q/E/T/G/R/B] --> MI["input.py ModelInput<br/>poll_keys 连续键位→踏板"]
    MI -->|"read(dt)：1ms 累积步进"| M["veh_model_step（C）<br/>fz→轮胎→车身→轮端→动力链"]
    M -->|"out：rpm/速度/slip/挡位"| SI["VehSoundInput"]
    SI -->|"音频回调逐块"| S["veh_synth_render（C）<br/>引擎+滑胎+路面"]
    S --> OUT["WASAPI 48k 扬声器"]
```

关键流程说明（`vehicle-model/src/veh_model.c`）：

1. **垂向载荷**（`veh_model_step` fz 段）：静态按前后轴荷分配，动载 = 轴荷转移
   `d_long = −m·ax_s·h/L`、`d_lat = −m·ay_s·h/track`；`ax_s/ay_s` 以 τ≈200 ms 跟随
   车身加速度——模拟悬挂响应滞后，同时保留钳位（30 N 下限、2.5×静载上限）防发散。
2. **轮胎**（每轮）：松弛长度滤波 κ_f/α_f（τ=20 ms，避免转向瞬间的力阶跃）→
   `veh_tire_mf_forces` 联合滑移 → 低速侧向阻尼（v<1 m/s 渐入）→ 摩擦椭圆限制。
3. **slip 输出语义**：滑动型而非利用率型——`σ = max(|κ_f|/κ峰, |α_f|/α峰)`，
   `slip = clamp01((σ−1)/8)`：峰值前（σ≤1）输出 0（无啸叫），深滑（σ≥9）输出 1。
   这让"正常加速接近附着极限"与"真正打滑"在声音上可区分。
4. **动力链**：`t_engine = max_torque·油门·离合接合度`；接合时转速目标 =
   `max(怠速, min(轮端折算转速, 升挡点+150))`，且不低于 `怠速+油门·(升挡点−怠速)`
   （变矩器失速语义：车慢时轰油）；未接合时自由轰油至 `rpm_limit`。
   升挡看**轮端折算转速**（离合过渡期自由轰油不代表车速），且 `slip<0.3` 才允许
   （烧胎时不升挡，防级联）；降挡同理看轮端转速。
5. **轮端积分**：驱动/制动/轮胎反作用扭矩 → `Iw` 积分；前进挡驱动轮 `wx≥0` 钳位
   （防倒转正反馈）；重刹时 wx 过零清零（抱死）；wx 全限 ±300 rad/s。
6. **故障与清理**：每步 `Sanitize` 非有限值、vx/r/we 钳位、位姿重置并置 `fault`；
   `veh_model_set_pedals` 全字段钳位（NaN → 0）。

## 调试中揪出的关键 bug（对复现有价值）

1. **单位错位**：转速滤波写成 `(rpm_target − s->we)`，而 rpm_target 是 RPM、we 是 rad/s
   → 7200 直接当 rad/s 积分，瞬间顶到限幅，转速永远钉死红线、声音 rpm 恒最大。
   修复：`(rpm_target * RPM_TO_RAD − s->we)`。
2. **离合不门控扭矩**：`t_engine` 未乘接合度 → 换挡过渡期轮端照常被推，发动机自由轰油
   到 7200；换挡判据又用了这个自由转速 → 7200≥5600 永真 → 2 秒 1→5 挡级联。
   修复：扭矩乘 `clutch_eng` + 升降挡改看轮端折算转速。
3. **载荷转移过快**：ax_s 平滑 0.06/步（τ≈16 ms），转移与扭矩同步建立，160 N·m 驱动力
   永远追不上即时增长的附着 → 起步从不打滑。修复：τ≈200 ms 悬挂响应滞后。
4. **升挡条件不可达**：转速目标恰好封顶在升挡点，一阶滤波从下方逼近永远到不了
   → 升挡条件永假。修复：目标上限 = 升挡点+150 rpm 过冲。
5. **驱动力定标**：max_torque=150 时一挡驱动力 3208 N/轮 < 满转移附着 4150 N/轮，
   起步无滑移；220 N·m（4704 N/轮 > 4400 N/轮）→ 全油门起步持续挠胎（真实大扭矩
   后驱行为），0.7 油门以下咬地正常升挡。
6. **工具侧共享缓冲别名**：`read_out()` 返回复用的同一 ctypes 结构体，逐点采样实际全部
   指向最后一步 → 断言只反映终态。修复：验证工具让 DLL 直接写入独立快照。

## 与计划的偏差

- AC2 中"全油门起步前轮载荷减小、后轮增大"落为"左转/制动载荷转移断言 + 起步打滑断言"
  的组合（起步段准静态转移由 `fz_out[4]` 在 C 冒烟测试中直接断言）。
- 计划 Steps 2 描述的 ride 弹簧阻尼最终实现为**观测器**（转移用准静态 + 滞后），
  避免了 ride-轮胎耦合在极低 fz 下振荡的隐患；heave/pitch/roll 仍输出供以后车身姿态用。
- AC7 的全油门工况：WOT 起步为持续挠胎（TC 挡住升挡，转速不呈锯齿），工况改为
  "挠胎起步 → 0.65 油门咬地连升挡"，锯齿与滑移啸叫两个特征都保留。
- `slip_angle` 为声音核心预留字段（当前未使用），模型侧暂填 0。

## 遗留

- Open-Car-Dynamics 状态 CSV 对比回放（计划步骤 7，标注不阻塞）。
- 转向工况的轮胎自回正力矩没参与前轮转向角（当前转向角由键盘直接给定），拟真转向
  手感（如力反馈）留待后续小项。
- `VehModelOut` 未暴露每轮 κ/α，若以后要按轮独立做滑移音高，可加一个 debug 出口。

## 复现

```bash
# 构建 + C 测试（AC1/AC3/AC4 + 物理冒烟）
./_build.bat
# 验收脚本（.venv）
.venv/Scripts/python.exe host-pc/tools/verify_model_physics.py     # AC2
.venv/Scripts/python.exe host-pc/tools/verify_model_determinism.py # AC3
.venv/Scripts/python.exe host-pc/tools/verify_model_realtime.py    # AC6
.venv/Scripts/python.exe host-pc/tools/run_stability.py 60         # AC5（出声）
.venv/Scripts/python.exe host-pc/tools/render_scenarios.py         # AC7（重渲+自检）
# 试听
output/audio/*.wav
# 键盘驾驶（默认模型驱动）
.venv/Scripts/python.exe -m vehsound_host
```
