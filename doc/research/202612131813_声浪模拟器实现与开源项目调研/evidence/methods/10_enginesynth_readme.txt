证据文件 10 — EngineSynth（GitHub: Maxsimuss/EngineSynth）README — Engine-Sim 之外的公开引擎声生成工具（面向 BeamNG）
====================================================================
URL: https://raw.githubusercontent.com/Maxsimuss/EngineSynth/master/README.md
最终 URL: 同上
HTTP 状态: 200（curl 下载）
抓取时间: 2026-12-13
标题: EngineSynth（仓库自述文件）
说明: 该仓库由搜索结果（BeamNG 官方文档检索）附带发现；README 全文如下（英文原样）。注意：本子题不做 GitHub 项目清点（另有人负责），此处仅作为"除 Engine-Sim 外的公开实现"单条证据。

全文：
"# EngineSynth
A tool to create engine noises for beamng!
# Demo
These engine sounds were created with this tool:
![F1_3.0_V10](/demo/F1_3.0_V10_DEMO.mov)
![F1_1.6_V6](/demo/F1_1.6_V6_DEMO.mov)
Configs for these engines are located in /demo/ directory.
# Dependencies
This app requires .NET 6.0 to run.
# Simple Usage
1. Drag and drop some percussive sounds into the samples area.
> Notes:
>   Total sample count must not be less than cylinder count.
>   Drum kit samples like snares tend to sound nice.
2. Select the number of cylinders, and power strokes per revolution.
3. Name your engine, select the folder of your mod and hit render!
4. You will get two beamng sounds: enginename_engine and enginename_exhaust
# User Interface
![User Interface](/demo/img/UI.png)"

[推断] 其合成原理是按"缸数 + 每转做功冲程数"调度用户提供的打击感采样生成发动机循环声（采样调度型，不是排气脉冲的物理建模）；README 未给出算法细节，以上为从 README 用法描述得出的推断。
