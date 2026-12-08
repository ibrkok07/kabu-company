# 損切り・利益確定(最高終値からの下落)ルールの検証
# 方法:全銘柄で5営業日ごとに「その日の終値で買った」と仮定。買った後の終値がラインを割ったら、その日の終値で売る。
#  (A) 期間比較:買ってから20/60営業日後の時点で「ルールどおり売った場合(売った後は現金0%)」と「持ち続けた場合」の騰落率の差
#  (B) 発動後の20営業日:ラインを割った日から20営業日後の騰落率・TOPIX(1306)比、取得単価まで戻った割合、売値より上がった割合、売る前の最高値を超えた割合
#      比べる相手:全銘柄・全日の20営業日後TOPIX比の平均(基準)
import sys,os,json,collections,statistics as st; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from load import load; import universe as U
EXCL={"8918","2726","3091"}
tp=load("1306"); TD=[r[0] for r in tp]; TI={d:k for k,d in enumerate(TD)}; TC=[r[2] for r in tp]
G=U.groups(); series={c:load(c) for c in G if c not in EXCL}
def tret(d0,d1): return TC[TI[d1]]/TC[TI[d0]]-1
# 基準:全銘柄・全日(5日ごと)の20営業日後 TOPIX比
base=[]
for c,r in series.items():
    D=[x[0] for x in r]; C=[x[2] for x in r]
    for i in range(25,len(r)-20,5):
        if D[i] in TI and D[i+20] in TI: base.append((C[i+20]/C[i]-1-tret(D[i],D[i+20]))*100)
BASE=st.mean(base)
def run(stop=None,trail=None,H=20,step=5,start=25):
    rec=[]
    for c,r in series.items():
        D=[x[0] for x in r]; C=[x[2] for x in r]
        for i in range(start,len(r)-H,step):
            if D[i] not in TI or D[i+H] not in TI: continue
            e=C[i]; pk=e; ex=None; why=None
            for k in range(i+1,i+H+1):
                lines=[]
                if stop is not None: lines.append((e*(1-stop),"損切り"))
                if trail is not None: lines.append((pk*(1-trail),"利確"))
                ln,w=max(lines)
                if C[k]<ln: ex=k; why=w; break
                pk=max(pk,C[k])
            hold=C[i+H]/e-1
            rule=hold if ex is None else C[ex]/e-1
            x=dict(c=c,grp=G[c],d=D[i],hold=hold*100,rule=rule*100,trig=ex is not None,why=why)
            if ex is not None and ex+20<len(r) and D[ex] in TI and D[ex+20] in TI:
                a=C[ex+20]/C[ex]-1; x["a20"]=a*100; x["a20x"]=(a-tret(D[ex],D[ex+20]))*100
                nxt=C[ex+1:ex+21]
                x["back"]=max(nxt)>=e          # 20営業日以内に取得単価まで戻った
                x["newhi"]=max(nxt)>pk         # 20営業日以内に売る前の最高値を超えた
                x["up10"]=max(nxt)>=C[ex]*1.10 # 20営業日以内に売値から+10%以上
            rec.append(x)
    return rec
def report(name,rec,show=True):
    n=len(rec); T=[x for x in rec if x["trig"]]; A=[x for x in T if "a20" in x]
    d=dict(n=n,trig=len(T),rule=st.mean(x["rule"] for x in rec),hold=st.mean(x["hold"] for x in rec))
    d["diff"]=d["rule"]-d["hold"]
    if A:
        d.update(na=len(A),a20=st.mean(x["a20"] for x in A),a20x=st.mean(x["a20x"] for x in A),
                 up=sum(1 for x in A if x["a20"]>0)/len(A)*100,back=sum(1 for x in A if x["back"])/len(A)*100,
                 newhi=sum(1 for x in A if x["newhi"])/len(A)*100,up10=sum(1 for x in A if x["up10"])/len(A)*100)
    if show:
        s=f"| {name} | {n} | {d['trig']}({d['trig']/n*100:.0f}%) | {d['rule']:+.2f}% | {d['hold']:+.2f}% | {d['diff']:+.2f}pt |"
        if A: s+=f" {d['na']} | {d['a20']:+.2f}% | {d['a20x']:+.2f}% | {d['up']:.0f}% | {d['back']:.0f}% | {d['newhi']:.0f}% |"
        print(s)
    return d
HDR="| ルール | 件数 | 発動 | ルールどおり | 持ち続け | 差 | 発動後20日を測れた件数 | 発動後20日の騰落 | 同TOPIX比 | 上がった割合 | 取得単価まで戻った | 売る前の最高値を超えた |\n|---|---|---|---|---|---|---|---|---|---|---|---|"
out={"BASE":BASE,"nbase":len(base)}
print(f"基準:全銘柄・全日の20営業日後TOPIX比 平均 {BASE:+.2f}% ({len(base)}件)")
for H in (20,60):
    print(f"\n### 買ってから{H}営業日で比べる\n"+HDR)
    for s_ in (0.05,0.08,0.10,0.15,0.20): out[f"stop{int(s_*100)}_{H}"]=report(f"損切り −{int(s_*100)}%",run(stop=s_,H=H))
    for t_ in (0.05,0.10,0.15,0.20): out[f"trail{int(t_*100)}_{H}"]=report(f"最高値から −{int(t_*100)}%",run(trail=t_,H=H))
    r=run(stop=0.08,trail=0.10,H=H); out[f"combo_{H}"]=report("今のルール(−8%+最高値から−10%)",r)
    ds=sorted(set(x["d"] for x in r)); mid=ds[len(ds)//2]
    out[f"combo_{H}_h1"]=report(f"今のルール 前半(〜{mid})",[x for x in r if x["d"]<mid])
    out[f"combo_{H}_h2"]=report(f"今のルール 後半({mid}〜)",[x for x in r if x["d"]>=mid])
    for g in ("大型","中型","小型","本採点"): report(f"今のルール {g}",[x for x in r if x["grp"]==g])
    for w in ("損切り","利確"): report(f"今のルール うち{w}で発動",[x for x in r if x["why"]==w or not x["trig"]] if False else [x for x in r if x["why"]==w])
    out[f"combo_{H}_no"]=report(f"今のルール 間引き({H}日ごと)",run(stop=0.08,trail=0.10,H=H,step=H))
json.dump(out,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
