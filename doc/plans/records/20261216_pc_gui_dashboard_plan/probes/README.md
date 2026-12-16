# 选型实测（计划 pc_gui_dashboard）

日期 2026-12-16。机器：i7-13650HX（20 线程）、Windows 11、屏幕 3440×1440 缩放 100%。

环境：在仓库 `.venv` 之外另建的临时环境（Python 3.11.15 + PySide6-Essentials 6.12.1 + numpy 2.4.6 +
sounddevice 0.5.6 + soundfile），只用来量数据，量完删掉，没有动项目环境。

## 结果

| 量什么 | 怎么量 | 结果 |
|---|---|---|
| PySide6 能不能装 | `pip install PySide6-Essentials` | 6.12.1，装后占 214 MB（shiboken6 另 3.2 MB） |
| 每帧画多久 | 两个表 + 三根踏板条 + 俯视车与轨迹 + 三条曲线 + G 值圆 + 12 行文字，1280×720，**全部每帧重画**，300 帧 | paintEvent p50 6.1 ms、p99 7.5 ms；整帧 render 到 QImage 6.4 ms |
| 离屏平台能不能出截图 | `QT_QPA_PLATFORM=offscreen` 抓图 | **不能**：所有文字（含数字）是方框，Qt 报 "Cannot find font directory" |
| 窗口不上屏能不能出截图 | 真平台 + `WA_DontShowOnScreen` 抓图 | 能：中文与数字正常，弧线与指针平滑 |
| tkinter 对照（项目 `.venv`，零依赖） | 同类内容；静态刻度只建一次，每帧改约 25 个图元 | 每帧 p50 8.56 ms、p99 11.53 ms——够 60 fps；但画布没有抗锯齿 |

界面重画会不会挤掉声音：真实音频流（WASAPI，块 256 帧 @48 kHz = 5.3 ms，流延迟 22 ms）+ 真实模型
（发动机不着火，输出静音，回调工作量与真实一致），每种负载 20 s、约 3750 块。

| 界面负载 | Python 线程切换间隔 | 音频回调 p50 / p99 | underrun | 渲染错误 |
|---|---|---|---|---|
| 不重画，定时器 62 次/s | 5 ms（默认） | 0.39 / 0.75 ms | 0 | 0 |
| 60 fps 全量重画 | 5 ms（默认） | 0.44 / 4.62 ms | 0 | 0 |
| 60 fps 全量重画 | 1 ms | 0.44 / 4.16 ms | 0 | 0 |
| 尽可能快（124 帧/s） | 5 ms（默认） | 1.10 / 6.09 ms | 0 | 0 |
| 尽可能快（124 帧/s） | 1 ms | 1.09 / 5.49 ms | 0 | 0 |

回调耗时的 max 约 190 ms 是流启动后的第一块，每种负载都有，PortAudio 没有把它计为 underrun。

## 怎么读这些数

- 60 fps 每帧预算 16.7 ms，全量重画 6.1 ms 有余量；真实现里刻度等静态内容会缓存，每帧只画指针和数值，会更低。
- 界面一重画，音频回调的 p99 就从 0.75 ms 涨到 4.6 ms（块长 5.3 ms）：有影响，没越界。压到 124 帧/s 时 p99 6.1 ms
  已经贴着块长——所以计划里要求静态缓存、数值不变不重画、`--gui-fps` 可调（D7），并把 underrun=0 写进 AC6。
- 调小线程切换间隔没有明显效果，不采用。
- 表里是第一次跑的数。同一脚本再跑一遍，p50 相差 0.5 ms 左右（PySide 6.1、tkinter 8.6~9.1），属于运行之间的波动。

## 复跑

在仓库根目录：

```bat
python -m venv build\plan_probe_venv
build\plan_probe_venv\Scripts\python -m pip install PySide6-Essentials numpy sounddevice soundfile
set P=doc\plans\records\20261216_pc_gui_dashboard_plan\probes
build\plan_probe_venv\Scripts\python %P%\probe_pyside.py paint offscreen
build\plan_probe_venv\Scripts\python %P%\probe_pyside.py paint hidden
build\plan_probe_venv\Scripts\python %P%\probe_pyside.py audio 20 heavy 60 0.005
.venv\Scripts\python %P%\probe_tkinter.py
```

`probe_pyside.py audio <秒数> <none|heavy> <fps，0 表示尽快> <线程切换间隔>`。截图写到 `build\plan_probe\`。
`audio` 会真的打开声音流（输出静音）；`paint hidden` 与 `audio` 都不会在屏幕上出现窗口。
