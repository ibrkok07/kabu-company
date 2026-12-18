#!/bin/bash
# 英字を含むコード(例 155A)は kabutore.biz では小文字のURL(155a)でだけ開ける。fetch_prices.sh で取れなかった英字コードを小文字のURLで取り直す。3秒あける。
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$HERE/out/kt
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
for c in $(grep '[A-Z]' "$1"); do
  [ -s "$OUT/$c.html.gz" ] && continue
  lc=$(echo $c | tr 'A-Z' 'a-z')
  curl -s -m 40 -A "$UA" "https://kabutore.biz/genzaikabuka/$lc.html?d=20261218" -o "$OUT/_p.html"; sleep 3
  n=$(grep -c 'date.push' "$OUT/_p.html"); [ "$n" -gt 0 ] && gzip -c "$OUT/_p.html" > "$OUT/$c.html.gz"
  echo "$(date -u +%FT%TZ) $c(小文字URL) 本数=$n" >> $HERE/out/fetch_prices_log.txt
done
