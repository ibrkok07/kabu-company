# 5営業日ごとの各日・各銘柄で⑥〜⑫・テクニカル合計・除外条件を計算し、20/60営業日後のTOPIX(1306)比を付けて samples.json に保存
import sys,os,json; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from load import load; from tech import tech_scores, rsi_series; import universe as U
EXCLUDE={"8918":"株価9円(v3で除外対象)","2726":"株式分割/併合で日足に段差","3091":"株式分割で日足に段差(調整なし)"}
tp=load("1306"); TD=[r[0] for r in tp]; TC={r[0]:r[2] for r in tp}; TIDX={d:k for k,d in enumerate(TD)}
dates=TD[199:len(TD)-20:5]
G=U.groups(); out=[]; used={}
for code,grp in G.items():
    if code in EXCLUDE: continue
    r=load(code); D=[x[0] for x in r]; C=[x[2] for x in r]; idx={d:k for k,d in enumerate(D)}; rsi=rsi_series(C)
    n=0
    for d in dates:
        i=idx.get(d)
        if i is None or i<199 or i+20>=len(r): continue
        o=tech_scores(r,i,rsi)
        if o is None: continue
        ti=TIDX[d]
        for h in (20,60):
            if i+h<len(r) and ti+h<len(TD) and D[i+h]==TD[ti+h]:
                f=C[i+h]/C[i]-1; t=tp[ti+h][2]/tp[ti][2]-1
                o[f"r{h}"]=f*100; o[f"x{h}"]=(f-t)*100
        if "x20" not in o: continue
        o.update(code=code,grp=grp,date=d,close=C[i]); out.append(o); n+=1
    used[code]=n
json.dump(dict(samples=out,dates=dates,exclude=EXCLUDE,used=used),open(sys.argv[1],"w"),ensure_ascii=False)
print(len(out),"件",dates[0],"〜",dates[-1],len(dates),"日", "銘柄",sum(1 for v in used.values() if v))
import collections; print(collections.Counter(o["grp"] for o in out))
print({c:v for c,v in used.items() if v<len(dates)})
