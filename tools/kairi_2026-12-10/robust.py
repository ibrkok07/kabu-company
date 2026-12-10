"""(後から加えた確認。判定には使わない)200日線−30%未満などで、1銘柄を抜いたときの差と、銘柄ごとに平均してから平均した値。
使い方: python3 robust.py out/long.json > out/robust.txt"""
import sys, json, collections, statistics as st
S = json.load(open(sys.argv[1]))["samples"]
def grp(s, m):
    d = s[f"d{m}"]; return 0 if d >= -0.1 else 1 if d >= -0.2 else 2 if d >= -0.3 else 3
for m, g in ((200, 3), (200, 2), (25, 2), (25, 3), (75, 3)):
    for h in (20, 60):
        X = [s for s in S if f"x{h}" in s]
        g0 = st.mean(s[f"x{h}"] for s in X if grp(s, m) == 0)
        G = [s for s in X if grp(s, m) == g]
        if not G: continue
        byc = collections.defaultdict(list)
        for s in G: byc[s["code"]].append(s[f"x{h}"])
        loo = sorted((st.mean([v for c2, L in byc.items() if c2 != c for v in L]) - g0, c) for c in byc if len(byc) > 1)
        eq = st.mean(st.mean(L) for L in byc.values()) - g0
        pos = sum(1 for L in byc.values() if st.mean(L) > g0)
        print(f"{m}日線 G{g} {h}日後: 差 {st.mean(s[f'x{h}'] for s in G) - g0:+.2f}pt / 銘柄ごとに平均してから {eq:+.2f}pt / G0より良かった銘柄 {pos}/{len(byc)} / 1銘柄抜き 最小 {loo[0][0]:+.2f}({loo[0][1]}を抜く) 最大 {loo[-1][0]:+.2f}({loo[-1][1]}を抜く)")
    # 時期を除く: 2024-08 を除いた場合
    for h in (20, 60):
        X = [s for s in S if f"x{h}" in s and not s["date"].startswith("2024-08")]
        g0 = st.mean(s[f"x{h}"] for s in X if grp(s, m) == 0); G = [s[f"x{h}"] for s in X if grp(s, m) == g]
        if G: print(f"   2024年8月を除く {h}日後: {len(G)}件 差 {st.mean(G) - g0:+.2f}pt")
