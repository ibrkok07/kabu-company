"""判定(方法は defs.py で先に固定)。使い方: python3 -I evaluate.py > out/eval.txt(out/results.json も作る)"""
import sys, os, json, random, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); sys.path.insert(0, HERE)
from defs import *
def thin(X, h):
    by = collections.defaultdict(list)
    for s in X: by[s["code"]].append(s)
    out = []
    for Z in by.values():
        last = -10**9
        for s in sorted(Z, key=lambda s: s["di"]):
            if s["di"] - last >= MONTHS[h]: out.append(s); last = s["di"]
    return out
def val(s, h, kind):
    x = s[f"x{h}"]
    return x if kind == "mean" else (100.0 if x <= BIGDROP[h] else 0.0)
def stats(X, h, kind="mean"):
    X = [s for s in X if f"x{h}" in s]
    if not X: return dict(n=0, stocks=0, tn=0, mean=float("nan"), med=float("nan"), win=float("nan"), big=float("nan"))
    v = [s[f"x{h}"] for s in X]
    return dict(n=len(v), mean=st.mean(v), med=st.median(v), win=sum(x > 0 for x in v) / len(v) * 100,
                big=sum(x <= BIGDROP[h] for x in v) / len(v) * 100, stocks=len({s["code"] for s in X}), tn=len(thin(X, h)))
def fmt(d, h):
    return "0件" if not d["n"] else f"{d['n']}件({d['stocks']}銘柄・間引き{d['tn']}) 平均{d['mean']:+.2f}% 中央{d['med']:+.2f}% 勝率{d['win']:.0f}% 大きく下げ({BIGDROP[h]:.0f}%以下){d['big']:.1f}%"
def boot(X, h, fa, fb, kind, reps=2000):
    dates = sorted({s["date"] for s in X if f"x{h}" in s}); di = {d: k for k, d in enumerate(dates)}
    acc = [[0.0, 0, 0.0, 0] for _ in dates]
    for s in X:
        if f"x{h}" not in s: continue
        a = acc[di[s["date"]]]; v = val(s, h, kind)
        if fa(s): a[0] += v; a[1] += 1
        if fb(s): a[2] += v; a[3] += 1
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
def mean(X, h, kind):
    v = [val(s, h, kind) for s in X if f"x{h}" in s]; return st.mean(v) if v else float("nan")
RES = {}
def judge(S, name, fa, fb, kind, hs=HS):
    D = sorted({s["date"] for s in S}); MID = D[len(D) // 2]
    for s in S: s["half"] = 1 if s["date"] < MID else 2
    for h in hs:
        A = [s for s in S if fa(s) and f"x{h}" in s]; B = [s for s in S if fb(s) and f"x{h}" in s]
        sa, sb = stats(A, h), stats(B, h)
        if not sa["n"] or not sb["n"]: print(f"{name} {MONTHS[h]}か月: 件数なし"); continue
        diff = mean(A, h, kind) - mean(B, h, kind); lo, hi = boot(S, h, fa, fb, kind)
        h1 = mean([s for s in A if s["half"] == 1], h, kind) - mean([s for s in B if s["half"] == 1], h, kind)
        h2 = mean([s for s in A if s["half"] == 2], h, kind) - mean([s for s in B if s["half"] == 2], h, kind)
        v = verdict(diff, lo, hi, h1, h2, sa["tn"], sb["tn"], sa["stocks"], sb["stocks"])
        if h not in MAIN_H: v = "(参考)" + v
        RES[f"{name}|{h}"] = dict(diff=diff, lo=lo, hi=hi, h1=h1, h2=h2, a=sa, b=sb, verdict=v, mid=MID)
        unit = "pt" if kind == "mean" else "pt(割合の差)"
        print(f"\n{name}  {MONTHS[h]}か月後\n  調べる側: {fmt(sa, h)}\n  比べる側: {fmt(sb, h)}\n  差 {diff:+.2f}{unit} (95%の幅 {lo:+.2f}〜{hi:+.2f}) 前半 {h1:+.2f} / 後半 {h2:+.2f}(境 {MID}) → {v}")
def table(S, key, groups, lab):
    print(f"\n-- {lab}")
    for g in groups:
        X = [s for s in S if s[key] == g]
        if X: print(f"  {g}: " + "\n      ".join(f"{MONTHS[h]}か月 " + fmt(stats(X, h), h) for h in HS))
# ---------- 問1 ----------
Q1 = json.load(open(os.path.join(OUT, "q1.json")))["samples"]
print(f"===== 問1 流動比率  件数 {len(Q1)} 銘柄 {len({s['code'] for s in Q1})} 評価月 {min(s['date'] for s in Q1)}〜{max(s['date'] for s in Q1)}")
table(Q1, "g", ("低", "中", "高"), "段(低=100%未満/中=100〜200%/高=200%以上)")
judge(Q1, "C1(主)平均 100%以上 − 100%未満", lambda s: s["g"] != "低", lambda s: s["g"] == "低", "mean")
judge(Q1, "C2(主)大きく下げる割合 100%未満 − 100%以上", lambda s: s["g"] == "低", lambda s: s["g"] != "低", "big")
# ---------- 問2 ----------
Q2 = json.load(open(os.path.join(OUT, "q2.json")))["samples"]
print(f"\n===== 問2 下方修正(通期)の回数  件数 {len(Q2)} 銘柄 {len({s['code'] for s in Q2})} 評価月 {min(s['date'] for s in Q2)}〜{max(s['date'] for s in Q2)}")
table(Q2, "g", ("0", "1", "2+"), "過去24か月の下方修正(通期)の回数")
judge(Q2, "R1(主)平均 0回 − 2回以上", lambda s: s["g"] == "0", lambda s: s["g"] == "2+", "mean")
judge(Q2, "R2 平均 0回 − 1回以上", lambda s: s["g"] == "0", lambda s: s["g"] != "0", "mean")
# ---------- B ----------
QB = [x for x in json.load(open(os.path.join(OUT, "qb.json"))) if x["ok"]]
print(f"\n===== B 期初予想と実績  件数 {len(QB)} 社 {len({x['code'] for x in QB})}")
def bstat(X):
    if not X: return dict(n=0)
    rc = [max(-RCLIP, min(RCLIP, x["r"])) * 100 for x in X]
    return dict(n=len(X), firms=len({x["code"] for x in X}), miss=sum(x["miss"] for x in X) / len(X) * 100,
                mean=st.mean(rc), med=st.median(x["r"] * 100 for x in X))
for g in ("0", "1", "2+"):
    b = bstat([x for x in QB if x["g"] == g])
    if b["n"]: print(f"  {g}回: {b['n']}件({b['firms']}社) 下回った割合 {b['miss']:.1f}% 達成率の平均(±100%で切る) {b['mean']:+.2f}% 中央 {b['med']:+.2f}%")
b = bstat(QB); print(f"  全部: {b['n']}件 下回った割合 {b['miss']:.1f}% 平均 {b['mean']:+.2f}% 中央 {b['med']:+.2f}%")
dates = sorted(x["init_date"] for x in QB); MIDB = dates[len(dates) // 2]
def bdiff(X, kind):
    A = [x for x in X if x["g"] == "2+"]; Z = [x for x in X if x["g"] == "0"]
    if not A or not Z: return float("nan")
    if kind == "miss": return bstat(A)["miss"] - bstat(Z)["miss"]
    return bstat(Z)["mean"] - bstat(A)["mean"]
for kind, name in (("miss", "B1(主)下回った割合 2回以上 − 0回"), ("mean", "B2(主)平均の達成率 0回 − 2回以上")):
    diff = bdiff(QB, kind)
    firms = sorted({x["code"] for x in QB}); by = collections.defaultdict(list)
    for x in QB: by[x["code"]].append(x)
    rng = random.Random(1); bs = []
    for _ in range(2000):
        X = [y for c in (rng.choice(firms) for _ in firms) for y in by[c]]
        v = bdiff(X, kind)
        if v == v: bs.append(v)
    bs.sort(); lo, hi = bs[int(len(bs) * .025)], bs[int(len(bs) * .975) - 1]
    h1 = bdiff([x for x in QB if x["init_date"] < MIDB], kind); h2 = bdiff([x for x in QB if x["init_date"] >= MIDB], kind)
    A = [x for x in QB if x["g"] == "2+"]; Z = [x for x in QB if x["g"] == "0"]
    na, nz = len({x["code"] for x in A}), len({x["code"] for x in Z})
    v = verdict(diff, lo, hi, h1, h2, len(A), len(Z), na, nz, minn=20, mins=20)
    RES[name] = dict(diff=diff, lo=lo, hi=hi, h1=h1, h2=h2, na=len(A), nz=len(Z), verdict=v, mid=MIDB)
    print(f"\n{name}\n  2回以上 {len(A)}件({na}社) / 0回 {len(Z)}件({nz}社)\n  差 {diff:+.2f}pt (95%の幅 {lo:+.2f}〜{hi:+.2f}) 前半 {h1:+.2f} / 後半 {h2:+.2f}(境 {MIDB}) → {v}")
json.dump(RES, open(os.path.join(OUT, "results.json"), "w"), ensure_ascii=False, indent=1, default=str)
