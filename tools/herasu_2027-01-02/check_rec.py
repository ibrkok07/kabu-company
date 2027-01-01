"""採点履歴(v4以降)の⑥〜⑫と、build.py の計算が合うか"""
import csv
from build import *
from collections import Counter
P=load('C');tp=P['1306'];TC=[x[2] for x in tp];TI={x[0]:k for k,x in enumerate(tp)}
ok=Counter();n=0;ex=[]
for r in csv.DictReader(open(T+'/../data/採点履歴.csv',encoding='utf-8-sig')):
    c=r['コード'];d=r['採点日']
    if r['採点表の版'] in('v1','v2','v3') or c not in P: continue
    x=P[c];I={a[0]:k for k,a in enumerate(x)};i=I.get(d)
    if i is None or i<199: continue
    t=TI[d];o=v14(x,i,rsi_series([a[2] for a in x]),TC[t]<=sum(TC[t-199:t+1])/200)
    if abs(x[i][2]/float(r['採点日終値'])-1)>.001: ex.append((c,d,'終値',x[i][2],r['採点日終値']));continue
    n+=1
    for k,v in zip('⑥⑦⑧⑨⑩⑪⑫',o['p']):
        if int(float(r[k]))==v: ok[k]+=1
        else: ex.append((c,d,k,v,r[k]))
print(n,dict(ok));print(ex)
