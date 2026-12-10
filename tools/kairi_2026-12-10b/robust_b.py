"""後から加えた確かめ(判定には使わない)。1銘柄ずつ抜く・件数の多い銘柄を抜く、と大きな値動きの日の一覧(30%超)。
使い方: python3 robust_b.py out/new.json 取得ディレクトリ > out/robust_b.txt"""
import sys, os, json, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "v4an_2026-12-08"))
from defs_b import HYP
from data import load_yahoo
S = json.load(open(sys.argv[1]))["samples"]
def m(X, h): 
    v = [s[f"x{h}"] for s in X if f"x{h}" in s]; return st.mean(v) if v else float("nan")
for name, fa, fb in HYP:
    for h in (20, 60):
        codes = sorted({s["code"] for s in S if fa(s)})
        ds = []
        for c in codes:
            X = [s for s in S if s["code"] != c]
            ds.append((round(m([s for s in X if fa(s)], h) - m([s for s in X if fb(s)], h), 2), c))
        print(f"{name} {h}日後 1銘柄ずつ抜いた差: 最小 {min(ds)} 最大 {max(ds)}")
print("\n# 日次騰落率の絶対値が30%を超えた日(調整後、新しい期間、使った銘柄)")
for c in sorted({s['code'] for s in S}) + ["1306"]:
    R = load_yahoo(c, sys.argv[2]); C = [r[2] for r in R]
    for k in range(1, len(C)):
        if abs(C[k] / C[k-1] - 1) > 0.30: print(c, R[k-1][0], "→", R[k][0], f"{C[k-1]:.1f}→{C[k]:.1f} {C[k]/C[k-1]-1:+.1%}")
print("(以上)")
