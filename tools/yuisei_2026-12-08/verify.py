# 12/8 本採点19銘柄で、tech.py の点数と調査部の付録(reports/screening_2026-12-08.md)の⑥〜⑫を突き合わせる
import sys,re,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from load import load; from tech import tech_scores
txt=open("/home/user/kabu-company/reports/screening_2026-12-08.md",encoding="utf-8").read()
secs=re.split(r"\n### 付録\d+\. ",txt)[1:]
tot=0; agree={k:0 for k in "⑥⑦⑧⑨⑩⑪⑫"}
for s in secs:
    m=re.match(r"(.+?)\((\d{4})\)",s.split("\n")[0]); code=m.group(2)
    rep={}
    for k in "⑥⑦⑧⑨⑩⑪⑫":
        mm=re.search(r"\n\| "+k+r"[^|]*\| *\d+ *\| *(\d+) *\|",s); rep[k]=int(mm.group(1)) if mm else None
    r=load(code); i=[k for k,q in enumerate(r) if q[0]=="2026-12-08"][0]
    o=tech_scores(r,i); tot+=1
    diff={k:(rep[k],o[k]) for k in rep if rep[k]!=o[k]}
    for k in rep: agree[k]+= rep[k]==o[k]
    print(code,m.group(1)[:8],"不一致" if diff else "一致",diff, "dev200=%.1f"%o["dev200"])
print(tot,"銘柄", agree)
