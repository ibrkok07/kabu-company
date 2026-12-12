"""確かめ(判定には使わない。計画 8 で先に決めたもの)。使い方: python3 -I robust.py > out/robust.txt"""
import sys, os, json, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from defs import *
S = json.load(open(os.path.join(HERE, "out", "samples.json")))["samples"]
def m(X, h):
    v = [s[f"x{h}"] for s in X if f"x{h}" in s]
    return (st.mean(v) if v else float("nan")), len(v), len({s["code"] for s in X if f"x{h}" in s})
def line(lab, X, h=60):
    a, n, k = m(X, h); return f"{lab}: 平均{a:+.2f}%({n}件・{k}銘柄)"
G = {"K1 b高×①": lambda s: s["gb"] == "高" and s["pf"] == "①", "K2 b高×②": lambda s: s["gb"] == "高" and s["pf"] == "②",
     "b高×その他": lambda s: s["gb"] == "高" and s["pf"] == "他", "K3 a高": lambda s: s["ga"] == "高", "K4 b中": lambda s: s["gb"] == "中",
     "K5 c高": lambda s: s["gc"] == "高", "ふつう b低": lambda s: s["gb"] == "低", "ふつう b低×①": lambda s: s["gb"] == "低" and s["pf"] == "①"}
for h in HS:
    print(f"\n===== {MONTHS[h]}か月後 =====")
    print("-- 市場区分(2026年12月時点)別")
    for name, f in G.items():
        print("  " + " / ".join(line(f"{name} {mk}", [s for s in S if f(s) and s["market"] == mk], h) for mk in ("Prime", "Standard", "Growth")))
    print("-- 時価総額(評価月)100億円未満/以上")
    for name, f in G.items():
        print("  " + " / ".join(line(f"{name} {lab}", [s for s in S if f(s) and c(s)], h) for lab, c in (("100億未満", lambda s: s["mcap_oku"] < 100), ("100億以上", lambda s: s["mcap_oku"] >= 100))))
    print("-- ②を「現金等が前の期より減った」で数えた版(赤字かつ現金減少。前の期がない件は入らない)")
    X = [s for s in S if s["gb"] == "高" and s["op"] is not None and s["op"] < 0 and s["cashdown"] is True]
    print("  " + line("b高×赤字×現金等減少", X, h))
    print("-- ①と②の直接比較: " + line("b高×①", [s for s in S if G["K1 b高×①"](s)], h) + " / " + line("b高×②", [s for s in S if G["K2 b高×②"](s)], h))
    print("-- 有利子負債倍率『－』の件を除く")
    for name in ("K1 b高×①", "K2 b高×②", "ふつう b低"):
        print("  " + line(name, [s for s in S if G[name](s) and not s["de_missing"]], h))
    print("-- 1銘柄ずつ抜いたときの (調べる側 − ふつう b低) の幅")
    base = m([s for s in S if G["ふつう b低"](s)], h)[0]
    for name in ("K1 b高×①", "K2 b高×②", "K3 a高"):
        X = [s for s in S if G[name](s) and f"x{h}" in s]; cs = sorted({s["code"] for s in X})
        if len(cs) < 2: print(f"  {name}: 銘柄が少ない"); continue
        ds = [st.mean([s[f'x{h}'] for s in X if s["code"] != c]) - base for c in cs]
        bc = collections.Counter(s["code"] for s in X).most_common(3)
        per = st.mean(st.mean([s[f'x{h}'] for s in X if s["code"] == c]) for c in cs) - base
        print(f"  {name}: {min(ds):+.2f}〜{max(ds):+.2f}pt、銘柄ごとに平均してから平均 {per:+.2f}pt、件数の多い銘柄 {bc}")
    print("-- 生き残りの偏り: 調べる側の何%が全損(−100%)なら差が消えるか = 差 ÷ (調べる側の平均+100)")
    for name in ("K1 b高×①", "K2 b高×②", "K3 a高", "K4 b中", "K5 c高"):
        a = m([s for s in S if G[name](s)], h)[0]; d = a - base
        print(f"  {name}: 差 {d:+.2f}pt → " + (f"{d/(a+100)*100:.1f}%" if d > 0 else "差がプラスでないので該当なし"))
print("\n===== 時期のかたより(3か月後がある件の評価月の数) =====")
for name in ("K1 b高×①", "K2 b高×②"):
    c = collections.Counter(s["date"][:4] for s in S if G[name](s) and "x60" in s); print(f"  {name}: {dict(sorted(c.items()))}")
print("\n===== 業種(2026年12月時点、件数の多い順)=====")
for name in ("K1 b高×①", "K2 b高×②"):
    c = collections.Counter(s["ind"] for s in S if G[name](s)); print(f"  {name}: {c.most_common(8)}")
print("\n===== ②の銘柄一覧(b高×②、評価月の数) =====")
c = collections.Counter(s["code"] for s in S if G["K2 b高×②"](s)); print(" ", sorted(c.items()))
