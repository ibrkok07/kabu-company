"""株価の成績を見ずに、キャッシュリッチ株が何銘柄あるかを数える(株探の取得時点の時価総額と、最新の期の現金等・有利子負債で)。
使い方: python3 -I count_now.py コード一覧ファイル"""
import sys, os, json, csv
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from defs import EXCLUDE_IND, bk3, prof
lines = open(os.path.join(HERE, "..", "kairi_2026-12-10", "out", "jpx_list_20261210.csv"), encoding="utf-8").read().splitlines()[1:]
jpx = {r["code"]: r for r in csv.DictReader(lines)}
n = 0; cnt = {}; fin = 0; miss = []
for c in open(sys.argv[1]).read().split():
    p = os.path.join(HERE, "out", "kabutan", c + ".json")
    if not os.path.exists(p): miss.append(c); continue
    K = json.load(open(p))
    if jpx.get(c, {}).get("industry") in EXCLUDE_IND: fin += 1; continue
    if not K["cf"] or not K["bs"] or not K.get("mcap_oku_now"): miss.append(c); continue
    cf = K["cf"][-1]; bs = K["bs"][-1]; m = K["mcap_oku_now"] * 100  # 百万円
    a = cf["cash"] / m; b = (cf["cash"] - (bs["de"] or 0) * bs["eq"]) / m
    k = (bk3(a), bk3(b), prof(cf["op"], cf["fcf"])); cnt[k] = cnt.get(k, 0) + 1; n += 1
print("数えた銘柄", n, "金融で対象外", fin, "表なし", miss)
for g in ("高", "中", "低"):
    print(f"ネットキャッシュ{g}:", sum(v for k, v in cnt.items() if k[1] == g), " 内訳(①/②/他):",
          [sum(v for k, v in cnt.items() if k[1] == g and k[2] == p) for p in "①②他"])
print("現金等÷時価総額 1倍以上:", sum(v for k, v in cnt.items() if k[0] == "高"))
