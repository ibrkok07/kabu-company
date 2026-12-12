"""集計(方法は defs.py で先に固定)。使い方: python3 -I evaluate.py [samples.json] > out/eval.txt(out/results.json も作る)
オプション環境変数 DROP_DEMISS=1 で、有利子負債倍率が「－」の件を除いた確かめ。"""
import sys, os, json, random, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from defs import *
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "samples.json")
S = json.load(open(P))["samples"]
if os.environ.get("DROP_DEMISS"): S = [s for s in S if not s["de_missing"]]
D = sorted({s["date"] for s in S}); MID = D[len(D) // 2]
for s in S: s["half"] = 1 if s["date"] < MID else 2

def thin(X, h):
    by = collections.defaultdict(list)
    for s in X: by[s["code"]].append(s)
    out = []
    for Z in by.values():
        last = -10**9
        for s in sorted(Z, key=lambda s: s["di"]):
            if s["di"] - last >= MONTHS[h]: out.append(s); last = s["di"]
    return out
def stats(X, h):
    X = [s for s in X if f"x{h}" in s]
    if not X: return dict(n=0, stocks=0, tn=0, mean=float("nan"), med=float("nan"), win=float("nan"))
    v = [s[f"x{h}"] for s in X]
    return dict(n=len(v), mean=st.mean(v), med=st.median(v), win=sum(x > 0 for x in v) / len(v) * 100,
                stocks=len({s["code"] for s in X}), tn=len(thin(X, h)))
def fmt(d):
    return "0件" if not d["n"] else f"{d['n']}件({d['stocks']}銘柄・間引き{d['tn']}) 平均{d['mean']:+.2f}% 中央{d['med']:+.2f}% 勝率{d['win']:.0f}%"
def boot(X, h, fa, fb, reps=2000):
    dates = sorted({s["date"] for s in X if f"x{h}" in s}); di = {d: k for k, d in enumerate(dates)}
    acc = [[0.0, 0, 0.0, 0] for _ in dates]
    for s in X:
        if f"x{h}" not in s: continue
        a = acc[di[s["date"]]]
        if fa(s): a[0] += s[f"x{h}"]; a[1] += 1
        if fb(s): a[2] += s[f"x{h}"]; a[3] += 1
    n = len(dates); b = MONTHS[h]; rng = random.Random(1); out = []
    for _ in range(reps):
        sa = ca = sb = cb = 0; k = 0
        while k < n:
            j = rng.randrange(0, n - b + 1)
            for a in acc[j:j+b]: sa += a[0]; ca += a[1]; sb += a[2]; cb += a[3]
            k += b
        if ca and cb: out.append(sa / ca - sb / cb)
    out.sort()
    if len(out) < 100: return float("nan"), float("nan")
    return out[int(len(out) * .025)], out[int(len(out) * .975) - 1]
def mean(X, h): 
    v = [s[f"x{h}"] for s in X if f"x{h}" in s]; return st.mean(v) if v else float("nan")

RES = {}
print(f"件数 {len(S)}  銘柄 {len({s['code'] for s in S})}  評価月 {D[0]}〜{D[-1]}({len(D)}か月) 前半/後半の境 {MID}")
print("\n== 指標ごとのグループ(全件) ==")
for key, lab in (("ga", "a 現金等÷時価総額"), ("gb", "b ネットキャッシュ÷時価総額"), ("gc", "c (現金−負債の合計)÷時価総額")):
    print(f"\n-- {lab}")
    for g in ("高", "中", "低"):
        X = [s for s in S if s[key] == g]
        if not X: continue
        print(f"  {g}: " + " | ".join(f"{MONTHS[h]}か月 " + fmt(stats(X, h)) for h in HS))
print("\n== ネットキャッシュ(b)の段 × 黒字・赤字 ==")
for g in ("高", "中", "低"):
    for pf in ("①", "②", "他"):
        X = [s for s in S if s["gb"] == g and s["pf"] == pf]
        if X: print(f"  b{g}×{pf}: " + " | ".join(f"{MONTHS[h]}か月 " + fmt(stats(X, h)) for h in HS))
print("\n== 仮説の判定(主な判定は1か月・3か月。6か月は参考) ==")
for name, fa, fb in HYP:
    for h in HS:
        A = [s for s in S if fa(s) and f"x{h}" in s]; B = [s for s in S if fb(s) and f"x{h}" in s]
        sa, sb = stats(A, h), stats(B, h)
        if not sa["n"] or not sb["n"]:
            print(f"{name} {MONTHS[h]}か月: 件数なし"); continue
        diff = sa["mean"] - sb["mean"]; lo, hi = boot(S, h, fa, fb)
        h1 = mean([s for s in A if s["half"] == 1], h) - mean([s for s in B if s["half"] == 1], h)
        h2 = mean([s for s in A if s["half"] == 2], h) - mean([s for s in B if s["half"] == 2], h)
        v = verdict(diff, lo, hi, h1, h2, sa["tn"], sb["tn"], sa["stocks"], sb["stocks"])
        if h not in MAIN_H: v = "(参考)" + v
        RES[f"{name}|{h}"] = dict(diff=diff, lo=lo, hi=hi, h1=h1, h2=h2, a=sa, b=sb, verdict=v)
        print(f"\n{name}  {MONTHS[h]}か月後\n  調べる側: {fmt(sa)}\n  ふつう  : {fmt(sb)}\n  差 {diff:+.2f}pt (95%の幅 {lo:+.2f}〜{hi:+.2f}) 前半 {h1:+.2f} / 後半 {h2:+.2f} → {v}")
json.dump(RES, open(os.path.join(HERE, "out", "results" + ("_dropde" if os.environ.get("DROP_DEMISS") else "") + ".json"), "w"), ensure_ascii=False, indent=1, default=str)
