# 子题调研报告：现成"声浪模拟器"产品是怎么做出来的（售后硬件 / 车厂原厂 / 手机 App / 法规）

调研轨：研究轨（只读）。抓取窗口：2026-12-13 18:15~18:37 (+0800)。
来源纪律：以下每条事实均对应证据文件 `evidence/industry/01~10_*.txt` 中保存的、本人打开并读到的原文；标注（推断）的为本人推断。未经原文核实的说法一律放"未核实"一节。

---

## A1 售后外挂式声浪模拟器（专利证据为主）

**事实 1：售后"引擎声浪控制器"的主流信号来源是 CAN 总线/OBD 口读取发动机（或电机）转速，按转速选择对应的声音文件（预制音频）经车载扬声器播放，并可混入原车音响而不占用音响通道。**（原文明确）
- CN108621931A（上海迪彼，2018，已授权）权利要求 1："步骤一，引擎声浪开关开启，引擎声浪控制器通过CAN总线读取发动机转速信号，根据发动机转速将对应的声音文件通过车载扬声器播放"[03]。
- 同专利有益效果："实时输出相应的引擎声浪信号直接混入原汽车音响……不影响汽车原有音乐播放效果"[03]。
- CN109532654A（上海迪彼，2018）权利要求 1："控制器模块从CAN总线读取车速、档位信息、电机转速、油门踏板位置信息，控制器通过计算后输出信号到扬声器，扬声器包含有行人警示扬声器、引擎声浪扬声器、车内扬声器"[04]。

**事实 2：在上述专利的背景技术里，"手机 APP 从汽车 OBD 数据口读取引擎转速 + 蓝牙连接汽车音响输出声浪"是 2018 年前国内市场上已存在的售后产品形态，其缺陷是占用汽车音响、无法同时听音乐。**（原文明确）
- "当前市场上也有引擎声浪输出控制器，通过汽车OBD数据口读取引擎转速输出对应转度的引擎声浪，但是声浪的输出是通过手机APP匹配蓝牙连接汽车音响方式输出给汽车音响，导致汽车音响被占用，无法同时听取音乐。"[03]
- "当前市场上已有的引擎声浪控制器，是用手机APP从汽车OBD数据口读取引擎转速，再通过蓝牙连接方式输出对应转速的引擎声浪到车内扬声器，这样会导致汽车音响通道被占用，无法同时收听音乐"[04]。

**事实 3：声音生成方式是"预制声音文件 + 按转速查表计算增益系数与播放间隔 + 定时中断乘增益后经 DA 输出到扬声器"，即按虚拟转速变调/变音量回放，而非逐样本实时合成。**（原文明确）
- CN108621931A 实施方式："增益系数Kp计算公式为：Kp＝(Tl-Th)/(Nh-Nl)……Tl：最低转速对应播放时间间隔，预设；Th：最高转速对应播放时间间隔，预设……在定时中断中将当前需要播放的声音数据乘以增益后输出给DA并去掉扬声器输出。"[03]（CN109532654A 权利要求 4-5 同一算法，另加"读取整车车速、油门踏板位置信息"[04]）
- （推断）Kp 以"播放时间间隔"为变量，意味着回放间隔随转速变化（音高/节奏变化），幅度随增益变化——即典型的"预制音频+变参回放"方案，不是物理建模合成。

**事实 4：售后产品常把"声浪控制器"与"电子油门加速器"打包成一个系统协同工作，用占空比（方波）信号互通开/关，实现"运动模式"一键切换与一键复原。**（原文明确）
- CN108621931A："步骤二，引擎声浪控制器同时发出占空比信号给油门加速控制器……将采集到的油门踏板信号放大，输出信号给汽车节气门……步骤三，当引擎声浪关闭时，引擎声浪控制器停止发声，同时输出另外一个占空比信号给油门加速器，让油门加速器恢复到原车模式"；"引擎声浪开关开启，则输出占空比为50％的方波信息给油门加速器，如果引擎声浪开关断开，则输出固定低电平"[03]。
- 该控制器参数："供电电压 5V/DC；工作电流 ≤20mA。输入和输出的延时控制在2ms以内"[03]；CN109532654A 集成控制器为"供电电压 12V/DC；工作电流 ≤5A"[04]。

**事实 5：声浪模式切换在专利中表现为"选取不同类型的引擎声浪"（多套声源/声音文件切换），早期本田专利（1993）已经给出"驾驶员手动切换多个声源"的方案。**（原文明确）
- CN109532654A 工作流程第 4 步："选取不同类型的引擎声浪"[04]。
- US5635903A（Honda，1993 申请）："a simulated sound source device 61 composed of a plurality of sound sources 1 through n, a sound source changeover switch 63 for selecting one of the sound sources 1 through n manually by the driver of the electric vehicle"[01]。
- （推断）今天国内电商产品用手机 App/微信小程序切换声浪，是同一"多声源选择"思路的联网实现；本次未抓到国内电商详情页或小程序文档，App 切换的具体证据见"未核实"。

**事实 6：车内外扬声器分工与安装位置在专利中有明确描述。**（原文明确）
- US5635903A 权利要求 12："further comprising a first loud speaker inside the electric vehicle and a second loud speaker outside the electric vehicle for separately producing said simulated sound inside and outside of the electric vehicle"；说明书："The loudspeaker 7 positioned outside of the electric vehicle is installed on the bottom of the body of the electric vehicle. Alternatively, two loudspeakers 7 may be mounted on front and rear portions"[01]。
- CN109532654A：车外警示音/引擎声浪扬声器与车内扬声器并存；"引擎声浪采用混入方式接入汽车音响……该模块可以制作成独立的选配模块或与车机或者功放集成"[04]。
- 功放：US5635903A 用"a pair of audio-frequency amplifiers 6, 8"驱动内、外扬声器[01]；中国售后集成控制器为 12V/DC、≤5A 输出[04]。

**事实 7：转速→声音的映射规则：频率随转速成正比升高、音量随转速与油门开度加大，超过阈值后饱和。**（原文明确）
- US5635903A："the simulated sound frequency f of running sounds increases in proportion to the rotational speed N"……"the simulated sound level P increases in proportion to the rotational speed N"……"The simulated sound level P with respect to the accelerator opening X increases in proportion to the accelerator opening X, but is not saturated"[01]。

**事实 8：车厂/供应商的"声浪声音样本"制作工艺：在燃油车上录制各工况真实发动机声音作为样本，按车速、转速、扭矩实时合成并经车内音响播放；一汽 2023 年专利给出"只保留燃烧噪声+空气动力性噪声、去除机械噪声"的样本提纯方法。**（原文明确）
- CN117577127A 背景技术："模拟发动机加速声音技术首先需要在传统燃油车上录制各个不同工况下真实的发动机声音作为声音样本，再根据车辆状态(车速、转速、扭矩变化等)在车内实时合成并通过车内音响系统播放出来。"[02]
- 同专利摘要："本发明可在原始发动机声音中分离并去掉机械噪声，从而只保留燃烧噪声和空气动力性噪声作为电动车主动声浪的声音样本……分离噪声的A计权声功率级误差能够小于0.6dB"[02]。
- （推断）这印证行业默认路线是"真实录音样本"而非纯合成；与 A3 中部分 App 明示"实时合成"形成对照。

**事实 9：环境噪声自适应音量在 1993 年专利中已出现（麦克风检测环境噪声，自动升降模拟声音量，夜间/安静处自动减小）。**（原文明确）
- US5635903A："the sound level selector 13 and the sound level switcher device 5 cause the loudspeakers 7, 9 to produce simulated starting and running sounds at a sound level depending on the ambient noise"；"the simulated sound generator can reduce simulated sounds at night and in quiet places"[01]。

---

## A2 车厂原厂方案

**事实 10：Active Sound Design（ASD）是行业通用概念，各家商用名称不同：Acura 的 Active Sound Control、起亚的 Active Sound System、大众的 Soundaktor、QNX 的 Acoustic Management System。**（原文明确）
- "ASD exists under multiple names, like Acura's Active Sound Control, Kia's Active Sound System, Volkswagen's Soundaktor, and QNX's Acoustic Management System."[05]

**事实 11：原厂 ESE（Engine Sound Enhancement）按"实时发动机数据（转速、扭矩）合成声音，经车内或车外扬声器播放"。**（原文明确）
- "Engine sound enhancement (ESE) is a technology that allows manufacturers to enhance engine sounds with synthetic noise composed from live engine data, including components such as engine revolutions per minute (RPM) and engine torque. This synthetically composed sound is relayed through interior or exterior vehicle speakers."[05]

**事实 12：ASD 的输入信号包括发动机转速、车速、踏板输入、排气噪声与车辆振动；老车用发动机上的加速度传感器取负荷，现代车走 CAN 总线。**（原文明确）
- "Active sound design (ASD) takes inputs from engine and vehicle speed, pedal input, exhaust noise, and vehicle vibrations"[05]
- "the engine load condition is identified by acceleration sensors on the engine of older vehicles, or by way of the Controller Area Network bus (CAN-bus) in modern cars."[05]

**事实 13：BMW（M5 等）用发动机管理系统按车速与动力过滤音频数据来增强车内声浪，驾驶模式会同时改变车内声学与实际性能；用户社群对"假声浪"反感，网上大量关闭 ASD 的教程。**（原文明确）
- "In vehicle models such as the BMW M5, an engine management system enhances the sounds provided by speed and engine power by filtering through the audio data it receives. Drivers can select a driving setting that will modify the interior acoustics as well as the actual performance of the vehicle."[05]
- "With recent BMW models, however, consumers feel cheated by the synthetic engine sound. Numerous instructional videos featured online give a step-by-step on disabling ASD within BMW's vehicles"[05]

**事实 14：起亚 Stinger 的五种驾驶模式调整车内声浪的响度与激进程度；保时捷走"机械传声"路线（亥姆霍兹共振器+声音导管，按 Sport 按键全开）。**（原文明确）
- "the Kia Stinger features five drive modes (eco, comfort, smart, sport, and custom) that adjust the loudness and aggressiveness of the sound inside the vehicle cabin."[05]
- "Porsche's ASD implementation combines a Helmholtz resonator and sound symposer to transport engine sounds directly into the vehicle cabin……When the Sport button is pressed, the resonator and sound symposer open fully to amplify the engine sound in the vehicle cabin."[05]

**事实 15：电动车的低速提示音/模拟声浪各厂方案（车内/车外扬声器、合成方式、停止车速等）：**（原文明确）
- Hyundai VESS："provides synthetic audio feedback mimicking the sound of an idling internal combustion engine"，2010 年 9 月起用于 BlueOn 试验车队[06]。
- Nissan VSP：声音"由仪表台内的电脑与合成器控制，经前驾驶员侧轮拱内扬声器发声"；正弦扫频 2.5kHz→600Hz，"前进/倒车两种声音"，≥30km/h 停止、<25km/h 恢复[06]。
- Toyota：2010 年 8 月起在日本销售三代普锐斯用的原厂选装发声装置，"¥12,600（约 150 美元）"，"emit a synthesised sound of an electric motor……up to approximately 25 km/h"，"音调随车速起伏"[06]。
- VW："Volkswagen offers a so-called e-Sound module on its electric and hybrid vehicles such as the e-Up, e-Golf and the GTE hybrid range. It provides a pedestrian warning sound up to 30 km/h."[06]
- Lotus/Harman HALOsonic：车内经音响系统发声、车外经前后扬声器；"four driver-selectable engine sounds, two of which have been designed to have characteristics of a multi-cylinder conventional V6 and V12 engine"[06]。
- Fisker Karma：声音"through a pair of external speakers embedded in the bumper"（保险杠内嵌外置扬声器），声音由三家声音公司提交"synthesised WAV file samples"评选而来[06]。
- Tesla：2019 年 9 月引入 Pedestrian Warning System，"<19mph/32km/h"时发声[06]。
- Chevrolet Volt：手动触发的 Pedestrian-Friendly Alert System，用喇叭发"warning chirps"[06]。

**事实 16（推断）：原厂方案分两类技术路线——"增强/混入真实声音或其谐波"（BMW M5、保时捷声导管）与"完全合成虚拟声"（Hyundai VESS、Nissan VSP、Lotus HALOsonic）；输入信号均为车速/转速/挡位/踏板类 CAN 信号。**（前半为原文归纳，后半见事实 11、12；类别划分是推断）

---

## A3 手机 App

**事实 17：App Store（美区）"Engine Sim - Sound Simulator"（即中文页名"Engine Sim – 汽车发动机声浪与改装模拟器"，id 6787443044）在商店描述中明示声音是实时合成、不是录音循环。**（原文明确；中文页名本身未在打开的页面中读到，见"未核实"）
- 描述原句："Every sound is made live, not a recording on loop — so the same rev never sounds exactly the same twice"；"Per-cylinder firing and uneven exhaust timing keep it from ever sounding like a loop"[07]。
- 基本信息：seller "Sena Takasawa"，免费+内购，类别 Games/Simulation/Racing/Entertainment，版本 1.8.9，更新于 2026-11-26，最低 iOS 18.0[07]。

**事实 18：Engine Sim 的交互为屏幕拖动控制油门（按压力度改变怠速/全油门）、H 型换挡杆（可切换拨片）、带断油点的彩色转速表、随转速振动的触感反馈；内置 28 种引擎声（V-twin 到 W16 及 19,000 rpm 赛车 V10），默认只解锁直列四缸，其余靠行驶里程解锁或看广告租用 10 分钟；可改装消声器/进气/排气头段/机械增压/凸轮/ECU，有直排模式增加回火放炮声。**（原文明确）
- "A throttle that reacts to exactly how hard you press: ease in for a soft idle, floor it for a full-throttle scream"；"An H-pattern shifter (switch to paddles anytime) so you change gears yourself"；"Color RPM gauge with a rev-limiter cutout"；"Haptics that pulse with the revs"；"28 engine sounds"；"Tune each engine: spend miles earned by driving on mufflers, intakes, headers, superchargers, cams and ECU maps"；"Straight-pipe mode in the chassis tuning screen: open up the exhaust for more pops and bangs on lift-off"[07]。

**事实 19：RevHeadz Engine Sounds（iOS）商店描述称声音来自"真实引擎声的声学模型 + 真实机械物理参数"，交互为挡位、刹车与油门控制；同类 App 中 SuperRev 明示"实时音频合成把录音映射到整个转速区间"、RealEngineSim 明示"引擎声合成技术"。**（原文明确）
- RevHeadz："incorporating sonic models of real engine sounds with real-world mechanical physical parameters"；"RevHeadz puts you in control of gear-shifts, brakes, and accelerator speed"[08]。
- SuperRev："SuperRev utilizes advanced real-time audio synthesis to seamlessly map premium acoustic recordings across the entire RPM band."；"Throttle and RPM Control: Push the limits of high-strung V10 screamers"；"Manual Gear Shifting: Experience crisp upshifts with realistic throttle cuts"[08]。
- RealEngineSim："enjoy the real engine sound of cars and motorcycles made by the innovative engine sound synthesis technology."[08]
- （推断）商店页表述呈两派：一派强调"真实录音/声学模型"，一派强调"实时合成"；与专利侧观察（预制样本回放 vs 合成）一致。

**事实 20：Microsoft Store 上存在名为"声浪模拟器"的 Windows 应用（产品 ID XP9MD3PWSS5GX5）。**（页面标题可核实；其余信息未核实，见下）
- 抓到的页面标题："声浪模拟器 - Windows官方下载 | 微软应用商店 | Microsoft Store"（zh-cn）/"声浪模拟器 - Download and install on Windows | Microsoft Store"（en-us）[09]。

---

## A4 法规与合规

**事实 21：UN R138 要求电动车/混动车装 AVAS（声学车辆报警系统），以降低弱势道路使用者听不到电动化车辆的风险；现有 3 系列修正案、8 版修订、62 个缔约方，由 GRBP 管理。**（原文明确）
- "This Regulation requires an 'audible vehicle alerting system' (AVAS) to reduce the risk of collisions with vulnerable road users unable to aurally detect the presence of electrified vehicles."[10]

**事实 22：欧盟（Regulation (EU) No 540/2014）自 2019-07-01 型式批准、2021-07 起所有新注册静音车强制装 AVAS；≤20km/h 时 2 米处连续噪声 56 dBA 以上、上限 75 dBA；AVAS 声音"应与同类别内燃机车声音相似"。**（原文明确，出自 Wikipedia 及其所引欧盟决议）
- "Manufacturers must install an AVAS in four-wheeled electric and hybrid electric vehicles that are approved from July 1, 2019, and in all new quiet electric and hybrid vehicles registered from July 2021. The vehicle must make a continuous noise level of at least 56 dBA (within 7 feet or 2 metres) if the car is going 12 mph (20 km/h) or slower, and a maximum of 75 dBA."[06]
- "The sound should be easily indicative of vehicle behavior and should sound similar to the sound of a vehicle of the same category equipped with an internal combustion engine."[06]

**事实 23：美国 NHTSA 2018 年 2 月最终规则（FMVSS 141）：时速低于 18.6 mph（30km/h）必须发提示音，2020 年 9 月全面合规。**（原文明确）
- "Their ruling requires vehicles to emit warning sounds at speeds below 18.6 mph (30 km/h), with full compliance by September 2020 and 50% of 'quiet' vehicles compliant by September 2019."[06]

**事实 24：中国法规线索有两条：GB/T 37153-2018《电动汽车低速行驶提示音》（2019 年 9 月实施，Wikipedia 引 codeofchina 条目）；GB7258-2017《机动车运行安全技术条件》要求"纯电动汽车、插电式混合动力汽车在车辆起步且车速低于20km/h时，应能给车外人员发出适当的提示性声响"（上海迪彼专利原文引用）。**（原文明确；GB/T 条目页未直接打开，标准全文未查）
- "Beginning in December 2018, the Chinese government explored guidelines regarding an acoustic vehicle alerting system of electric vehicles running at low speed and implemented them in September 2019."（注脚指向 GB/T 37153-2018）[06]
- 《GB7258—2017机动车运行安全技术条件》引用原文："纯电动汽车、插电式混合动力汽车在车辆起步且车速低于20km/h时，应能给车外人员发出适当的提示性声响"[04]。

**事实 25：加装外置声浪装置的合规处境：日本 2010 年指南/美国立法后，丰田的原厂选装发声装置明确"符合 2010 年政府法规"；而对私人加装的"装饰性/非提示音"外置声浪，本次未找到公开的权威解读。美国售后方案 VOSES 的做法是"20-25mph 以上自动关断、发动机工作时关断"以贴近法规的"低速才需要"边界。**（部分原文明确 + 推断）
- "The device meets the 2010 government regulations issued for hybrid and other near-silent vehicles."（Toyota 选装件）[06]
- "At speeds higher than between 20 and 25 miles per hour (32 and 40 km/h) the sound system shuts off. The system also shuts off when the hybrid combustion engine is active."（VOSES）[06]
- （推断）AVAS 类法规只管"提示音"的最低要求与频段/声级；主动加大声浪的"声浪模拟器"不在其强制范围，其合法性取决于各地改装与噪声法规——本次未查到针对外置声浪改装的公开权威条文或解读，列入未核实。

---

## 未核实 / 打不开的来源

1. **Microsoft Store"声浪模拟器"详情页正文**（apps.microsoft.com/detail/xp9md3pwss5gx5）：页面 JS 渲染，仅抓到标题；displaycatalog API 返回 {"Products":[]}。因此"长沙硕捷汽车服务有限公司"开发者名、"法拉利/兰博基尼选车型"描述、"通过 Tencent MyApp 提供"等信息均来自 WebSearch 摘要，未在原文核实[09]。
2. **Google Play"汽车声音：引擎声浪模拟器"（com.revit.sounds）**：play.google.com 反复连接失败（ECONNRESET，多次尝试不同参数），商店页未能打开，包名 com.revit.sounds 本身来自任务描述，未核实[记录于本文件，无证据文件]。
3. **App Store 中文页名"Engine Sim – 汽车发动机声浪与改装模拟器"**：apps.apple.com US 页被重定向到中国区 Today 页，中文页名只见于 WebSearch 摘要；美区 lookup 返回的官方名称是"Engine Sim - Sound Simulator"，中国区 lookup resultCount=0（未在中国区上架）[07][09]。
4. **UNECE 官网 unece.org**（UN R138 原文/PDF）：403 Forbidden，改用 globalautoregs.com 条目页[10]；WP.29/2024/66（R138 02 系列修正案）仅见于搜索结果未打开。
5. **GB/T 37153-2018、GB 7258-2017 原文**：未直接打开标准文本；GB7258-2017 的引用句出自专利原文（CN109532654A），GB/T 37153-2018 名称与实施时间出自 Wikipedia 及其注脚。
6. **按优先级砍掉/未查的内容**：雷克萨斯/丰田 Active Sound Control 的官方技术说明（仅从 Wikipedia ASD 词条获得 Acura 名称）、福特原厂引擎声浪增强官方说明（Wikipedia 仅有 Ford Focus Electric 提示音与 Nancy Gioia 引语）、Mustang Mach-E 模拟声浪、比亚迪原厂声浪、宝马/现代官方新闻稿、国内电商在售产品详情页（数百款、"虚拟挡位/虚拟转速"的电商话术）、微信小程序证据。以上均未打开原文，不做事实表述。
7. 时间预算内未再扩展：AKM/旭化成 DSP 方案、Continental/Harman 供应商方案细节（仅专利引用列表可见）。

## 证据文件索引
同目录 `00_manifest.txt` 有逐条清单。文件：01_patent_US5635903A_honda_simulated_sound_generator.txt、02_patent_CN117577127A_faw_主动声浪声音提取.txt、03_patent_CN108621931A_dibe_油门加速匹配引擎声浪.txt、04_patent_CN109532654A_dibe_声浪与行人警示音集成.txt、05_wikipedia_active_sound_design.txt、06_wikipedia_ev_warning_sounds_AVAS.txt、07_appstore_engine_sim_itunes_lookup.txt、08_appstore_revheadz_itunes_search.txt、09_microsoft_store_shenglang_moniqi.txt、10_globalautoregs_un_r138_avas.txt
