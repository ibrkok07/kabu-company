"""乖離率検証の件数(銘柄×日)を作る。定義は defs.py(先に固定)。
使い方: python3 build.py long out/long.json   … 長い期間(Yahoo、72銘柄+足した40銘柄)
        python3 build.py kt   out/kt.json     … 今年の期間(kabutore、本採点などを除く)"""
import sys, os, json, gzip, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "yuisei_2026-12-08"))
sys.path.insert(0, os.path.join(HERE, "..", "v4an_2026-12-08"))
from defs import MAS, HS, dev, sigma120, zdev, knife_feats, sma

def load_gz(p, D=None):
    D = D if D is not None else collections.defaultdict(list)
    with gzip.open(p, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or line.startswith("code"): continue
            c, d, o, cl, h, l, v = line.strip().split(",")
            D[c].append((d, float(o), float(cl), float(h), float(l), float(v)))
    for c in D: D[c].sort()
    return D

JPX = {r["code"]: r for r in csv.DictReader(l for l in open(os.path.join(HERE, "out", "jpx_list_20261210.csv"), encoding="utf-8") if not l.startswith("#"))}
mode, outp = sys.argv[1], sys.argv[2]
if mode == "long":
    import universe_long as U
    P = load_gz(os.path.join(HERE, "..", "v4an_2026-12-08", "out", "prices_yahoo_20210401_20250930.csv.gz"))
    G = dict(U.groups())
    addp = os.path.join(HERE, "out", "prices_yahoo_added_20210401_20250930.csv.gz")
    A = load_gz(addp) if os.path.exists(addp) else {}
    for c in A:
        P[c] = A[c]; G[c] = "追加"
else:
    import universe as U
    P = load_gz(os.path.join(HERE, "..", "yuisei_2026-12-08", "out", "prices_kabutore_20261208.csv.gz"))
    G = {c: g for c, g in U.groups().items() if c not in {"8918", "2726", "3091"} and g != "本採点"}
tp = P["1306"]; TD = [r[0] for r in tp]; TC = [r[2] for r in tp]; TIDX = {d: k for k, d in enumerate(TD)}
dates = TD[199:len(TD)-20:5]
out = []; used = {}; jumps = {}
for code, grp in G.items():
    r = P.get(code, [])
    if len(r) < 221: used[code] = 0; continue
    D = [x[0] for x in r]; C = [x[2] for x in r]; V = [x[5] for x in r]; idx = {d: k for k, d in enumerate(D)}
    big = [D[k] for k in range(1, len(C)) if abs(C[k] / C[k-1] - 1) > 0.45]
    if big and not os.environ.get("KAIRI_KEEP_JUMPS"): jumps[code] = big; used[code] = 0; continue  # KAIRI_KEEP_JUMPS=1 は感度確認用(判定には使わない)
    n = 0
    for d in dates:
        i = idx.get(d)
        if i is None or i < 199 or V[i] <= 0: continue
        ti = TIDX[d]
        s = sigma120(C, i)
        o = dict(code=code, grp=grp, date=d, di=dates.index(d), sig=s,
                 market=JPX.get(code, {}).get("market", "?"), ind=JPX.get(code, {}).get("industry", "?"))
        for m in MAS:
            o[f"d{m}"] = dev(C, i, m); o[f"td{m}"] = dev(TC, ti, m)
            o[f"z{m}"] = zdev(o[f"d{m}"], s, m); o[f"r{m}"] = o[f"d{m}"] - o[f"td{m}"]
        o["rev20"], o["vr"] = knife_feats(C, V, i)
        o["mkt_above200"] = TC[ti] > sma(TC, ti, 200)
        for h in HS:
            if i + h < len(r) and ti + h < len(TD) and D[i+h] == TD[ti+h]:
                f = C[i+h] / C[i] - 1; tt = TC[ti+h] / TC[ti] - 1
                o[f"x{h}"] = (f - tt) * 100; o[f"t{h}"] = tt * 100; o[f"f{h}"] = f * 100
        if "x20" not in o: continue
        out.append(o); n += 1
    used[code] = n
json.dump(dict(samples=out, dates=dates, used=used, jumps=jumps), open(outp, "w"), ensure_ascii=False)
print(mode, len(out), "件", dates[0], "〜", dates[-1], len(dates), "日 銘柄", sum(1 for v in used.values() if v),
      "/ 使えなかった銘柄", [c for c, v in used.items() if not v], "/ 段差で除いた", jumps)
