# 子题报告：引擎声音的合成方法（学术文献 / 商业中间件 / 游戏与模拟器 / 基础概念出处）

> 调研日期：2026-12-13。只读调研；每条事实对应一份已打开并保存于 `evidence/methods/` 的证据文件（编号见 `00_manifest.txt`）。
> 引文一律为原语言原句。标注"（推断）"的为本调研员推断，非原文。

---

## B1. Crankcase Audio REV 与 Wwise Rev 插件

**F1.1** REV 是 Crankcase Audio 公司面向游戏的引擎声浪合成方案（authoring 工具 + runtime + 仿真器三件套）。
> "REV is an all-in-one solution created specifically to facilitate the creation and implementation of amazing sounding vehicle engines" / "A PC tool providing easy spectral analysis, engine cycle tracking and playback in a simulation mode" / "A runtime component supporting, either C++ or C#/Mono allowing the playback of the engine content"
- 来源 03（03_crankcase_homepage_faq.txt）

**F1.2** REV 的工作方式：对**一段录制好的加速（或减速）全油门录音（ramp/sweep）**在频域做处理，支持正反双向、任意变速的"无循环"回放，而不是按静态 RPM 循环采样。
> "It works in the frequency domain to allow bi-directional and variable speed playback of recorded accelerations"
> "with REV you can scrub through a recording of an accelerating (or decelerating) vehicle, either forwards or backwards"
> "rather than simply looping a flat section at a static RPM" / "Simple 'loopless' model (fewer moving parts means fewer voices)"
- 来源 03

**F1.3** REV 官方 Quickstart（随 Wwise 文档库分发的 PDF）描述的制作流程是：打开加速/减速录音 → 频谱分析（普通燃烧发动机有效能量多在 1000 Hz 以下）→ "Cycle Tracking (Harmonic Tagging)"：**用谐波检测算法生成音高图，引擎的主谐波与气缸数对应**（文中 V8 示例里最强谐波恰为第 8 谐波）→ 自动算出各点 RPM，允许 ±1 octaves 修正倍频错认 → 回放时可正反、可冻结在静态 RPM 而保持原录音的音色。
> "The Cycle Tracking phase uses an advanced harmonic detection algorithm to create a pitch map of the engine sound. With some variability, engines will tend to have dominant harmonics corresponding to the number of cylinders in the engine."
> "REV uses multiple harmonics to guide its tracking"
> "By scrubbing the mouse in the display window, you can play the sample forwards and backwards, ... to the point of being able to 'freeze' the playback at a static RPM"
- 来源 02（02_crankcase_rev_quickstart_guide.txt）

**F1.4** （推断）就"打开并读到的官方材料"而言，REV 的原理是**"整段录音谐波结构分析 + RPM 驱动的双向变速回放"**，官方 Quickstart 与官网均未描述"提取单缸点火脉冲再按点火顺序叠加"或"曲轴转角物理建模"这类机制。"基于曲轴转角的物理建模"的说法在已核实材料中不成立；"granular synthesis（粒合成）"一词出现在搜索摘要对 Audiokinetic 官方插件页的转述，但该页在本环境打不开（403），**未核实**。

**F1.5** REV 的 runtime 含仿真参数：升降挡模式与离合器建模；authoring 工具的 Simulation 页与 runtime 功能互为镜像。
> "Audio Engine Simulator / Upshift/downshift patterning / Clutch modeling" / "The simulation tab is an advanced parameter control and modeling section which is a mirror of the functionality available in the runtime."
- 来源 03、02

**F1.6** 集成与商业关系：Crankcase 与 Audiokinetic 有官方合作协议（REV 进入 Wwise）；另有 FMOD DSP 插件（"shipped on several games"）和 Unreal 引擎实现；已覆盖 PC/Mac/iOS/Android/Xbox 360/One/PS3/PS4 等平台。
> "We have a partnership agreement with AK that makes it very easy to integrate REV into a game that is using Wwise."
> "We offer an FMOD designer/studio DSP plugin implementation of REV that has shipped on several games" / "We have an unreal engine implementation" / "REV has been run on PC, Mac, iPhone, Android, WinPhone, Xbox 360/One, PS3/4"
- 来源 03

**F1.7** 官网与 FAQ **没有点名任何具体游戏**（只有"some of the best games in the industry"一类表述）；"Uncharted 4 用 REV"仅在搜索结果摘要中出现，**未核实**。

---

## B2. 学术文献中的引擎声合成方法

**F2.1（阶次/谐波加法合成 + 分析-合成）** Dupré, Denjean, Aramaki, Kronland-Martinet, *Acta Acustica* 7:36 (2023)，开放获取。引擎声被建模为随转速变化的谐波声：约定 H1 = 曲轴一转对应的频率，四缸机每缸每两转点火一次，故基频为 H0.5，逐缸点火重复过程的基频是 H2（即点火频率）；合成用加法正弦模型，**只需转速一个输入**即可得到各 partial 的频率 fn = n/60·ω。
> "Engine sound is a harmonic sound that results from the periodic combustion process that takes place inside the engine cylinders. The frequency of these harmonics called partials is determined by the engine speed ω and the number of cylinders."
> "By convention, the harmonic corresponding to one engine rotation is denoted as H1, hence, the fundamental partial is denoted as H0.5 ..."
> "To synthesize the measures, or synthesize new engine sounds, only the engine speed ω(t) is required as input."
- 来源 01（01_acta_acustica_dupre2023.txt）

**F2.2** 该文沿用 Sciabica（2011 博士论文）的经验参数模型：LH2（H2 幅度随转速的斜率，影响 presence）、ΔLHp/Hs（主/次谐波衰减，影响 roughness）、ΔLHp（主谐波衰减，影响 brightness）；并把动力总成→车内的共振称为 formants，用 source/filter 模型解释。感知测试结论：**共振(formants)保持真实感、对电动车反馈自然度有帮助；幅度/频率微调制无显著贡献**。
> "LH2 ... has an influence on engine presence; ... ΔLHp/Hs has an impact on engine roughness; ... ΔLHp has an influence on engine brightness."
> "the vibroacoustic transfer from the powertrain to the cabin and the diffusion inside the cabin filters the engine sound (i.e. the source) as in a source/filter model."
> "the presence of modulations decreased the realism of the sounds, whereas applying formants helped maintain realism."
- 来源 01

**F2.3（基于采样的拼接合成）** Chen & Zhang, *Journal of Vibroengineering* 23(5):1254–1266 (2021)：滤波把引擎声分解为"随转速的低频谐波 + 高频窄带调幅信号"，用 Hilbert 变换提取载波与包络，段间 overlap smoothing 拼接，可合成任意长度引擎声；用倒谱距离与主观实验评价。
> "A methodology for synthesising engine sound based on concatenating samples is proposed."
> "The carrier and envelope of the amplitude-modulated signal are extracted with a Hilbert transform. The decomposed segments are concatenated by overlap smoothing."
- 来源 09（09_extrica_chen2021.txt）

**F2.4（阶次参数化 + 神经网络/梯度学习）** Doerfler, Kuntz, Zimmer, "Gradient-Based Learning of Parametric Engine Sound Representations for Real-Time Resynthesis and Tuning on Embedded Systems"（AES 6th International Automotive Audio Conference 2026, arXiv:2606.21521）：开篇即指出"engine order enhancement 是汽车声音设计的核心"——按阶次选择性合成谐波来塑造 sportiness/refinedness/power 等感知品质；该文用端到端可微 analysis-by-synthesis 从录音中学习"每阶次 + 宽带"随 RPM-转矩工况变化的参数，且参数可直接转回传统 DSP 部署到嵌入式平台（EVx Suite）。
> "Engine order enhancement is central in automotive sound design, where selective harmonics are synthesized to shape perceptual qualities such as sportiness, refinedness, or power."
> "The approach leverages gradient-based optimization and analysis-by-synthesis through an end-to-end differentiable implementation. The resulting synthesis parameter set is directly transferable to conventional DSP implementations for deployment on embedded targets."
- 来源 07（07_arxiv_parametric_engine_sound.txt）

**F2.5（神经网络方法基础：DDSP）** Engel et al., "DDSP: Differentiable Digital Signal Processing" (ICLR 2020, arXiv:2001.04643)：把经典 DSP 元件（谐波振荡器、滤波噪声等）与深度学习直接结合，可解释、模块化、无需大型自回归模型或对抗损失即可高保真合成；这是近年"neural engine sound"类工作（如 F2.4）的直接方法基础。
> "we introduce the Differentiable Digital Signal Processing (DDSP) library, which enables direct integration of classic signal processing elements with deep learning methods."
- 来源 08（08_ddsp_arxiv_abs.txt）

**F2.6（方法谱系的更早文献，经 01 的参考文献列表核实）**：Schirmacher "Active design of automotive engine sound"（AES Convention 112, 2002）、McAulay & Quatieri 正弦模型（IEEE TASSP 1986）、Serra & Smith SMS 模型（CMJ 1990）——这些条目存在于 01 原文参考文献列表，但**未打开原文**，仅可作为线索。
- 来源 01（参考文献节）

---

## B3. 游戏 / 模拟器的做法（官方文档）

**F3.1（BeamNG.drive，官方文档 2026-06-08 版）** 引擎声由 runtime 混合的多层组成，主层为 engine 与 exhaust 两个 soundConfig（分别代表机舱侧与排气口侧），其余（起动机、熄火、回火、涡轮、机械增压、变速箱、风、胎、碰撞）围绕主层混合。
> "Engine audio is built from several parts that are mixed together at runtime. The two main continuous layers are the engine sound and the exhaust sound."
> "soundConfig is the engine-side layer. It represents mechanical sound, induction sound, and sound emitted near the engine bay."
- 来源 04（04_beamng_engine_audio.txt）

**F3.2（BeamNG 参数语义）** `sampleName` 选择 blend sample set（采样组）；`fundamentalFrequencyCylinderCount` 告诉系统**如何由 RPM 计算基频**（设成采样源的缸数，设错会"强调错误的 engine order"）；`onLoadGain/offLoadGain` 与 `maxLoadMix/minLoadMix` 控制**负载（油门）两侧采样的混合**；`rpmSmootherInRate/OutRate`、`loadSmootherInRate/OutRate` 控制 RPM/负载变化的平滑；`eqFundamentalGain` 调 engine order 的强调。
> "fundamentalFrequencyCylinderCount tells the audio system how to calculate the engine's fundamental frequency from RPM."
> "maxLoadMix and minLoadMix control the blend between off-load and on-load sound."
> "rpmSmootherInRate and rpmSmootherOutRate affect how fast RPM changes are followed by the sound."
- 来源 04

**F3.3（BeamNG 排气声走物理路径）** 排气声学依赖物理排气管路：用 `isExhaust` 标记的 beam 链 + 尾管节点上的音频/回火系数；排气管路被撞断时，声音与效果会移到实际断点而非尾管；车内声音还受 `cabinFilterCoef` 车舱滤波影响。World Editor 有 Engine Audio Debug 工具可实时调参并回写 JBeam。
> "When an exhaust path is broken, the game can move sound and effects to the effective break point instead of always using the final tailpipe."
- 来源 04

**F3.4（Wwise 生态侧）** Wwise 的官方样例项目含 "Car Engine Using Crankcase Audio REV"（雪佛兰科迈罗演示），且 REV for Wwise 的官方 Quickstart 指南（见来源 02）由 Crankcase 撰写、随 Wwise 文档库分发——说明 Wwise 生态现行做法是把"录音分析型合成插件"作为引擎声方案；Wwise 本体的 Blend Container/RTPC 官方文档页在本环境打不开（403），**未核实**。
- 来源 02、03；Audiokinetic 官网 403 见"未核实"

**F3.5** FMOD 官方文档（fmod.com/docs）为 JS 单页应用，抓取只返回 453 字节空壳，未能读到官方原文；Unreal Engine 官方文档未能在时间预算内打开核实。搜索摘要显示的通行做法（FMOD Studio 里 RPM game parameter + 多层 RPM 循环采样 crossfade、UE Chaos 车辆读 EngineRPM 驱动声音）**未核实**。
- 见"未核实"

---

## B4. 基础概念出处

**F4.1（阶次定义，Ansys 官方帮助文档，Release 2024 R2）**
> "The harmonics and partial components related to this rotational speed are called orders. Their respective frequency is directly proportional to the speed of revolution. Usually the fundamental frequency of this phenomenon is called order #1, and order #N is the N-th harmonic of this fundamental."
- 来源 05（05_ansys_order_analysis.txt）

**F4.2（点火频率与转速/缸数的数值关系，Vibration Research 技术文章）**
> "For example, if an engine rotates at 900RPM (15Hz), then order 2 equals 30Hz, order 3 equals 45Hz, and so on."
> "The number of harmonics depends on the number of events per revolution. For example, many four-cylinder, four-stroke automotive engines have a second-order vibration; for every engine revolution, half—or two—of the cylinders fire."
- 来源 06（06_vibrationresearch_order_analysis.txt）

**F4.3（精确公式表述，Dupré 2023）** 原文以 H0.5 约定给出 f0.5(ω) = 0.5·ω/60，且 fn = n/60·ω；并明确四缸机 H2 是"逐缸点火重复过程"的基频。（推断：把 H2 代入即 firing frequency = RPM/60 × 缸数/2，与 F4.2 的"每转两缸点火"一致；这一换算为推断，原文用 H 约定表达。）
> "f0.5 is the frequency of H0.5 and the fundamental frequency. It is related to the engine speed ω as follows: f0.5(ω)=0.5·ω/60."
> "The first visible partial is H2, ... the fundamental partial of a second periodic process: the repetition of combustions from one cylinder to the next."
- 来源 01

**F4.4（引擎噪声/车内声主要组成，Dupré 2023）** 传统内燃车车内声学环境由三个主要声源构成：低中速下以引擎声和低频轮胎-路面噪声为主，高速时宽带气动噪声掩盖引擎声。
> "Traditional ICEV acoustic environment is composed of three main acoustic sources. At low and medium speeds, engine sound and low frequency tire-road contacts noise are predominant. At higher speed, wide-band aerodynamic noise tends to mask engine sound."
- 来源 01
（注意：任务提示的"燃烧激励 / 进排气辐射 / 机械噪声 / 气动噪声"四分法的教材级出处（如 Heywood 或 SAE 教材）未能在时间预算内打开原文，**未核实**。）

**F4.5（阶次追踪方法，Vibration Research）** run-up/coast-down 扫掠录制 + 转速计；order tracking 在角度域按固定角度增量重采样，与时间速度无关。
> "Order tracking uses resampling to correspond the response to the angular position of the rotating component."
- 来源 06

---

## B5. Engine-Sim 之外的"物理建模式"公开实现

**F5.1** EngineSynth（GitHub: Maxsimuss/EngineSynth，.NET 6 工具，面向 BeamNG）：用户拖入打击感采样、设置缸数与每转做功冲程数（power strokes per revolution），即可渲染出 BeamNG 的 engine/exhaust 两条声音；README 附 F1 V10/V6 演示。（推断：属"按发动机循环事件调度采样"的生成器，README 未描述排气管声学建模，不是严格物理建模。）
> "Select the number of cylinders, and power strokes per revolution." / "You will get two beamng sounds: enginename_engine and enginename_exhaust"
- 来源 10（10_enginesynth_readme.txt）

**F5.2** 在本环境能打开的来源范围内，**没有找到** Engine-Sim 之外"严格物理建模"（模拟排气脉冲/进排气管声学）的公开可运行实现；学术侧最接近的是 Dupré 2023（含完整合成公式的分析-合成模型，但论文未提及公开代码）与 Doerfler 2026（部署于商业 EVx Suite，非开源）。Baldan et al. 2015 "Physically informed car engine sound synthesis"（SIVE 2015）的 PDF 在本环境 403，未能读到原文，**未核实**。

---

## 未核实 / 打不开的来源

1. **Audiokinetic 官网全部页面**（`/en/wwise/plugins/crankcase-rev-plugin`、样例项目页 `?id=chevrolet_camaro_crankcase_audio_rev`、Wwise 文档）：curl 返回 202/空或 403，WebFetch 403，webReader 只返回壳页——Wwise 官方文档原文未取得。搜索摘要称插件页写 REV 用 "granular synthesis"，**未核实**。
2. **Baldan, Lachambre, Delle Monache, Boussard, "Physically informed car engine sound synthesis for virtual and augmented environments"（IEEE SIVE 2015）**：IUAV 机构库 PDF 403；IEEE CSDL / Semantic Scholar 网页为 JS 空壳；Semantic Scholar API 持续 429。题录（标题/作者/年份/会议）仅来自搜索摘要，**未核实**。
3. **diva-portal 学位论文 "Procedural Engine Sounds Using Neural Audio Synthesis"**（diva2:1465597 FULLTEXT01.pdf）：多次下载失败（000）。
4. **RWTH Aachen Pischinger 团队的 engine sound synthesis 论文**：多轮检索未找到可直接打开的该团队合成论文；搜索结果仅给出其学者主页，且 Dupré 一文的实际单位是 Aix-Marseille/CNRS PRISM + Stellantis（不是 RWTH）。该方向**未核实**。
5. **FMOD 官方文档**（fmod.com/docs/...）：SPA 空壳，官方原文未取得；FMOD/UE/Unity 官方文档中"RPM 驱动 pitch、多层 crossfade"的标准做法表述**未核实**（仅搜索摘要）。
6. **"Uncharted 4 使用 REV"**：仅搜索摘要，打开的官网/FAQ 未点名任何游戏。
7. **"crankshaft audio synthesis" 一词**：在打开的 Crankcase 官网、FAQ、REV Quickstart 中均未出现；该提法本身**未核实**（可能来自 GDC 演讲或第三方转述）。
8. **引擎噪声"燃烧/机械/进排气/气动"四分法的教材出处**：未打开教材原文（可用已核实的 F4.4 三声源表述替代）。
9. 技术性失败记录：acta-acustica.edpsciences.org、crankcaseaudio.com、arxiv.org（部分）、diva-portal 对 curl 返回 000/403，改用 webReader/WebFetch 成功；api.semanticscholar.org 连续 429。

## 时间预算说明

按优先级执行：B1、B2、B4 基本完成；B3 完成 BeamNG 官方文档部分，FMOD/Wwise/UE 官方文档因站点反爬/SPA 未能取证（见上）；B5 仅完成一条（EngineSynth）。Wwise 官方文档原文（Blend Container/RTPC/样例项目）是本次最大的取证缺口，建议后续换浏览器会话或代理环境补充。
