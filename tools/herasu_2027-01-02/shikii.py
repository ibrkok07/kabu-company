"""案1(79点満点)の目安:件数だけで決める。成績は使わない"""
import csv,collections
R=[r for r in csv.DictReader(open('../../data/採点履歴.csv',encoding='utf-8-sig')) if r['採点表の版'] not in('v1','v2','v3')]
f=lambda r,k:float(r[k] or 0)
S=[f(r,'総合点') for r in R];N=[s-sum(f(r,k) for k in'⑦⑨⑩⑪') for s,r in zip(S,R)]
for nm,a in(('今',S),('案1',N)): print(nm,{c:sum(x>=c for x in a) for c in((90,85,80,75,70,65,60,50) if nm=='今' else (79,78,77,76,75,70,65,60,55,50,45,40,39))})
def cat(x,c): return sum(x>=y for y in c)
for c2 in((78,75,65,55),(77,75,65,55)):
    A=[cat(x,(90,85,75,65)) for x in S];B=[cat(x,c2) for x in N];L='見送り 慎重 監視 検討 有力'.split()
    print(c2,'同じ',sum(a==b for a,b in zip(A,B)),'1段違い',sum(abs(a-b)==1 for a,b in zip(A,B)),'2段以上',sum(abs(a-b)>1 for a,b in zip(A,B)),[collections.Counter(Z)[i] for Z in(A,B) for i in range(5)])
    print(' 監視以上に新しく入る',sorted({r['コード']+r['銘柄名'] for r,a,b in zip(R,A,B) if a<2<=b}),'\n 外れる',sorted({r['コード']+r['銘柄名'] for r,a,b in zip(R,A,B) if b<2<=a}))
