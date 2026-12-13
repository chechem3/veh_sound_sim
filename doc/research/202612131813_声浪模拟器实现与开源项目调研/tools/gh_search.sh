#!/usr/bin/env bash
# GitHub 仓库搜索（未认证 REST API：搜索限额 10 次/分钟，查询词从标准输入逐行读入）
# 用法: printf '%s\n' "query1" "query2" | gh_search.sh <输出目录>
set -uo pipefail
OUT="${1:?usage: gh_search.sh <out dir> [间隔秒数, 默认 13]}"
SLEEP="${2:-13}"
mkdir -p "$OUT"
i=0
while IFS= read -r q; do
  [ -z "$q" ] && continue
  i=$((i+1))
  f="$OUT/search_$(printf '%02d' "$i").json"
  enc="$(python -I -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))' "$q")"
  url="https://api.github.com/search/repositories?q=${enc}&sort=stars&order=desc&per_page=50"
  code="$(curl -sS -L -m 60 -H 'Accept: application/vnd.github+json' -o "$f" -w '%{http_code}' "$url" 2>/dev/null)"
  printf '%02d\t%s\t%s\n' "$i" "$code" "$q"
  sleep "$SLEEP"
done
