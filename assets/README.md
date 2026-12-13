# assets —— 声音素材与许可

本目录存放合成核心用到的采样素材。每条素材的来源与许可逐条记录如下；
随项目分发或再利用时，必须保留对应的署名信息。

## tires_squal_loop.wav（滑胎循环采样）

- **来源**：<https://opengameart.org/content/car-tire-squeal-skid-loop>（OpenGameArt.org）
- **作者**：qubodup（OpenGameArt 用户页 /users/qubodup），提交于 2012-02-22
- **许可**：**CC-BY 3.0**（2026-12-13 在上述页面核实，页面标注 "License(s): CC-BY 3.0"）
- **署名要求**：CC-BY 要求署名。使用/分发本项目产物时请附：
  "Car tire squeal skid loop" by qubodup — <https://opengameart.org/content/car-tire-squeal-skid-loop>（CC-BY 3.0）
- **文件**：`tires_squal_loop.wav`，864,044 字节，SHA-256
  `2b341cfa20987388fcca9fd91d8be5056cb6c6c54abc2a97846c2be5e5a4f604`
- **格式**：WAV，单声道，96,000 Hz，24-bit PCM，时长 3.000 s，峰值 0.827
- **用途**：synth-core 滑胎层的循环采样。宿主加载时按圆形插值重采样到 44,100 Hz
  （288,000 点 × 44100/96000 = 恰好 132,300 点），保持循环接缝连续。

## 备注：与计划表述的差异

计划与上游研究报告（`doc/research/202612131813_...md` 的 [62]）曾把这条素材记为
"CC0 线索"——该说法来自搜索结果摘要，未在素材页面上核实。本次在页面上核实到的
实际许可是 **CC-BY 3.0**（要求署名，不要求相同方式共享，可商用）。已在实现报告的
"与计划的偏差"一节记录此修正；素材按 CC-BY 3.0 的要求使用。
