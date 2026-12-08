"""1つの日(i 本目の終値時点)について、v3 の⑥〜⑫と、v4 案に使う追加の数字を計算する。
v3 の点数は成績検証担当の tools/yuisei_2026-12-08/tech.py をそのまま使う(12/8 の本採点19銘柄で照合済み)。"""
import os,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","yuisei_2026-12-08"))
from tech import tech_scores, rsi_series, sma
def gc_age(C,i,maxback=60):
    """5日線が25日線を上回っている状態が何営業日続いているか(今日上回っていなければ 0)"""
    n=0
    for k in range(i,max(i-maxback,25),-1):
        if sma(C,k,5)>sma(C,k,25): n+=1
        else: break
    return n
def features(rows,i,rsi):
    o=tech_scores(rows,i,rsi)
    if o is None: return None
    C=[r[2] for r in rows]; V=[r[5] for r in rows]
    o["ret5"]=(C[i]/C[i-5]-1)*100
    o["ret10"]=(C[i]/C[i-10]-1)*100
    o["ret20"]=(C[i]/C[i-20]-1)*100
    o["gcage"]=gc_age(C,i)
    o["up"]=C[i]>C[i-1]
    # 直近5日間で「上昇日かつ出来高が前日までの25日平均の2倍以上」の日があったか
    big=0
    for k in range(i-4,i+1):
        va=sum(V[k-25:k])/25
        if va and C[k]>C[k-1] and V[k]/va>=2: big=1
    o["bigvol5"]=big
    return o
