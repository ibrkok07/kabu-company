"""前回の株探ページ(tools/cash_2026-12-12/out/kabutan_html)から、修正履歴の日付・業績表(経常益つき)を取り出し、取得する項目の一覧を作る。
使い方: python3 -I prep.py → out/events.json(銘柄ごとの 初・修・実 の日付と業績表)と out/tasks.txt(取得の一覧)"""
import os, re, gzip, html, json, csv, glob, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); sys.path.insert(0, HERE)
from defs import *
CASH = os.path.join(HERE, "..", "cash_2026-12-12", "out")
jpx = {}
lines = open(os.path.join(HERE, "..", "kairi_2026-12-10", "out", "jpx_list_20261210.csv"), encoding="utf-8").read().splitlines()[1:]
for r in csv.DictReader(lines): jpx[r["code"]] = r
order = [c for c in open(os.path.join(CASH, "fetch_order.txt")).read().split() if c != "1306"]
def num(x):
    try: return float(x.replace(",", ""))
    except: return None
def d8(s): return "20" + s.replace("/", "-")   # 24/05/10 -> 2024-05-10
EV = {}; tasks = []; skipped = {}
for c in order:
    p = os.path.join(CASH, "kabutan_html", c + ".html.gz")
    if not os.path.exists(p): skipped[c] = "株探ページなし"; continue
    if jpx.get(c, {}).get("industry") in EXCLUDE_IND: skipped[c] = "対象外(金融)"; continue
    if not os.path.exists(os.path.join(CASH, "yahoo_m", c + ".done")): skipped[c] = "株価なし"; continue
    t = gzip.open(p, "rt", errors="replace").read()
    t = re.sub(r"<script.*?</script>", "", t, flags=re.S); t = re.sub(r"<[^>]+>", " ", t); t = html.unescape(t); t = re.sub(r"\s+", " ", t)
    i = t.find("決算期 修正日"); j = t.find("※「初」", i)
    ev = []; fy = None
    for m in re.finditer(r"(?:(\d{4}\.\d\d) )?(\d\d/\d\d/\d\d) (初|修|実)", t[i:j] if i >= 0 else ""):
        if m.group(1): fy = m.group(1)
        ev.append(dict(fy=fy, date=d8(m.group(2)), kind=m.group(3)))
    i = t.find("今期の業績予想 通期"); j = t.find("前期比", i); pl = []
    if i >= 0 and j > i:
        for m in re.finditer(r"(?:^|(?<= ))((?:(?:連|単|U|I|変|予) )*)(\d{4}\.\d\d)\*? ((?:\S+ ){7})", t[i:j]):
            fl = m.group(1); v = m.group(3).split()
            if "予" in fl: continue
            ann = d8(v[6]) if re.fullmatch(r"\d\d/\d\d/\d\d", v[6]) else None
            pl.append(dict(fy=m.group(2), acc=fl.strip(), sales=num(v[0]), op=num(v[1]), ord=num(v[2]), net=num(v[3]), ann=ann))
    if not ev: skipped[c] = "修正履歴が読めない"; continue
    EV[c] = dict(ev=ev, pl=pl, ind=jpx.get(c, {}).get("industry"), market=jpx.get(c, {}).get("market"))
    tasks.append(f"{c} n2main")
    months = sorted({e["date"][:7] for e in ev if e["kind"] == "修" and "2023-01-01" <= e["date"] < LINK_FROM})
    for mth in months: tasks.append(f"{c} n2 {mth.replace('-', '')}00")
    anns = sorted({x["ann"] for x in pl if x["ann"] and x["ann"] >= LINK_FROM})[-2:]
    for a in anns: tasks.append(f"{c} n3 {a[:7].replace('-', '')}00 {a}")
json.dump(dict(ev=EV, skipped=skipped), open(os.path.join(OUT, "events.json"), "w"), ensure_ascii=False)
open(os.path.join(OUT, "tasks.txt"), "w").write("\n".join(tasks) + "\n")
from collections import Counter
print("銘柄", len(EV), "除外", Counter(skipped.values()), "取得", Counter(x.split()[1] for x in tasks))
