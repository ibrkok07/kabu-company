"""「動き出したばかり」と「急に上がりすぎた直後」を分けて、その後のTOPIX比を見る。点数別の成績(日ごとの5分位)も出す。
使い方: python3 breakdown.py out/long.json"""
import sys,os,json,statistics as st,collections
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","yuisei_2026-12-08"))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stats import spear
from schemes import SCHEMES
S=json.load(open(sys.argv[1]))["samples"]
dates=sorted({s["date"] for s in S}); mid=dates[len(dates)//2]
def row(name,f):
    out=[name]
    for h in ("x20","x60"):
        X=[s[h] for s in S if h in s and f(s)]
        A=[s[h] for s in S if h in s and f(s) and s["t20"]>0]; B=[s[h] for s in S if h in s and f(s) and s["t20"]<=0]
        if not X: out.append("-"); continue
        out.append(f"{len(X)}件 {st.mean(X):+.2f}% 勝率{sum(1 for q in X if q>0)/len(X)*100:.0f}% (上げ{st.mean(A) if A else float('nan'):+.2f}/下げ{st.mean(B) if B else float('nan'):+.2f})")
    print(" | ".join(out))
print("区分 | 20日後TOPIX比 | 60日後TOPIX比  (かっこ内は、その後20日のTOPIXが上げ/下げの日に分けた平均)")
inf=1e9
print("\n-- 10日騰落率 --")
for a,b in ((-inf,-5),(-5,0),(0,5),(5,10),(10,15),(15,inf)):
    row(("10日騰落率 "+(f"{b}%未満" if a==-inf else f"{a}%以上" if b==inf else f"{a}〜{b}%未満")),lambda s,a=a,b=b:a<=s["ret10"]<b)
print("\n-- v3⑦=10(ゴールデンクロス完成・両線上昇)を、10日騰落率で分ける --")
row("⑦=10 かつ 10日騰落率 +5%未満(動き出したばかり)",lambda s:s["⑦"]==10 and s["ret10"]<5)
row("⑦=10 かつ +5〜10%未満",lambda s:s["⑦"]==10 and 5<=s["ret10"]<10)
row("⑦=10 かつ +10%以上(上がりすぎ)",lambda s:s["⑦"]==10 and s["ret10"]>=10)
row("⑦=7",lambda s:s["⑦"]==7); row("⑦=5",lambda s:s["⑦"]==5); row("⑦=3",lambda s:s["⑦"]==3); row("⑦=1",lambda s:s["⑦"]==1)
print("\n-- ゴールデンクロスが続いている日数 --")
for a,b in ((0,1),(1,6),(6,16),(16,41),(41,inf)):
    row((f"{a}日以上" if b==inf else f"{a}〜{b-1}日"),lambda s,a=a,b=b:a<=s["gcage"]<b)
print("\n-- 当日 上昇日で出来高1.5倍以上 --")
row("あり",lambda s:s["up"] and s["volx"]>=1.5); row("なし",lambda s:not(s["up"] and s["volx"]>=1.5))
print("\n-- 案2の「上がりすぎていないか」(16点)の点数別 --")
from schemes import an2_kanetsu
for p in (16,12,10,6,5,1,0):
    row(f"{p}点",lambda s,p=p:an2_kanetsu(s)==p)
print("\n-- 日ごとに点数で5つに分けた成績(5=上位2割) 20日後TOPIX比の平均 --")
for k,f in SCHEMES.items():
    q=collections.defaultdict(list)
    by=collections.defaultdict(list)
    for s in S: by[s["date"]].append(s)
    for d,X in by.items():
        X=sorted(X,key=lambda s:(f(s),s["code"])); n=len(X)
        for j,s in enumerate(X): q[min(4,j*5//n)].append(s["x20"])
    print(f"  {k:8s} "+"  ".join(f"Q{j+1} {st.mean(q[j]):+.2f}%" for j in range(5)))
