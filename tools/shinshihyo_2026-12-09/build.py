"""新指標の検証用の件数(銘柄×日)を作る。
使い方: python3 build.py long out/long.json   … 長い期間(Yahoo、72銘柄)
        python3 build.py kt   out/kt.json     … 今年の期間(kabutore、166銘柄)
各件に indicators.py の13指標、採点表の⑥〜⑫(tools/yuisei_2026-12-08/tech.py)、20/60営業日後のTOPIX(1306)比を付ける。"""
import sys, os, json, gzip, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "yuisei_2026-12-08"))
sys.path.insert(0, os.path.join(HERE, "..", "v4an_2026-12-08"))
from indicators import indicators, topix_ret, KEYS, s6_v4
from tech import tech_scores, rsi_series

def load_gz(p):
    D = collections.defaultdict(list)
    with gzip.open(p, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or line.startswith("code"): continue
            c, d, o, cl, h, l, v = line.strip().split(",")
            D[c].append((d, float(o), float(cl), float(h), float(l), float(v)))
    for c in D: D[c].sort()
    return D

mode, outp = sys.argv[1], sys.argv[2]
if mode == "long":
    import universe_long as U
    P = load_gz(os.path.join(HERE, "..", "v4an_2026-12-08", "out", "prices_yahoo_20210401_20250930.csv.gz"))
    G = U.groups()
else:
    import universe as U
    P = load_gz(os.path.join(HERE, "..", "yuisei_2026-12-08", "out", "prices_kabutore_20261208.csv.gz"))
    G = {c: g for c, g in U.groups().items() if c not in {"8918", "2726", "3091"}}
tp = P["1306"]; TD = [r[0] for r in tp]; TC = [r[2] for r in tp]; TIDX = {d: k for k, d in enumerate(TD)}
tr = topix_ret(tp)
if mode == "long":
    dates = [d for d in TD[252:len(TD)-20:5] if d <= "2025-06-30"]
else:
    dates = TD[199:len(TD)-20:5]
out = []; used = {}
for code, grp in G.items():
    r = P.get(code, [])
    if len(r) < 220: used[code] = 0; continue
    D = [x[0] for x in r]; C = [x[2] for x in r]; idx = {d: k for k, d in enumerate(D)}; rsi = rsi_series(C)
    n = 0
    for d in dates:
        i = idx.get(d)
        if i is None or i < 199 or i + 20 >= len(r): continue
        if r[i][5] <= 0: continue
        t = tech_scores(r, i, rsi)
        if t is None: continue
        o = indicators(r, i, tr)
        o.update(dev200=t["dev200"], s6v4=s6_v4(t["dev200"]), gap5_25=t["gap5_25"], rsi=t["rsi"], T3=t["T"])
        ti = TIDX[d]
        for h in (20, 60):
            if i + h < len(r) and ti + h < len(TD) and D[i+h] == TD[ti+h]:
                f = C[i+h] / C[i] - 1; tt = TC[ti+h] / TC[ti] - 1
                o[f"x{h}"] = (f - tt) * 100; o[f"t{h}"] = tt * 100
        if "x20" not in o: continue
        o["mkt_above200"] = TC[ti] > sum(TC[ti-199:ti+1]) / 200
        o.update(code=code, grp=grp, date=d); out.append(o); n += 1
    used[code] = n
json.dump(dict(samples=out, dates=dates, used=used), open(outp, "w"), ensure_ascii=False)
print(mode, len(out), "件", dates[0], "〜", dates[-1], len(dates), "日 銘柄", sum(1 for v in used.values() if v),
      "使えなかった銘柄", [c for c, v in used.items() if not v])
