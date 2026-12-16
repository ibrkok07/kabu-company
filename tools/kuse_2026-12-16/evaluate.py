"""くせの成績を計算して判定する(定義は defs.py、手順は plan.txt)。出力 out/eval.txt と out/results.json"""
import os, sys, json, csv, random, math, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import defs
from build import load

CODES = ["9984", "5803", "7011"]
P = {c: load(c) for c in CODES + ["1306"]}
TIDX = {r[0]: k for k, r in enumerate(P["1306"])}
rng = random.Random(defs.SEED)


def topix(rows, t, h):
    """同じ買い日(t+1 始値)・売り日(t+h 終値)の1306の成績(費用なし)"""
    T = P["1306"]; a = TIDX.get(rows[t+1][0]); b = TIDX.get(rows[t+h][0])
    if a is None or b is None: return None
    return T[b][2] / T[a][1] - 1


def boot_lo(x):
    if len(x) < 2: return float("nan")
    m = []
    for _ in range(defs.NBOOT):
        s = [x[rng.randrange(len(x))] for _ in x]; m.append(sum(s) / len(s))
    m.sort(); return m[int(0.025 * defs.NBOOT)]


def stats(rows, idx, h, base):
    R = [defs.trade(rows, t, h) for t in idx]
    keep = [(t, r) for t, r in zip(idx, R) if r]
    x = [r[0] for _, r in keep]
    if not x: return dict(n=0, mean=float("nan"), base=base, lo95=float("nan"), win=float("nan"), worst=float("nan"), mdd=float("nan"), stop=float("nan"), topix=float("nan"), dates=[])
    tp = [topix(rows, t, h) for t, _ in keep]; tp = [v for v in tp if v is not None]
    return dict(n=len(x), mean=sum(x) / len(x), base=base, lo95=boot_lo(x), win=sum(v > 0 for v in x) / len(x),
                worst=min(x), mdd=min(r[2] for _, r in keep), stop=sum(r[1] for _, r in keep) / len(x),
                topix=sum(tp) / len(tp) if tp else float("nan"), dates=[rows[t][0] for t, _ in keep], rets=x)


def sim_rate(allx, npre, npost, h):
    """でたらめに選んだ日で同じ判定をしたとき「成り立つ」になる割合(95%の幅は正規近似)"""
    xp, xq = allx["前"], allx["後"]
    if npre < 15 or npost < 8 or len(xp) < npre or len(xq) < npost: return 0.0
    bp, bq = sum(xp) / len(xp), sum(xq) / len(xq); hit = 0
    for _ in range(defs.NSIM):
        a = rng.sample(xp, npre); b = rng.sample(xq, npost)
        ma, mb = sum(a) / npre, sum(b) / npost
        lo = ma - 1.96 * st.pstdev(a) / math.sqrt(npre)
        hit += (ma > bp and mb > bq and lo > 0)
    return hit / defs.NSIM


res = []; simsum = 0.0; base_tab = {}; sig_all = {}
for c in CODES:
    rows = P[c]; D = [r[0] for r in rows]
    sig = defs.signals(rows); sig_all[c] = {p: [D[i] for i in v] for p, v in sig.items()}
    for h in defs.HS:
        allx = {"前": [], "後": []}; allt = {"前": [], "後": []}
        for t in range(len(rows)):
            per = defs.period_of(D[t]); r = defs.trade(rows, t, h) if per else None
            if r: allx[per].append(r[0]); tv = topix(rows, t, h); allt[per].append(tv) if tv is not None else None
        base = {k: sum(v) / len(v) for k, v in allx.items()}
        base_tab[(c, h)] = dict(base=base, n={k: len(v) for k, v in allx.items()}, win={k: sum(x > 0 for x in v) / len(v) for k, v in allx.items()},
                                topix={k: sum(v) / len(v) for k, v in allt.items()})
        for p in defs.PATTERNS:
            idx = defs.thin(sig[p], h)
            s = {per: stats(rows, [t for t in idx if defs.period_of(D[t]) == per], h, base[per]) for per in ("前", "後")}
            v = defs.verdict(s["前"], s["後"])
            rate = sim_rate(allx, s["前"]["n"], s["後"]["n"], h); simsum += rate
            res.append(dict(code=c, pat=p, h=h, verdict=v, pre=s["前"], post=s["後"], sim=rate))

# 同時に当てはまるか
co = {}
for p in defs.PATTERNS:
    sets = {c: set(sig_all[c][p]) for c in CODES}
    same = sum(1 for d in set().union(*sets.values()) if sum(d in sets[c] for c in CODES) >= 2)
    all3 = sum(1 for d in set().union(*sets.values()) if sum(d in sets[c] for c in CODES) == 3)
    # 3営業日以内(1306の営業日で数える)
    near = 0; T = [r[0] for r in P["1306"]]
    pos = {c: sorted(TIDX[d] for d in sets[c] if d in TIDX) for c in CODES}
    for c in CODES:
        for i in pos[c]:
            if any(any(abs(i - j) <= 3 for j in pos[o]) for o in CODES if o != c): near += 1
    co[p] = dict(n={c: len(sets[c]) for c in CODES}, same2=same, same3=all3, near_share=near / max(1, sum(len(pos[c]) for c in CODES)))
# 日々の騰落率の相関
corr = {}
for per in ("前", "後"):
    ret = {}
    for c in CODES:
        r = P[c]; ret[c] = {r[k][0]: r[k][2] / r[k-1][2] - 1 for k in range(1, len(r)) if defs.period_of(r[k][0]) == per}
    for a, b in (("9984", "5803"), ("9984", "7011"), ("5803", "7011")):
        ds = sorted(set(ret[a]) & set(ret[b])); x = [ret[a][d] for d in ds]; y = [ret[b][d] for d in ds]
        corr[f"{per} {a}-{b}"] = st.correlation(x, y)

json.dump(dict(res=[{k: v for k, v in r.items()} for r in res], base={f"{c} {h}": v for (c, h), v in base_tab.items()}, co=co, corr=corr, simsum=simsum),
          open(os.path.join(HERE, "out", "results.json"), "w"), ensure_ascii=False, default=str)

pc = lambda v: "-" if v != v else f"{v*100:+.2f}%"
L = [f"# くせ検証 計算結果({len(res)}回 = 9形×3銘柄×3つの持ち日数)。偶然でも出そうな「成り立つ」の数(でたらめな日の試し)= {simsum:.2f}回"]
for c in CODES:
    r = P[c]; L.append(f"\n## {c} 日足 {len(r)}日 {r[0][0]}〜{r[-1][0]}")
    for h in defs.HS:
        b = base_tab[(c, h)]
        L.append(f"何もしない h={h}: 前 平均{pc(b['base']['前'])} 勝率{b['win']['前']:.0%} ({b['n']['前']}日) / 後 平均{pc(b['base']['後'])} 勝率{b['win']['後']:.0%} ({b['n']['後']}日) / TOPIX 前{pc(b['topix']['前'])} 後{pc(b['topix']['後'])}")
    L.append("形 h | 判定 | 前: 件数 平均 勝率 95%下端 差 最悪 最大下げ 損切時平均 TOPIX | 後: 件数 平均 勝率 差 最悪 最大下げ 損切時平均 TOPIX | 偶然率")
    for x in res:
        if x["code"] != c: continue
        a, b = x["pre"], x["post"]
        L.append(f"{x['pat']} {x['h']} | {x['verdict']} | {a['n']} {pc(a['mean'])} {a['win']:.0%} {pc(a['lo95'])} {pc(a['mean']-a['base'])} {pc(a['worst'])} {pc(a['mdd'])} {pc(a['stop'])} {pc(a['topix'])} | "
                 f"{b['n']} {pc(b['mean'])} {(b['win'] if b['n'] else float('nan')):.0%} {pc(b['mean']-b['base'])} {pc(b['worst'])} {pc(b['mdd'])} {pc(b['stop'])} {pc(b['topix'])} | {x['sim']:.3f}")
L.append("\n## 同時に当てはまるか(くせの日・間引き前、2016-01-04〜)")
for p, v in co.items():
    L.append(f"{p}: 件数{v['n']} 2銘柄以上が同じ日 {v['same2']}日 3銘柄同じ日 {v['same3']}日 / 他の銘柄も3営業日以内に当てはまった割合 {v['near_share']:.0%}")
L.append("日々の騰落率の相関: " + " / ".join(f"{k} {v:.2f}" for k, v in corr.items()))
open(os.path.join(HERE, "out", "eval.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
