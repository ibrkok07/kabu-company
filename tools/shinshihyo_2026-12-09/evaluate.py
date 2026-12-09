"""新指標の優位性を集計する(方法は out/plan_fixed.txt で先に固定したとおり)。
使い方: python3 evaluate.py out/long.json out/kt.json > out/eval.txt
- 日ごとの順位相関の平均(符号は「良いと考える向き」に合わせる。プラス=考えた向きで当たり)
- 95%の幅:日をかたまりで選び直す(20日後=4日、60日後=12日のかたまり、2000回)。tools/v4an_2026-12-08/evaluate.py と同じ方法
- 5分位、前半/後半、規模、相場、間引き、今の採点表との重なり"""
import sys, os, json, random, math, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "yuisei_2026-12-08"))
from stats import spear, rank
from indicators import KEYS, NAME, GOOD

L_ = json.load(open(sys.argv[1])); K_ = json.load(open(sys.argv[2]))
SL = L_["samples"]; SK_all = K_["samples"]
SK = [s for s in SK_all if s["grp"] != "本採点"]
for S in (SL, SK_all):
    for s in S:
        for k in KEYS:
            if k in s: s["g_" + k] = GOOD[k] * s[k]

def daily_ic(S, key, h, minn=10):
    by = collections.defaultdict(list)
    for s in S:
        if h in s and key in s and s[key] is not None: by[s["date"]].append(s)
    ic = {}
    for d, X in by.items():
        if len(X) < minn or len(set(x[key] for x in X)) < 2: continue
        r = spear([x[key] for x in X], [x[h] for x in X])
        if r == r: ic[d] = r
    return ic

def boot(ic, block, reps=2000):
    ds = sorted(ic); n = len(ds); v = [ic[d] for d in ds]
    if n < 2 * block: return (float("nan"),) * 3
    rng = random.Random(1); out = []
    for _ in range(reps):
        x = []
        while len(x) < n:
            j = rng.randrange(0, n - block + 1); x += v[j:j+block]
        out.append(st.mean(x[:n]))
    out.sort()
    return out[50], out[1949], st.pstdev(out)

def pval(m, se):
    if not se or se != se: return float("nan")
    z = abs(m / se); return math.erfc(z / math.sqrt(2))

def mean_ic(S, key, h):
    ic = daily_ic(S, key, h)
    return (st.mean(ic.values()) if ic else float("nan")), len(ic), ic

def quint(S, key, h):
    by = collections.defaultdict(list)
    for s in S:
        if h in s and key in s: by[s["date"]].append(s)
    q = collections.defaultdict(list)
    for d, X in by.items():
        if len(X) < 10: continue
        X = sorted(X, key=lambda s: (s[key], s["code"])); n = len(X)
        for j, s in enumerate(X): q[min(4, j * 5 // n)].append(s[h])
    return [(len(q[j]), st.mean(q[j]) if q[j] else float("nan"),
             (sum(1 for v in q[j] if v > 0) / len(q[j]) * 100) if q[j] else float("nan")) for j in range(5)]

def halves(S):
    ds = sorted({s["date"] for s in S}); mid = ds[len(ds) // 2]
    return [s for s in S if s["date"] < mid], [s for s in S if s["date"] >= mid], mid

H1, H2, MID = halves(SL)
SUBS = [("前半", H1), ("後半", H2),
        ("小型", [s for s in SL if s["grp"] == "小型"]), ("大型・中型", [s for s in SL if s["grp"] != "小型"]),
        ("TOPIX200日線より上", [s for s in SL if s["mkt_above200"]]), ("TOPIX200日線より下", [s for s in SL if not s["mkt_above200"]]),
        ("(参考)その後20日TOPIX上げ", [s for s in SL if s["t20"] > 0]), ("(参考)その後20日TOPIX下げ", [s for s in SL if s["t20"] <= 0])]
KH1, KH2, KMID = halves(SK)
NTEST = len(KEYS) * 2
dl = sorted({s["date"] for s in SL})
print(f"長い期間: {len(SL)}件 {dl[0]}〜{dl[-1]} {len(dl)}日 銘柄{len({s['code'] for s in SL})} 前半<{MID} {len(H1)}件 / 後半 {len(H2)}件")
dk = sorted({s["date"] for s in SK})
print(f"今年の期間(本採点を除く): {len(SK)}件 {dk[0]}〜{dk[-1]} {len(dk)}日 銘柄{len({s['code'] for s in SK})} / 166銘柄全部 {len(SK_all)}件")
print(f"試した回数 {NTEST}回(13指標×20日・60日)")
RES = {}
for h, block, step in (("x20", 4, 4), ("x60", 12, 12)):
    print(f"\n\n######## {h}(その後{h[1:]}営業日のTOPIX比) ########")
    for k in KEYS:
        key = "g_" + k
        m, nd, ic = mean_ic(SL, key, h)
        lo, hi, se = boot(ic, block); p = pval(m, se)
        sub = {nm: mean_ic(X, key, h)[0] for nm, X in SUBS}
        km, knd, kic = mean_ic(SK, key, h); kma, _, _ = mean_ic(SK_all, key, h)
        kh1 = mean_ic(KH1, key, h)[0]; kh2 = mean_ic(KH2, key, h)[0]
        kn = sum(1 for s in SK if h in s and key in s)
        # 間引き:step 日ごと(20日後=4つおき=20営業日、60日後=12おき)
        thin = []
        for off in range(step):
            dd = set(dl[off::step]); X = [s for s in SL if s["date"] in dd and h in s]
            icx = [ic[d] for d in ic if d in dd]
            thin.append((len(X), len(icx), st.mean(icx) if icx else float("nan")))
        n = sum(1 for s in SL if h in s and key in s)
        # 判定
        a1, a2 = sub["前半"], sub["後半"]
        if m >= 0.03 and a1 > 0 and a2 > 0 and km > 0 and lo > 0: v = "優位性あり"
        elif abs(m) < 0.03 or (a1 > 0) != (a2 > 0): v = "優位性なし"
        elif m <= -0.03 and a1 < 0 and a2 < 0: v = "優位性なし(逆向き)"
        else: v = "まだ分からない"
        RES[(k, h)] = dict(m=m, lo=lo, hi=hi, p=p, nd=nd, n=n, sub=sub, km=km, knd=knd, kn=kn, kma=kma, kh1=kh1, kh2=kh2, thin=thin, v=v,
                          pos=sum(1 for x in ic.values() if x > 0))
        print(f"\n### {k} {NAME[k]}(良い向き: {'大きいほど' if GOOD[k] > 0 else '小さいほど'})  判定: {v}")
        print(f"長い期間 日ごと相関 {m:+.3f} [95% {lo:+.3f}, {hi:+.3f}] p={p:.3f} p×{NTEST}={min(1, p * NTEST):.2f}  {n}件 {nd}日(プラスの日 {RES[(k, h)]['pos']}/{nd})")
        print("  " + " / ".join(f"{nm} {val:+.3f}" for nm, val in sub.items()))
        print(f"  間引き({step}日ごと) " + " ".join(f"[{a}件 {b}日 {c:+.3f}]" for a, b, c in thin))
        print(f"今年の期間(本採点除く) {km:+.3f}({kn}件 {knd}日) 前半{kh1:+.3f} 後半{kh2:+.3f} / 166銘柄全部 {kma:+.3f}")
        for nm, S in (("長い期間", SL), ("今年(本採点除く)", SK)):
            q = quint(S, key, h)
            print(f"  5分位 {nm}: " + "  ".join(f"Q{j+1}(悪い側→良い側) {c}件 {mm:+.2f}% 勝{w:.0f}%" if j == 0 else f"Q{j+1} {c}件 {mm:+.2f}% 勝{w:.0f}%" for j, (c, mm, w) in enumerate(q)))

# 参考:今の採点表の⑥(同じ件数で)
print("\n\n######## 参考:今の採点表⑥(同じ件数で) ########")
for k, nm in (("s6v4", "⑥ v4の点"), ("dev200", "⑥ 200日線乖離の生の値(小さいほど良い)")):
    for s in SL + SK_all: s["g_" + k] = (s[k] if k == "s6v4" else -s[k])
    for h, block in (("x20", 4), ("x60", 12)):
        m, nd, ic = mean_ic(SL, "g_" + k, h); lo, hi, se = boot(ic, block)
        print(f"{nm} {h}: 長い期間 {m:+.3f} [{lo:+.3f}, {hi:+.3f}] 前半{mean_ic(H1,'g_'+k,h)[0]:+.3f} 後半{mean_ic(H2,'g_'+k,h)[0]:+.3f} / 今年(本採点除く) {mean_ic(SK,'g_'+k,h)[0]:+.3f}")

# 今の採点表との重なり(日ごとの順位相関の平均。良い向きにそろえた値どうし)
print("\n\n######## 今の採点表との重なり(長い期間、日ごとの順位相関の平均) ########")
print("指標 | ⑥200日線乖離(低いほど良い) | ⑥ v4の点 | ⑧5日÷25日(生) | ⑫RSI(生) | ⑥〜⑫合計(v3) | ⑥の生の値を除いた残りの相関 20日/60日")
by = collections.defaultdict(list)
for s in SL: by[s["date"]].append(s)
def avgcorr(a, b):
    r = [spear([x[a] for x in X], [x[b] for x in X]) for X in by.values() if all(a in x and b in x for x in X) and len(X) >= 10]
    r = [v for v in r if v == v]; return st.mean(r) if r else float("nan")
def partial(key, h):
    out = []
    for X in by.values():
        X = [x for x in X if key in x and h in x]
        if len(X) < 10: continue
        a = rank([x[key] for x in X]); b = rank([x["g_dev200"] for x in X])
        ma, mb = st.mean(a), st.mean(b); vb = sum((y - mb) ** 2 for y in b)
        beta = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / vb if vb else 0
        res = [x - ma - beta * (y - mb) for x, y in zip(a, b)]
        r = spear(res, [x[h] for x in X])
        if r == r: out.append(r)
    return st.mean(out)
OV = {}
for k in KEYS:
    key = "g_" + k
    row = [avgcorr(key, "g_dev200"), avgcorr(key, "s6v4"), avgcorr(key, "gap5_25"), avgcorr(key, "rsi"), avgcorr(key, "T3"), partial(key, "x20"), partial(key, "x60")]
    OV[k] = row
    print(f"{k} {NAME[k]} | " + " | ".join(f"{v:+.2f}" for v in row[:5]) + f" | {row[5]:+.3f} / {row[6]:+.3f}")
# 指標どうしの重なり
print("\n指標どうしの日ごとの順位相関(良い向きにそろえた値、長い期間)")
print("      " + " ".join(f"{k[:7]:>8s}" for k in KEYS))
for a in KEYS:
    print(f"{a[:7]:7s}" + " ".join(f"{avgcorr('g_'+a, 'g_'+b):+8.2f}" for b in KEYS))
json.dump({f"{k}|{h}": v for (k, h), v in RES.items()} | {"overlap": OV}, open(os.path.join(HERE, "out", "results.json"), "w"), ensure_ascii=False, default=str)
