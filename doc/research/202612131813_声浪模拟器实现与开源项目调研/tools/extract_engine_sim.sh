#!/usr/bin/env bash
# 从本地的 engine-sim 克隆里按行号抽取源码节选，供离线核对报告里的 file:line 引用。
#
# 用法：  bash extract_engine_sim.sh <engine-sim 克隆目录> <输出文件>
# 克隆（只读，放进系统临时目录的一个空目录，不要在项目里克隆，也不要执行其中的任何东西）：
#   git clone --depth 1 --no-tags https://github.com/ange-yaghi/engine-sim.git <空目录>
# 依赖：  git、awk。行号取自克隆下来的文件，与 GitHub 页面上的行号一致。
# 上游若继续提交，行号会漂移；报告依据的是文件头里记录的那个 commit。
set -euo pipefail

SRC="${1:?用法: extract_engine_sim.sh <engine-sim 克隆目录> <输出文件>}"
OUT="${2:?用法: extract_engine_sim.sh <engine-sim 克隆目录> <输出文件>}"
# Windows 上 python3 可能只是应用商店的占位程序，所以优先找真正的解释器
PY="$(command -v python || command -v python3)"

# 每行: 相对路径|起-止;起-止
SPECS='
README.md|4-11;36-47;53-58;60-84
LICENSE|1-3
CMakeLists.txt|1-25;137-143
.gitmodules|1-21
include/synthesizer.h|18-55
src/synthesizer.cpp|37-105;168-195;281-331
src/convolution_filter.cpp|37-52
include/jitter_filter.h|22-47
src/leveling_filter.cpp|17-34
src/derivative_filter.cpp|12-17
include/feedback_comb_filter.h|1-25
src/piston_engine_simulator.cpp|211-227;283-321;370-413
src/simulator.cpp|28-43;64-93;204-212
src/engine.cpp|39-42;386-396
src/combustion_chamber.cpp|169-224;235-355
include/gas_system.h|10-33;109-120
src/exhaust_system.cpp|22-54;60-81
es/sound-library/impulse_responses.mr|1-26
es/objects/objects.mr|108-135
assets/engines/bmw/M52B28.mr|236-251
src/engine_sim_application.cpp|169-184;234-245;482-509
'

{
  echo "# engine-sim 源码节选（行号取自克隆下来的文件，与 GitHub 页面一致）"
  echo "克隆地址: https://github.com/ange-yaghi/engine-sim"
  echo "commit: $(git -C "$SRC" rev-parse HEAD)"
  echo "提交时间: $(git -C "$SRC" log -1 --format=%cI)"
  echo "抽取时间: $(date '+%Y-%m-%d %H:%M:%S %z')"
  echo
  echo "## 附带资源的只读统计"
  echo "### 仓库自带的冲激响应 WAV（python 标准库 wave 读文件头）"
  "$PY" -I - "$(cd "$SRC" && pwd)" <<'PY' 2>/dev/null || echo "(统计失败：需要 python 与 wave 模块)"
import glob, os, sys, wave
sys.stdout.reconfigure(encoding="utf-8", newline="\n")  # Windows 管道默认按本地代码页输出，统一成 UTF-8
base = sys.argv[1]
for f in sorted(glob.glob(os.path.join(base, "es", "sound-library", "**", "*.wav"), recursive=True)):
    w = wave.open(f, "rb")
    n, fr = w.getnframes(), w.getframerate()
    print(f"{os.path.relpath(f, base).replace(os.sep, '/')} | 单声道 | {8 * w.getsampwidth()} 位 | {fr} Hz | {n} 帧 | {1000.0 * n / fr:.1f} ms")
    w.close()
PY
  echo "### 自带发动机脚本里设置的仿真频率（grep simulation_frequency）"
  grep -rn "simulation_frequency" "$SRC/assets/engines" --include='*.mr' | tr -d '\r' | sed "s|${SRC}/||" | sed 's|\\|/|g'
  echo "### 自带发动机脚本数量"
  echo "$(cd "$SRC" && git ls-files 'assets/engines/**/*.mr' | wc -l | tr -d ' ') 个 .mr 文件"
  echo "### 几个滤波器类在 src/、include/ 里出现在哪些文件（grep -l；只出现在自己那一对文件里就是没人用）"
  for cls in FeedbackCombFilter DelayFilter JitterFilter ConvolutionFilter LevelingFilter; do
    printf '%s: ' "$cls"
    grep -l "$cls" "$SRC"/src/*.cpp "$SRC"/include/*.h | sed "s|$SRC/||" | sed 's|\\|/|g' | tr '\n' ' '
    echo
  done
  echo
  echo "$SPECS" | while IFS= read -r line; do
    [ -z "$line" ] && continue
    f="${line%%|*}"
    ranges="${line#*|}"
    IFS=';' read -ra segs <<< "$ranges"
    for seg in "${segs[@]}"; do
      s="${seg%%-*}"; e="${seg##*-}"
      echo "=== $f:$s-$e ==="
      awk -v s="$s" -v e="$e" 'NR>=s && NR<=e { sub(/\r$/, ""); printf "%6d\t%s\n", NR, $0 }' "$SRC/$f"
      echo
    done
  done
} > "$OUT"

echo "源码节选已写入: $OUT"
