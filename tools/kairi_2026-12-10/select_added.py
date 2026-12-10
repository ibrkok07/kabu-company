"""長い期間に足す40銘柄を、くじ引きで選ぶ(plan_fixed.txt の [銘柄の追加] のとおり)。
使い方: python3 select_added.py > out/added_codes.txt"""
import csv, gzip, random, re, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "yuisei_2026-12-08"))
from universe import SCREEN
have = set()
with gzip.open(os.path.join(HERE, "..", "v4an_2026-12-08", "out", "prices_yahoo_20210401_20250930.csv.gz"), "rt") as f:
    for line in f:
        if line[0].isdigit(): have.add(line.split(",")[0])
rows = list(csv.DictReader(l for l in open(os.path.join(HERE, "out", "jpx_list_20261210.csv"), encoding="utf-8") if not l.startswith("#")))
cand = sorted(r["code"] for r in rows if re.fullmatch(r"\d{4}", r["code"]) and r["code"] not in have and r["code"] not in SCREEN)
pick = sorted(random.Random(20261210).sample(cand, 40))
print("# 母集団", len(rows), "銘柄 / 候補", len(cand), "銘柄 / random.Random(20261210).sample(候補, 40)")
print(" ".join(pick))
