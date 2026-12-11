"""改定案(⑥200日線乖離と地合い)の過去データでの効き方(2026-12-11 戦略企画部 練 直人)。
既存の件のデータをそのまま使う(新しく株価は取らない):
  新しい期間 2018-03〜2021-11: ../kairi_2026-12-10b/out/new.json(97銘柄)
  前回の期間 2022-01〜2025-08: ../kairi_2026-12-10/out/long.json(103銘柄、3350を除く)
x20/x60 = その後20/60営業日のTOPIX(1306)比(%)。mkt_above200 = 1306の終値が200日線より上。
使い方: python3 schemes6.py > out_schemes6.txt"""
import json, os, statistics as st, collections
H = os.path.dirname(os.path.abspath(__file__))
P = {"新しい期間2018-21": os.path.join(H, "..", "kairi_2026-12-10b", "out", "new.json"),
     "前回の期間2022-25": os.path.join(H, "..", "kairi_2026-12-10", "out", "long.json")}

def s6_now(d):  # v6の⑥(200日線乖離、境界は「以上」を上の段)
    if d >= 0.30: return 2
    if d >= 0.20: return 4
    if d >= 0.15: return 9
    if d >= 0.10: return 13
    if d >= 0.05: return 18
    if d >= 0: return 20
    if d >= -0.20: return 22
    return 18

def h1(s): return s["d200"] < -0.30 and not s["mkt_above200"]
def down(s): return not s["mkt_above200"]

SCH = {
 "案A 今のまま(参考記録)": lambda s: s6_now(s["d200"]),
 "案B −30%より下×TOPIX下だけ18→22": lambda s: 22 if h1(s) else s6_now(s["d200"]),
 "案C 案B+別枠+3(計25)": lambda s: 25 if h1(s) else s6_now(s["d200"]),
 "案D −20%より下をすべて22(並びを平らに)": lambda s: 22 if s["d200"] < -0.20 else s6_now(s["d200"]),
 "案E −20%より下×TOPIX下は22、TOPIX上は18": lambda s: 22 if (s["d200"] < -0.20 and down(s)) else s6_now(s["d200"]),
}

def row(X, h):
    v = [s[f"x{h}"] for s in X if f"x{h}" in s]
    if not v: return "0件"
    return f"{len(v)}件({len({s['code'] for s in X if f'x{h}' in s})}銘柄) 平均{st.mean(v):+.2f}% 中央{st.median(v):+.2f}% 勝率{sum(x>0 for x in v)/len(v)*100:.0f}%"

def mean(X, h):
    v = [s[f"x{h}"] for s in X if f"x{h}" in s]
    return st.mean(v) if v else float("nan")

for pname, f in P.items():
    S = json.load(open(f))["samples"]
    print(f"\n######## {pname}: {len(S)}件 {len({s['code'] for s in S})}銘柄 {min(s['date'] for s in S)}〜{max(s['date'] for s in S)}")
    for name, fn in SCH.items():
        ch = [s for s in S if fn(s) != s6_now(s["d200"])]
        print(f"\n■ {name}  点が変わる件数 {len(ch)}件({len(ch)/len(S)*100:.1f}%・{len({s['code'] for s in ch})}銘柄)")
        if ch:
            for h in (20, 60): print(f"   変わる件 {h}日後: {row(ch, h)}")
        g = collections.defaultdict(list)
        for s in S: g[fn(s)].append(s)
        for p in sorted(g, reverse=True):
            print(f"   ⑥{p:>2}点: 20日後 {row(g[p], 20)} / 60日後 {row(g[p], 60)}")
        # 22点(以上)の段 − 18点の段(−20%より下に残った分)。並びが成績と合うか
        for h in (20, 60):
            top = [s for s in S if fn(s) >= 22]; low18 = [s for s in S if fn(s) == 18 and s["d200"] < -0.20]
            print(f"   {h}日後: (22点以上の段)−(−20%より下で18点のまま) = {mean(top,h)-mean(low18,h):+.2f}pt" if low18 else f"   {h}日後: −20%より下で18点のままの件なし")
