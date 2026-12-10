"""乖離率検証の集計(方法は out/plan_fixed.txt で先に固定したとおり)。
使い方: python3 evaluate.py out/long.json out/kt.json > out/eval.txt (out/results.json も作る)"""
import sys, os, json, random, math, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "yuisei_2026-12-08"))
from stats import spear
from defs import MAS, HS, CUTS, GNAME, bucket, bucket6, topix_state, match_cuts, verdict

L_ = json.load(open(sys.argv[1])); K_ = json.load(open(sys.argv[2]))
SL = L_["samples"]; SK = K_["samples"]
DL = sorted({s["date"] for s in SL}); MID = DL[len(DL) // 2]
for s in SL: s["half"] = 1 if s["date"] < MID else 2
STEP = {20: 4, 60: 12, 120: 24}   # h 営業日 = 評価日いくつ分
RES = {}

def thin(S, h):
    """同じ銘柄の件は h 営業日以上あける(グループの中で、古い順に残す)"""
    by = collections.defaultdict(list)
    for s in S: by[s["code"]].append(s)
    out = []
    for X in by.values():
        last = -10**9
        for s in sorted(X, key=lambda s: s["di"]):
            if s["di"] - last >= STEP[h]: out.append(s); last = s["di"]
    return out

def stats(S, h):
    v = [s[f"x{h}"] for s in S if f"x{h}" in s]
    if not v: return dict(n=0, mean=float("nan"), med=float("nan"), win=float("nan"), stocks=0, tn=0, tmean=float("nan"))
    S2 = [s for s in S if f"x{h}" in s]; T = thin(S2, h)
    return dict(n=len(v), mean=st.mean(v), med=st.median(v), win=sum(1 for x in v if x > 0) / len(v) * 100,
                stocks=len({s["code"] for s in S2}), tn=len(T), tmean=st.mean(s[f"x{h}"] for s in T))

def fmt(d):
    if not d["n"]: return "0件"
    return f"{d['n']}件({d['stocks']}銘柄、間引き{d['tn']}件 平均{d['tmean']:+.2f}%) 平均{d['mean']:+.2f}% 中央{d['med']:+.2f}% 勝率{d['win']:.0f}%"

def boot_diff(S, h, ga, gb, key, reps=2000):
    """評価日のかたまりを選び直して、平均(ga)−平均(gb)の95%の幅"""
    dates = sorted({s["date"] for s in S}); di = {d: k for k, d in enumerate(dates)}
    acc = [[0.0, 0, 0.0, 0] for _ in dates]
    for s in S:
        if f"x{h}" not in s: continue
        g = s[key]; a = acc[di[s["date"]]]
        if g in ga: a[0] += s[f"x{h}"]; a[1] += 1
        if g in gb: a[2] += s[f"x{h}"]; a[3] += 1
    n = len(dates); b = STEP[h]; rng = random.Random(1); out = []
    for _ in range(reps):
        sa = ca = sb = cb = 0; k = 0
        while k < n:
            j = rng.randrange(0, n - b + 1)
            for a in acc[j:j+b]:
                sa += a[0]; ca += a[1]; sb += a[2]; cb += a[3]
            k += b
        if ca and cb: out.append(sa / ca - sb / cb)
    out.sort()
    if len(out) < 100: return float("nan"), float("nan")
    return out[int(len(out) * 0.025)], out[int(len(out) * 0.975) - 1]

def gmean(S, h, g, key):
    v = [s[f"x{h}"] for s in S if f"x{h}" in s and s[key] in g]
    return st.mean(v) if v else float("nan")

def daily_ic(S, key, h):
    by = collections.defaultdict(list)
    for s in S:
        if f"x{h}" in s and s.get(key) is not None: by[s["date"]].append(s)
    r = []
    for X in by.values():
        if len(X) < 10: continue
        c = spear([-x[key] for x in X], [x[f"x{h}"] for x in X])   # 乖離が小さいほど良い向き
        if c == c: r.append(c)
    return st.mean(r) if r else float("nan")

# ---------- 区切りを付ける ----------
ZCUT = {}
for m in MAS:
    zs = [s[f"z{m}"] for s in SL if s[f"z{m}"] is not None]
    ds = [s[f"d{m}"] for s in SL if s[f"z{m}"] is not None]
    ZCUT[m] = match_cuts(zs, ds)
for S in (SL, SK):
    for s in S:
        for m in MAS:
            s[f"b_raw{m}"] = bucket(s[f"d{m}"])
            s[f"b_rel{m}"] = bucket(s[f"r{m}"])
            s[f"b_z{m}"] = bucket(s[f"z{m}"], ZCUT[m]) if s[f"z{m}"] is not None else None
        s["b6"] = bucket6(s["d200"])

print(f"長い期間: {len(SL)}件 {DL[0]}〜{DL[-1]} {len(DL)}日 銘柄{len({s['code'] for s in SL})}(元の72銘柄 {len({s['code'] for s in SL if s['grp'] != '追加'})}、足した {len({s['code'] for s in SL if s['grp'] == '追加'})}) 前半<{MID}")
print("  段差で除いた銘柄:", L_["jumps"], " 使えなかった銘柄:", [c for c, v in L_["used"].items() if not v])
DK = sorted({s["date"] for s in SK})
print(f"今年の期間: {len(SK)}件 {DK[0]}〜{DK[-1]} {len(DK)}日 銘柄{len({s['code'] for s in SK})}")
for h in HS:
    print(f"  {h}日後がある件数: 長い期間 {sum(1 for s in SL if f'x{h}' in s)} / 今年 {sum(1 for s in SK if f'x{h}' in s)}")
print("荒さで割った乖離の区切り(z、生と同じ件数の割合):", {m: tuple(round(x, 3) for x in ZCUT[m]) for m in MAS})
print("  σ(前日までの120日の日次騰落率の標準偏差)の中央値:", f"{st.median(s['sig'] for s in SL if s['sig']):.4f}")

METH = [("raw", "生の乖離"), ("z", "荒さで割った乖離"), ("rel", "TOPIX比の乖離(銘柄−TOPIX)")]
NT = 0
for m in MAS:
    for meth, mname in METH:
        key = f"b_{meth}{m}"
        print(f"\n\n######## {m}日線 {mname} ########")
        if meth == "z":
            c = ZCUT[m]; print(f"区切り: G0 z≥{c[0]:.2f} / G1 {c[1]:.2f}≤z<{c[0]:.2f} / G2 {c[2]:.2f}≤z<{c[1]:.2f} / G3 z<{c[2]:.2f}")
        for h in HS:
            print(f"\n-- {h}営業日後のTOPIX比 --")
            G = {g: [s for s in SL if s[key] == g] for g in range(4)}
            GK = {g: [s for s in SK if s[key] == g] for g in range(4)}
            for g in range(4):
                a = stats(G[g], h); b = stats(GK[g], h)
                h1 = stats([s for s in G[g] if s["half"] == 1], h); h2 = stats([s for s in G[g] if s["half"] == 2], h)
                RES[(m, meth, h, g)] = dict(long=a, kt=b, h1=h1, h2=h2)
                print(f"{GNAME[g]}: 長い期間 {fmt(a)}")
                print(f"      前半 {h1['n']}件 {h1['mean']:+.2f}% / 後半 {h2['n']}件 {h2['mean']:+.2f}% / 今年 {fmt(b)}")
            for lab, ga, gb in (("A(G2−G0)「−20%はまあまあ」", {2}, {0}), ("B(G3−G2)「−30%は積極的」", {3}, {2}),
                                ("参考 G3−G0", {3}, {0}), ("参考 G1−G0", {1}, {0})):
                d = gmean(SL, h, ga, key) - gmean(SL, h, gb, key)
                lo, hi = boot_diff(SL, h, ga, gb, key)
                d1 = gmean([s for s in SL if s["half"] == 1], h, ga, key) - gmean([s for s in SL if s["half"] == 1], h, gb, key)
                d2 = gmean([s for s in SL if s["half"] == 2], h, ga, key) - gmean([s for s in SL if s["half"] == 2], h, gb, key)
                dk = gmean(SK, h, ga, key) - gmean(SK, h, gb, key)
                A = RES[(m, meth, h, min(ga))]["long"]; B = RES[(m, meth, h, min(gb))]["long"]
                v = verdict(d, lo, hi, d1, d2, A["tn"], B["tn"], A["stocks"], B["stocks"]) if lab[0] in "AB" else "-"
                if lab[0] in "AB": NT += 1
                RES[(m, meth, h, lab[:1])] = dict(d=d, lo=lo, hi=hi, d1=d1, d2=d2, dk=dk, v=v)
                print(f"  {lab}: 差 {d:+.2f}pt [95% {lo:+.2f}, {hi:+.2f}] 前半 {d1:+.2f} 後半 {d2:+.2f} 今年 {dk:+.2f} → {v}")
            icl = daily_ic(SL, {"raw": f"d{m}", "z": f"z{m}", "rel": f"r{m}"}[meth], h)
            ick = daily_ic(SK, {"raw": f"d{m}", "z": f"z{m}", "rel": f"r{m}"}[meth], h)
            RES[(m, meth, h, "ic")] = dict(long=icl, kt=ick)
            print(f"  参考 日ごとの順位相関(乖離が小さいほど良い向き): 長い期間 {icl:+.3f} / 今年 {ick:+.3f}")
print(f"\n主な判定の回数: {NT}回")

# ---------- 元の72銘柄と足した40銘柄を分けて(生の乖離) ----------
print("\n\n######## 元の72銘柄/足した40銘柄に分けて(生の乖離、60日後) ########")
for m in MAS:
    for lab, cond in (("元の72銘柄", lambda s: s["grp"] != "追加"), ("足した40銘柄", lambda s: s["grp"] == "追加")):
        X = [s for s in SL if cond(s)]
        print(f"{m}日線 {lab}: " + " | ".join(f"{GNAME[g].split()[0]} {stats([s for s in X if s[f'b_raw{m}'] == g], 60)['n']}件 {stats([s for s in X if s[f'b_raw{m}'] == g], 60)['mean']:+.2f}%" for g in range(4)))

# ---------- 地合い ----------
print("\n\n######## 地合い ########")
for m in (200, 25):
    for h in (20, 60):
        print(f"\n-- {m}日線の生の乖離、{h}日後 / その日の1306が200日線より上・下 --")
        for up, lab in ((True, "TOPIX 200日線より上"), (False, "TOPIX 200日線より下")):
            X = [s for s in SL if s["mkt_above200"] == up]
            print(f"{lab}: " + " | ".join(f"{GNAME[g].split()[0]} {fmt(stats([s for s in X if s[f'b_raw{m}'] == g], h))}" for g in range(4)))
            Y = [s for s in SK if s["mkt_above200"] == up]
            print(f"   今年: " + " | ".join(f"{GNAME[g].split()[0]} {stats([s for s in Y if s[f'b_raw{m}'] == g], h)['n']}件 {stats([s for s in Y if s[f'b_raw{m}'] == g], h)['mean']:+.2f}%" for g in range(4)))
        print(f"-- {m}日線、1306自身の{m}日線乖離で分けて、{h}日後(−20%未満=G2+G3 と、ふつう=G0) --")
        for ts in ("TOPIX上(0%以上)", "TOPIXやや下(−5〜0%)", "TOPIXも下げ(−5%未満)"):
            X = [s for s in SL if topix_state(s[f"td{m}"]) == ts]
            a = stats([s for s in X if s[f"b_raw{m}"] >= 2], h); b = stats([s for s in X if s[f"b_raw{m}"] == 0], h)
            Y = [s for s in SK if topix_state(s[f"td{m}"]) == ts]
            c = stats([s for s in Y if s[f"b_raw{m}"] >= 2], h); e = stats([s for s in Y if s[f"b_raw{m}"] == 0], h)
            print(f"{ts}: −20%未満 {fmt(a)} / ふつう {b['n']}件 {b['mean']:+.2f}% / 差 {a['mean'] - b['mean']:+.2f}pt || 今年 −20%未満 {c['n']}件({c['stocks']}銘柄) {c['mean']:+.2f}% / ふつう {e['mean']:+.2f}%")
            RES[("regime", m, h, ts)] = dict(a=a, b=b, c=c, e=e)

# ---------- セクター・荒さ・規模 ----------
print("\n\n######## 業種(東証33業種、2026-12時点) ########")
for m in (200, 25):
    for h in (60,):
        X = [s for s in SL if s[f"b_raw{m}"] >= 2]
        cnt = collections.Counter(s["ind"] for s in X)
        print(f"\n{m}日線 −20%未満の件数(長い期間): 計{len(X)}件 " + ", ".join(f"{k} {v}" for k, v in cnt.most_common()))
        for ind, _ in cnt.most_common():
            a = stats([s for s in X if s["ind"] == ind], h)
            if a["tn"] >= 20: print(f"  {ind}: {fmt(a)}")
            else: print(f"  {ind}: 間引き{a['tn']}件 → 件数不足(平均{a['mean']:+.2f}%、{a['stocks']}銘柄)")
# 業種の荒さ
IS = collections.defaultdict(list)
for s in SL:
    if s["sig"]: IS[s["ind"]].append(s["sig"])
IMED = {k: st.median(v) for k, v in IS.items()}
cut = st.median(IMED.values())
print(f"\n業種ごとの σ の中央値(長い期間の全件): " + ", ".join(f"{k} {v:.4f}" for k, v in sorted(IMED.items(), key=lambda x: -x[1])) + f"\n 区切り {cut:.4f}")
for s in SL + SK: s["indvol"] = "荒い業種" if IMED.get(s["ind"], cut) > cut else "穏やかな業種"
SIG = sorted(s["sig"] for s in SL if s["sig"]); T1, T2 = SIG[len(SIG) // 3], SIG[2 * len(SIG) // 3]
print(f"銘柄の σ の3等分の区切り: {T1:.4f} / {T2:.4f}(日次。×√250 で年率 {T1*math.sqrt(250)*100:.0f}% / {T2*math.sqrt(250)*100:.0f}%)")
for s in SL + SK: s["voltier"] = None if not s["sig"] else ("穏やか" if s["sig"] < T1 else "ふつう" if s["sig"] < T2 else "荒い")
for s in SL + SK: s["mkt2"] = "プライム" if s["market"] == "Prime" else "スタンダード・グロース"
for lab, key, vals in (("業種の荒さ", "indvol", ("穏やかな業種", "荒い業種")), ("銘柄の荒さ(3等分)", "voltier", ("穏やか", "ふつう", "荒い")),
                       ("市場区分(2026-12)", "mkt2", ("プライム", "スタンダード・グロース")), ("昨日までの規模(元の72銘柄)", "grp", ("大型", "中型", "小型"))):
    for m in (200, 25):
        for meth in ("raw", "z"):
            print(f"\n-- {lab} / {m}日線 {dict(METH)[meth]} / 60日後 --")
            for val in vals:
                X = [s for s in SL if s[key] == val]
                row = [stats([s for s in X if s[f"b_{meth}{m}"] == g], 60) for g in range(4)]
                RES[("sub", lab, m, meth, val)] = row
                print(f"{val}: " + " | ".join(f"{GNAME[g].split()[0]} {r['n']}件(間引{r['tn']}・{r['stocks']}銘柄) {r['mean']:+.2f}%" for g, r in enumerate(row)))
                if key != "grp":
                    Y = [s for s in SK if s[key] == val]
                    rk = [stats([s for s in Y if s[f"b_{meth}{m}"] == g], 60) for g in range(4)]
                    print(f"   今年: " + " | ".join(f"{GNAME[g].split()[0]} {r['n']}件 {r['mean']:+.2f}%" for g, r in enumerate(rk)))

# ---------- 落ちるナイフ ----------
print("\n\n######## 落ちるナイフの見分け(60日後) ########")
def knife(S, lab):
    X = [s for s in S if "x60" in s]
    if len(X) < 4: print(lab, "件数不足", len(X)); return
    mr = st.median(s["rev20"] for s in X); mv = st.median(s["vr"] for s in X if s["vr"])
    def show(name, Y):
        v = [s["x60"] for s in Y]
        if not v: print(f"  {name}: 0件"); return
        T = thin(Y, 60)
        print(f"  {name}: {len(v)}件({len({s['code'] for s in Y})}銘柄、間引き{len(T)}件 平均{st.mean(s['x60'] for s in T):+.2f}%) 平均{st.mean(v):+.2f}% 中央{st.median(v):+.2f}% 勝率{sum(1 for x in v if x > 0)/len(v)*100:.0f}% さらに下げ(−10%未満){sum(1 for x in v if x < -10)/len(v)*100:.0f}% 戻った(+10%超){sum(1 for x in v if x > 10)/len(v)*100:.0f}%")
    print(f"\n{lab}: 全体")
    show("全体", X)
    print(f" 1. 下げの速さ(直近20日の騰落率、中央値 {mr*100:+.1f}%)")
    show("急に下げた(中央値未満)[良いと考えた側]", [s for s in X if s["rev20"] < mr]); show("ゆっくり下げた(中央値以上)", [s for s in X if s["rev20"] >= mr])
    print(f" 2. 出来高の増え方(20日÷120日、中央値 {mv:.2f})")
    show("増えていない(中央値未満)[良いと考えた側]", [s for s in X if s["vr"] and s["vr"] < mv]); show("増えた(中央値以上)", [s for s in X if s["vr"] and s["vr"] >= mv])
    print(" 3. TOPIXの状態")
    show("1306が200日線より下[良いと考えた側]", [s for s in X if not s["mkt_above200"]]); show("1306が200日線より上", [s for s in X if s["mkt_above200"]])
for m in (200, 25):
    knife([s for s in SL if s[f"d{m}"] < -0.20], f"長い期間 {m}日線乖離 −20%未満")
    knife([s for s in SK if s[f"d{m}"] < -0.20], f"今年 {m}日線乖離 −20%未満")

# ---------- 採点表⑥ ----------
print("\n\n######## 採点表⑥の段(200日線) ########")
B6 = ("0%以上", "−20%以上0%未満(⑥22点)", "−20%未満(⑥18点)")
for h in HS:
    print(f"\n-- {h}日後 --")
    for b in B6:
        a = stats([s for s in SL if s["b6"] == b], h); k = stats([s for s in SK if s["b6"] == b], h)
        h1 = stats([s for s in SL if s["b6"] == b and s["half"] == 1], h); h2 = stats([s for s in SL if s["b6"] == b and s["half"] == 2], h)
        print(f"{b}: {fmt(a)} / 前半 {h1['mean']:+.2f}% 後半 {h2['mean']:+.2f}% / 今年 {k['n']}件 {k['mean']:+.2f}%")
        RES[("s6", h, b)] = dict(long=a, kt=k, h1=h1, h2=h2)
    lo, hi = boot_diff(SL, h, {B6[1]}, {B6[2]}, "b6")
    d = gmean(SL, h, {B6[1]}, "b6") - gmean(SL, h, {B6[2]}, "b6")
    print(f"  (22点の段)−(18点の段): {d:+.2f}pt [95% {lo:+.2f}, {hi:+.2f}]")
    RES[("s6", h, "diff")] = dict(d=d, lo=lo, hi=hi)

# ---------- 生き残りの偏り(損益分岐) ----------
print("\n\n######## 生き残りの偏り:上場廃止(全損)が何%あれば、ふつう(G0)との差が消えるか ########")
for m in (200, 25, 75):
    for h in HS:
        g0 = RES[(m, "raw", h, 0)]["long"]["mean"]
        for g in (2, 3):
            mg = RES[(m, "raw", h, g)]["long"]["mean"]
            if mg != mg: print(f"{m}日線 {GNAME[g]} {h}日後: 件数なし"); continue
            tv = [s[f"t{h}"] for s in SL if s[f"b_raw{m}"] == g and f"t{h}" in s]
            tt = st.mean(tv) if tv else 0
            # 全損の件の TOPIX比 = −100 − TOPIXの騰落率。割合 p を入れ替えたときに平均が g0 まで下がる p
            p = (mg - g0) / (mg - (-100 - tt)) if mg > g0 else 0
            print(f"{m}日線 {GNAME[g]} {h}日後: 平均 {mg:+.2f}% / G0 {g0:+.2f}% → 損益分岐 {p*100:.1f}%(この割合が全損なら差が消える)")
            RES[("surv", m, h, g)] = p

json.dump({"|".join(map(str, k)): v for k, v in RES.items()} | {"zcut": ZCUT, "ntest": NT}, open(os.path.join(HERE, "out", "results.json"), "w"), ensure_ascii=False, default=str)
