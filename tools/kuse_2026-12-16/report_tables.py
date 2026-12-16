"""out/results.json から報告書用の一覧表(Markdown)を作る(判定には関わらない、書き写しの間違いを防ぐため)。出力 out/tables.md"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import defs
d = json.load(open(os.path.join(HERE, "out", "results.json")))
pc = lambda v: "-" if v != v else f"{v*100:+.2f}%"
def why(r):
    a, b = r["pre"], r["post"]
    if r["verdict"] != "まだ分からない": return r["verdict"]
    if a["n"] < 15 or b["n"] < 8: return "件数不足"
    if (a["mean"] > a["base"]) != (b["mean"] > b["base"]): return "片方の期間だけ良い"
    return "両方良いが前の期間の95%の幅の下の端が0以下"
L = []
for c in ("9984", "5803", "7011"):
    L.append(f"\n### {c} 全27回の一覧\n")
    L.append("| 形 | 持ち日数 | 判定 | 理由 | 前:件数 | 前:平均 | 前:勝率 | 前:差 | 前:95%下端 | 後:件数 | 後:平均 | 後:勝率 | 後:差 | 最悪の1回(前/後) | 持っている間の最大の下げ(前/後) | 損切り−5%時の平均(前/後) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in d["res"]:
        if r["code"] != c: continue
        a, b = r["pre"], r["post"]; wb = f"{b['win']:.0%}" if b["n"] else "-"; wa = f"{a['win']:.0%}" if a["n"] else "-"
        L.append(f"| {r['pat']} {defs.NAMES[r['pat']]} | {r['h']}日 | **{r['verdict']}** | {why(r)} | {a['n']} | {pc(a['mean'])} | {wa} | {pc(a['mean']-a['base'])} | {pc(a['lo95'])} | {b['n']} | {pc(b['mean'])} | {wb} | {pc(b['mean']-b['base'])} | {pc(a['worst'])}/{pc(b['worst'])} | {pc(a['mdd'])}/{pc(b['mdd'])} | {pc(a['stop'])}/{pc(b['stop'])} |")
open(os.path.join(HERE, "out", "tables.md"), "w").write("\n".join(L) + "\n")
