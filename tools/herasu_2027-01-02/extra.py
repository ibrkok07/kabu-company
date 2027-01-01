"""判定のあとに足した確かめ(判定は変えない): python3 extra.py repro|three|stock|surv|per|power|rec"""
import sys;from ev import *
sys.path.insert(0,H+'/../v4an_2026-12-08')
K=sys.argv[1];g=np.random.default_rng(7)
W={k:W0[k] for k in('現行','−⑦','−⑨','−⑩','−⑪','−4つ(⑥⑧⑫)')};W3={'現行':[1]*7,'−⑦⑨⑩(⑪は残す)':[1,0,1,0,0,1,1],'−4つ(⑥⑧⑫)':W0['−4つ(⑥⑧⑫)']}
if K=='repro':
    import universe_long as U;G=U.groups()
    for nm,f in(('72銘柄・6/24まで(前回と同じ)',lambda s:s['c'] in G and s['d']<='2025-06-24'),('足した銘柄だけ',lambda s:s['c'] not in G)):
        for fl in(False,True):
            by=load('B',filt=fl,pred=f)
            for h in(20,60):
                R=daily(by,h,{'⑥':[1]+[0]*6,'⑦':[0,1]+[0]*5,'⑧':[0,0,1,0,0,0,0],'⑨':[0,0,0,1,0,0,0],'⑩':[0]*4+[1,0,0],'⑪':[0]*5+[1,0],'⑫':[0]*6+[1]})
                print(nm,'絞り込み' if fl else '全件',sum(map(len,by.values())),h,*(f"{k}{np.nanmean(arr(R,k)[:,0]):+.3f}" for k in R))
if K=='three':
    D={z:load(z) for z in'ABC'}
    T={h:table(D,W3,h) for h in(20,60)}
    for h in T: show(T[h],h);yrs(T[h],h)
    for k in list(W3)[1:]: print(k,*judge(T[20],T[60],k))
    print('Cの60日後の日数',T[60]['現行']['C']['n'])
    d=np.array([a-b for a,b in zip(*[[v[0] for z in'AB' for v in (lambda R:[R[k][q] for q in sorted(R[k])])(daily(D[z],20,W3))] for k in('−4つ(⑥⑧⑫)','−⑦⑨⑩(⑪は残す)')])]);print('20日 −4つ と −3つ のICの差',d.mean(),boot(d,4))
if K=='stock':
    for h in(20,60):
        res={k:[] for k in W}
        B={z:load(z) for z in'AB'}
        cs=sorted({s['c'] for z in B for X in B[z].values() for s in X})
        for _ in range(300):
            n=dict(zip(*np.unique(g.choice(cs,len(cs)),return_counts=True)));v={k:[] for k in W}
            for z in B:
                R=daily({d:[s for s in X for _ in range(n.get(s['c'],0))] for d,X in B[z].items() if int(d[8:])%2==0},h,W)
                for k in W: v[k]+=[R[k][d][0] for d in R[k]]
            for k in W: res[k].append(np.mean(v[k])-np.mean(v['現行']))
        print(h,'銘柄の選び直し ICの差95%',{k:tuple(np.round(np.percentile(v,[2.5,97.5]),3)) for k,v in res.items()},flush=True)
if K=='surv':
    for h in(20,60):
        for p in(0,.005,.01,.02,.05):
            o=[]
            for z in'ABC':
                by=load(z)
                for X in by.values():
                    for s in X:
                        if s['dev']<-20 and f'x{h}' in s: s[f'x{h}']=(1-p)*s[f'x{h}']+p*(-100-(s[f'f{h}']-s[f'x{h}']))
                R=daily(by,h,W3);o.append([arr(R,k)[:,1].mean()-arr(R,'現行')[:,1].mean() for k in list(W3)[1:]])
            print(h,f'−20%より下の{p:.1%}が全損: 上下差の変化pt A/B/C −3つ',np.round([x[0] for x in o],2),'−4つ',np.round([x[1] for x in o],2))
    for z in'ABC':
        by=load(z);a=[]
        for k in W3:
            u=[]
            for X in by.values():
                P=np.array([s['p'] for s in X],float)@np.array(W3[k],float);u.append(topm(P,np.array([s['dev']<-20 for s in X],float)))
            a.append(round(np.mean(u)*100,1))
        print(z,'上位2割に占める−20%より下の割合%',a)
if K=='per':
    J={}
    for f in glob.glob(H+'/../cash_2026-12-12/out/kabutan/*.json'):
        j=json.load(open(f))
        if j.get('ok') and j.get('price_now'): J[j['code']]=j
    def ok(s):
        j=J.get(s['c']);
        if not j: return False
        L=[x for x in j['pl'] if x.get('ann') and x['net'] is not None and '20'+x['ann'].replace('/','-')<s['d']]
        if len(L)<2: return False
        n,pv=L[-1]['net'],L[-2]['net'];sh=j['mcap_oku_now']*100/j['price_now']
        return n>0 and n>=pv and sh*s['px']/n<30
    by=load('C',pred=ok);print('黒字・増益・実績PER30倍未満',sum(map(len,by.values())),'件',len({s['c'] for X in by.values() for s in X}),'銘柄')
    for h in(20,60):
        R=daily(by,h,W);b=arr(R,'現行')
        for k in W: a=arr(R,k);print(h,k,len(a),f'IC{a[:,0].mean():+.3f} 差{(a-b)[:,0].mean():+.3f}',np.round(boot((a-b)[:,0],BL[h]),3),f'上下差{a[:,1].mean():+.2f} 変化{(a-b)[:,1].mean():+.2f}')
if K=='power':
    # 4つの合計(M)を「本当に効く作り物」に置きかえ、20日後の条件(1)〜(4)がそれを外してよいと誤るか
    B={z:load(z) for z in'AB'};w0=[1,0,1,0,0,0,1]
    for rho in(0,.03,.05,.08):
        r=[];dm=[]
        for _ in range(60):
            dic={};dsp={}
            for z in B:
                for d,X in B[z].items():
                    X=[s for s in X if 'x20' in s]
                    if len(X)<20: continue
                    P=np.array([s['p'] for s in X],float);x=np.array([s['x20'] for s in X]);ry=rank(x);n=len(x)
                    zz=(ry-ry.mean())/ry.std()*rho+g.standard_normal(n)*np.sqrt(1-rho**2)
                    M=np.sort(P@np.array([0,1,0,1,1,1,0.]))[rank(zz).astype(int)];a=P@np.array(w0,float);f=a+M
                    dic[d]=ic(a,ry)-ic(f,ry);dsp[d]=(topm(a,x)-topm(-a,x))-(topm(f,x)-topm(-f,x))
            s=sorted(dic);v=np.array([dic[d] for d in s]);A=np.array([d<'2022' for d in s]);q=np.array([dsp[d] for d in s]);y=np.array([d[:4] for d in s])
            lo,hi=boot(v,4,500);r.append((min(v[A].mean(),v[~A].mean())>=-.015 and lo>-.03 and min(q[A].mean(),q[~A].mean())>=-.5 and sum(v[y==t].mean()<-.03 for t in set(y))<=2,hi<0));dm.append(v.mean())
        print(f'作り物の強さIC{rho}: 外すとICの差 平均{np.mean(dm):+.3f} 「外してよい」になった割合{np.mean([a for a,_ in r]):.0%} 「幅が丸ごとマイナス」{np.mean([b for _,b in r]):.0%}')
if K=='rec':
    rows=[r for r in csv.DictReader(open(H+'/../../data/採点履歴.csv',encoding='utf-8-sig')) if r['採点表の版'] not in('v1','v2','v3')]
    f=lambda r,k:float(r[k] or 0)
    S=np.array([f(r,'総合点') for r in rows]);F=np.array([f(r,'F') for r in rows]);cut4=np.array([sum(f(r,k) for k in'⑦⑨⑩⑪') for r in rows]);e=np.array([f(r,'⑪') for r in rows])
    PP=np.array([f(r,'減点') for r in rows]);d6=np.array([f(r,'⑥') for r in rows]);assert np.allclose(F+np.array([f(r,'T') for r in rows])+PP,S) or print('減点の符号確認',set(PP))
    N=S-cut4;print('v4以降',len(rows),'行',len({r['コード'] for r in rows}),'銘柄 4つの点の平均',cut4.mean(),'幅',np.percentile(cut4,[0,10,50,90,100]),'T残り',np.percentile(N-F-PP,[0,10,50,90,100]))
    opt={'今':S,'案1 79点満点':N,'案1b 100点換算':N*100/79,'案2 ⑥へ(43点)':N+d6*21/22,'案3 業績へ(61点)':N+F*21/40,'−3つ(86点満点)':N+e}
    for k,v in opt.items():
        print(k,'平均%.1f'%v.mean(),'Fとの順位相関%.2f'%np.corrcoef(rank(v),rank(F))[0,1],'今との順位相関%.2f'%np.corrcoef(rank(v),rank(S))[0,1],'目安そのまま 90/85/75/65以上:',[int((v>=c-1e-9).sum()) for c in(90,85,75,65)])
        # 件数がいちばん近くなる整数の目安
        u=np.round(v,4);out=[]
        for c in(90,85,80,75,70,65,60,50):
            t=(S>=c).sum();b=min(range(20,101),key=lambda q:(abs((u>=q).sum()-t),abs(q-c*(.79 if '79点' in k else 1))));out.append((c,b,int(t),int((u>=b).sum())))
        print('   件数が同じになる目安(今,新,今の件数,新の件数)',out)
        cat=lambda w,cs:sum((w>=c).astype(int) for c in cs);ch=cat(u,[o[1] for o in out if o[0] in(90,85,75,65)])-cat(S,(90,85,75,65));print('   区分が変わる行 上がる%d 下がる%d'%((ch>0).sum(),(ch<0).sum()), '監視候補以上の入れ替わり',int(((u>=dict((o[0],o[1]) for o in out)[75])&(S<75)).sum()))
    x=np.array([f(r,'5日後騰落率%')-f(r,'同期間TOPIX5日騰落率%') if r['5日後騰落率%'] else np.nan for r in rows]);days=np.array([r['採点日'] for r in rows]);m=~np.isnan(x);print('5日後',m.sum())
    for k,v in opt.items():
        q=[ic(v[m&(days==d)],rank(x[m&(days==d)])) for d in sorted(set(days[m]))];print('  記録での5日後IC',k,f'{np.mean(q):+.3f}',f'プラス{sum(a>0 for a in q)}/{len(q)}日')
