import sys; sys.path.insert(0,"/tmp/claude-0/s/224659794516/scratchpad/work")
from r11 import *
import json
S=json.load(open("/tmp/claude-0/s/224659794516/scratchpad/work/scores.json"))
# split check
import glob,os
for f in sorted(glob.glob(RAW+"*.html")):
    c=os.path.basename(f)[:-5]
    if not c.isdigit() or len(c)!=4: continue
    r=load(c)
    for j in range(1,len(r)):
        ch=r[j][2]/r[j-1][2]-1
        if abs(ch)>0.3: print("JUMP",c,r[j][0],round(ch*100,1))
for day,dt in [("12/07","2026-12-07"),("12/08","2026-12-08")]:
    for x in S[day]:
        r=load(x["code"]); i=[k for k,q in enumerate(r) if q[0]==dt][0]
        s,k,v,d=score(r,i,"v2")
        print(day,x["code"],x["name"][:8],"report",x["items"]["⑪"],"mine_v2",s,k,v,None if d is None else round(d,2))
