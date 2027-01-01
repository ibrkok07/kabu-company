"""投資成果と、項目の調べの参考(後から足した見方)。入力:資産推移.csv、out/prices_kabutan_20270102.csv、採点履歴.csv"""
import numpy as np,pandas as pd
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]
p=pd.read_csv(H/'out/prices_kabutan_20270102.csv',dtype={'コード':str}).pivot(index='日付',columns='コード',values='終値')
A=pd.read_csv(R/'data/資産推移.csv')
A['損益']=A['評価損益']+A['実現損益累計'];s,e=A.iloc[0],A.iloc[-1]
g=e['損益']-s['損益'];tp=e['TOPIX終値']/s['TOPIX終値']-1
print('始',s['評価額合計'],s['損益'],'終',e['評価額合計'],e['損益'],'増えた額',g,'率%',g/s['評価額合計']*100,'TOPIX%',tp*100,'1306%',(p['1306']['2026-12-30']/p['1306']['2026-12-04']-1)*100)
for n,d in(('配当税引前',7000),('配当税引後',5578)):print(n,g+d,(g+d)/s['評価額合計']*100,'差',(g+d)/s['評価額合計']*100-tp*100)
# 現金を除いた株だけの日々の騰落をつないだもの(売却日は売値まで)
w={'2522':111,'3252':100,'9506':100,'9993':100}
h={**w,'8136':100,'435A':6};sell={'8136':('2026-12-08',1005),'435A':('2026-12-17',2704)}
ds=[d for d in p.index if d>='2026-12-04'];v=1;tw=[];tot=[]
for a,b in zip(ds,ds[1:]):
    st=sum(n*p[c][a] for c,n in h.items());en=sum(n*(sell[c][1] if c in sell and sell[c][0]==b else p[c][b]) for c,n in h.items())
    v*=en/st;h={c:n for c,n in h.items() if not(c in sell and sell[c][0]==b)};tw.append(v)
print('株だけ%',(v-1)*100)
T=(A['評価額合計']+(A['実現損益累計']-(0)) + (1305107-A['取得額合計'])) # 売却代金=取得額の減り+実現損益
print('現金込み総額',T.iloc[0],T.iloc[-1]);dd=(T/T.cummax()-1);td=(A['TOPIX終値']/A['TOPIX終値'].cummax()-1)
print('最大の下げ%',dd.min()*100,A['日付'][dd.idxmin()],'TOPIX',td.min()*100,A['日付'][td.idxmin()])
x=pd.DataFrame({'日付':A['日付'],'資産%':(T/T.iloc[0]-1)*100,'TOPIX%':(A['TOPIX終値']/A['TOPIX終値'].iloc[0]-1)*100});x['差']=x['資産%']-x['TOPIX%'];print(x.round(2).to_string())
for c,(q,a,b) in {'2522':(111,7860,7932),'3252':(100,2851,2947),'9506':(100,1267,1316),'9993':(100,1140,1143),'8136':(100,1021.5,1005),'435A':(6,2797,2704)}.items():
    print(c,q*(b-a),'率%',(b/a-1)*100,'寄与pt',q*(b-a)/s['評価額合計']*100,'配分%',q*a/s['評価額合計']*100)
for c,d,pr in(('8136','2026-12-08',1005),('435A','2026-12-17',2704)):
    z=p[c][p.index>d];print(c,'売値→12/30 %',(z.iloc[-1]/pr-1)*100,'最高終値',z.max(),z.idxmax(),'最低',z.min(),z.idxmin(),'1306 %',(p['1306'].iloc[-1]/p['1306'][d]-1)*100)
# 採点:外れ値と10営業日後(参考)
d=pd.read_csv(R/'data/採点履歴.csv',dtype={'コード':str},encoding='utf-8-sig')
k=d['5日後騰落率%'].notna();d['x']=d['5日後騰落率%']-d['同期間TOPIX5日騰落率%']
print(d[k].sort_values('x')[['採点日','コード','銘柄名','総合点','ランク','x']].iloc[list(range(5))+list(range(-8,0))].to_string())
C=d[k&(d['ランク']=='C')];print('C 上位1件抜き',C.x.sort_values()[:-1].mean(),'上位2件抜き',C.x.sort_values()[:-2].mean(),len(C))
for r,z in d[k].groupby('ランク'):
    l,u=z.x.quantile([.05,.95]);print(r,'上下5%を端の値にそろえた平均',round(z.x.clip(l,u).mean(),2))
cal=list(p.index)
def f10(r):
    i=cal.index(r['採点日'])+10
    return np.nan if i>=len(cal) or r['コード']=='6490' else ((p[r['コード']].iloc[i]/r['採点日終値'])-(p['1306'].iloc[i]/p['1306'][r['採点日']]))*100
d['x10']=d.apply(f10,axis=1);t=d[d.x10.notna()]
print('10日',len(t),t['コード'].nunique(),t['採点日'].nunique());print(t.groupby('ランク').x10.agg(['size','mean','median',lambda v:(v>0).mean()*100]).round(2))
def sp(a,b):
    a,b=a.rank(),b.rank();return np.nan if a.std()==0 or b.std()==0 else np.corrcoef(a,b)[0,1]
for c in list('①②③④⑤⑥⑦⑧⑨⑩⑪⑫')+['F','T','総合点']:
    ic=[sp(g[c],g.x10) for _,g in t.groupby('採点日')];ic=[i for i in ic if i==i];print(c,'10日後 日ごと相関の平均',round(np.mean(ic),3),f'{sum(i>0 for i in ic)}/{len(ic)}',end=' | ')
n=d['採点表の版'].isin(['v1','v2']);print('\n⑥18点以上(v4以降)',(d[~n]['⑥']>=18).mean(),'④6点以上',(d['④']>=6).mean(),'⑧8点以上',(d['⑧']>=8).mean(),'⑫6点以上',(d['⑫']>=6).mean(),'⑩1点(v4以降)',(d[~n]['⑩']==1).mean())
print('F:',d['F'].std(),'T',d['T'].std(),'総との相関',sp(d['F'],d['総合点']),sp(d['T'],d['総合点']))
