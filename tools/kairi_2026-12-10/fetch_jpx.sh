#!/bin/bash
# 東証「上場会社検索」(www2.jpx.co.jp、英語版)から、プライム・スタンダード・グロースの全上場銘柄の
# コード・名前・市場区分・業種(東証33業種の英語名)を取る。1リクエストごとに3秒空ける。
# 使い方: bash fetch_jpx.sh 保存先ディレクトリ
OUT=$1; mkdir -p "$OUT"; CJ="$OUT/cookie.txt"; U=https://www2.jpx.co.jp/tseHpFront
for seg in 011 012 013; do
  rm -f "$CJ"
  curl -s -c "$CJ" -b "$CJ" -o "$OUT/_top.html" "$U/JJK020010Action.do"; sleep 3
  curl -s -c "$CJ" -b "$CJ" -o "$OUT/jpx_${seg}_1.html" -X POST "$U/JJK020010Action.do" \
       --data "ListShow=ListShow&sniMtGmnId=&dspSsuPd=200&mgrMiTxtBx=&eqMgrCd=&szkbuChkbx=$seg"; sleep 3
  tot=$(grep -o 'souKnsu" value="[0-9]*' "$OUT/jpx_${seg}_1.html" | grep -o '[0-9]*$' | head -1)
  pages=$(( (tot + 199) / 200 )); echo "seg=$seg total=$tot pages=$pages"
  for p in $(seq 2 $pages); do
    curl -s -c "$CJ" -b "$CJ" -o "$OUT/jpx_${seg}_$p.html" -X POST "$U/JJK020030Action.do" \
      --data "Transition=Transition&lstDspPg=$p&dspGs=200&souKnsu=$tot&sniMtGmnId=JJK020010&dspJnKbn=0&dspJnKmkNo=0&mgrCd=&jjHisiFlg=1"; sleep 3
  done
done
