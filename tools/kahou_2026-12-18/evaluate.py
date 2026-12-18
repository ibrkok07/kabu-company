"""成績の集計と判定(定義は defs.py)。使い方: python3 -I evaluate.py → out/eval.txt, out/results.json"""
import os, sys, json, random, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); sys.path.insert(0, HERE)
from defs import *
SUF = "_a1" if os.environ.get("A1") else ""
S = json.load(open(os.path.join(OUT, f"samples{SUF}.json")))["outs"]
ROBUST = os.environ.get("ROBUST")   # "trim" = 差の上下5%を除いた平均 / "median" = 差の中央値(どちらも参考 A2)
def agg(v):
    if not v: return None
    if ROBUST == "median": return st.median(v)
    if ROBUST == "trim":
        v = sorted(v); k = int(len(v) * 0.05); return sum(v[k:len(v) - k]) / len(v[k:len(v) - k])
    return sum(v) / len(v)
L = []; RES = {}
def p(*a): s = " ".join(str(x) for x in a); print(s); L.append(s)
def f(x, d=2): return "—" if x is None else f"{x:+.{d}f}"
def mean(a): return sum(a) / len(a) if a else None
def boot(ev, H, seed=SEED):
    ms = sorted({e["t"][:7] for e in ev});
    if not ms: return None, None
    y0, m0 = int(ms[0][:4]), int(ms[0][5:]); y1, m1 = int(ms[-1][:4]), int(ms[-1][5:])
    allm = []; y, m = y0, m0
    while (y, m) <= (y1, m1): allm.append(f"{y:04d}-{m:02d}"); m += 1; y += m > 12; m = m - 12 if m > 12 else m
    by = {}
    for e in ev: by.setdefault(e["t"][:7], []).append(e["nmean"] - e["x"])
    Lb = BLOCK_M[H]; starts = list(range(max(1, len(allm) - Lb + 1))); nb = -(-len(allm) // Lb)
    rng = random.Random(seed); out = []
    for _ in range(NBOOT):
        v = []
        for _ in range(nb):
            s0 = rng.choice(starts)
            for mm in allm[s0:s0 + Lb]: v += by.get(mm, [])
        if v: out.append(agg(v))
    out.sort(); return out[int(0.025 * len(out))], out[int(0.975 * len(out)) - 1]
def summary(ev, H):
    d = [e["nmean"] - e["x"] for e in ev]
    return dict(n=len(ev), codes=len({e["code"] for e in ev}), diff=agg(d), dmean=mean([e["x"] for e in ev]), nmean=mean([e["nmean"] for e in ev]),
                dmed=st.median([e["x"] for e in ev]) if ev else None, nmed=mean([e["nmed"] for e in ev]),
                dwin=mean([1.0 if e["x"] > 0 else 0.0 for e in ev]), nwin=mean([e["nwin"] for e in ev]),
                dbig=mean([1.0 if e["x"] <= BIGDROP[H] else 0.0 for e in ev]), nbig=mean([e["nbig"] for e in ev]),
                gap=mean([e["gap"] for e in ev if e["gap"] is not None]))
for vn, byH in S.items():
    p(f"===== {vn} ====="); RES[vn] = {}
    for H in HS:
        o = byH[str(H)]; ev = o["ev"]
        A = summary(ev, H); B1 = summary([e for e in ev if e["t"] < SPLIT], H); B2 = summary([e for e in ev if e["t"] >= SPLIT], H)
        lo, hi = boot(ev, H)
        lo1, hi1 = boot([e for e in ev if e["t"] < SPLIT], H); lo2, hi2 = boot([e for e in ev if e["t"] >= SPLIT], H)
        v = verdict(A["diff"] or 0, lo or 0, hi or 0, B1["diff"] or 0, B2["diff"] or 0, A["n"], o["n_ctrl_codes"], A["codes"], o["n_ctrl_codes"]) if A["n"] else "まだ分からない"
        if A["n"] and (B1["n"] < 20 or B2["n"] < 20): v += "(注:片方の期間が20件未満)"
        RES[vn][H] = dict(all=A, build=B1, confirm=B2, ci=(lo, hi), ci_build=(lo1, hi1), ci_confirm=(lo2, hi2), verdict=v, reason=o["reason"], n_ctrl_codes=o["n_ctrl_codes"], n_ctrl_samples=o["n_ctrl_samples"])
        p(f"-- {H}営業日  判定: {v}")
        for nm, X, ci in (("全体", A, (lo, hi)), ("作る期間", B1, (lo1, hi1)), ("確かめる期間", B2, (lo2, hi2))):
            if not X["n"]: p(f"  {nm}: 件数0"); continue
            p(f"  {nm}: 件{X['n']}(銘柄{X['codes']}) 差(N−D) {f(X['diff'])}pt 95%の幅 {f(ci[0])}〜{f(ci[1])} | 下方修正 平均{f(X['dmean'])}% 中央{f(X['dmed'])}% 勝率{X['dwin']*100:.0f}% 大きく下げ{X['dbig']*100:.1f}% | 比べる会社 平均{f(X['nmean'])}% 中央{f(X['nmed'])}% 勝率{X['nwin']*100:.0f}% 大きく下げ{X['nbig']*100:.1f}% | 発表翌朝の窓(参考) {f(X['gap'])}%")
        p(f"  比べる会社 のべ{o['n_ctrl_samples']}件・{o['n_ctrl_codes']}銘柄  使わなかった件: {o['reason']}")
TAG = SUF + ("_" + ROBUST if ROBUST else "")
json.dump(RES, open(os.path.join(OUT, f"results{TAG}.json"), "w"), ensure_ascii=False, indent=1)
open(os.path.join(OUT, f"eval{TAG}.txt"), "w").write("\n".join(L) + "\n")
