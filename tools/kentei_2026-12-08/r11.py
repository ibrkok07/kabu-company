import re, json, math
RAW="/tmp/claude-0/s/224659794516/scratchpad/raw/"
def load(code):
    t=open(RAW+code+".html",encoding="utf-8").read()
    pat=re.compile(r'date\.push\( "([0-9-]+)" \);open\.push\( ([0-9.]+) \);close\.push\( ([0-9.]+) \);high\.push\( ([0-9.]+) \);low\.push\( ([0-9.]+) \);dekidaka\.push\( ([0-9.]+) \)')
    rows=[(d,float(o),float(c),float(h),float(l),float(v)) for d,o,c,h,l,v in pat.findall(t)]
    return rows
def sma(c,i,n):
    if i+1<n: return None
    return sum(c[i-n+1:i+1])/n
def bins(dist):  # dist in %
    if dist is None: return 7
    if dist<2: return 1
    if dist<5: return 2
    if dist<10: return 4
    return 7
def candidates(rows,i,variant):
    """variant: dict with keys cluster('v2'|'A'), ma(bool), recent('20+60'|'20')"""
    D=[r[0] for r in rows]; O=[r[1] for r in rows]; C=[r[2] for r in rows]; H=[r[3] for r in rows]; L=[r[4] for r in rows]
    close=C[i]; cands=[]
    lo=max(0,i-120)
    # cluster
    if variant["cluster"]=="v2":
        hs=[H[j] for j in range(lo,i) if H[j]>close]
        best=None
        for h in hs:
            grp=[x for x in hs if abs(x/h-1)<=0.005]
            if len(grp)>=2:
                m=min(grp)
                if best is None or m<best: best=m
        if best: cands.append(("並び",best))
    elif variant["cluster"]=="A":
        peaks=[]
        for j in range(lo,i):
            a=max(0,j-3); b=min(i,j+3)  # window up to today
            if j+3>i: continue  # need 3 days after (today counts)
            if H[j]<max(H[a:b+1]): continue
            fut=C[j+1:min(i,j+5)+1]
            if fut and min(fut)<=H[j]*0.97: peaks.append((j,H[j]))
        ps=[p for p in peaks if p[1]>close]
        best=None
        for j,h in ps:
            grp=[(k,x) for k,x in ps if abs(x/h-1)<=0.01]
            idx=sorted(k for k,_ in grp)
            # need >=2 separated by >=5 bars
            ok=any(idx[b]-idx[a]>=5 for a in range(len(idx)) for b in range(a+1,len(idx)))
            if ok:
                m=min(x for _,x in grp)
                if best is None or m<best: best=m
        if best: cands.append(("反落の並び",best))
    # recent highs (exclude today)
    h20=max(H[max(0,i-20):i]); cands.append(("20日高値",h20))
    if variant["recent"]=="20+60":
        cands.append(("60日高値",max(H[max(0,i-60):i])))
    # year high
    y=D[i][:4]
    yh=[H[j] for j in range(0,i) if D[j][:4]==y]
    if yh: cands.append(("年初来高値",max(yh)))
    # crash days
    for j in (range(max(1,lo),i) if variant.get("crash",True) else []):
        if C[j]/C[j-1]-1<=-0.05: cands.append(("急落日高値",H[j]))
    if variant["ma"]:
        for n in (100,200):
            m=sma(C,i,n)
            if m: cands.append((f"{n}日線",m))
    ab=[(k,v) for k,v in cands if v>close]
    if not ab: return None,None
    k,v=min(ab,key=lambda x:x[1])
    return k,v
def atrpct(rows,i,n=14):
    C=[r[2] for r in rows]; H=[r[3] for r in rows]; L=[r[4] for r in rows]
    trs=[max(H[j]-L[j],abs(H[j]-C[j-1]),abs(L[j]-C[j-1]))/C[j-1]*100 for j in range(i-n+1,i+1)]
    return sum(trs)/n
def score(rows,i,vname):
    V={
     "v2":dict(cluster="v2",ma=True,recent="20+60"),
     "A":dict(cluster="A",ma=True,recent="20+60"),
     "B":dict(cluster="v2",ma=False,recent="20+60"),
     "C":dict(cluster="v2",ma=True,recent="20"),
     "ABC":dict(cluster="A",ma=False,recent="20"),
     "ABC_ATR":dict(cluster="A",ma=False,recent="20"),
     "E60":None,
     "ABCX":dict(cluster="A",ma=False,recent="20",crash=False),
     "ABCX_ATR":dict(cluster="A",ma=False,recent="20",crash=False),
    }[vname]
    close=rows[i][2]
    if vname=="E60":
        H=[r[3] for r in rows]; h=max(H[max(0,i-60):i])
        if h<=close: return 7,"60日高値より上",None,None
        d=(h/close-1)*100; return bins(d),"60日高値",h,d
    k,v=candidates(rows,i,V)
    if v is None: return 7,"なし",None,None
    d=(v/close-1)*100
    if vname in ("ABC_ATR","ABCX_ATR"):
        a=atrpct(rows,i); u=d/a
        s=1 if u<1 else 2 if u<2 else 4 if u<4 else 7
        return s,k,v,d
    return bins(d),k,v,d
