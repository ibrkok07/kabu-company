"""日足の読み込み(2つの出典)。行の形は (date, open, close, high, low, volume) にそろえる(成績検証担当の tech.py と同じ)。
- 作った期間(2025-05〜2026-12):kabutore.biz(成績検証担当が 12/8 に取得した tools/yuisei_2026-12-08/out/prices_kabutore_20261208.csv.gz)
- 確かめる期間(2021-04〜2025-09):Yahoo!ファイナンスの時系列ページ(fetch_yahoo.sh で取得)。
  分割・併合は「調整後終値÷終値」の比で始値・高値・安値・終値・出来高をそろえる。"""
import os,gzip,csv,collections
HERE=os.path.dirname(os.path.abspath(__file__))
KT=os.path.join(HERE,"..","yuisei_2026-12-08","out","prices_kabutore_20261208.csv.gz")
YH=os.environ.get("V4_YH","/tmp/claude-0/s/224659794516/scratchpad/v4/yh/")
def load_kabutore():
    D=collections.defaultdict(list)
    with gzip.open(KT,"rt",encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or line.startswith("code"): continue
            c,d,o,cl,h,l,v=line.strip().split(",")
            D[c].append((d,float(o),float(cl),float(h),float(l),float(v)))
    for c in D: D[c].sort()
    return D
def load_yahoo(code,path=None):
    p=os.path.join(path or YH,code+".csv")
    # 最後のページまで取れた銘柄(完了印 .done)だけ使う
    if not os.path.exists(p) or not os.path.exists(os.path.join(path or YH,code+".done")): return []
    rows={}
    for c,d,o,h,l,cl,v,adj in csv.reader(open(p)):
        o,h,l,cl,v,adj=map(float,(o,h,l,cl,v,adj))
        if cl<=0: continue
        f=adj/cl
        rows[d]=(d,o*f,adj,h*f,l*f,v/f if f else v)
    return [rows[d] for d in sorted(rows)]
