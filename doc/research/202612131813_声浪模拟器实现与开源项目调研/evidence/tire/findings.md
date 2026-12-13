# 子题调研：轮胎声音的模拟——物理机理、学术文献、游戏音频实践（重点：滑胎/打滑啸叫声）

- 性质：只读调研补充轮。每条事实对应一个已打开并保存原文的证据文件（见 `00_manifest.txt`）；引用均为原语言原句。
- 范围限定：不含 GitHub 仓库清点、不含 BeamNG 官方文档（另有人负责）；不含刹车啸叫（brake squeal）。
- 证据目录：`D:\Programs\202612131807_声浪模拟器\doc\research\202612131813_声浪模拟器实现与开源项目调研\evidence\tire\`

## 一、事实清单

### A. 滚动噪声（tyre/road rolling noise）的成因与经典概念【来源 01】

A1.【原文明确】胎面块撞击是结构振动类噪声来源：路面纹理激励胎面，胎面块被压缩时在胎体中产生弯曲波。
> "Tyre vibration noise is caused by road-texture-induced excitation of the tyre tread." "When the tread blocks are compressed, bending waves are generated in the tyre carcass"
（来源 01，Appl. Sci. 2026 综述）

A2.【原文明确】气泵效应：花纹沟内的空气被反复压缩释放。
> "the air trapped within the grooves is repeatedly compressed and released, producing the air-pumping effect"
（来源 01）

A3.【原文明确】花纹沟闭合还可形成声学管道、产生管共振。
> "When a groove is closed by the road surface, it may also form an acoustic pipe and generate pipe resonance"
（来源 01）

A4.【原文明确】contact filtering（接触滤波）概念存在于现代综述中，且主要作用于短波长激励。
> "these models can simulate the enveloping effect and contact filtering associated with short-wavelength texture" "confirming that contact filtering mainly affects short-wavelength excitation"
（来源 01）

A5.【原文明确】horn effect（喇叭效应）：轮胎与路面之间的楔形会聚空间放大向外辐射的声波。
> "The wedge-shaped converging space between the tyre and the road surface amplifies the sound waves radiated outwards"
（来源 01）

A6.【原文明确】频段：振动辐射噪声约 400–5000 Hz；气动机制（气泵等）主要在 1 kHz 以上；多机制叠加的谱峰约 800–1250 Hz（峰约 1 kHz）；侧壁振动 1 kHz 以下主导；horn effect 在 400 Hz 以上起作用。
> "Aerodynamic mechanisms act mainly in the high-frequency range above 1 kHz."
（来源 01；其余频段数字为同一综述正文多处数字的摘录，见证据文件）

A7.【原文明确】不同机理"均在特定频段放大声压，但空间起源、主导频段与速度依赖不同"。
> "...horn effect all amplify sound pressure within specific frequency bands; however, they differ in their spatial origin, dominant frequency range, and speed dependence."
（来源 01）

### B. 滑移率、侧偏角与轮胎力饱和（摩擦圆的模型化表述）【来源 02】

B1.【原文明确】Dugoff 模型是车辆动力学中描述纵/侧向 combined slip 的常用半经验模型；接触区剪切应力线性分布直至饱和；轮胎力由滑移率、侧偏角、垂直载荷、路面摩擦系数共同决定。
> "The Dugoff tire model [97] is a semi-empirical model widely used in vehicle dynamics for representing tire–road interaction, particularly in longitudinal and lateral slip conditions. It accounts for both longitudinal and lateral forces under combined slip conditions. ... the contact patch is modeled with a linear distribution of shear stresses until saturation. The model estimates tire forces as a function of slip ratio, slip angle, vertical load, and tire–road friction coefficient."
（来源 02）

B2.【原文明确】滑移率越低、路面宏观纹理越粗糙，摩擦越高（反向即：滑移增大→摩擦进入饱和/衰减段）。
> "a lower tire slip ratio and a more highly macro-textured pavement resulted in higher friction."
（来源 02）

B3.【原文明确】电驱瞬态大扭矩常导致加速/动能回收制动时更大的滑移率——支撑"急加速打滑"这一啸叫触发场景。
> "electric powertrains deliver instant and high torque at low speeds, often leading to larger slip ratios during acceleration or regenerative braking."
（来源 02）

### C. 橡胶界面 stick-slip（粘滑）机理【来源 03、09】

C1.【原文明确】橡胶在光滑表面上滑动时界面存在 stick-slip 机制（Schallamach 提出），并伴随脱离波（Schallamach 波）。
> "Schallamach proposed a stick-slip mechanism at the interface and discovered detachment waves (Schallamach waves) that characterize the sliding of soft rubber on smooth surfaces."
（来源 03，arXiv 橡胶摩擦综述）

C2.【原文明确】基本粘滑单元不是单个分子链段，而是具有特征尺寸 D 的分子链团簇；实验对象含丁苯橡胶（SBR，即胎面胶常用胶种）。
> "The actual elementary stick-slip units are not likely to be individual molecular segments, but rather small patches of molecular segments with a characteristic size D." "Results are for styrene–butadiene (SB) rubber."
（来源 03）

C3.【原文明确】干态下滑移自接触区后缘（trailing edge）起始并向前传播；有水时滑移沿界面更均匀发生。
> "In the dry state, slip initiates at the trailing edge and propagates forward, ... In the presence of water, slip initiates more uniformly along the interface, ..."
（来源 03）

C4.【原文明确】存在经同行评审的轮胎-路面 stick-slip 相互作用研究：Zhang & Yi, "Static Tire/Road Stick–Slip Interactions: Analysis and Experiments", IEEE/ASME Trans. Mechatronics, 2014, DOI 10.1109/TMECH.2013.2292872（非开放获取）。
（来源 09）

### D. 游戏音频中滑胎声的通行做法【来源 04、05、08】

D1.【原文明确（官方文档）】SCS 游戏（ETS2/ATS）轮胎声按路面材质分为 4 个声音事件：asphalt / rumble / gravel / grass。
> "Currently there are 4 supported substances each with their own sound event: asphalt rumble gravel grass"
（来源 05）

D2.【原文明确（官方文档）】行驶声由速度参数调制音高与音量；滑移声有独立参数 skid_speed，即车轮滑移速度（m/s）。
> "The parameter \"speed\" (km/h) controls the pitch and volume of the substance sound." "The parameter \"skid_speed\" (m/s) represents the speed of wheel slip in either direction."
（来源 05）——这正是"滑胎采样 + 滑移量调制"的官方文档实例。

D3.【原文明确（rF2 官方论坛帖）】rFactor 2 车辆 .sfx 中滑胎声按轮独立播放（scrub），且有 ScrubFreq=(base, grip, speed, load) 四参数调制；skid 样本按干/湿/草/泥/砾石分表面。
> "SFX=ScrubIndividually=1 // set to 1 to play individual sounds" "SFX=ScrubFreq=(1.0,-0.55,0.005,-0.00002) // (<base>,<grip>,<speed>,<load>)" "SFX=VS_INSIDE_TIRE_SCRUB=1.8, f488gte_SFX\scrub1_dry_in.wav" "SFX=VS_INSIDE_SKID_DRY=1.4, f488gte_SFX\skid2_dry_in.wav" "SFX=VS_INSIDE_SKID_WET=1.4, f488gte_SFX\skid2_wet_in.wav" "SFX=VS_INSIDE_SKID_GRASS= f488gte_SFX\grass_skid.wav" "SFX=VS_INSIDE_SKID_DIRT= f488gte_SFX\gravel_skid.wav" "SFX=VS_INSIDE_SKID_GRAVEL= f488gte_SFX\gravel_skid.wav"
（来源 04；帖子作者称这些参数"自 rF2 之初就存在"。注意：这是官方论坛上的社区帖，非 S397 官方文档。）

D4.【推断】把 D2/D3 合并：商业与社区实践共同的模式是——每轮一段（或多段）滑胎/scrub 循环采样，音量/音高随滑移速度（或 grip/speed/load 参数）调制，轻滑用 scrub 噪声、非沥青路面切换 gravel/grass/dirt 专用样本。此条为基于以上原文的归纳。

D5.【原文明确（AC 官方论坛社区帖，侧证）】Assetto Corsa 中轮胎啸叫声按轮独立（用户询问能否听出"哪个轮先失去抓地"）。
> "Is there a way to set sound in Assetto Corsa so I can hear which tire is letting go? Right now I just get tire squealing all around."
（来源 08）

### E. 产品侧（轻量）【来源 06、07】

E1.【原文明确】A Sound Effect 商城有专门滑胎声库（Herutsu "Isolated Tire Skids"）：22 个 UCS 格式文件、约 16 分 43 秒、24bit/96kHz，塔armac 漂移实录，车内（DPA 4060/MKH 8020）+车外（KM184/MKH 8060）双视角，实录车为 Porsche Taycan Turbo (2021) 与 Toyota GT86 (2014)。
> "Fully Universal Category System (UCS) compliant sound effects library of isolated tire skids (without any engine sounds!)."
（来源 06）——印证滑胎声的商用素材形态是"无引擎混入的纯滑胎实录循环"。

E2.【原文明确（弱）】Krotos Studio 有车辆驾驶 SFX 产品线（"Everyday Vehicles"），但其页面内容围绕怠速到高速的驾驶/引擎声；页面全文对 tire/tyre/skid/screech 均无命中，不能作为其有滑胎声产品的证据。
> "Create full vehicle sequences in real time, covering soft idling to driving at speed"
（来源 07）

## 二、未核实 / 打不开的来源

以下内容在检索结果中出现，但**未能打开原文**，不得作为事实引用，仅作线索：

1. 【滑胎啸叫频段】多个检索结果称"stick-slip/粘滑噪声约落在 800–3500 Hz"（出自 Automotive Tire Noise and Vibrations 一书的摘录页 dokumen.pub，原页连接失败）；"滑胎在侧向力峰值前即开始啸叫"（Speed Secrets 博客，未抓取）。**未核实。**
2. 【滑胎 stick-slip 专门论文】Tan Li et al., "Tire Braking/Cornering Noise Analysis: Stick/Slip Mechanism", NoiseCon 2019——ResearchGate 与 IngentaConnect（crawler PDF 链接）均返回 403，未能读到原文。**未核实（仅标题级信息）。**
3. Zhang & Yi 论文的摘要内容（Semantic Scholar 被出版商隐去，仅元数据已核实为来源 09）。
4. Assetto Corsa 官方"AC Audio Pipeline"文档（Scribd 托管，抓取失败）——AC 每车指定 tyre squeal 样本的 FMOD 管线细节**未核实**。
5. 打不开/被拦：rpug.org Kennedy "Tire/Pavement Noise 101" PDF（403）；vaasphalt.org Bernhard 综述 PDF（403）；HAL horn effect 论文 PDF（Anubis 反爬虫页）；Acta Acustica 花纹沟共振论文（403）；ISMA 2010 tread-block stick-slip PDF（连接失败）；scispace Zhang & Yi PDF（空响应）；Sonniss "SKID AND DRIFT" 产品页（403）；MDPI 站内搜索未返回可用滑胎论文；arXiv 检索 "tire squeal" 结果为 0。
6. 【概念】horn effect 的"10–20 dB 放大"量级（多来源转述，含 Kuo et al. 1999 经典工作）**未核实**；本报告 A5 只引综述的定性表述。
7. GDC 相关演讲（"Vehicle Recordings for Modern Games" 等）仅有检索摘要，未打开 Vault 页面。**未核实。**

## 三、与上轮报告的关系

本子题证据文件均以 `01_`–`09_` 编号存于 `evidence\tire\`，清单见 `00_manifest.txt`，与上一轮"声浪模拟器实现与开源项目调研"的证据目录相互独立，未在 `evidence/` 其他子目录写入任何内容。
