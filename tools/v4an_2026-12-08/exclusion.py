"""一次チェックのテクニカル除外条件2つ(200日線から+20%超/5日線が25日線より3%以上下)を、
「除外される側」と「残る側」のTOPIX比で比べる。日ごとの差の平均と、ブロック・ブートストラップの95%の幅も出す。
使い方: python3 exclusion.py out/long.json"""
import sys,os,json,random,statistics as st,collections
S=json.load(open(sys.argv[1]))["samples"]
# 2つめの引数で規模を絞る:小型/大中(大型+中型)/作った期間の「本採点」など
if len(sys.argv)>2:
    G=sys.argv[2]; S=[s for s in S if ((s["grp"] in ("大型","中型")) if G=="大中" else s["grp"]==G)]
    print("規模の絞り込み:",G,len(S),"件")
dates=sorted({s["date"] for s in S}); mid=dates[len(dates)//2]
SUBS=[("全体",lambda s:True),("前半",lambda s:s["date"]<mid),("後半",lambda s:s["date"]>=mid),
      ("その後20日TOPIX上げ",lambda s:s["t20"]>0),("その後20日TOPIX下げ",lambda s:s["t20"]<=0),
      ("その後20日TOPIX −3%以下",lambda s:s["t20"]<=-3),
      ("TOPIXが200日線より上",lambda s:s["mkt_above200"]),("TOPIXが200日線より下",lambda s:not s["mkt_above200"])]
def boot(vals,block):
    n=len(vals); rng=random.Random(1); out=[]
    if n<2*block: return float('nan'),float('nan')
    for _ in range(2000):
        x=[]
        while len(x)<n:
            j=rng.randrange(0,n-block+1); x+=vals[j:j+block]
        out.append(st.mean(x[:n]))
    out.sort(); return out[50],out[1949]
for cond,label in (("ex200","200日線から+20%超"),("ex5_25","5日線が25日線より3%以上下")):
    for h,block in (("x20",4),("x60",12)):
        print(f"\n== {label}  {h} ==")
        print("  区分 | 除外側 件数/平均/勝率 | 残る側 件数/平均/勝率 | 差 | 日ごとの差の平均 [95%の幅] | 除外側が悪かった日")
        for name,f in SUBS:
            L=[s for s in S if f(s) and h in s]
            A=[s[h] for s in L if s[cond]]; B=[s[h] for s in L if not s[cond]]
            if len(A)<5 or len(B)<5: print(f"  {name}: 件数不足 {len(A)}/{len(B)}"); continue
            by=collections.defaultdict(lambda:([],[]))
            for s in L: by[s["date"]][0 if s[cond] else 1].append(s[h])
            dd=[st.mean(a)-st.mean(b) for d,(a,b) in sorted(by.items()) if len(a)>=2 and len(b)>=2]
            lo,hi=boot(dd,block)
            w=lambda X:sum(1 for q in X if q>0)/len(X)*100
            print(f"  {name} | {len(A)} / {st.mean(A):+.2f}% / {w(A):.0f}% | {len(B)} / {st.mean(B):+.2f}% / {w(B):.0f}% | {st.mean(A)-st.mean(B):+.2f}pt | {st.mean(dd) if dd else float('nan'):+.2f}pt [{lo:+.2f}, {hi:+.2f}] | {sum(1 for q in dd if q<0)}/{len(dd)}")
