"""月次の振り返り 2027-01-01 の集計。入力は data/採点履歴.csv。決めごとは plan_fixed.txt。"""
import numpy as np, pandas as pd
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
K=list('①②③④⑤⑥⑦⑧⑨⑩⑪⑫')
MAP={'⑥':{10:22,9:20,8:18,6:13,4:9,2:4,1:2},'⑦':{10:6,7:4,5:3,3:2,1:1},
     '⑨':{8:4,6:3,4:2,3:2,1:1,0:0},'⑩':{8:4,6:3,4:2,2:1,1:1,0:0}}
MAX=dict(zip(K,[8,8,8,8,8,22,6,10,4,4,7,7]))
a=pd.read_csv(ROOT/'data/採点履歴.csv',dtype={'コード':str},encoding='utf-8-sig')
old=a['採点表の版'].isin(['v1','v2'])
for k,m in MAP.items():
    bad=set(a.loc[old,k])-set(m)
    if bad: print('換算表にない点',k,bad)
    a.loc[old,k]=a.loc[old,k].map(lambda x:m.get(x,x))
a['総']=a['総合点'];a['DED']=(a['減点']<0).astype(int)
d=a[a['5日後騰落率%'].notna()].copy()
d['r']=d['5日後騰落率%'];d['x']=d.r-d['同期間TOPIX5日騰落率%']
d['dx']=d.x-d.groupby('採点日').x.transform('mean')
def first(df): return df.sort_values('採点日',kind='stable').drop_duplicates('コード')
f=first(d).copy(); f['dx1']=f.dx
def row(g):
    day=g.groupby('採点日').x.mean()
    return dict(件数=len(g),銘柄=g['コード'].nunique(),騰落平均=g.r.mean(),平均=g.x.mean(),中央=g.x.median(),勝率=(g.x>0).mean()*100,上昇率=(g.r>0).mean()*100,
      日ならし=g.dx.mean(),日数=len(day),日平均の平均=day.mean(),日勝=(day>0).sum())
def tab(df,key,name):
    t=pd.DataFrame({k:row(g) for k,g in df.groupby(key,sort=True,observed=True)}).T
    print('\n##',name);print(t.round(2).to_string())
pd.set_option('display.width',250);pd.set_option('display.unicode.east_asian_width',True)
B=pd.cut
def band(df): return pd.cut(df['総'],[0,59,64,69,74,79,84,100],labels=['-59','60-64','65-69','70-74','75-79','80-84','85-'])
for df,n in((d,'全件'),(f,'銘柄ごとに最初の1回')):
    print('\n=====',n);print(pd.Series(row(df)).round(2).to_dict())
    df=df.assign(帯=band(df),区=df['区分'].str.replace(r'\(.*','',regex=True))
    tab(df,'ランク','ランク');tab(df,'帯','点数帯');tab(df,'採点表の版','版')
    tab(df,df['入口'].fillna('空欄').map(lambda s:'F入り' if 'F' in s else '空欄' if s=='空欄' else 'その他'),'入口');tab(df,'区','区分')
tab(d,'採点日','採点日')
def sp(x,y):
    x=pd.Series(np.asarray(x,float)).rank();y=pd.Series(np.asarray(y,float)).rank()
    return np.nan if x.std()==0 or y.std()==0 else np.corrcoef(x,y)[0,1]
rng=np.random.default_rng(1)
def study(d,items,label,nperm=10000,nboot=4000):
    d=d.copy();d['dx']=d.x-d.groupby('採点日').x.transform('mean')
    for k in items: d['m'+k]=d[k]-d.groupby('採点日')[k].transform('mean')
    s=d.groupby('コード')[['dx']+['m'+k for k in items]].mean();n=len(s)
    y=s.dx.rank().values;y=(y-y.mean())/y.std()
    X=np.column_stack([s['m'+k].rank().values for k in items]);X=(X-X.mean(0))/X.std(0)
    obs=X.T@y/n
    perm=np.array([X.T@rng.permutation(y)/n for _ in range(nperm)])
    p1=(np.abs(perm)>=np.abs(obs)).mean(0);pm=(np.abs(perm).max(1)[:,None]>=np.abs(obs)).mean(0)
    grp=[g for _,g in d.groupby('コード')]
    out=[]
    for j,k in enumerate(items):
        ic=pd.Series({t:sp(g[k],g.x) for t,g in d.groupby('採点日')}).dropna()
        cuts=sorted(d[k].unique())[1:]
        c=min(cuts,key=lambda c:abs((d[k]>=c).mean()-.5))
        hi=d[d[k]>=c];lo=d[d[k]<c]
        def diff(z): 
            h=z[:,0]==1; return z[h,1].mean()-z[~h,1].mean() if h.any() and (~h).any() else np.nan
        arr=[np.column_stack([(g[k]>=c).astype(int),g.dx]) for g in grp]
        bs=[diff(np.concatenate([arr[i] for i in rng.integers(0,len(arr),len(arr))])) for _ in range(nboot)]
        q=np.nanpercentile(bs,[2.5,97.5])
        A=ic.mean();pos=(ic>0).sum();neg=(ic<0).sum();nd=len(ic)
        small=min(len(hi),len(lo))<10 or min(hi['コード'].nunique(),lo['コード'].nunique())<5
        if small:v='件数不足'
        elif A>=.1 and pos>=.8*nd and obs[j]>0 and pm[j]<.05:v='見える'
        elif A<=-.1 and neg>=.8*nd and obs[j]<0 and pm[j]<.05:v='逆'
        elif A>0 and obs[j]>0 and p1[j]<.05:v='見えるかも'
        elif A<0 and obs[j]<0 and p1[j]<.05:v='逆かも'
        else:v='見えない'
        out.append(dict(項目=k,分け=f'{c}点以上',高件=len(hi),高銘=hi['コード'].nunique(),高平均=hi.x.mean(),高勝=(hi.x>0).mean()*100,
           低件=len(lo),低銘=lo['コード'].nunique(),低平均=lo.x.mean(),低勝=(lo.x>0).mean()*100,
           差=hi.x.mean()-lo.x.mean(),差日=hi.dx.mean()-lo.dx.mean(),幅下=q[0],幅上=q[1],A=A,正日=f'{pos}/{nd}',B=obs[j],p1=p1[j],p12=pm[j],判定=v))
    t=pd.DataFrame(out);print(f'\n## {label}(件数{len(d)}・銘柄{n})');print(t.round(3).to_string(index=False));return t
print('\n===== 項目')
t=study(d,K,'主:全件');t.to_csv(Path(__file__).parent/'out/items_main.csv',index=False)
study(d,['F','T','総'],'合計点')
W=['3252','3036','3110','5802']
study(d[~d['コード'].isin(W)],K+['F','T','総'],'参考:毎日採点の4銘柄を除く')
study(d[~d['採点表の版'].isin(['v1','v2'])],K+['F','T','総'],'参考:v4以降だけ')
study(f,K+['F','T','総'],'参考:最初の1回だけ')
m=sorted(d['採点日'].unique())
study(d[d['採点日']<=m[6]],K+['総'],'参考:前半 '+m[0]+'〜'+m[6]);study(d[d['採点日']>m[6]],K+['総'],'参考:後半 '+m[7]+'〜'+m[-1])
print('\n## 段ごと')
for k in K:
    g=d.groupby(k);print(k,{int(v):(len(z),z['コード'].nunique(),round(z.x.mean(),2),round((z.x>0).mean()*100),round(z.dx.mean(),2)) for v,z in g})
print('\n## 減点');print(d[d.DED==1][['採点日','コード','銘柄名','総','r','x','dx']].to_string())
print('\n## 重なり(315件、採点日の平均を引いた点の順位相関)と、銘柄ごとに最初の1回')
def ov(z,n):
    q=z[K+['F','T']].sub(z.groupby('採点日')[K+['F','T']].transform('mean')) if n=='全件' else z[K+['F','T']]
    c=q.rank().corr();print(n,len(z));print(c.round(2).to_string());return c
c1=ov(a,'全件');c2=ov(first(a),'最初')
L=[(round(c1.loc[i,j],2),round(c2.loc[i,j],2),i+j) for n,i in enumerate(K) for j in K[n+1:]]
print(sorted(L,key=lambda z:-abs(z[0]))[:12])
tot=a['総']
print('\n点の散らばり:標準偏差と、満点の割合、総合点との順位相関(315件)')
for k in K: print(k,round(a[k].std(),2),'最頻点の割合',round(a[k].value_counts(normalize=True).iloc[0]*100),'%',a[k].mode()[0],'満点',round((a[k]==MAX[k]).mean()*100),'% 総合点との相関',round(sp(a[k],tot),2))
print('xの標準偏差',d.x.std(),'dx',d.dx.std())
# 1項目を抜いた総合点(参考)
print('\n## 1項目を抜いた総合点の日ごと順位相関の平均(参考)')
base=np.mean([sp(g['総'],g.x) for _,g in d.groupby('採点日')]);print('そのまま',round(base,3))
for k in K:
    print(k,round(np.mean([sp(g['総']-g[k],g.x) for _,g in d.groupby('採点日')]),3),end=' ')
