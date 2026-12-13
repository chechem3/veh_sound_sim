# vendored：gj26-cs（Gamejam 2026 Car Synth）

- 上游：<https://github.com/lassedtu/gj26-cs>（main 分支，commit `ff1cd3e407b432c637b4af1cad58e04a0b38db55`，git ls-remote 于 2026-12-13 记录）
- 许可：公有领域（Unlicense），原文见本目录 `LICENSE`
- 抓取方式：raw.githubusercontent.com，HTTP 200；文件 `include/car_synth.h`（5062 B）、
  `src/car_synth.c`（11825 B）、`LICENSE`、`README.md`，均未改动
- 用途：引擎、起动机、熄火、地面噪声、滑移擦地噪声、换挡 clunk 的实时合成（研究 [54]）
- 已核实：`CarSynthRender` 无堆分配、无锁、无文件 IO；`slip` 单位为 m/s
  （擦地 8~60、啸叫 20~90）；气缸数固定四缸；断油转速 `CAR_SYNTH_RPM_LIMIT` 编译期 6300；
  采样率 `CAR_SYNTH_SAMPLE_RATE` 编译期 44100
- 本项目不修改此目录内上游文件；适配（如编译选项）只写在我们自己的 CMakeLists 里
