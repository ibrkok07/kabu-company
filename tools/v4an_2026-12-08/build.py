"""検証用の件数(銘柄×日)を作る。
使い方: python3 build.py dev  out/dev.json   … 作った期間(kabutore、2026-03〜11。成績検証担当の優位性チェックと同じ日・同じ銘柄)
        python3 build.py long out/long.json  … 確かめる期間(Yahoo、2022-02〜2025-06)
各件に v3 の⑥〜⑫、追加の数字、20/60営業日後の騰落率とTOPIX(1306)比、相場の状態を付ける。"""
import sys,os,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from data import load_kabutore, load_yahoo
from features import features, rsi_series
mode,outp=sys.argv[1],sys.argv[2]
if mode=="dev":
    sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","yuisei_2026-12-08"))
    import universe as U
    K=load_kabutore(); G=U.groups()
    EXC={"8918","2726","3091"}
    G={c:g for c,g in G.items() if c not in EXC}
    get=lambda c:K.get(c,[])
else:
    import universe_long as U
    G=U.groups(); get=load_yahoo
tp=get("1306"); TD=[r[0] for r in tp]; TC=[r[2] for r in tp]; TIDX={d:k for k,d in enumerate(TD)}
dates=TD[199:len(TD)-20:5]
if mode=="long": dates=[d for d in dates if d<="2025-06-30"]
out=[]; used={}
for code,grp in G.items():
    r=get(code)
    if len(r)<220: used[code]=0; continue
    D=[x[0] for x in r]; C=[x[2] for x in r]; idx={d:k for k,d in enumerate(D)}; rsi=rsi_series(C)
    n=0
    for d in dates:
        i=idx.get(d)
        if i is None or i<199 or i+20>=len(r): continue
        # 売買の止まっていた日(出来高0)や値段がない日は使わない
        if r[i][5]<=0: continue
        o=features(r,i,rsi)
        if o is None: continue
        ti=TIDX[d]
        for h in (20,60):
            if i+h<len(r) and ti+h<len(TD) and D[i+h]==TD[ti+h]:
                f=C[i+h]/C[i]-1; t=TC[ti+h]/TC[ti]-1
                o[f"r{h}"]=f*100; o[f"x{h}"]=(f-t)*100; o[f"t{h}"]=t*100
        if "x20" not in o: continue
        m200=sum(TC[ti-199:ti+1])/200
        o["mkt_above200"]=TC[ti]>m200
        o["mkt_ret60b"]=(TC[ti]/TC[ti-60]-1)*100
        o.update(code=code,grp=grp,date=d,close=C[i]); out.append(o); n+=1
    used[code]=n
json.dump(dict(samples=out,dates=dates,used=used),open(outp,"w"),ensure_ascii=False)
print(mode,len(out),"件",dates[0],"〜",dates[-1],len(dates),"日 銘柄",sum(1 for v in used.values() if v))
