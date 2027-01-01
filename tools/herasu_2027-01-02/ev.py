"""比べる本体: python3 ev.py main|sens|subsets|boot"""
import sys,json,gzip,os,itertools,collections,csv,glob
import numpy as np
H=os.path.dirname(os.path.abspath(__file__))
W0={'現行':[1]*7,'−⑦':[1,0,1,1,1,1,1],'−⑨':[1,1,1,0,1,1,1],'−⑩':[1,1,1,1,0,1,1],'−⑪':[1,1,1,1,1,0,1],
 '−4つ(⑥⑧⑫)':[1,0,1,0,0,0,1],'⑥だけ':[1,0,0,0,0,0,0],'参考:21点を⑥へ':[43/22,0,1,0,0,0,1]}
def load(m,filt=True,s6old=False,excl_old=True,pred=None):
    S=json.load(gzip.open(H+f'/out/s_{m}.json.gz','rt'))
    S=[s for s in S if (not filt or (s['dev']<=20 and s['px']>=100)) and not(m=='C' and excl_old and s['old']) and (pred is None or pred(s))]
    if s6old:
        for s in S: s['p'][0]=s['s6']
    by=collections.defaultdict(list)
    for s in S: by[s['d']].append(s)
    return by
def rank(a):
    u,inv,c=np.unique(a,return_inverse=True,return_counts=True);e=np.cumsum(c);return ((e-c+e-1)/2)[inv]
def ic(a,ry):
    r=rank(a);r=r-r.mean();y=ry-ry.mean();d=np.sqrt((r@r)*(y@y));return r@y/d if d>0 else np.nan
def topm(a,x,q=.2):
    """同点は重みを分ける上位q割の平均"""
    n=len(a);k=q*n;u,inv,c=np.unique(-a,return_inverse=True,return_counts=True);s=np.cumsum(c)-c
    return float((np.clip(k-s,0,c)/c)[inv]@x/k)
def daily(by,h,W):
    """案→ {日:(IC,上位−下位,上位)}"""
    R={k:{} for k in W}
    for d in sorted(by):
        X=[s for s in by[d] if f'x{h}' in s]
        if len(X)<20: continue
        P=np.array([s['p'] for s in X],float);x=np.array([s[f'x{h}'] for s in X]);ry=rank(x);m=x.mean()
        for k,w in W.items():
            a=np.round(P@np.array(w,float),6);t=topm(a,x);R[k][d]=(ic(a,ry),t-topm(-a,x),t-m)
    return R
def boot(v,b,n=2000):
    v=np.asarray(v);N=len(v)
    if N<2*b: return (np.nan,np.nan)
    g=np.random.default_rng(1);k=-(-N//b);st=g.integers(0,N-b+1,(n,k));ix=(st[...,None]+np.arange(b)).reshape(n,-1)[:,:N]
    return tuple(np.percentile(v[ix].mean(1),[2.5,97.5]))
BL={5:4,20:4,60:12}
def arr(R,k): return np.array([R[k][d] for d in sorted(R[k])])
def table(D,W,h,mult=1,verbose=True):
    """D: {名:by}。案ごとに A,B,A+B,C"""
    R={m:daily(by,h,W) for m,by in D.items()};out={}
    for k in W:
        row={}
        for m in list(D)+(['AB'] if 'A' in D and 'B' in D else []):
            ms=['A','B'] if m=='AB' else [m]
            a=np.concatenate([arr(R[z],k) for z in ms]);b=np.concatenate([arr(R[z],'現行') for z in ms]);d=a-b
            row[m]=dict(ic=a[:,0].mean(),sp=a[:,1].mean(),top=a[:,2].mean(),dic=d[:,0].mean(),dsp=d[:,1].mean(),dtop=d[:,2].mean(),
              ci=boot(d[:,0],BL[h]*mult),csp=boot(d[:,1],BL[h]*mult),cic=boot(a[:,0],BL[h]*mult),ctop=boot(d[:,2],BL[h]*mult),n=len(a))
        y=collections.defaultdict(list)
        for m in D:
            for d in R[m][k]: y[d[:4]].append((R[m][k][d][0]-R[m]['現行'][d][0],R[m][k][d][0],R[m][k][d][1]))
        row['yr']={q:np.mean(v,0) for q,v in sorted(y.items())};out[k]=row
    return out
def judge(t20,t60,k):
    r=[];bad=False
    for t,lim in((t20,-.5),(t60,-1.)):
        x=t[k];c=[min(x['A']['dic'],x['B']['dic'])>=-.015,x['AB']['ci'][0]>-.03,min(x['A']['dsp'],x['B']['dsp'])>=lim,
          sum(v[0]<-.03 for q,v in x['yr'].items() if q<'2026')<=2, not x['C']['ci'][1]<0]
        r.append(c);bad|=x['AB']['ci'][1]<0 or max(x['A']['dic'],x['B']['dic'])<-.015
    good=all(x[k][m]['dic']>0 for x in(t20,t60) for m in'ABC') and t20[k]['AB']['ci'][0]>0
    return ('外さないほうがよい' if bad else '外してよい' if all(map(all,r)) else 'まだ分からない'),[''.join('○×'[not z] for z in c) for c in r],'良くなる(20日)' if good else ''
def show(T,h):
    print(f'\n== {h}日後 ==  IC現値 A/B/AB/C | 差 A/B/AB[幅]/C[幅] | 上下差pt A/B/AB/C | その変化 A/B/AB[幅]/C | 上位2割の変化 AB[幅]/C')
    for k,x in T.items():
        g=lambda f,ms:' '.join(f'{x[m][f]:+.3f}' if 'ic' in f else f'{x[m][f]:+.2f}' for m in ms)
        c=lambda m,f,p:'[%+.*f,%+.*f]'%(p,x[m][f][0],p,x[m][f][1])
        print(k,'|',g('ic',['A','B','AB','C']),'AB',c('AB','cic',3),'|',g('dic',['A','B','AB']),c('AB','ci',3),g('dic','C'),c('C','ci',3),'|',g('sp',['A','B','AB','C']),'|',g('dsp',['A','B','AB']),c('AB','csp',2),g('dsp','C'),c('C','csp',2),'|',g('dtop',['AB']),c('AB','ctop',2),g('dtop','C'))
def yrs(T,h):
    print(f'-- 年ごと {h}日後 ICの差(現行は値そのもの)')
    for k,x in T.items(): print(k,' '.join(f"{q}:{(v[1] if k=='現行' else v[0]):+.3f}" for q,v in x['yr'].items()))
if __name__=='__main__':
    m=sys.argv[1];D=lambda **k:{z:load(z,**k) for z in'ABC'}
    if m=='main':
        d=D();print({z:(sum(map(len,v.values())),len({s['c'] for X in v.values() for s in X}),len(v)) for z,v in d.items()})
        T={h:table(d,W0,h) for h in(5,20,60)}
        for h in T: show(T[h],h);yrs(T[h],h)
        print('\n判定 (20日,60日の条件1〜5)');[print(k,*judge(T[20],T[60],k)) for k in W0 if k!='現行']
    if m=='items':
        I={'現行':[1]*7};
        for j,c in enumerate('⑥⑦⑧⑨⑩⑪⑫'): w=[0]*7;w[j]=1;I[c]=w
        I['4つの合計']=[0,1,0,1,1,1,0]
        for h in(20,60):
            t=table(D(),I,h);print(f'\n項目そのもの {h}日 IC A B AB[幅] C | 上下差 A B C')
            for k,x in t.items(): print(k,*(f"{x[z]['ic']:+.3f}" for z in('A','B','AB')),'[%+.3f,%+.3f]'%x['AB']['cic'],f"{x['C']['ic']:+.3f} [%+.3f,%+.3f]"%x['C']['cic'],'|',*(f"{x[z]['sp']:+.2f}" for z in'ABC'))
    if m=='sens':
        q=sys.argv[2];w={k:W0[k] for k in('現行','−⑦','−⑨','−⑩','−⑪','−4つ(⑥⑧⑫)','⑥だけ')}
        kw=dict(nofilt=dict(filt=False),s6old=dict(s6old=True),all_old=dict(excl_old=False),x2={})[q]
        d=D(**kw)
        for h in(20,60): print('\n#感度',q,end='');show(table(d,w,h,mult=2 if q=='x2' else 1),h)
    if m=='subsets':
        W={'現行':[1]*7}
        for r in itertools.combinations(range(7),4): W['外す'+''.join('⑥⑦⑧⑨⑩⑪⑫'[i] for i in r)]=[0 if i in r else 1 for i in range(7)]
        for j in range(7): W['外す'+'⑥⑦⑧⑨⑩⑪⑫'[j]]=[int(i!=j) for i in range(7)]
        d=D()
        for h in(20,60):
            t=table(d,W,h);L=sorted((k for k in t if len(k)==6),key=lambda k:-t[k]['AB']['dic'])
            print(f'\n{h}日 4つ外す35通り(A+BのICの差の順)');
            for i,k in enumerate(L,1):
                if i<=8 or i>=33 or k=='外す⑦⑨⑩⑪': print(i,k,*(f"{t[k][z]['dic']:+.3f}" for z in('A','B','AB','C')))
            print('1つ外す',*(f"{k}:{t[k]['A']['dic']:+.3f}/{t[k]['B']['dic']:+.3f}/{t[k]['C']['dic']:+.3f}" for k in t if len(k)==3))
