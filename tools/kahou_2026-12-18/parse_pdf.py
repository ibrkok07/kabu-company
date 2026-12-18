"""業績予想の修正の PDF から、通期の表の 営業利益・経常利益(IFRSは税引前)の 前回予想(A)→今回(B) を読む。
使い方: python3 -I parse_pdf.py → out/pdf_parsed.json {ファイル: {res: down/other/None, why, a, b}}
読み方:pdftotext -layout。「前回」「(A)」を含む行と、次の「(B)」を含む行の数字を列ごとに比べる。
表の見出し(A行の前12行)に 営業利益 と 経常利益/税引前 があり、A・B 行に数字(または ―)が4つ以上あれば、2列目=営業・3列目=経常(税引前)とみる。
通期と上期の2つの表があるときは、見出し(前15行)に「通期」がある表を使う。決まらないものは None(担当者が目で読む)。"""
import os, re, json, subprocess, glob
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
Z = str.maketrans("０１２３４５６７８９，．－（）ＡＢ", "0123456789,.-()AB")
def toks(line):
    line = line.translate(Z)
    line = re.sub(r"\d+\s*円\s*\d*\s*銭?.*$|\d+(\.\d+)?\s*円.*$", "", line)   # 1株当たり以降を捨てる
    out = []
    for t in re.findall(r"[△▲\-]?\s?[\d,]+(?:\.\d+)?|―|－|—|-(?=\s|$)|未定", line):
        t = t.replace(" ", "")
        if t in ("―", "－", "—", "-", "未定"): out.append(None); continue
        neg = t[0] in "△▲-"; v = float(t.lstrip("△▲-").replace(",", "")); out.append(-v if neg else v)
    return out
R = {}
for p in sorted(glob.glob(os.path.join(OUT, "pdf", "*.pdf"))):
    f = os.path.basename(p)
    txt = subprocess.run(["pdftotext", "-layout", "-l", "3", p, "-"], capture_output=True, text=True).stdout
    L = txt.splitlines(); pairs = []
    for i, l in enumerate(L):
        lt = l.translate(Z).replace(" ", "")
        if "(A)" in lt and ("前回" in lt or "予想" in lt):
            for j in range(i + 1, min(i + 6, len(L))):
                if "(B)" in L[j].translate(Z).replace(" ", ""):
                    head = "".join(L[max(0, i - 12):i]).replace(" ", "").replace("　", "")
                    ctx = "".join(L[max(0, i - 15):i]).replace(" ", "").replace("　", "")
                    pairs.append((i, j, head, ctx)); break
    if not pairs: R[f] = dict(res=None, why="A/B の行が見つからない"); continue
    full = [x for x in pairs if "通期" in x[3]]
    if len(pairs) > 1 and not full: R[f] = dict(res=None, why="表が複数で通期が決まらない"); continue
    i, j, head, ctx = ((full[0] if os.environ.get("FIRST") else full[-1]) if full else pairs[0])
    def row(k, tag):
        s = re.sub(r"^.*?\(" + tag + r"\)\*?", "", L[k].translate(Z).replace("（", "(").replace("）", ")"))
        s = re.sub(r"\([^)]*\)", " ", s)
        t = toks(s)
        if not t and tag == "A":     # 数字が次の行にある書き方
            for k2 in range(k + 1, j):
                t = toks(re.sub(r"\([^)]*\)", " ", L[k2].translate(Z).replace("（", "(").replace("）", ")")))
                if t: break
        return t
    a = row(i, "A"); b = row(j, "B")
    if any(w in head for w in ("コア", "事業利益", "調整後", "経常収益", "営業収益")):
        R[f] = dict(res=None, why="表の列が特別(コア営業利益など)。目で読む", a=a, b=b); continue
    if not ("営業利益" in head and ("経常利益" in head or "税引前" in head or "税引き前" in head)):
        R[f] = dict(res=None, why="見出しに営業利益と経常利益(税引前)がそろわない", a=a, b=b); continue
    if len(a) < 4 or len(b) < 4: R[f] = dict(res=None, why="数字が4つ未満", a=a, b=b); continue
    down = False; cmp = False
    for k in (1, 2):
        if a[k] is not None and b[k] is not None:
            cmp = True
            if b[k] < a[k]: down = True
    if not cmp: R[f] = dict(res=None, why="営業・経常の前回か今回が ―(比べられない)", a=a, b=b); continue
    R[f] = dict(res="down" if down else "other", why="自動", a=a, b=b)
json.dump(R, open(os.path.join(OUT, "pdf_parsed.json"), "w"), ensure_ascii=False, indent=0)
from collections import Counter
print(len(R), Counter((v["res"], v["why"]) for v in R.values()))
