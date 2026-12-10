"""−20%・−30%のグループが、どの銘柄・どの時期に集中しているかを数える(結果の読み方の確認用)。
使い方: python3 concentration.py out/long.json out/kt.json > out/concentration.txt"""
import sys, json, collections, statistics as st
for p in sys.argv[1:3]:
    S = json.load(open(p))["samples"]
    print("=====", p)
    for m in (200, 25, 75):
        for lo, hi, lab in ((-0.30, -0.20, "−20〜−30%"), (-9, -0.30, "−30%未満")):
            X = [s for s in S if lo <= s[f"d{m}"] < hi] if lab.startswith("−20") else [s for s in S if s[f"d{m}"] < -0.30]
            if not X: print(m, lab, "0件"); continue
            byc = collections.defaultdict(list)
            for s in X: byc[s["code"]].append(s)
            top = sorted(byc.items(), key=lambda kv: -len(kv[1]))[:6]
            ym = collections.Counter(s["date"][:7] for s in X)
            print(f"{m}日線 {lab}: {len(X)}件 {len(byc)}銘柄")
            print("  多い銘柄: " + ", ".join(f"{c}({X0[0]['grp']}・{X0[0]['ind'][:14]}) {len(X0)}件 60日後平均{st.mean([s['x60'] for s in X0 if 'x60' in s]) if any('x60' in s for s in X0) else float('nan'):+.1f}%" for c, X0 in top))
            print("  多い月: " + ", ".join(f"{k} {v}" for k, v in ym.most_common(6)))
