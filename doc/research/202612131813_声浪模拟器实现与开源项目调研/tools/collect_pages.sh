#!/usr/bin/env bash
# 抓取报告直接引用的网页与 PDF：登记清单，并抽出原文片段（证据文件 12、15、16）。
#
# 用法：  bash collect_pages.sh <evidence 输出目录>
# 依赖：  curl、pdftotext（poppler）、python3（仅标准库，见同目录 html2text.py）、sha256sum、git
# 产出：  <输出目录>/00_manifest.txt          每次下载的地址、HTTP 状态、字节数与 SHA-256
#         <输出目录>/12_github_branches.txt   engine-sim 的远端分支头
#         <输出目录>/15_cn_vendor_pages.txt   国内厂商资料、芯片方案页、手机 App 页的原文片段
#         <输出目录>/16_pages_recheck.txt     用 curl 直接抓取、用来复核子题证据的原文片段
# 下载内容只落到系统临时目录，脚本退出时删除；这里保留的是原文片段，供离线核对报告里的引用。
# 有些站点对本机网络连不上或返回 403（Google Patents、维基百科、Acta Acustica、百度百科等），
# 清单里如实记录；报告里对应的内容取自调研当时用网页阅读工具存下的
# evidence/industry/、evidence/methods/ 快照。
set -uo pipefail

OUT="${1:?用法: collect_pages.sh <evidence 输出目录>}"
HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$OUT"

UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
MANIFEST="$OUT/00_manifest.txt"
LAST_CODE=""

# 解释器以隔离模式运行，从调用方的工作目录启动，下载目录从不作为工作目录。
if python3 -I -c 'import sys' >/dev/null 2>&1; then PY=python3; else PY=python; fi

{
  echo "# 证据采集清单"
  echo "采集时间: $(date '+%Y-%m-%d %H:%M:%S %z')"
  echo "curl:      $(curl --version | head -n1)"
  echo "pdftotext: $(pdftotext -v 2>&1 | head -n1)"
  echo "python:    $("$PY" -I -c 'import sys; print(sys.version)')"
  echo
  printf '%s\t%s\t%s\t%s\t%s\n' "HTTP" "字节" "SHA-256" "保存为" "地址"
} > "$MANIFEST"

# fetch <相对路径> <地址> [curl 额外参数...]：下载到 $WORK 并登记清单，状态存入 LAST_CODE
fetch() {
  local rel="$1" url="$2" out rc code
  shift 2
  mkdir -p "$WORK/$(dirname "$rel")"
  out="$(curl -sS -L -m 180 -A "$UA" "$@" --output "$WORK/$rel" --write-out '%{http_code}' "$url" 2>/dev/null)" && rc=0 || rc=$?
  code="${out:-000}"
  [ "$rc" -ne 0 ] && code="ERR(${out:-000})"
  LAST_CODE="$code"
  printf '%s\t%s\t%s\t%s\t%s\n' "$code" "$(wc -c < "$WORK/$rel" 2>/dev/null | tr -d ' ')" \
    "$(sha256sum "$WORK/$rel" 2>/dev/null | cut -d' ' -f1)" "$rel" "$url" >> "$MANIFEST"
}

html2txt() { "$PY" -I "$HERE/html2text.py" "$1" "$2"; }

# show <标题> <地址> <文本文件> <固定字符串模式>...：打印标题和含任一模式的行（每个模式最多 3 行）
show() {
  local title="$1" url="$2" file="$3" p
  shift 3
  echo "## $title"
  echo "地址: $url"
  for p in "$@"; do
    grep -n -i -F -- "$p" "$file" | cut -c1-900 | head -n 3
  done
  echo
}

# ---- 12. engine-sim 远端分支头 ----
{
  echo "# git ls-remote --heads（$(date '+%Y-%m-%d %H:%M:%S %z')）"
  echo "仓库: https://github.com/ange-yaghi/engine-sim"
  git ls-remote --heads https://github.com/ange-yaghi/engine-sim.git 2>&1
} > "$OUT/12_github_branches.txt"

# ---- 15. 国内厂商资料、芯片方案页、手机 App 页 ----
CN="$OUT/15_cn_vendor_pages.txt"
: > "$CN"
KIC="https://www.kicchina.org/uploadfile/2020/0916/20200916102909484.pdf"
fetch "kic/ass.pdf" "$KIC"
if [ "$LAST_CODE" = "200" ]; then
  pdftotext -layout "$WORK/kic/ass.pdf" "$WORK/kic/ass.txt"
  # pdfinfo 在中文 Windows 上按本地代码页输出时区名，这里只取其中的 ASCII 日期部分
  PDATE="$(pdfinfo "$WORK/kic/ass.pdf" 2>/dev/null | grep -a -i 'CreationDate' \
    | grep -a -o -E '[A-Z][a-z]{2} [A-Z][a-z]{2} +[0-9]+ [0-9:]{8} [0-9]{4}' | head -n 1)"
  {
    echo "## 北京普瑞众创科技有限公司《汽车主动声浪系统 Active Sound System》产品资料（PDF，文件创建时间 $PDATE）"
    echo "地址: $KIC  HTTP $LAST_CODE"
    echo "说明: pdftotext -layout 转文本后的行号；PDF 以图为主，文字只占一小部分。"
    tr -d '\r\f' < "$WORK/kic/ass.txt" | \
    awk 'NR>=14 && NR<=25 || NR>=35 && NR<=42 || NR>=51 && NR<=57 || NR>=62 && NR<=76 || NR>=83 && NR<=97 \
           || NR>=102 && NR<=120 || NR>=124 && NR<=135 || NR>=142 && NR<=157 || NR>=188 && NR<=190 {
           if ($0 ~ /[^[:space:]]/) printf "%4d\t%s\n", NR, $0 }'
    echo
  } >> "$CN"
else
  echo "## KIC 产品资料 — $KIC — HTTP $LAST_CODE（未取到）" >> "$CN"; echo >> "$CN"
fi

AKM="https://www.akm.com/cn/zh-cn/products/audio-voice-dsp/solution/engine-sound-creator"
fetch "akm/page.html" "$AKM"
if [ "$LAST_CODE" = "200" ]; then
  html2txt "$WORK/akm/page.html" "$WORK/akm/page.txt"
  show "旭化成微电子（AKM）「模拟引擎声浪」方案页" "$AKM" "$WORK/akm/page.txt" \
    "AKM模拟引擎声浪技术" "CAN 信息" "V8、V12" >> "$CN"
else
  echo "## AKM 方案页 — $AKM — HTTP $LAST_CODE（未取到）" >> "$CN"; echo >> "$CN"
fi

EVROAR="https://www.evroar.de/zh"
fetch "evroar/page.html" "$EVROAR"
if [ "$LAST_CODE" = "200" ]; then
  html2txt "$WORK/evroar/page.html" "$WORK/evroar/page.txt"
  show "EVRoar（手机 App，中文页）" "$EVROAR" "$WORK/evroar/page.txt" \
    "EVRoar 模拟的是整台机器" "GPS、加速度计" "真实 V8 录音" "S3XY Commander" "通过蓝牙连接车载音响系统" \
    "无需硬件、无需安装" >> "$CN"
else
  echo "## EVRoar — $EVROAR — HTTP $LAST_CODE（未取到）" >> "$CN"; echo >> "$CN"
fi

BAIKE="https://baike.baidu.com/item/%E6%A8%A1%E6%8B%9F%E5%A3%B0%E6%B5%AA/67690780"
fetch "baike/page.html" "$BAIKE" --connect-timeout 10 -m 30
echo "## 百度百科「模拟声浪」— $BAIKE — HTTP $LAST_CODE" >> "$CN"
if [ "$LAST_CODE" = "200" ]; then
  html2txt "$WORK/baike/page.html" "$WORK/baike/page.txt"
  grep -n -F "模拟声浪" "$WORK/baike/page.txt" | cut -c1-600 | head -n 6 >> "$CN"
fi
echo >> "$CN"

# ---- 16. 用 curl 直接抓取，复核子题证据里的引文 ----
RC="$OUT/16_pages_recheck.txt"
{
  echo "# 复核记录：用 curl 直接抓取原文，按固定字符串搜出报告引用的句子（行号为转文本后的行号）"
  echo "抓取时间: $(date '+%Y-%m-%d %H:%M:%S %z')"
  echo
} > "$RC"

# page <标题> <相对路径> <地址> <模式>...
page() {
  local title="$1" rel="$2" url="$3"
  shift 3
  fetch "$rel" "$url" --connect-timeout 10 -m 60
  if [ "$LAST_CODE" = "200" ]; then
    html2txt "$WORK/$rel" "$WORK/${rel%.html}.txt"
    show "$title（HTTP 200）" "$url" "$WORK/${rel%.html}.txt" "$@"
  else
    printf '## %s\n地址: %s\nHTTP %s（本机 curl 没取到，对应内容见 evidence/industry、evidence/methods 的快照）\n\n' \
      "$title" "$url" "$LAST_CODE"
  fi
}

{
  page "BeamNG 官方文档 Engine Sound Tuning" "recheck/beamng.html" \
    "https://documentation.beamng.com/modding/vehicle/sections/sounds/engine_audio/" \
    "two main continuous layers" "soundConfigExhaust is the exhaust-side layer" "fundamentalFrequencyCylinderCount tells" \
    "onLoadGain and offLoadGain" "maxLoadMix and minLoadMix" "eqFundamentalGain" "rpmSmootherInRate" \
    "loadSmootherInRate" "effective break point" "cabinFilterCoef" "Last modified"
  page "arXiv 2606.21521（Doerfler 等，2026）" "recheck/arxiv2606.html" "https://arxiv.org/abs/2606.21521v1" \
    "Engine order enhancement is central" "directly transferable to conventional DSP implementations" \
    "EVx Suite" "Accepted for publication" "Submitted on"
  page "arXiv 2001.04643（Engel 等，DDSP，2020）" "recheck/arxiv2001.html" "https://arxiv.org/abs/2001.04643" \
    "Differentiable Digital Signal Processing (DDSP) library" "Submitted on"
  page "Journal of Vibroengineering（Chen & Zhang，2021）" "recheck/extrica.html" \
    "https://www.extrica.com/article/21920" "concatenating samples" "Hilbert transform" "overlap smoothing"
  page "Vibration Research：What is Order Analysis?" "recheck/vr.html" \
    "https://vibrationresearch.com/blog/what-is-order-analysis/" "900RPM (15Hz)" "second-order vibration" \
    "Order tracking uses resampling"
  REVURL="https://media.gowwise.com/documents/library/CrankcaseAudioREV_Quickstart_Guide_en.pdf"
  fetch "recheck/rev.pdf" "$REVURL"
  if [ "$LAST_CODE" = "200" ]; then
    pdftotext -layout "$WORK/recheck/rev.pdf" "$WORK/recheck/rev.txt"
    show "Crankcase Audio REV 2 Quickstart Guide（PDF，HTTP 200，pdftotext 转文本）" \
      "$REVURL" "$WORK/recheck/rev.txt" \
      "copyrighted" "Cycle Tracking phase" "eighth harmonic" "Octaves" "simulation tab" "multiple harmonics"
  else
    printf '## Crankcase Audio REV 2 Quickstart Guide（PDF）\n地址: %s\nHTTP %s（未取到）\n\n' "$REVURL" "$LAST_CODE"
  fi
  page "Ansys 帮助文档：What Order Analysis Is" "recheck/ansys.html" \
    "https://ansyshelp.ansys.com/public/Views/Secured/corp/v242/en/Sound_SAS_UG/Sound/UG_SAS/what_order_analysis__is_76022.html" \
    "called orders" "order #1"
  page "Acta Acustica（Dupré 等，2023）" "recheck/acta.html" \
    "https://acta-acustica.edpsciences.org/articles/aacus/full_html/2023/01/aacus220112/aacus220112.html" \
    "f0.5" "only the engine speed" "formants helped maintain realism"
  page "Wikipedia：Active sound design" "recheck/wiki_asd.html" "https://en.wikipedia.org/wiki/Active_sound_design" \
    "Volkswagen's Soundaktor" "Controller Area Network bus" "Helmholtz resonator"
  page "Wikipedia：Electric vehicle warning sounds" "recheck/wiki_ev.html" \
    "https://en.wikipedia.org/wiki/Electric_vehicle_warning_sounds" "56 dBA" "Nissan" "HALOsonic"
  page "Crankcase Audio 官网" "recheck/crankcase.html" "https://www.crankcaseaudio.com" \
    "frequency domain" "loopless"
  page "Global Automotive Regulations：UN R138 Quiet Road Transport Vehicles" "recheck/gar_r138.html" \
    "https://globalautoregs.com/rules/205-quiet-road-transport-vehicles" \
    "audible vehicle alerting system" "series of amendments" "62 contracting" "8 revision"
} >> "$RC"

# itunes_json <相对路径> <地址> <短语>...：Apple 的查询接口返回 JSON，不走 html2text，
# 直接取出各条目的字段和描述里含指定短语的句子，结果写到标准输出
itunes_json() {
  local rel="$1" url="$2"
  shift 2
  fetch "$rel" "$url"
  if [ "$LAST_CODE" != "200" ]; then
    printf '## Apple iTunes 接口\n地址: %s\nHTTP %s（未取到）\n\n' "$url" "$LAST_CODE"
    return
  fi
  echo "## Apple iTunes 接口（HTTP 200，JSON）"
  echo "地址: $url"
  "$PY" -I - "$WORK/$rel" "$@" <<'PY'
import json, sys
sys.stdout.reconfigure(encoding="utf-8", newline="\n")  # Windows 管道默认按本地代码页输出
data = json.load(open(sys.argv[1], encoding="utf-8"))
print("resultCount:", data.get("resultCount"))
for r in data.get("results", []):
    for key in ("trackId", "trackName", "sellerName", "version", "currentVersionReleaseDate"):
        print(f"{key}: {r.get(key)}")
    desc = (r.get("description") or "").replace("\n", " ")
    for phrase in sys.argv[2:]:
        i = desc.find(phrase)
        print(f"[{phrase}] " + (desc[i:i + 170] if i >= 0 else "MISSING"))
    print()
PY
  echo
}

{
  itunes_json "recheck/itunes_lookup_6787443044.json" "https://itunes.apple.com/lookup?id=6787443044" \
    "Every sound is made live" "Per-cylinder firing" "28 engine sounds" "H-pattern shifter" "Straight-pipe mode"
  itunes_json "recheck/itunes_search_revheadz.json" \
    "https://itunes.apple.com/search?term=RevHeadz+engine+sounds&entity=software&limit=5" \
    "sonic models of real engine sounds" "real-time audio synthesis" "engine sound synthesis technology" \
    "RevHeadz puts you in control"
} >> "$RC"

# Google Patents 在本机网络连不上，只登记尝试结果
for p in US5635903A/en CN117577127A/zh CN108621931A/zh CN109532654A/zh CN116279112B/zh CN112259067A/zh; do
  fetch "patents/${p%%/*}.html" "https://patents.google.com/patent/$p" --connect-timeout 10 -m 30
done
{
  echo "## Google Patents（本机 curl 连接超时，状态见 00_manifest.txt）"
  echo "前四篇的原文片段是调研当时用网页阅读工具存下的，见 evidence/industry/01~04；"
  echo "CN116279112B、CN112259067A 两篇没能打开，报告中记为未核实。"
} >> "$RC"

echo "证据已写入: $OUT"
