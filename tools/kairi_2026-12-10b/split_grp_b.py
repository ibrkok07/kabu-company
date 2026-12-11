"""後から加えた確かめ(判定には使わない)。H1〜H3 を「元の72銘柄」と「くじ引きで足した銘柄」に分ける。
使い方: python3 split_grp_b.py out/new.json > out/split_grp_b.txt"""
import sys, os, json, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from defs_b import HYP
S = json.load(open(sys.argv[1]))["samples"]
for name, fa, fb in HYP:
    for lab, cond in (("元の72銘柄", lambda s: s["grp"] != "追加"), ("足した銘柄", lambda s: s["grp"] == "追加")):
        X = [s for s in S if cond(s)]
        for h in (20, 60):
            a = [s[f"x{h}"] for s in X if fa(s) and f"x{h}" in s]; b = [s[f"x{h}"] for s in X if fb(s) and f"x{h}" in s]
            na = len({s["code"] for s in X if fa(s) and f"x{h}" in s})
            print(f"{name} {lab} {h}日後: 調べる側 {len(a)}件・{na}銘柄 平均{st.mean(a) if a else float('nan'):+.2f}% / ふつう 平均{st.mean(b):+.2f}% → 差 {(st.mean(a) - st.mean(b)) if a else float('nan'):+.2f}pt")
