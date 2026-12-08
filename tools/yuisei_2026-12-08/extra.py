# 追加の確かめ:⑥の生の乖離率の帯、テクニカル合計から⑥を除いたもの、除外条件の間引き4通り
import sys,os,json,collections,statistics as st; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stats import spear, summ
J=json.load(open(sys.argv[1])); S=J["samples"]; dates=J["dates"]; mid=dates[len(dates)//2]
print("## 200日線乖離率の帯別(20日後/60日後 TOPIX比)")
bands=[(-99,-20),(-20,-10),(-10,0),(0,5),(5,10),(10,20),(20,30),(30,50),(50,999)]
for a,b in bands:
    L=[s for s in S if a<=s["dev200"]<b]; L6=[s["x60"] for s in L if "x60" in s]
    n,m,w=summ([s["x20"] for s in L]); h1=summ([s["x20"] for s in L if s["date"]<mid]); h2=summ([s["x20"] for s in L if s["date"]>=mid])
    print(f"| {a}〜{b}% | {n} | {m:+.2f}% | {w:.0f}% | {h1[1]:+.2f}% | {h2[1]:+.2f}% | {summ(L6)[1]:+.2f}% ({len(L6)}) |")
def chk(name,f):
    x=[f(s) for s in S]; y=[s["x20"] for s in S]
    r=spear(x,y); r1=spear([f(s) for s in S if s["date"]<mid],[s["x20"] for s in S if s["date"]<mid]); r2=spear([f(s) for s in S if s["date"]>=mid],[s["x20"] for s in S if s["date"]>=mid])
    no=[]
    for off in range(4):
        ds=set(dates[off::4]); L=[s for s in S if s["date"] in ds]; no.append(spear([f(s) for s in L],[s["x20"] for s in L]))
    by=collections.defaultdict(list)
    for s in S: by[s["date"]].append(s)
    pd=[spear([f(s) for s in L],[s["x20"] for s in L]) for L in by.values()]
    print(f"{name}: {r:+.3f} 前半{r1:+.3f} 後半{r2:+.3f} 間引き "+" ".join(f"{v:+.3f}" for v in no)+f" 日ごと{st.mean(pd):+.3f}({sum(1 for q in pd if q>0)}/{len(pd)})")
print("\n## 合計の分解")
chk("テクニカル合計(⑥〜⑫)",lambda s:s["T"])
chk("合計−⑥",lambda s:s["T"]-s["⑥"])
chk("⑥+⑧のみ",lambda s:s["⑥"]+s["⑧"])
chk("⑦+⑨+⑩(勢いの項目)",lambda s:s["⑦"]+s["⑨"]+s["⑩"])
print("\n## 除外条件:間引き4通り(20営業日ごと)の差(除外側−残る側)")
for k in ("ex200","ex5_25"):
    out=[]
    for off in range(4):
        ds=set(dates[off::4]); L=[s for s in S if s["date"] in ds]
        a=[s["x20"] for s in L if s[k]]; b=[s["x20"] for s in L if not s[k]]
        out.append(f"{st.mean(a)-st.mean(b):+.2f}pt({len(a)}/{len(b)})")
    print(k," ".join(out))
# 除外後に残った銘柄の中でのテクニカル合計の効き
print("\n## 一次チェックの除外(テクニカル2条件)を通った銘柄だけでの順位相関")
P=[s for s in S if not s["ex200"] and not s["ex5_25"]]
for k in ["⑥","⑦","⑧","⑨","⑩","⑪","⑫","T"]:
    r=spear([s[k] for s in P],[s["x20"] for s in P]); r1=spear([s[k] for s in P if s["date"]<mid],[s["x20"] for s in P if s["date"]<mid]); r2=spear([s[k] for s in P if s["date"]>=mid],[s["x20"] for s in P if s["date"]>=mid])
    print(f"{k}: {r:+.3f} (前半{r1:+.3f} 後半{r2:+.3f}) {len(P)}件")
