"""fetch_jpx.sh で取った東証「上場会社検索」(英語版)の結果ページから、コード・名前・市場区分・業種を取り出す。
使い方: python3 -I parse_jpx.py 取得ディレクトリ 出力.csv
出典: https://www2.jpx.co.jp/tseHpFront/JJK020010Action.do(東京証券取引所 上場会社検索)2026-12-10 取得"""
import sys, re, glob, html, os
rows = {}
for p in sorted(glob.glob(os.path.join(sys.argv[1], "jpx_*_*.html"))):
    t = open(p, encoding="utf-8", errors="replace").read()
    txt = [html.unescape(x).strip() for x in re.sub(r"<[^>]*>", "\n", t).split("\n")]
    txt = [x for x in txt if x and x != "\xa0"]
    for k, x in enumerate(txt):
        if re.fullmatch(r"[0-9][0-9A-Z]{3}0", x) and k + 4 < len(txt) and txt[k+2] in ("Prime", "Standard", "Growth"):
            rows[x[:4]] = (x[:4], txt[k+1], txt[k+2], txt[k+3], txt[k+4])
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write("# 出典: 東京証券取引所 上場会社検索 https://www2.jpx.co.jp/tseHpFront/JJK020010Action.do (英語版) 2026-12-10 取得\n")
    f.write("code,name,market,industry,fy_end\n")
    for c in sorted(rows):
        f.write(",".join('"' + v.replace('"', "'") + '"' if "," in v else v for v in rows[c]) + "\n")
print(len(rows), "銘柄")
