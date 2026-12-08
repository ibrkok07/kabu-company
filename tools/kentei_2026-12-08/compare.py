import sys; sys.path.insert(0,"/tmp/claude-0/s/224659794516/scratchpad/work")
from r11 import *
import json, collections
S=json.load(open("/tmp/claude-0/s/224659794516/scratchpad/work/scores.json"))
VS=["v2","A","B","C","ABC","ABCX","ABC_ATR","ABCX_ATR","E60"]
def grade(t): return "A" if t>=80 else "B+" if t>=70 else "B" if t>=60 else "C" if t>=50 else "D"
def kubun(t): return "有力" if t>=85 else "検討" if t>=80 else "監視" if t>=70 else "慎重" if t>=60 else "見送り"
res={}
for day,dt in [("12/07","2026-12-07"),("12/08","2026-12-08")]:
    print("=====",day)
    tab=[]
    for x in S[day]:
        r=load(x["code"]); i=[k for k,q in enumerate(r) if q[0]==dt][0]
        base=x["total"]-x["items"]["⑪"]
        row=dict(code=x["code"],name=x["name"],base=base)
        for v in VS:
            s,k,p,d=score(r,i,v); row[v]=(s,k,p,d)
        row["atr"]=atrpct(r,i)
        tab.append(row)
    res[day]=tab
    for v in VS:
        cnt=collections.Counter(t[v][0] for t in tab)
        print(v,{k:cnt.get(k,0) for k in (1,2,4,7)})
    # detail
    for t in tab:
        line=f"{t['code']} {t['name'][:6]:<6} ATR{t['atr']:.1f}% "
        for v in VS:
            s,k,p,d=t[v]; line+=f"| {v}:{s} {k}{'' if d is None else f'+{d:.1f}%'} "
        print(line)
    # totals & ranks
    for v in VS:
        tots=sorted([(t["base"]+t[v][0],t["code"]) for t in tab],reverse=True)
        print(v,"TOP5",[(c,s) for s,c in tots[:5]])
json.dump({d:[{**{k:t[k] for k in ("code","name","base","atr")},**{v:list(t[v]) for v in VS}} for t in tab] for d,tab in res.items()},open("/tmp/claude-0/s/224659794516/scratchpad/work/cmp.json","w"),ensure_ascii=False)
