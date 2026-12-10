"""足した40銘柄の Yahoo 日足(最後のページまで取れた銘柄だけ、分割調整後)を1つの CSV にまとめて残す。
使い方: python3 export_added.py 取得ディレクトリ out/prices_yahoo_added_20210401_20250930.csv.gz"""
import sys, os, gzip
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "v4an_2026-12-08"))
from data import load_yahoo
codes = open(os.path.join(HERE, "out", "added_codes.txt")).read().split("\n")[1].split()
ok, ng = [], []
with gzip.open(sys.argv[2], "wt", encoding="utf-8") as f:
    f.write("# 出典 https://finance.yahoo.co.jp/quote/コード.T/history (期間 2021-04-01〜2025-09-30、日足、ページ送り) 取得 2026-12-10。分割調整後\ncode,date,open,close,high,low,volume\n")
    for c in codes:
        R = load_yahoo(c, sys.argv[1])
        if not R: ng.append(c); continue
        ok.append(c)
        for r in R: f.write(c + "," + ",".join(f"{x:.4f}" if isinstance(x, float) else x for x in r) + "\n")
print("書き出し", len(ok), "銘柄 / 取れなかった", ng)
