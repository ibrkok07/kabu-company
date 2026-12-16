#!/bin/bash
# Yahoo!ファイナンス時系列ページ(日足)をページごとに保存する。2026-12-16 チャート研究室
# 1リクエストごとに3秒以上あける。開始から6300秒(1時間45分)で自分で止まる。保存済みのページはとばすので、もう一度動かせば続きから。
# 「現在表示できません」なら180秒待って取り直す(最大8回)。最後のページまで取れた区間には .done を付ける。
# 使い方: bash fetch.sh 保存先 コード...
OUT=$1; shift; mkdir -p "$OUT"
HERE=$(cd "$(dirname "$0")" && pwd)
PARSE="$HERE/../v4an_2026-12-08/parse_yahoo.py"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
START=$(date +%s); LIMIT=${LIMIT:-6300}
RANGES="20150601-20201231 20210101-20261216"
echo "開始 $(date -u +%FT%TZ)"
for c in "$@"; do
  for rg in $RANGES; do
    FROM=${rg%-*}; TO=${rg#*-}; key="${c}_${rg}"
    [ -e "$OUT/$key.done" ] && continue
    p=1
    while :; do
      if [ $(( $(date +%s) - START )) -ge $LIMIT ]; then echo "時間切れで停止 $(date -u +%FT%TZ) ($key p=$p)"; exit 3; fi
      f="$OUT/${key}_p$(printf %03d $p).csv"
      if [ ! -s "$f.ok" ]; then
        try=0
        while :; do
          curl -s -m 40 -A "$UA" "https://finance.yahoo.co.jp/quote/$c.T/history?from=$FROM&to=$TO&timeFrame=d&page=$p" -o "$OUT/_page.html"
          sleep ${WAIT:-3}
          if grep -q '現在表示できません' "$OUT/_page.html"; then
            try=$((try+1)); echo "  $key p=$p 表示できません(再試行$try)"; [ $try -ge 8 ] && { echo "あきらめ $key p=$p"; break 2; }; sleep 180; continue
          fi
          break
        done
        python3 -I "$PARSE" "$OUT/_page.html" "$c" > "$f" 2> "$f.ok"
      fi
      r=$(cat "$f.ok")
      case "$r" in
        hasNext=True*) p=$((p+1));;
        hasNext=False*) echo "$key pages=$p $(date -u +%T)"; touch "$OUT/$key.done"; break;;
        *) echo "読めない $key p=$p: $r"; rm -f "$f.ok"; break;;
      esac
      [ $p -gt 120 ] && { echo "ページ数が多すぎ $key"; break; }
    done
  done
done
echo "終了 $(date -u +%FT%TZ)"
