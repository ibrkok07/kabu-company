"""件を作る(定義は defs.py で先に固定)。使い方: python3 -I build.py → out/q1.json, out/q2.json, out/qb.json と取れた件数の記録"""
import os, sys, json, re, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); sys.path.insert(0, HERE)
from defs import *
CASH = os.path.join(HERE, "..", "cash_2026-12-12", "out")
E = json.load(open(os.path.join(OUT, "events.json")))["ev"]
BS = json.load(open(os.path.join(OUT, "bs_pdf.json")))
HL = json.load(open(os.path.join(OUT, "headlines.json")))
QD = {}
for l in open(os.path.join(OUT, "pdf_queue.txt")).read().splitlines():
    v = l.split("\t"); QD[(v[0], v[1])] = f"{v[2][:4]}-{v[2][4:6]}-{v[2][6:]}"
def ym_add(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]); m += k; y += (m - 1) // 12; m = (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"
def ym_diff(a, b): return (int(a[:4]) - int(b[:4])) * 12 + int(a[5:7]) - int(b[5:7])
def load_y(c):
    if not os.path.exists(os.path.join(CASH, "yahoo_m", c + ".done")): return None
    R = {}
    for line in open(os.path.join(CASH, "yahoo_m", c + ".csv")):
        v = line.strip().split(",")
        if len(v) < 8 or v[1][:7] > "2026-11": continue
        R[v[1][:7]] = float(v[7])
    return R
T = load_y("1306")
def outcomes(Y, M):
    s = {}
    for h in HS:
        M2 = ym_add(M, MONTHS[h])
        if M2 in Y and M in Y and M2 in T and M in T and Y[M] > 0:
            s[f"x{h}"] = ((Y[M2] / Y[M] - 1) - (T[M2] / T[M] - 1)) * 100
    return s
def asof(M): return f"{M}-{ANN_DAY:02d}"
def months(a, b):
    out = []; m = a
    while m <= b: out.append(m); m = ym_add(m, 1)
    return out
log = []
# ---------- 問1 ----------
Q1 = []; q1info = {}
for c, e in E.items():
    Y = load_y(c)
    if not Y: q1info[c] = "株価なし"; continue
    pl = [x for x in e["pl"] if x["ann"]]
    pts = {}   # fy -> (使える日, 流動比率, 出どころ)
    keys = sorted(k for k in BS if k.startswith(c + "_"))
    for k in keys:
        v = BS[k]
        if not v["ok"]: continue
        ann = v["ann"]; fy = next((x["fy"] for x in pl if x["ann"] == ann), None)
        if not fy: continue
        avail = max(ann, QD.get((c, ann), ann))
        pts[fy] = (avail, v["cr"], "当期")
        i = [x["fy"] for x in pl].index(fy)
        if i > 0 and pl[i-1]["fy"] not in pts:
            pts[pl[i-1]["fy"]] = (pl[i-1]["ann"], v["cr_prev"], "前期欄")
    if not pts:
        q1info[c] = "流動比率が取れない(" + ",".join(BS[k].get("why", "") for k in keys if not BS[k]["ok"]) + ("短信が見つからない" if not keys else "") + ")"; continue
    n0 = len(Q1)
    for M in months(Q1_FROM, Q1_TO):
        ann_ok = [x for x in pl if x["ann"] <= asof(M)]
        if not ann_ok: continue
        fy = ann_ok[-1]["fy"]
        if fy not in pts or pts[fy][0] > asof(M): continue
        if ym_diff(M, fy.replace(".", "-")) > STALE_MONTHS: continue
        s = dict(code=c, date=M, fy=fy, cr=pts[fy][1], src=pts[fy][2], g=cr_band(pts[fy][1]), ind=e["ind"], market=e["market"])
        s.update(outcomes(Y, M)); Q1.append(s)
    q1info[c] = f"使えた {len(Q1)-n0}件"
# ---------- 問2 ----------
def hl_on(c, d): return [t for dd, t in HL.get(c, {}).get("h", []) if dd == d]
def covered(c, d):
    pages = HL.get(c, {}).get("pages", [])
    if d >= LINK_FROM: return "n2main" in pages
    return ("n2_" + d[:7].replace("-", "") + "00") in pages
Q2 = []; QB = []; q2info = {}; revlog = {"down": 0, "up": 0, None: 0, "未取得": 0}
for c, e in E.items():
    Y = load_y(c)
    if not Y: q2info[c] = "株価なし"; continue
    revs = []
    for x in e["ev"]:
        if x["kind"] != "修" or x["date"] < "2023-01-01": continue
        if not covered(c, x["date"]): revs.append((x["date"], "未取得", False)); revlog["未取得"] += 1; continue
        h = hl_on(c, x["date"]); d = rev_dir(h); revlog[d] += 1
        revs.append((x["date"], d, any_down(h)))
    def D(lo, hi, allmode=False):   # lo < 日付 <= hi
        X = [r for r in revs if lo < r[0] <= hi]
        if any(r[1] == "未取得" for r in X): return None
        return sum(1 for r in X if (r[2] if allmode else r[1] == "down"))
    n0 = len(Q2)
    for M in months(Q2_FROM, Q2_TO):
        lo = f"{ym_add(M, -LOOKBACK_M)}-{ANN_DAY:02d}"; hi = asof(M)
        d = D(lo, hi)
        if d is None: continue
        s = dict(code=c, date=M, d=d, g=d_band(d), d_all=D(lo, hi, True), ind=e["ind"], market=e["market"])
        s.update(outcomes(Y, M)); Q2.append(s)
    q2info[c] = f"使えた {len(Q2)-n0}件"
    # 期初予想と実績
    pl = e["pl"]
    for x in e["ev"]:
        if x["kind"] != "初" or x["date"] < LINK_FROM: continue
        fy = x["fy"]; rows = [r["fy"] for r in pl]
        if fy not in rows: continue
        i = rows.index(fy); act = pl[i]
        if not act["ann"] or act["ann"] > "2026-12-12" or i == 0: continue
        if "変" in act["acc"] or "変" in pl[i-1]["acc"]: continue
        if not covered(c, x["date"]): continue
        g = None
        for h in hl_on(c, x["date"]):
            g = initial_growth(h)
            if g: break
        if not g: QB.append(dict(code=c, fy=fy, ok=False, why="見出しで期初予想の%が読めない")); continue
        col = {"経常": "ord", "税引き前": "ord", "営業": "op", "最終": "net"}[g[0]]
        prior, actual = pl[i-1][col], act[col]
        if prior is None or actual is None or prior <= 0: QB.append(dict(code=c, fy=fy, ok=False, why="前期の実績が0以下・欠け")); continue
        fc = prior * g[1]; r = actual / fc - 1 if fc > 0 else None
        if r is None: QB.append(dict(code=c, fy=fy, ok=False, why="期初予想が0以下")); continue
        y0 = x["date"]; lo = f"{int(y0[:4])-2:04d}{y0[4:]}"
        # 発表日の前24か月(発表日当日は含まない)
        X = [rv for rv in revs if lo <= rv[0] < y0]
        if any(rv[1] == "未取得" for rv in X): QB.append(dict(code=c, fy=fy, ok=False, why="修正の見出しが未取得")); continue
        d = sum(1 for rv in X if rv[1] == "down")
        QB.append(dict(code=c, fy=fy, ok=True, init_date=y0, item=g[0], growth=g[1], prior=prior, actual=actual, fc=fc, r=r,
                       miss=r < MISS, d=d, g=d_band(d), ind=e["ind"]))
for S in (Q1, Q2):
    dates = sorted({s["date"] for s in S}); di = {d: k for k, d in enumerate(dates)}
    for s in S: s["di"] = di[s["date"]]
json.dump(dict(samples=Q1, info=q1info), open(os.path.join(OUT, "q1.json"), "w"), ensure_ascii=False)
json.dump(dict(samples=Q2, info=q2info, revlog={str(k): v for k, v in revlog.items()}), open(os.path.join(OUT, "q2.json"), "w"), ensure_ascii=False)
json.dump(QB, open(os.path.join(OUT, "qb.json"), "w"), ensure_ascii=False)
from collections import Counter
print("問1 件数", len(Q1), "銘柄", len({s['code'] for s in Q1}), "段", Counter(s["g"] for s in Q1))
print("問1 使えない理由", Counter(v if not v.startswith("使えた") else "使えた" for v in q1info.values()))
print("問2 件数", len(Q2), "銘柄", len({s['code'] for s in Q2}), "段", Counter(s["g"] for s in Q2))
print("問2 修正の向き(2023年以降の「修」)", revlog)
print("B 期初予想", Counter(x["ok"] for x in QB), Counter(x.get("why") for x in QB if not x["ok"]), "段", Counter(x["g"] for x in QB if x["ok"]))
