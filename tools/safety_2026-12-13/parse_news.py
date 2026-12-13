"""決算速報の見出し(out/news/コード_n2main.html.gz・コード_n2_日付.html.gz)から (日付, 見出し) を取り出す。
使い方: python3 -I parse_news.py → out/headlines.json {コード: {"pages": [取れたページ], "h": [[日付, 見出し], ...]}}"""
import os, re, gzip, glob, json, html as H
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
R = {}
for p in sorted(glob.glob(os.path.join(OUT, "news", "*_n2*.html.gz"))):
    if "FAILED" in p: continue
    name = os.path.basename(p)[:-8]; c = name.split("_")[0]
    h = gzip.open(p, "rt", errors="replace").read()
    i = h.find("<!-- news start -->"); j = h.rfind("<!-- news end -->")
    seg = h[i:j] if i >= 0 and j > i else ""
    r = R.setdefault(c, dict(pages=[], h=[]))
    r["pages"].append("_".join(name.split("_")[1:]))
    for tr in re.findall(r"<tr>.*?</tr>", seg, re.S):
        m = re.search(r'<time datetime="(\d{4}-\d\d-\d\d)', tr)
        if not m or not re.search(r">(決算|修正)</div>", tr): continue
        tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        txt = H.unescape(re.sub(r"<[^>]+>", "", tds[-1])).strip() if tds else ""
        if txt and [m.group(1), txt] not in r["h"]: r["h"].append([m.group(1), txt])
for r in R.values(): r["h"].sort()
json.dump(R, open(os.path.join(OUT, "headlines.json"), "w"), ensure_ascii=False)
print("銘柄", len(R), "見出し", sum(len(r["h"]) for r in R.values()))
