#!/bin/bash
# kabutore.biz の日足(最新372本)を1銘柄1リクエストで取る。3秒あける。取れたページは out/kt/コード.html.gz
# 使い方: bash fetch_prices.sh コード一覧ファイル
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$HERE/out/kt; mkdir -p "$OUT"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
echo "開始 $(date -u +%FT%TZ)" >> $HERE/out/fetch_prices_log.txt
for c in $(cat "$1"); do
  [ -s "$OUT/$c.html.gz" ] && continue
  for try in 1 2 3; do
    curl -s -m 40 -A "$UA" "https://kabutore.biz/genzaikabuka/$c.html?d=20261218" -o "$OUT/_p.html"; sleep 3
    n=$(grep -c 'date.push' "$OUT/_p.html"); [ "$n" -gt 0 ] && break; grep -q "ページが見つかりません" "$OUT/_p.html" && { n="0(ページなし)"; break; }; sleep 30
  done
  if [ "${n%%(*}" -gt 0 ] 2>/dev/null; then gzip -c "$OUT/_p.html" > "$OUT/$c.html.gz"; fi
  echo "$(date -u +%FT%TZ) $c 本数=$n" >> $HERE/out/fetch_prices_log.txt
done
echo "終了 $(date -u +%FT%TZ)" >> $HERE/out/fetch_prices_log.txt
