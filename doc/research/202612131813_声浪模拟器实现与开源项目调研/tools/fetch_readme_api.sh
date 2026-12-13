#!/usr/bin/env bash
# 逐个抓取 GitHub 仓库的 README 原文。raw.githubusercontent.com 在本机网络超时，改走 REST API
# 的 readme 端点（未认证核心限额 60 次/小时，每个仓库 1 次）。仓库全名从标准输入逐行读入。
# 用法: printf '%s\n' owner/repo ... | fetch_readme_api.sh <输出目录>
set -uo pipefail
OUT="${1:?usage: fetch_readme_api.sh <out dir>}"
mkdir -p "$OUT"
while IFS= read -r repo; do
  [ -z "$repo" ] && continue
  dst="$OUT/${repo//\//__}.md"
  tmp="$dst.http"
  code="$(curl -sS -L -m 60 -H 'Accept: application/vnd.github.raw' -o "$tmp" -w '%{http_code}' \
    "https://api.github.com/repos/${repo}/readme" 2>/dev/null)"
  printf '%s\t%s\n' "$code" "$repo"
  if [ "$code" = "200" ]; then
    { echo "## source: https://github.com/${repo} (REST API readme, HTTP ${code}, fetched $(date '+%Y-%m-%d %H:%M:%S %z'))"; echo
      cat "$tmp"; } > "$dst"
  fi
  rm -f "$tmp"
  sleep 1
done
