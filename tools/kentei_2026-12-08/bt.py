import sys; sys.path.insert(0,"/tmp/claude-0/s/224659794516/scratchpad/work")
from r11 import *
import json, collections, statistics as st
VS=["v2","A","B","C","ABC","ABCX","ABC_ATR","ABCX_ATR","E60"]
codes=["3252","5714","3036","8918","3110","1964","5802","8793","4222","7102","3199","6653","3976","5965","6862","5976","6718","8151","8316","1930","5185","2266","1898","4709","3071","9267"]
tp=load("1306"); tmap={r[0]:r[2] for r in tp}; tdates=[r[0] for r in tp]
recs=[]
for c in codes:
    r=load(c)
    if c=="8918": continue  # 超低位(9円)は除く
    for i in range(200,len(r)-20,5):
        d=r[i][0]; fwd=r[i+20][2]/r[i][2]-1
        ti=tdates.index(d); tf=tp[ti+20][2]/tp[ti][2]-1
        rec=dict(code=c,date=d,fwd=fwd*100,ex=(fwd-tf)*100)
        for v in VS: rec[v]=score(r,i,v)[0]
        recs.append(rec)
print("件数",len(recs),"期間",min(x["date"] for x in recs),"〜",max(x["date"] for x in recs))
def rank(a):
    s=sorted(range(len(a)),key=lambda k:a[k]); rk=[0]*len(a); k=0
    while k<len(s):
        j=k
        while j+1<len(s) and a[s[j+1]]==a[s[k]]: j+=1
        for q in range(k,j+1): rk[s[q]]=(k+j)/2
        k=j+1
    return rk
def spear(x,y):
    rx,ry=rank(x),rank(y); mx,my=st.mean(rx),st.mean(ry)
    num=sum((a-mx)*(b-my) for a,b in zip(rx,ry)); den=(sum((a-mx)**2 for a in rx)*sum((b-my)**2 for b in ry))**.5
    return num/den if den else float('nan')
dates=sorted(set(x["date"] for x in recs)); mid=dates[len(dates)//2]
out={}
for half,sel in [("全期間",recs),("前半",[x for x in recs if x["date"]<mid]),("後半",[x for x in recs if x["date"]>=mid])]:
    print("==",half,len(sel),"件", "境目",mid)
    for v in VS:
        g=collections.defaultdict(list)
        for x in sel: g[x[v]].append(x["ex"])
        parts=[]
        for s in (1,2,4,7):
            L=g.get(s,[])
            parts.append(f"{s}点:{len(L)}件 {st.mean(L):+.1f}% 勝{sum(1 for q in L if q>0)/len(L)*100:.0f}%" if L else f"{s}点:0件")
        # high(4,7) vs low(1,2)
        hi=[x["ex"] for x in sel if x[v]>=4]; lo=[x["ex"] for x in sel if x[v]<=2]
        rho=spear([x[v] for x in sel],[x["ex"] for x in sel])
        print(f"{v:9} rho={rho:+.3f} | "+" | ".join(parts)+f" || 4-7点 {st.mean(hi) if hi else float('nan'):+.1f}% vs 1-2点 {st.mean(lo) if lo else float('nan'):+.1f}%")
# also raw fwd (not excess) all
print("TOPIX(1306) 平均20日騰落", st.mean([x["fwd"]-x["ex"] for x in recs]))
json.dump(recs,open("bt.json","w"))
