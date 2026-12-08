"""v3 と v4 案を、点数とその後のTOPIX比の関係で比べる。
使い方: python3 evaluate.py out/dev.json   (作った期間)
        python3 evaluate.py out/long.json  (確かめる期間)
見るもの
- 日ごとの順位相関の平均(同じ日の銘柄どうしで比べる。相場全体の上げ下げの影響を除ける。これを主に使う)
- 全件まとめた順位相関(参考)
- 上位2割−下位2割:日ごとに点数の上位2割と下位2割のTOPIX比の差の平均
- 「案−v3」の差の95%の幅:日を4日(=20営業日)ずつのかたまりで選び直す方法(ブロック・ブートストラップ、2000回)。60日後は12日ずつ。"""
import sys,os,json,random,statistics as st,collections
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","yuisei_2026-12-08"))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stats import spear
from schemes import SCHEMES
S=json.load(open(sys.argv[1]))["samples"]
# 2つめの引数で規模を絞る:小型/大中(大型+中型)/作った期間の「本採点」など
if len(sys.argv)>2:
    G=sys.argv[2]; S=[s for s in S if ((s["grp"] in ("大型","中型")) if G=="大中" else s["grp"]==G)]
    print("規模の絞り込み:",G,len(S),"件")
for s in S:
    for k,f in SCHEMES.items(): s["sc_"+k]=f(s)
dates=sorted({s["date"] for s in S}); mid=dates[len(dates)//2]
def daily(L,key,h):
    by=collections.defaultdict(list)
    for s in L:
        if h in s: by[s["date"]].append(s)
    ic={}; sp={}
    for d,X in by.items():
        if len(X)<10: continue
        a=[x["sc_"+key] for x in X]; b=[x[h] for x in X]
        r=spear(a,b)
        if r==r: ic[d]=r
        Xs=sorted(X,key=lambda x:x["sc_"+key]); q=max(1,len(Xs)//5)
        sp[d]=st.mean(x[h] for x in Xs[-q:])-st.mean(x[h] for x in Xs[:q])
    return ic,sp
def boot(diff_by_date,block):
    ds=sorted(diff_by_date); n=len(ds)
    if n<2*block: return (float('nan'),float('nan'))
    vals=[diff_by_date[d] for d in ds]; rng=random.Random(1); out=[]
    for _ in range(2000):
        x=[]
        while len(x)<n:
            j=rng.randrange(0,n-block+1); x+=vals[j:j+block]
        out.append(st.mean(x[:n]))
    out.sort(); return out[50],out[1949]
SUBS=[("全体",lambda s:True),
      ("前半",lambda s:s["date"]<mid),("後半",lambda s:s["date"]>=mid),
      ("その後20日TOPIX上げ",lambda s:s["t20"]>0),("その後20日TOPIX下げ",lambda s:s["t20"]<=0),
      ("その後20日TOPIX −3%以下",lambda s:s["t20"]<=-3),
      ("TOPIXが200日線より上の日",lambda s:s["mkt_above200"]),("TOPIXが200日線より下の日",lambda s:not s["mkt_above200"]),
      ("一次チェック後(v3の2条件)",lambda s:not s["ex200"] and not s["ex5_25"]),
      ("一次チェック後(+20%超のみ)",lambda s:not s["ex200"])]
def run(h,block):
    print(f"\n===== {h}(その後{h[1:]}営業日のTOPIX比) =====")
    for name,f in SUBS:
        L=[s for s in S if f(s) and h in s]
        nd=len({s['date'] for s in L})
        print(f"\n[{name}] 件数{len(L)} 日数{nd}")
        print("  案 | 日ごと相関の平均 | 全件相関 | 上位2割−下位2割 | 案−v3(日ごと相関)の95%の幅 | 相関がプラスの日")
        base_ic,_=daily(L,"v3",h)
        for k in SCHEMES:
            ic,sp=daily(L,k,h)
            if not ic: continue
            pooled=spear([s["sc_"+k] for s in L],[s[h] for s in L])
            dd={d:ic[d]-base_ic[d] for d in ic if d in base_ic}
            lo,hi=boot(dd,block) if k!="v3" else (float('nan'),)*2
            pos=sum(1 for v in ic.values() if v>0)
            print(f"  {k:8s} | {st.mean(ic.values()):+.3f} | {pooled:+.3f} | {st.mean(sp.values()):+.2f}pt | {st.mean(dd.values()) if k!='v3' else 0:+.3f} [{lo:+.3f}, {hi:+.3f}] | {pos}/{len(ic)}")
run("x20",4); run("x60",12)
