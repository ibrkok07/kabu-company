"""項目ごと(⑥〜⑫と10日騰落率)の、日ごとの順位相関の平均。期間を前半/後半、相場の上げ/下げで分ける。
使い方: python3 items.py out/long.json"""
import sys,os,json,statistics as st,collections
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","yuisei_2026-12-08"))
from stats import spear
S=json.load(open(sys.argv[1]))["samples"]
# 2つめの引数で規模を絞る:小型/大中(大型+中型)/作った期間の「本採点」など
if len(sys.argv)>2:
    G=sys.argv[2]; S=[s for s in S if ((s["grp"] in ("大型","中型")) if G=="大中" else s["grp"]==G)]
    print("規模の絞り込み:",G,len(S),"件")
dates=sorted({s["date"] for s in S}); mid=dates[len(dates)//2]
KEYS=[("⑥",1),("⑦",1),("⑧",1),("⑨",1),("⑩",1),("⑪",1),("⑫",1),("ret10",-1),("T",1)]
SUBS=[("全体",lambda s:True),("前半",lambda s:s["date"]<mid),("後半",lambda s:s["date"]>=mid),
      ("TOPIX上げ",lambda s:s["t20"]>0),("TOPIX下げ",lambda s:s["t20"]<=0),("TOPIX200日線より下",lambda s:not s["mkt_above200"])]
for h in ("x20","x60"):
    print(f"\n== {h}  日ごとの順位相関の平均(10日騰落率は符号を逆にして「低いほど良い」で表示) ==")
    print("項目 | "+" | ".join(n for n,_ in SUBS))
    for k,sg in KEYS:
        out=[]
        for n,f in SUBS:
            by=collections.defaultdict(list)
            for s in S:
                if f(s) and h in s: by[s["date"]].append(s)
            ic=[spear([sg*x[k] for x in X],[x[h] for x in X]) for X in by.values() if len(X)>=10]
            ic=[v for v in ic if v==v]
            out.append(f"{st.mean(ic):+.3f}" if ic else "-")
        print(("テクニカル合計" if k=="T" else "10日騰落率(逆)" if k=="ret10" else k)+" | "+" | ".join(out))
