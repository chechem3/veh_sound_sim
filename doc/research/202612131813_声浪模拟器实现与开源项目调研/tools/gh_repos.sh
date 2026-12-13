#!/usr/bin/env bash
# 逐个读取 GitHub 仓库元数据（未认证 REST API：核心限额 60 次/小时）。仓库名从标准输入逐行读入。
# 用法: printf '%s\n' owner/repo ... | gh_repos.sh <输出目录>
set -uo pipefail
OUT="${1:?usage: gh_repos.sh <out dir>}"
mkdir -p "$OUT"
while IFS= read -r r; do
  [ -z "$r" ] && continue
  f="$OUT/${r//\//__}.json"
  enc="$(python -I -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1], safe="/"))' "$r")"
  code="$(curl -sS -L -m 60 -H 'Accept: application/vnd.github+json' -o "$f" -w '%{http_code}' "https://api.github.com/repos/${enc}" 2>/dev/null)"
  printf '%s\t%s\n' "$code" "$r"
  sleep 1
done
