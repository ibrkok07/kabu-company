# samples.json から項目ごとの優位性チェック表を作る
import sys,os,json,collections,statistics as st; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stats import spear, summ
J=json.load(open(sys.argv[1])); S=J["samples"]; dates=J["dates"]
mid=dates[len(dates)//2]
H1=[s for s in S if s["date"]<mid]; H2=[s for s in S if s["date"]>=mid]
ITEMS=["⑥","⑦","⑧","⑨","⑩","⑪","⑫","T"]
def nonover(off):  # 20営業日ごと(5日刻みの4つおき)
    ds=set(dates[off::4]); return [s for s in S if s["date"] in ds]
def perdate(sel,k,y="x20"):
    by=collections.defaultdict(list)
    for s in sel: by[s["date"]].append(s)
    rs=[spear([s[k] for s in L],[s[y] for s in L]) for L in by.values() if len(L)>=10 and len(set(s[k] for s in L))>1]
    rs=[r for r in rs if r==r]
    return (st.mean(rs) if rs else float('nan'), sum(1 for r in rs if r>0), len(rs))
res={}
print(f"全{len(S)}件 期間 {dates[0]}〜{dates[-1]} ({len(dates)}日) 前半<{mid}: {len(H1)}件 / 後半: {len(H2)}件")
print("TOPIX(1306)20日騰落の平均: %.2f%%"%st.mean(s["r20"]-s["x20"] for s in S))
for k in ITEMS:
    x=[s[k] for s in S]; y=[s["x20"] for s in S]
    rho=spear(x,y); r1=spear([s[k] for s in H1],[s["x20"] for s in H1]); r2=spear([s[k] for s in H2],[s["x20"] for s in H2])
    pdm,pdp,pdn=perdate(S,k)
    no=[]; non=0
    for off in range(4):
        L=nonover(off); no.append(spear([s[k] for s in L],[s["x20"] for s in L])); non=len(L) if off==0 else non
    x60=[s for s in S if "x60" in s]; rho60=spear([s[k] for s in x60],[s["x60"] for s in x60])
    grp={}
    for g in ("大型","中型","小型","本採点"):
        L=[s for s in S if s["grp"]==g]; grp[g]=spear([s[k] for s in L],[s["x20"] for s in L])
    res[k]=dict(rho=rho,h1=r1,h2=r2,pd=(pdm,pdp,pdn),no=no,non=non,rho60=rho60,n60=len(x60),grp=grp)
    print(f"\n### {k}  全体rho={rho:+.3f} 前半{r1:+.3f} 後半{r2:+.3f} 日ごと平均{pdm:+.3f}({pdp}/{pdn}日プラス) 間引き(20日ごと,{non}件前後)" +" ".join(f"{v:+.3f}" for v in no)+f" | 60日後rho={rho60:+.3f}({len(x60)}件) | 規模別 "+" ".join(f"{g}{v:+.3f}" for g,v in grp.items()))
    if k=="T":
        bands=[(0,35),(35,40),(40,45),(45,50),(50,55),(55,61)]
        lab=lambda v: next(f"{a}-{b-1}" for a,b in bands if a<=v<b)
    else:
        lab=lambda v: v
    tab=collections.defaultdict(lambda:[[],[],[]])
    for s in S:
        t=tab[lab(s[k])]; t[0].append(s["x20"]); (t[1] if s["date"]<mid else t[2]).append(s["x20"])
    keys=sorted(tab,key=lambda z: (int(str(z).split('-')[0])))
    print("| 点数 | 件数 | 20日後TOPIX比 平均 | 勝率 | 前半 件数/平均 | 後半 件数/平均 |"); print("|---|---|---|---|---|---|")
    for z in keys:
        a,b,c=tab[z]; n,m,w=summ(a); n1,m1,_=summ(b); n2,m2,_=summ(c)
        print(f"| {z} | {n} | {m:+.2f}% | {w:.0f}% | {n1} / {m1:+.2f}% | {n2} / {m2:+.2f}% |")
# 連続値(参考)
print("\n## 参考:生の数値との順位相関(全体/前半/後半)")
for k,lab in (("dev200","200日線乖離率"),("gap5_25","5日÷25日−1"),("rsi","RSI14"),("volx","出来高倍率"),("res_dist","抵抗線までの距離(なし除く)")):
    L=[s for s in S if s.get(k) is not None]
    f=lambda A: spear([s[k] for s in A],[s["x20"] for s in A])
    print(f"{lab}: {f(L):+.3f} / {f([s for s in L if s['date']<mid]):+.3f} / {f([s for s in L if s['date']>=mid]):+.3f}  ({len(L)}件)")
# 除外条件
print("\n## 一次チェックのテクニカル除外条件")
for k,lab in (("ex200","200日線から+20%超"),("ex5_25","5日線が25日線より3%以上下")):
    for nm,sel in (("全期間",S),("前半",H1),("後半",H2),("間引き(off0)",nonover(0))):
        a=[s["x20"] for s in sel if s[k]]; b=[s["x20"] for s in sel if not s[k]]
        n,m,w=summ(a); n2,m2,w2=summ(b)
        a6=[s["x60"] for s in sel if s[k] and "x60" in s]; b6=[s["x60"] for s in sel if not s[k] and "x60" in s]
        print(f"{lab} {nm}: 除外される側 {n}件 {m:+.2f}% 勝{w:.0f}% | 残る側 {n2}件 {m2:+.2f}% 勝{w2:.0f}% | 差 {m-m2:+.2f}pt | 60日後 除外{summ(a6)[1]:+.2f}%({len(a6)}) 残る{summ(b6)[1]:+.2f}%({len(b6)})")
    by=collections.defaultdict(lambda:[[],[]])
    for s in S: by[s["date"]][0 if s[k] else 1].append(s["x20"])
    dd=[(st.mean(a)-st.mean(b)) for a,b in by.values() if len(a)>=3 and len(b)>=3]
    print(f"  日ごと(除外側が3件以上の日 {len(dd)}日): 除外側が残る側より悪かった日 {sum(1 for q in dd if q<0)}日, 差の平均 {st.mean(dd):+.2f}pt")
    for g in ("大型","中型","小型","本採点"):
        a=[s["x20"] for s in S if s[k] and s["grp"]==g]; b=[s["x20"] for s in S if not s[k] and s["grp"]==g]
        print(f"  {g}: 除外 {summ(a)[0]}件 {summ(a)[1]:+.2f}% / 残る {summ(b)[0]}件 {summ(b)[1]:+.2f}%")
json.dump(res,open(os.path.join(os.path.dirname(sys.argv[1]),"res_items.json"),"w"),ensure_ascii=False)
