"""取得した Yahoo の日足(完了した銘柄のみ、分割調整後)を1つの CSV にまとめて残す。
使い方: python3 export_prices.py out/prices_yahoo_20210401_20250930.csv.gz"""
import sys,os,gzip; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from data import load_yahoo; import universe_long as U
with gzip.open(sys.argv[1],"wt",encoding="utf-8") as f:
    f.write("# 出典 https://finance.yahoo.co.jp/quote/コード.T/history (期間 2021-04-01〜2025-09-30、日足、ページ送り) 取得 2026-12-08。分割調整後\ncode,date,open,close,high,low,volume\n")
    for c in ["1306"]+list(U.groups()):
        for r in load_yahoo(c): f.write(c+","+",".join(f"{x:.4f}" if isinstance(x,float) else x for x in r)+"\n")
