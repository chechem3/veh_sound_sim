"""抽取 SuperTuxKart 与 VDrift 的滑胎声代码节选，生成离线核对文件。

用法: python -I extract_skid_code.py <stk_kart.cpp> <stk_skidding.cpp> <vd_cardynamics.cpp> <vd_carsound.cpp> <stk_head> <vd_head> <输出文件>
  前四个参数是按下列地址抓下来的源码文件（Windows 路径，调用方用 cygpath -w 转换）：
    https://raw.githubusercontent.com/supertuxkart/stk-code/master/src/karts/kart.cpp
    https://raw.githubusercontent.com/supertuxkart/stk-code/master/src/karts/skidding.cpp
    https://raw.githubusercontent.com/VDrift/vdrift/master/src/physics/cardynamics.cpp
    https://raw.githubusercontent.com/VDrift/vdrift/master/src/carsound.cpp
  第 5、6 个参数分别是两个仓库 master 分支的 HEAD（git ls-remote 取得）。
只依赖标准库；以隔离模式（-I）运行。
"""
import sys

BLOCKS = [
    ("stk_skidding", "skidding.cpp —— m_skid_factor 的增减与钳位", 385, 406),
    ("stk_kart", "kart.cpp —— 播放条件（漂移累积状态且未跳跃）", 2664, 2680),
    ("stk_kart", "kart.cpp —— 每帧更新声源位置", 2714, 2724),
    ("stk_kart", "kart.cpp —— 声源来自车辆属性 getSkidSound()（可配置的采样文件）", 3094, 3106),
    ("stk_kart", "kart.cpp —— 多本地玩家时的整体音量因子", 212, 224),
    ("vd_cardynamics", "cardynamics.cpp —— GetTireSqueal 的定义（滑移率/侧偏角相对理想值之比 + 轮速差项）", 974, 991),
    ("vd_carsound", "carsound.cpp —— 载入 tire_squeal 采样，每轮一个声源，按轮位平移", 168, 178),
    ("vd_carsound", "carsound.cpp —— 每帧更新：增益=滑胎量，音高=1-sqrt(增益)×变化量", 331, 385),
]


def main():
    if len(sys.argv) != 8:
        sys.exit(__doc__)
    paths = {
        "stk_kart": sys.argv[1],
        "stk_skidding": sys.argv[2],
        "vd_cardynamics": sys.argv[3],
        "vd_carsound": sys.argv[4],
    }
    stk_head, vd_head, out_path = sys.argv[5], sys.argv[6], sys.argv[7]
    files = {k: open(p, encoding="utf-8", errors="replace").read().replace("\r\n", "\n").split("\n")
             for k, p in paths.items()}
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        out.write("# 滑胎声的代码证据（原文摘录，行号取自各仓库 master 分支在抓取时刻的文件）\n")
        out.write(f"# SuperTuxKart (GPL-3)：https://github.com/supertuxkart/stk-code master HEAD {stk_head}\n")
        out.write(f"# VDrift (GPL-3)：https://github.com/VDrift/vdrift master HEAD {vd_head}\n")
        out.write("# 抓取方式: raw.githubusercontent.com，master 分支 HEAD 经 git ls-remote 记录\n")
        for key, title, a, b in BLOCKS:
            lines = files[key]
            out.write(f"\n=== {title} | {paths[key].split(chr(92))[-1] if chr(92) in paths[key] else paths[key].rsplit('/', 1)[-1]}:{a}-{b} ===\n")
            for i in range(a, min(b, len(lines)) + 1):
                out.write(f"{i:6d}\t{lines[i-1]}\n")


if __name__ == "__main__":
    main()
