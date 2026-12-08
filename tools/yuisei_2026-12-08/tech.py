"""採点表 v3 のテクニカル⑥〜⑫を、日足の i 本目(その日の終値時点)で計算する。
⑪は戦略企画部 tools/kentei_2026-12-08/r11.py の「案ABC」(= v3 で採用された数え方)と同じ論理。"""
def sma(C,i,n,off=0):
    j=i-off
    if j+1<n: return None
    return sum(C[j-n+1:j+1])/n

def rsi_series(C,n=14):
    out=[None]*len(C)
    if len(C)<=n: return out
    g=[max(C[k]-C[k-1],0) for k in range(1,len(C))]; l=[max(C[k-1]-C[k],0) for k in range(1,len(C))]
    ag=sum(g[:n])/n; al=sum(l[:n])/n
    out[n]=100 if al==0 else 100-100/(1+ag/al)
    for k in range(n,len(g)):
        ag=(ag*(n-1)+g[k])/n; al=(al*(n-1)+l[k])/n
        out[k+1]=100 if al==0 else 100-100/(1+ag/al)
    return out

def s6(dev):
    if dev<-20: return 8
    if dev<0: return 10
    if dev<5: return 9
    if dev<10: return 8
    if dev<15: return 6
    if dev<20: return 4
    if dev<30: return 2
    return 1
def s7(m5,m5p,m25,m25p):
    u5=m5>m5p; u25=m25>m25p
    if m5>m25: return 10 if (u5 and u25) else 7
    if u5 and u25: return 5
    if u5: return 3
    return 1
def s8(gap):
    g=abs(gap)
    return 10 if g<3 else 8 if g<5 else 5 if g<7 else 3 if g<10 else 1
def s9(O,H,L,C,Cp):
    rng=H-L
    if rng<=0 or abs(C-O)<=0.05*rng: return 3
    if C>O:
        pb=(H-C)/rng
        return 8 if pb<0.10 else 6 if pb<0.30 else 4
    return 0 if C/Cp-1<=-0.05 else 1
def s10(V,Vavg,C,Cp):
    if not Vavg: return None
    x=V/Vavg
    if C>Cp: return 8 if x>=2 else 6 if x>=1.5 else 4 if x>=1 else 2
    if C<Cp: return 2 if x<1 else 1 if x<1.5 else 0
    return 2 if x<1.5 else 1
def s12(r):
    return 7 if r<50 else 6 if r<65 else 4 if r<75 else 2 if r<85 else 0

def resist_v3(D,C,H,i):
    close=C[i]; lo=max(0,i-120); cands=[]
    peaks=[]
    for j in range(lo,i):
        a=max(0,j-3); b=min(i,j+3)
        if j+3>i: continue
        if H[j]<max(H[a:b+1]): continue
        fut=C[j+1:min(i,j+5)+1]
        if fut and min(fut)<=H[j]*0.97: peaks.append((j,H[j]))
    ps=[p for p in peaks if p[1]>close]; best=None
    for j,h in ps:
        grp=[(k,x) for k,x in ps if abs(x/h-1)<=0.01]
        idx=sorted(k for k,_ in grp)
        if any(idx[b]-idx[a]>=5 for a in range(len(idx)) for b in range(a+1,len(idx))):
            m=min(x for _,x in grp)
            if best is None or m<best: best=m
    if best: cands.append(best)
    cands.append(max(H[max(0,i-20):i]))
    y=D[i][:4]; yh=[H[j] for j in range(0,i) if D[j][:4]==y]
    if yh: cands.append(max(yh))
    for j in range(max(1,lo),i):
        if C[j]/C[j-1]-1<=-0.05: cands.append(H[j])
    ab=[v for v in cands if v>close]
    if not ab: return 7,None
    d=(min(ab)/close-1)*100
    return (1 if d<2 else 2 if d<5 else 4 if d<10 else 7),d

def tech_scores(rows,i,rsi=None):
    """rows: [(date,open,close,high,low,vol)], i>=199。戻り値 dict"""
    D=[r[0] for r in rows]; O=[r[1] for r in rows]; C=[r[2] for r in rows]; H=[r[3] for r in rows]; L=[r[4] for r in rows]; V=[r[5] for r in rows]
    if i<199: return None
    m200=sma(C,i,200); m5=sma(C,i,5); m5p=sma(C,i,5,1); m25=sma(C,i,25); m25p=sma(C,i,25,1)
    dev=(C[i]/m200-1)*100; gap=(m5/m25-1)*100
    if rsi is None: rsi=rsi_series(C)
    vavg=sum(V[i-25:i])/25
    o={}
    o["dev200"]=dev; o["gap5_25"]=gap; o["rsi"]=rsi[i]; o["volx"]=V[i]/vavg if vavg else None
    o["⑥"]=s6(dev); o["⑦"]=s7(m5,m5p,m25,m25p); o["⑧"]=s8(gap)
    o["⑨"]=s9(O[i],H[i],L[i],C[i],C[i-1]); o["⑩"]=s10(V[i],vavg,C[i],C[i-1])
    o["⑪"],o["res_dist"]=resist_v3(D,C,H,i); o["⑫"]=s12(rsi[i])
    if o["⑩"] is None: return None
    o["T"]=sum(o[k] for k in "⑥⑦⑧⑨⑩⑪⑫")
    # 一次チェックのテクニカル除外条件
    o["ex200"]=dev>20
    o["ex5_25"]=gap<=-3
    return o
