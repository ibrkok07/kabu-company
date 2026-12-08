import statistics as st
def rank(a):
    s=sorted(range(len(a)),key=lambda k:a[k]); rk=[0]*len(a); k=0
    while k<len(s):
        j=k
        while j+1<len(s) and a[s[j+1]]==a[s[k]]: j+=1
        for q in range(k,j+1): rk[s[q]]=(k+j)/2
        k=j+1
    return rk
def spear(x,y):
    if len(x)<3: return float('nan')
    rx,ry=rank(x),rank(y); mx,my=st.mean(rx),st.mean(ry)
    num=sum((a-mx)*(b-my) for a,b in zip(rx,ry)); den=(sum((a-mx)**2 for a in rx)*sum((b-my)**2 for b in ry))**.5
    return num/den if den else float('nan')
def summ(L):
    if not L: return (0,float('nan'),float('nan'))
    return (len(L),st.mean(L),sum(1 for q in L if q>0)/len(L)*100)
