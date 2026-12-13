"""決算短信の文字(out/pdf_txt/コード_発表日.txt)から、最初に出てくる「流動資産合計」「流動負債合計」の行の数字を読む。
最初の表 = 連結(連結のない会社は単体)。行の最後の数字 = 当期末、その前 = 前期末。
使い方: python3 -I parse_bs.py → out/bs_pdf.json"""
import os, re, json, glob
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
PA = re.compile(r"流\s*動\s*資\s*産\s*(?:合\s*)?計"); PL = re.compile(r"流\s*動\s*負\s*債\s*(?:合\s*)?計")
NUM = re.compile(r"(?<![\d,.])(△|▲|-)?(\d{1,3}(?:,\d{3})+|\d+)(?![\d,.])")
def nums(line):
    line = re.sub(r"[※＊*]\s*\d+", " ", line)
    return [float(m.group(2).replace(",", "")) * (-1 if m.group(1) else 1) for m in NUM.finditer(line)]
JP = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")
def first(lines, pat):
    """表の行だけを見る(項目名のあとに日本語の文字がない行。説明文の「流動資産合計は…」は飛ばす)。
    数字が3つで3つ目が「増減」(2つ目−1つ目)なら、1つ目・2つ目を使う。"""
    for k, l in enumerate(lines):
        m = pat.search(l)
        if not m or l[:m.start()].strip().startswith("非") or JP.search(l[m.end():]): continue
        v = nums(l[m.end():])
        if len(v) < 2 and k + 1 < len(lines) and not JP.search(lines[k + 1]): v += nums(lines[k + 1])
        if len(v) >= 3 and abs(v[-1] - (v[-2] - v[-3])) <= 2: v = v[:-1]           # 前期・当期・増減
        elif len(v) >= 3 and abs(v[-1] - (v[-3] - v[-2])) <= 2: v = [v[-2], v[-3]]  # 当期・前期・増減(当期が先の並び)
        if len(v) >= 2: return v[-2], v[-1]
    return None
R = {}
for p in sorted(glob.glob(os.path.join(OUT, "pdf_txt", "*.txt"))):
    key = os.path.basename(p)[:-4]; c, ann = key.split("_")
    L = open(p, encoding="utf-8", errors="replace").read().splitlines()
    a, l = first(L, PA), first(L, PL)
    if not L or not "".join(L).strip(): R[key] = dict(code=c, ann=ann, ok=False, why="文字にできない")
    elif not a or not l: R[key] = dict(code=c, ann=ann, ok=False, why="流動資産合計・流動負債合計の行がない")
    elif min(a + l) <= 0: R[key] = dict(code=c, ann=ann, ok=False, why="数字がおかしい(0以下)")
    else: R[key] = dict(code=c, ann=ann, ok=True, ca_prev=a[0], ca=a[1], cl_prev=l[0], cl=l[1], cr=a[1] / l[1] * 100, cr_prev=a[0] / l[0] * 100)
json.dump(R, open(os.path.join(OUT, "bs_pdf.json"), "w"), ensure_ascii=False, indent=0)
from collections import Counter
print(len(R), Counter(v["ok"] for v in R.values()), Counter(v.get("why") for v in R.values() if not v["ok"]))
# 同じ会社の2つの短信で「前期末」と「当期末」が合うかの確かめ
by = {}
for v in R.values():
    if v["ok"]: by.setdefault(v["code"], []).append(v)
agree = dis = 0
for c, X in by.items():
    if len(X) == 2:
        X.sort(key=lambda v: v["ann"])
        if abs(X[0]["ca"] - X[1]["ca_prev"]) <= 1 and abs(X[0]["cl"] - X[1]["cl_prev"]) <= 1: agree += 1
        else: dis += 1; print("合わない", c, X[0]["ca"], X[1]["ca_prev"], X[0]["cl"], X[1]["cl_prev"])
print("2つの短信の突き合わせ 一致", agree, "不一致", dis)
big = 0
for c, X in by.items():
    if len(X) == 2:
        X.sort(key=lambda v: v["ann"])
        if abs(X[0]["cr"] / X[1]["cr_prev"] - 1) > 0.05: big += 1; print("流動比率が5%超ずれる", c, round(X[0]["cr"], 1), round(X[1]["cr_prev"], 1))
print("流動比率で5%超ずれた会社", big)
