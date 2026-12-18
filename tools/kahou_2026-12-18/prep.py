"""株探の決算ページ(2026-12-12 取得)の修正履歴から「修」の行(日付・期・矢印)を取り出し、見出しと合わせて向きを決める(defs の(1)(2))。
使い方: python3 -I prep.py → out/revs.json と out/need_check.txt(開示一覧で確かめる件)"""
import os, re, gzip, json, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); sys.path.insert(0, HERE)
from defs import *
CASH = os.path.join(HERE, "..", "cash_2026-12-12", "out", "kabutan_html")
codes = [c for c in open(os.path.join(OUT, "codes.txt")).read().split() if c != "1306"]
HL = json.load(open(os.path.join(HERE, "..", "safety_2026-12-13", "out", "headlines.json")))
R = {}; need = []
from collections import Counter; cnt = Counter()
for c in codes:
    t = gzip.open(os.path.join(CASH, c + ".html.gz"), "rt", errors="replace").read()
    i = t.find("fin_year_forecast_d"); j = t.find("fin_year_growth_d", i)
    seg = t[i:j]; fy = None; rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>\s*(?=<tr|</tbody)", seg, re.S):
        m = re.search(r'td_hpd"[^>]*>(\d{4}\.\d\d)', tr)
        if m: fy = m.group(1)
        d = re.search(r'tac fs14">(\d\d)/(\d\d)/(\d\d)</td>\s*<td class="tal fs12">(初|修|実)', tr)
        if not d: continue
        arr = []
        a = re.search(r'<table class="arrow"><tr>(.*?)</tr></table>', tr, re.S)
        if a:
            arr = [re.sub(r"<[^>]+>|&nbsp;|\s", "", x) for x in re.findall(r"<td[^>]*>(.*?)</td>", a.group(1))]
        rows.append(dict(fy=fy, date=f"20{d.group(1)}-{d.group(2)}-{d.group(3)}", kind=d.group(4), arr=arr))
    revs = []
    hl = HL.get(c, {}).get("h", [])
    for r in rows:
        if r["kind"] != "修" or r["date"] < "2025-03-01": continue
        hs = [h for d, h in hl if d == r["date"]]
        ac = arrow_class(r["arr"]); hc = headline_class(hs)
        cls = ac if ac else hc
        src = "矢印" if ac else ("見出し" if hc else "なし")
        if cls is None: cls = "unknown"
        revs.append(dict(date=r["date"], fy=r["fy"], arr=r["arr"], hs=hs, ac=ac, hc=hc, cls=cls, src=src, zenki=is_zenki(hs)))
        cnt[(src, cls)] += 1
        if cls in ("net", "unknown"): need.append(f"{c}\t{r['date']}\t{cls}")
    R[c] = revs
json.dump(R, open(os.path.join(OUT, "revs.json"), "w"), ensure_ascii=False, indent=0)
open(os.path.join(OUT, "need_check.txt"), "w").write("\n".join(need) + "\n")
print("銘柄", len(R), "修(2025-03以降)", sum(len(v) for v in R.values()), dict(cnt))
