"""件を作る: python3 build.py A|B|C → out/s_X.json.gz"""
import sys,os,json,gzip,re,glob
H=os.path.dirname(os.path.abspath(__file__));T=os.path.join(H,'..')
sys.path.insert(0,os.path.join(T,'yuisei_2026-12-08'))
from tech import tech_scores,rsi_series
M6={10:22,9:20,8:18,6:13,4:9,2:4,1:2};M7={10:6,7:4,5:3,3:2,1:1}
M9={8:4,6:3,4:2,3:2,1:1,0:0}
def v14(rows,i,rsi,mktdown):
    o=tech_scores(rows,i,rsi)
    if o is None: return None
    C=rows[i][2];Cp=rows[i-1][2];x=o['volx']
    p10=(4 if x>=2 else 3 if x>=1.5 else 2 if x>=1 else 1) if C>Cp else (0 if C<Cp and x>=1.5 else 1)
    s6=M6[o['⑥']];s6b=22 if (o['dev200']<-30 and mktdown) else s6
    return dict(p=[s6b,M7[o['⑦']],o['⑧'],M9[o['⑨']],p10,o['⑪'],o['⑫']],s6=s6,dev=o['dev200'])
def gz(p,P):
    for l in gzip.open(p,'rt'):
        if l[0]=='#' or l.startswith('code'): continue
        c,*a=l.strip().split(',');P.setdefault(c,[]).append((a[0],*map(float,a[1:])))
PAT=re.compile(r'date\.push\( "([0-9-]+)" \);open\.push\( ([0-9.]+) \);close\.push\( ([0-9.]+) \);high\.push\( ([0-9.]+) \);low\.push\( ([0-9.]+) \);dekidaka\.push\( ([0-9.]+) \)')
def load(m):
    P={}
    if m=='A': gz(T+'/kairi_2026-12-10b/out/prices_yahoo_20170601_20211230.csv.gz',P)
    if m=='B':
        gz(T+'/v4an_2026-12-08/out/prices_yahoo_20210401_20250930.csv.gz',P)
        Q={};gz(T+'/kairi_2026-12-10/out/prices_yahoo_added_20210401_20250930.csv.gz',Q)
        for c in Q: P.setdefault(c,Q[c])
    if m=='C':
        for f in glob.glob(T+'/kahou_2026-12-18/out/kt/*.html.gz'):
            r=[(a[0],*map(float,a[1:])) for a in PAT.findall(gzip.open(f,'rt',errors='replace').read())]
            P[os.path.basename(f)[:-8]]=r
    for c in P: P[c]=sorted({x[0]:x for x in P[c] if x[2]>0}.values())
    return P
def splitmonths(c):
    p=T+f'/cash_2026-12-12/out/yahoo_m/{c}.csv'
    if not os.path.exists(p): return set()
    F={}
    for l in open(p):
        v=l.strip().split(',')
        if len(v)>=8 and float(v[5])>0: F[v[1][:7]]=float(v[7])/float(v[5])
    k=sorted(F);return {x for a,b in zip(k,k[1:]) if abs(F[b]/F[a]-1)>.01 for x in (a,b)}
if __name__=='__main__':
    m=sys.argv[1];P=load(m);tp=P['1306'];TD=[r[0] for r in tp];TC=[r[2] for r in tp];TI={d:k for k,d in enumerate(TD)}
    ds=TD[199:len(TD)-5:5];out=[];drop={};n=0
    old=set()
    if m=='C':
        for l in gzip.open(T+'/yuisei_2026-12-08/out/prices_kabutore_20261208.csv.gz','rt'):
            if l[0]!='#': old.add(l.split(',')[0])
    for c,r in P.items():
        if c=='1306': continue
        if len(r)<206: drop[c]='短い';continue
        C=[x[2] for x in r];D=[x[0] for x in r];I={d:k for k,d in enumerate(D)}
        if any(abs(C[k]/C[k-1]-1)>.45 for k in range(1,len(C))): drop[c]='45%';
        if c in drop and not os.environ.get('KEEP'): continue
        if m=='C':
            s=splitmonths(c)
            if any(C[k]/C[k-1]-1<=-.15 and D[k][:7] in s for k in range(1,len(C))): drop[c]='分割';continue
        rsi=rsi_series(C);n+=1
        for d in ds:
            i=I.get(d)
            if i is None or i<199 or r[i][5]<=0: continue
            t=TI[d];o=v14(r,i,rsi,TC[t]<=sum(TC[t-199:t+1])/200)
            if o is None: continue
            o.update(c=c,d=d,px=C[i],old=c in old)
            for h in (5,20,60):
                if i+h<len(r) and t+h<len(TD) and D[i+h]==TD[t+h]:
                    o[f'f{h}']=(C[i+h]/C[i]-1)*100;o[f'x{h}']=o[f'f{h}']-(TC[t+h]/TC[t]-1)*100
            if 'x5' in o: out.append(o)
    json.dump(out,gzip.open(H+f'/out/s_{m}.json.gz','wt'))
    from collections import Counter
    print(m,len(out),'件',n,'銘柄',len({o['d'] for o in out}),'日',ds[0],ds[-1],'除いた',Counter(drop.values()),[c for c in drop if drop[c]!='短い'][:40])
