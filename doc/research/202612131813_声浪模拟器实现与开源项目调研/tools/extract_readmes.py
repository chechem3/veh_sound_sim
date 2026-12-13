"""从抓下来的 README 原文里按行号抽取节选，供离线核对报告里对各开源项目的描述。

用法: python -I extract_readmes.py <README 目录> <输出文件>
  README 目录是 fetch_readme_api.sh 的输出目录，每个仓库一个 <owner>__<repo>.md，
  首行是 "## source: ..." 记录来源地址与抓取时间。
行号说明: SPECS 里写的是 README 自身的行号（与 GitHub 页面上文件视图的行号一致），
节选里印的也是这个行号。上游 README 改动后行号会漂移，报告依据的是文件头记录的抓取时间。
只依赖标准库；以隔离模式（-I）运行，路径都通过参数传入。
"""
import hashlib
import os
import sys

# 文件名: [(README 起始行, README 结束行), ...]
SPECS = {
    "Engine-Simulator__engine-sim-community-edition.md": [(1, 33), (64, 70)],
    "TheDIYGuy999__Rc_Engine_Sound_ESP32.md": [(1, 13), (58, 86), (115, 127), (146, 148)],
    "TheDIYGuy999__Rc_Engine_Sound.md": [(1, 19), (52, 61)],
    "BeigeMatchbox__mojoEngineSim.md": [(5, 11), (16, 16)],
    "DasEtwas__enginesound.md": [(1, 35), (44, 72), (99, 101)],
    "Antonio-R1__engine-sound-generator.md": [(1, 7), (18, 19), (43, 74), (76, 82), (88, 90)],
    "markeasting__engine-audio.md": [(1, 5)],
    "YigitSalihEmecen__Engine_Sim.md": [(3, 7), (42, 57), (98, 98)],
    "zolaski333__EngineLab.md": [(8, 24), (56, 57), (63, 73), (101, 112)],
    "Wasabules__revforge.md": [(5, 9), (81, 107), (152, 168)],
    "nicholas477__EngineSimulatorPlugin.md": [(2, 21)],
    "ATG-Simulator__VehicleNoiseSynthesizer.md": [(10, 10), (52, 52), (58, 76), (92, 104), (123, 127), (153, 155)],
    "Jonas-Hack__Granular-Synthesis-for-Engine-Audio.md": [(1, 14), (29, 36)],
    "rdoerfler__ptr-model.md": [(1, 32), (138, 162), (206, 224)],
    "BitResonant__EV-engine-sound-sonification.md": [(1, 9), (15, 26), (79, 99), (107, 121)],
    "Maxsimuss__EngineSynth.md": [(1, 3), (19, 28)],
    "jgardner8__engine-sound-simulator.md": [(1, 9)],
    "SyedOmarNooredu__Engine-sound-simulator---.md": [(1, 1), (3, 10)],
    "buntine__CarEngines.md": [(1, 1), (3, 3)],
    "r00ta__pimp-my-engine.md": [(1, 1), (3, 13)],
    "dr-week__CAR-SOUND-CHANGER.md": [(8, 9), (48, 65)],
}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    readme_dir, out_path = sys.argv[1], sys.argv[2]
    missing, shifted = [], []
    chunks = [
        "# 开源项目 README 节选（原文，不翻译不改写）\n",
        "生成: extract_readmes.py。每个仓库一段，文件头记录来源地址、抓取时间与 README 正文的 SHA-256。",
        "行号是 README 自身的行号（与 GitHub 文件视图一致）。\n",
    ]
    for name in sorted(SPECS):
        path = os.path.join(readme_dir, name)
        if not os.path.exists(path):
            missing.append(name)
            continue
        with open(path, encoding="utf-8", newline="") as f:
            lines = f.read().replace("\r\n", "\n").split("\n")
        # 来源行之后，经 REST API 抓的有一个空行，经 raw 地址抓的没有
        offset = 2 if len(lines) > 1 and lines[1].strip() == "" else 1
        body = "\n".join(lines[offset:]).encode("utf-8")
        chunks.append("\n" + "=" * 78 + "\n" + lines[0] + "\n")
        chunks.append(f"README 正文 SHA-256: {hashlib.sha256(body).hexdigest()}  字节: {len(body)}\n")
        for start, end in SPECS[name]:
            chunk = [f"--- README 第 {start}-{end} 行 ---\n"]
            for k in range(start, end + 1):
                index = k + offset - 1
                if index < len(lines):
                    chunk.append(f"{k:5d}\t{lines[index]}\n")
            # 起始行是空行多半说明行号对错了，记下来提醒复核
            if len(chunk) > 1 and chunk[1].split("\t", 1)[1].strip() == "":
                shifted.append(f"{name} 第 {start}-{end} 行")
            chunks.append("".join(chunk))
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(chunks))
    print(f"README excerpts written for {len(SPECS) - len(missing)} repositories")
    for name in missing:
        print(f"缺少 README 文件: {name}", file=sys.stderr)
    for item in shifted:
        print(f"注意，节选起始行是空行: {item}", file=sys.stderr)


if __name__ == "__main__":
    main()
