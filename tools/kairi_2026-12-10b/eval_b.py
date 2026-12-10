"""下げ相場を含む確かめ直しの集計(方法は out/plan_fixed.txt で先に固定)。
使い方: python3 eval_b.py out/new.json > out/eval_b.txt (out/results_b.json も作る)
前回の期間の件は ../kairi_2026-12-10/out/long.json(前回の主な判定のもの、3350を除く)。"""
import sys, os, json, random, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from defs_b import HYP, REF, MAIN_H, REF_H, g200, below, verdict
from defs import bucket, GNAME, bucket6
STEP = {20: 4, 60: 12, 120: 24}
NEW = json.load(open(sys.argv[1])); SN = NEW["samples"]
OLD = json.load(open(os.path.join(HERE, "..", "kairi_2026-12-10", "out", "long.json"))); SO = OLD["samples"]
for s in SO: s["di"] = s["di"] + 100000; s["per"] = "前回"
for s in SN: s["per"] = "新"
SB = SN + SO

def halves(S):
    D = sorted({s["date"] for s in S}); mid = D[len(D) // 2]
    return mid

def thin(S, h):
    by = collections.defaultdict(list)
    for s in S: by[s["code"]].append(s)
    out = []
    for X in by.values():
        last = -10**9
        for s in sorted(X, key=lambda s: s["di"]):
            if s["di"] - last >= STEP[h]: out.append(s); last = s["di"]
    return out

def stats(S, h):
    S = [s for s in S if f"x{h}" in s]
    if not S: return dict(n=0, mean=float("nan"), med=float("nan"), win=float("nan"), stocks=0, tn=0, tmean=float("nan"))
    v = [s[f"x{h}"] for s in S]; T = thin(S, h)
    return dict(n=len(v), mean=st.mean(v), med=st.median(v), win=sum(x > 0 for x in v) / len(v) * 100,
                stocks=len({s["code"] for s in S}), tn=len(T), tmean=st.mean(s[f"x{h}"] for s in T))

def fmt(d):
    return "0件" if not d["n"] else f"{d['n']}件({d['stocks']}銘柄・間引き{d['tn']}件 平均{d['tmean']:+.2f}%) 平均{d['mean']:+.2f}% 中央{d['med']:+.2f}% 勝率{d['win']:.0f}%"

def mean_of(S, h, f):
    v = [s[f"x{h}"] for s in S if f"x{h}" in s and f(s)]
    return st.mean(v) if v else float("nan")

def boot(S, h, fa, fb, reps=2000):
    dates = sorted({s["date"] for s in S}); di = {d: k for k, d in enumerate(dates)}
    acc = [[0.0, 0, 0.0, 0] for _ in dates]
    for s in S:
        if f"x{h}" not in s: continue
        a = acc[di[s["date"]]]
        if fa(s): a[0] += s[f"x{h}"]; a[1] += 1
        if fb(s): a[2] += s[f"x{h}"]; a[3] += 1
    n = len(dates); b = STEP[h]; rng = random.Random(1); out = []
    for _ in range(reps):
        sa = ca = sb = cb = 0; k = 0
        while k < n:
            j = rng.randrange(0, n - b + 1)
            for a in acc[j:j+b]: sa += a[0]; ca += a[1]; sb += a[2]; cb += a[3]
            k += b
        if ca and cb: out.append(sa / ca - sb / cb)
    out.sort()
    if len(out) < 100: return float("nan"), float("nan")
    return out[int(len(out) * 0.025)], out[int(len(out) * 0.975) - 1]

def test(S, name, fa, fb, h, judge=True):
    mid = halves(S)
    A = stats([s for s in S if fa(s)], h); B = stats([s for s in S if fb(s)], h)
    d = A["mean"] - B["mean"]; lo, hi = boot(S, h, fa, fb)
    d1 = mean_of([s for s in S if s["date"] < mid], h, fa) - mean_of([s for s in S if s["date"] < mid], h, fb)
    d2 = mean_of([s for s in S if s["date"] >= mid], h, fa) - mean_of([s for s in S if s["date"] >= mid], h, fb)
    v = (verdict(d, lo, hi, d1, d2, A["tn"], B["tn"], A["stocks"], B["stocks"]) if d == d else "まだ分からない(件数なし)") if judge else "-"
    p = (A["mean"] - B["mean"]) / (A["mean"] + 100) * 100 if d == d and d > 0 else float("nan")
    print(f"  {h}日後  調べる側 {fmt(A)}")
    print(f"         ふつう   {fmt(B)}")
    print(f"         差 {d:+.2f}pt [95% {lo:+.2f}, {hi:+.2f}] 前半 {d1:+.2f} / 後半 {d2:+.2f}(区切り {mid}) 損益分岐の全損割合 {p:.1f}% → {v}")
    return dict(name=name, h=h, A=A, B=B, d=d, lo=lo, hi=hi, d1=d1, d2=d2, mid=mid, v=v, p=p)

R = dict(main=[], old=[], both=[], ref=[], extra={})
DN = sorted({s["date"] for s in SN})
print(f"新しい期間: {len(SN)}件 評価日 {DN[0]}〜{DN[-1]}({len(DN)}日) 銘柄 {len({s['code'] for s in SN})}"
      f"(元の72銘柄から {len({s['code'] for s in SN if s['grp'] != '追加'})}、足した銘柄から {len({s['code'] for s in SN if s['grp'] == '追加'})})")
print("  取れなかった銘柄:", NEW["missing"], " 段差で除いた銘柄:", {c: v for c, v in NEW["jumps"].items() if not NEW["used"].get(c)},
      " 日足が足りず使えなかった:", [c for c, v in NEW["used"].items() if not v and c not in NEW["jumps"]])
for h in (20, 60, 120): print(f"  {h}日後がある件数 {sum(1 for s in SN if f'x{h}' in s)}")
nb = sum(1 for d in DN if any(not s["mkt_above200"] for s in SN if s["date"] == d))
print(f"  1306が200日線以下だった評価日: {nb}日 / {len(DN)}日")
byym = collections.Counter(d[:7] for d in DN if any(not s["mkt_above200"] for s in SN if s["date"] == d))
print("    その年月:", dict(sorted(byym.items())))

for title, S, key, judge in (("【主】新しい期間だけ(2018〜2021)で判定", SN, "main", True),
                             ("【別に示す】前回の期間(2022〜2025、仮説を作ったデータ)", SO, "old", False),
                             ("【参考】通し(前回+新しい期間)", SB, "both", False)):
    print(f"\n\n======== {title} ========")
    for name, fa, fb in HYP + REF:
        print(f"\n■ {name}")
        for h in MAIN_H + REF_H:
            R[key].append(test(S, name, fa, fb, h, judge=judge and h in MAIN_H and not name.startswith("参考")))

# ---- 時期のかたより(新しい期間) ----
print("\n\n======== 時期のかたより(新しい期間、判定には使わない) ========")
for name, fa, fb in HYP:
    c = collections.Counter(s["date"][:7] for s in SN if fa(s) and "x20" in s)
    print(f"■ {name} 調べる側の件数(年月): {dict(sorted(c.items()))}")
    for lab, ex in (("2020年2〜4月を除く", lambda s: "2020-02" <= s["date"][:7] <= "2020-04"),
                    ("2018年10月〜2019年1月を除く", lambda s: "2018-10" <= s["date"][:7] <= "2019-01")):
        S2 = [s for s in SN if not ex(s)]
        for h in MAIN_H:
            A = stats([s for s in S2 if fa(s)], h); B = stats([s for s in S2 if fb(s)], h)
            print(f"   {lab} {h}日後: 調べる側 {fmt(A)} / ふつう 平均{B['mean']:+.2f}% → 差 {A['mean']-B['mean']:+.2f}pt")
    for h in MAIN_H:
        X = [s for s in SN if fa(s) and f"x{h}" in s]
        by = collections.defaultdict(list)
        for s in X: by[s["code"]].append(s[f"x{h}"])
        b = st.mean(mean_of([s for s in SN if fb(s)], h, lambda s: True) for _ in [0])
        better = sum(1 for v in by.values() if st.mean(v) > b)
        print(f"   {h}日後 銘柄ごと: {len(by)}銘柄のうち ふつうの平均より良かった {better}銘柄 / 銘柄ごとに平均してから平均 {st.mean(st.mean(v) for v in by.values()) if by else float('nan'):+.2f}%"
              + f"(ふつう {b:+.2f}%)")
        top = sorted(((len(v), c) for c, v in by.items()), reverse=True)[:5]
        print(f"   {h}日後 件数の多い銘柄: {top}")

# ---- 参考の表(新しい期間) ----
print("\n\n======== 参考:200日線・25日線の4段と地合い(新しい期間) ========")
for m in (200, 25):
    for lab, cond in (("全日", lambda s: True), ("TOPIXが200日線より上", lambda s: s["mkt_above200"]), ("TOPIXが200日線以下", lambda s: not s["mkt_above200"])):
        print(f"\n-- {m}日線 {lab} --")
        for g in range(4):
            X = [s for s in SN if cond(s) and bucket(s[f"d{m}"]) == g]
            print(f"  {GNAME[g]}: " + " / ".join(f"{h}日後 {fmt(stats(X, h))}" for h in (20, 60)))
print("\n-- 採点表⑥の3段(200日線、新しい期間) --")
for lab in ("0%以上", "−20%以上0%未満(⑥22点)", "−20%未満(⑥18点)"):
    X = [s for s in SN if bucket6(s["d200"]) == lab]
    print(f"  {lab}: " + " / ".join(f"{h}日後 {fmt(stats(X, h))}" for h in (20, 60)))
for h in (20, 60):
    fa = lambda s: bucket6(s["d200"]) == "−20%以上0%未満(⑥22点)"; fb = lambda s: bucket6(s["d200"]) == "−20%未満(⑥18点)"
    d = mean_of(SN, h, fa) - mean_of(SN, h, fb); lo, hi = boot(SN, h, fa, fb)
    print(f"  (22点の段)−(18点の段) {h}日後: {d:+.2f}pt [95% {lo:+.2f}, {hi:+.2f}]")
    R["extra"][f"b6_{h}"] = dict(d=d, lo=lo, hi=hi)
print("\n主な判定の回数:", sum(1 for r in R["main"] if r["v"] != "-"), " 結果:", collections.Counter(r["v"] for r in R["main"] if r["v"] != "-"))
json.dump(R, open(os.path.join(HERE, "out", "results_b.json"), "w"), ensure_ascii=False, indent=1, default=str)
