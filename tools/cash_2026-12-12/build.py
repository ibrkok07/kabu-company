"""件(銘柄×評価月)を作る。定義は defs.py(先に固定)。
使い方: python3 -I build.py > out/build_log.txt  → out/samples.json"""
import os, sys, json, csv, glob, re
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)
from defs import *

def ym_add(ym, k):
    y, m = int(ym[:4]), int(ym[5:7]); m += k; y += (m - 1) // 12; m = (m - 1) % 12 + 1
    return f"{y:04d}-{m:02d}"
def ym_diff(a, b):  # a - b (月)
    return (int(a[:4]) - int(b[:4])) * 12 + int(a[5:7]) - int(b[5:7])
def load_y(c):
    p = os.path.join(OUT, "yahoo_m", c + ".csv")
    if not os.path.exists(os.path.join(OUT, "yahoo_m", c + ".done")): return None
    R = {}
    for line in open(p):
        v = line.strip().split(",")
        if len(v) < 8: continue
        ym = v[1][:7]
        if ym > "2026-11": continue          # 2026年12月はまだ途中
        R[ym] = (float(v[5]), float(v[7]))  # 終値, 調整後終値
    return R
jpx = {}
lines = open(os.path.join(HERE, "..", "kairi_2026-12-10", "out", "jpx_list_20261210.csv"), encoding="utf-8").read().splitlines()[1:]
for r in csv.DictReader(lines): jpx[r["code"]] = r
T = load_y("1306")
codes = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(OUT, "kabutan", "*.json")))
S = []; info = {}
for c in codes:
    K = json.load(open(os.path.join(OUT, "kabutan", c + ".json")))
    ind = jpx.get(c, {}).get("industry"); mk = jpx.get(c, {}).get("market")
    if ind in EXCLUDE_IND: info[c] = "対象外(金融)"; continue
    Y = load_y(c)
    if not Y: info[c] = "株価なし(Yahoo未取得・失敗)"; continue
    bs = {b["fy"]: b for b in K["bs"] if b.get("bps") and b.get("eq") and re.fullmatch(r"\d\d/\d\d/\d\d", b.get("ann") or "")}  # 追記2: 発表日が「－」(上場前の期)は使わない
    cf = {x["fy"]: x for x in K["cf"] if x.get("cash") is not None}
    pl = {x["fy"]: x for x in K["pl"]}
    fys = sorted(f for f in bs if f in cf)
    if not fys: info[c] = "財務の表が使えない"; continue
    def fofs(fy):
        r = Y.get(fy.replace(".", "-"))
        return r[1] / r[0] if r and r[0] else None
    # 株数の確かめ(最新の期 × 取得時点の株価 vs 株探の時価総額)
    last = fys[-1]; b = bs[last]; sh = b["eq"] * 1e6 / b["bps"]; f = fofs(last)
    if not K.get("price_now"):   # 追記1: 取得日に売買がなく株探の株価が「－」のときは、Yahoo 月足の 2026-12 の行(12/11 時点の終値)で代える
        for line in open(os.path.join(OUT, "yahoo_m", c + ".csv")):
            v = line.strip().split(",")
            if len(v) >= 8 and v[1].startswith("2026-12"): K["price_now"] = float(v[5])
    if f is None or not K.get("price_now") or not K.get("mcap_oku_now"):
        info[c] = "株数の確かめができない(期末月の株価なし等)"; continue
    est = K["price_now"] * sh / f / 1e8; ratio = est / K["mcap_oku_now"]
    if not (MCAP_CHECK[0] <= ratio <= MCAP_CHECK[1]):
        info[c] = f"株数の確かめで除外(推定{est:.0f}億/株探{K['mcap_oku_now']:.0f}億)"; continue
    n0 = len(S)
    for M in sorted(Y):
        if M < EVAL_FROM or M > EVAL_TO: continue
        cand = []
        for fy in fys:
            a = bs[fy]["ann"]; ad = f"20{a[:2]}-{a[3:5]}"; dd = int(a[6:8])
            if ad < M or (ad == M and dd <= ANN_DAY): cand.append(fy)
        if not cand: continue
        fy = cand[-1]
        if ym_diff(M, fy.replace(".", "-")) > STALE_MONTHS: continue
        f = fofs(fy)
        if f is None: continue
        b = bs[fy]; x = cf[fy]; sh = b["eq"] * 1e6 / b["bps"]
        mcap = Y[M][1] * sh / f
        if mcap <= 0: continue
        cash = x["cash"] * 1e6
        debt = (b["de"] or 0) * b["eq"] * 1e6
        liab = (b["ta"] - b["eq"]) * 1e6
        op = pl[fy]["op"] if fy in pl and pl[fy]["op"] is not None else x.get("op")
        i = fys.index(fy); prev = cf[fys[i-1]]["cash"] if i > 0 else None
        s = dict(code=c, date=M, fy=fy, a=cash / mcap, b=(cash - debt) / mcap, c=(cash - liab) / mcap,
                 mcap_oku=mcap / 1e8, op=op, fcf=x.get("fcf"), de_missing=b["de"] is None,
                 cashdown=(None if prev is None else x["cash"] < prev), market=mk, ind=ind)
        s["ga"] = bk3(s["a"]); s["gb"] = bk3(s["b"]); s["gc"] = bkc(s["c"]); s["pf"] = prof(op, x.get("fcf"))
        for h in HS:
            M2 = ym_add(M, MONTHS[h])
            if M2 in Y and M2 in T and M in T:
                s[f"x{h}"] = ((Y[M2][1] / Y[M][1] - 1) - (T[M2][1] / T[M][1] - 1)) * 100
        S.append(s)
    info[c] = f"使えた {len(S)-n0}件"
dates = sorted({s["date"] for s in S}); di = {d: k for k, d in enumerate(dates)}
for s in S: s["di"] = di[s["date"]]
json.dump(dict(samples=S, info=info), open(os.path.join(OUT, "samples.json"), "w"), ensure_ascii=False)
print("件数", len(S), "銘柄", len({s['code'] for s in S}))
for c, v in sorted(info.items()):
    if not v.startswith("使えた"): print(c, v)
