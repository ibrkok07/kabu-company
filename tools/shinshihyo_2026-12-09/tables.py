"""out/results.json からレポート用の表(マークダウン)を作る。使い方: python3 tables.py > out/tables.md"""
import json,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from indicators import KEYS,NAME,GOOD
R=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"out","results.json")))
for h,lab in (("x20","20営業日後"),("x60","60営業日後")):
    print(f"\n#### {lab}のTOPIX比(日ごとの順位相関の平均。プラス=考えた向きで当たり)\n")
    print("| 指標(良いと考えた向き) | 長い期間 | 95%の幅 | p値 / ×26 | 前半 / 後半 | 小型 / 大型・中型 | TOPIX200日線の上 / 下 | 間引きでプラスの組 | 今年(本採点除く、日数) | 判定 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for k in KEYS:
        r=R[f"{k}|{h}"]; s=r["sub"]; th=r["thin"]
        pos=sum(1 for t in th if t[2]>0)
        print(f"| {NAME[k]}({'大きいほど良い' if GOOD[k]>0 else '小さいほど良い'}) | {r['m']:+.3f} | {r['lo']:+.3f}〜{r['hi']:+.3f} | {r['p']:.3f} / {min(1,r['p']*26):.2f} | {s['前半']:+.3f} / {s['後半']:+.3f} | {s['小型']:+.3f} / {s['大型・中型']:+.3f} | {s['TOPIX200日線より上']:+.3f} / {s['TOPIX200日線より下']:+.3f} | {pos}/{len(th)} | {r['km']:+.3f}({r['knd']}日) | {r['v']} |")
