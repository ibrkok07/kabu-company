#!/bin/bash
# Yahoo!ファイナンス(finance.yahoo.co.jp)の時系列ページを、期間指定+ページ送りで取得する。
# 1ページ20営業日。1リクエストごとに WAIT 秒(既定3秒)空ける。
# 「現在表示できません」のページ(アクセスが多すぎるときに返る)が来たら、RETRY_WAIT 秒(既定180秒)待って同じページを取り直す(最大8回)。
# 途中で止まっても続きから再開できる(最後のページまで取れた銘柄だけ完了印 .done を付ける)。
# 使い方: bash fetch_yahoo.sh 保存先ディレクトリ 開始YYYYMMDD 終了YYYYMMDD コード...
OUT=$1; FROM=$2; TO=$3; shift 3; mkdir -p "$OUT"
HERE=$(cd "$(dirname "$0")" && pwd)
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
for c in "$@"; do
  [ -e "$OUT/$c.done" ] && continue
  : > "$OUT/$c.csv"; p=1; tot=0; ok=0
  while :; do
    try=0
    while :; do
      curl -s -m 40 -A "$UA" "https://finance.yahoo.co.jp/quote/$c.T/history?from=$FROM&to=$TO&timeFrame=d&page=$p" -o "$OUT/_page.html"
      sleep ${WAIT:-3}
      if grep -q '現在表示できません' "$OUT/_page.html"; then
        try=$((try+1)); echo "  $c p=$p 表示できません(再試行$try)"; [ $try -ge 8 ] && break 2; sleep ${RETRY_WAIT:-180}; continue
      fi
      break
    done
    r=$(python3 -I "$HERE/parse_yahoo.py" "$OUT/_page.html" "$c" 2>&1 >>"$OUT/$c.csv")
    n=$(echo "$r" | awk '{print $2}'); tot=$((tot+${n:-0}))
    case "$r" in hasNext=True*) p=$((p+1));; hasNext=False*) ok=1; break;; *) break;; esac
    [ $p -gt 80 ] && break
  done
  echo "$c pages=$p rows=$tot ok=$ok"; [ $ok = 1 ] && touch "$OUT/$c.done"
done
