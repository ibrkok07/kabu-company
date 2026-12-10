"""新しい期間(2017-06〜2021-12)の件数(銘柄×日)を作る。定義は前回の defs.py と defs_b.py(先に固定)。
使い方: python3 build_b.py 取得ディレクトリ out/new.json          … 主(段差ルールどおり)
        KAIRI_KEEP_REAL=1 python3 build_b.py 取得ディレクトリ out/new_keepreal.json … 参考(本当の動きと分かった銘柄を戻す)
同時に out/prices_yahoo_20170601_20211230.csv.gz(使った日足)と out/jumps.txt(段差の一覧)を書く。"""
import sys, os, json, gzip, csv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kairi_2026-12-10")); sys.path.insert(0, os.path.join(HERE, "..", "v4an_2026-12-08"))
from defs import MAS, HS, dev, sigma120, zdev, knife_feats, sma
from data import load_yahoo
YH = sys.argv[1]; outp = sys.argv[2]; KEEP = os.environ.get("KAIRI_KEEP_REAL")
prev = json.load(open(os.path.join(HERE, "..", "kairi_2026-12-10", "out", "long.json")))
GRP = {s["code"]: s["grp"] for s in prev["samples"]}; GRP["3350"] = "追加"
order = open(os.path.join(HERE, "out", "fetch_order.txt")).read().split()
P = {c: load_yahoo(c, YH) for c in order}
missing = [c for c in order if not P[c]]

def raw_factor(code):
    """調整係数(調整後終値÷終値)を日付ごとに。分割かどうかの確かめに使う"""
    f = {}
    for row in csv.reader(open(os.path.join(YH, code + ".csv"))):
        if float(row[5]) > 0: f[row[1]] = (float(row[5]), float(row[7]) / float(row[5]))
    return f

with gzip.open(os.path.join(HERE, "out", "prices_yahoo_20170601_20211230.csv.gz"), "wt", encoding="utf-8") as f:
    f.write("# 出典 https://finance.yahoo.co.jp/quote/コード.T/history (期間 2017-06-01〜2021-12-30、日足、ページ送り) 取得 2026-12-10〜11 UTC。分割調整後\ncode,date,open,close,high,low,volume\n")
    for c in order:
        for r in P[c]: f.write(c + "," + ",".join(f"{x:.4f}" if isinstance(x, float) else x for x in r) + "\n")

tp = P["1306"]; TD = [r[0] for r in tp]; TC = [r[2] for r in tp]; TIDX = {d: k for k, d in enumerate(TD)}
dates = TD[199:len(TD)-20:5]
out = []; used = {}; jumps = {}; jl = []
for code in order:
    if code == "1306": continue
    r = P[code]
    if len(r) < 221: used[code] = 0; continue
    D = [x[0] for x in r]; C = [x[2] for x in r]; V = [x[5] for x in r]; idx = {d: k for k, d in enumerate(D)}
    big = [k for k in range(1, len(C)) if abs(C[k] / C[k-1] - 1) > 0.45]
    real = None
    if big:
        F = raw_factor(code); real = True
        for k in big:
            a, b = F.get(D[k-1]), F.get(D[k])
            split = bool(a and b and abs(a[1] / b[1] - 1) > 0.01)
            if split: real = False
            jl.append(f"{code} {D[k-1]}→{D[k]} 調整後終値 {C[k-1]:.1f}→{C[k]:.1f} ({C[k]/C[k-1]-1:+.1%}) 元の終値 {a[0] if a else '?'}→{b[0] if b else '?'} 調整係数 {'変化あり=分割など' if split else '変化なし=本当の値動き'}")
        jumps[code] = dict(days=[D[k] for k in big], real=real)
        if not (KEEP and real): used[code] = 0; continue
    n = 0
    for d in dates:
        i = idx.get(d)
        if i is None or i < 199 or V[i] <= 0: continue
        ti = TIDX[d]; s = sigma120(C, i)
        o = dict(code=code, grp=GRP.get(code, "?"), date=d, di=dates.index(d), sig=s)
        for m in MAS:
            o[f"d{m}"] = dev(C, i, m); o[f"td{m}"] = dev(TC, ti, m)
        o["mkt_above200"] = TC[ti] > sma(TC, ti, 200)
        for h in HS:
            if i + h < len(r) and ti + h < len(TD) and D[i+h] == TD[ti+h]:
                f_ = C[i+h] / C[i] - 1; tt = TC[ti+h] / TC[ti] - 1
                o[f"x{h}"] = (f_ - tt) * 100; o[f"t{h}"] = tt * 100
        if "x20" not in o: continue
        out.append(o); n += 1
    used[code] = n
json.dump(dict(samples=out, dates=dates, used=used, jumps=jumps, missing=missing), open(outp, "w"), ensure_ascii=False)
if not KEEP: open(os.path.join(HERE, "out", "jumps.txt"), "w").write("# 日次騰落率の絶対値が45%を超えた日(新しい期間)\n" + "\n".join(jl) + "\n")
print(len(out), "件", dates[0] if dates else "", "〜", dates[-1] if dates else "", len(dates), "日 / 使った銘柄", sum(1 for v in used.values() if v),
      "/ 取れなかった", missing, "/ 段差で除いた", {c: v["real"] for c, v in jumps.items() if not used.get(c)})
