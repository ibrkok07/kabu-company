#!/bin/bash
# kabutore.biz の日足(372本)を1銘柄1リクエストで取得。間隔1.5秒。
# 使い方: bash fetch.sh 出力先ディレクトリ コード...
OUT=$1; shift; mkdir -p "$OUT"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
for c in "$@"; do
  [ -s "$OUT/$c.html" ] && continue
  curl -s -m 30 -A "$UA" "https://kabutore.biz/genzaikabuka/$c.html?d=20261208" -o "$OUT/$c.html"
  echo "$c $(grep -c 'date.push' "$OUT/$c.html")"
  sleep 1.5
done
