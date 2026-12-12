"""足す銘柄をくじ引きで決める(2026-12-12、株価の成績を見る前)。
母集団: 東証 上場会社検索の一覧(tools/kairi_2026-12-10/out/jpx_list_20261210.csv、2026-12-10 取得、3,690銘柄)。
除くもの: 前回の104銘柄、東証33業種の銀行・証券商品先物・保険・その他金融。英字入りのコード(2024年以降の上場)は**除かない**(赤字で現金の多い新しい会社が抜けないように)。
選び方: コード順に並べて random.Random(20261212).sample(候補, 700)。この順番のまま取得する(時間切れで途中までになっても偏らないように)。
値動き・PBR・現金の多さでは選んでいない。"""
import os, csv, random
HERE = os.path.dirname(os.path.abspath(__file__))
lines = open(os.path.join(HERE, "..", "kairi_2026-12-10", "out", "jpx_list_20261210.csv"), encoding="utf-8").read().splitlines()[1:]
J = list(csv.DictReader(lines))
ex = set(open(os.path.join(HERE, "out", "codes_existing104.txt")).read().split())
EXC = {"Banks", "Securities & Commodity Futures", "Insurance", "Other Financing Business"}
cand = sorted(r["code"] for r in J if r["code"] not in ex and r["industry"] not in EXC)
pick = random.Random(20261212).sample(cand, 700)
open(os.path.join(HERE, "out", "codes_added700.txt"), "w").write(" ".join(pick) + "\n")
print("母集団", len(J), "候補", len(cand), "選んだ", len(pick))
