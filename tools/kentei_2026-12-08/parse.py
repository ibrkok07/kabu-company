import re, json, sys
out={}
for day,f in [("12/07","/home/user/kabu-company/reports/screening_2026-12-07.md"),("12/08","/home/user/kabu-company/reports/screening_2026-12-08.md")]:
    txt=open(f,encoding="utf-8").read()
    secs=re.split(r"\n### 付録\d+\. ",txt)[1:]
    rows=[]
    for s in secs:
        head=s.split("\n")[0]
        m=re.match(r"(.+?)\((\d{4})\) 総合(\d+)点\(F(\d+)・T(\d+)",head)
        name,code,tot,F,T=m.group(1),m.group(2),int(m.group(3)),int(m.group(4)),int(m.group(5))
        items={}
        for k in "①②③④⑤⑥⑦⑧⑨⑩⑪⑫":
            mm=re.search(r"\n\| "+k+r"[^|]*\| *\d+ *\| *(\d+) *\|",s)
            items[k]=int(mm.group(1)) if mm else None
        rows.append(dict(name=name,code=code,total=tot,F=F,T=T,items=items))
    out[day]=rows
json.dump(out,open(sys.argv[1],"w"),ensure_ascii=False,indent=1)
for d,r in out.items():
    print(d,len(r))
    for x in r: print(" ",x["code"],x["name"],x["total"],x["F"],x["T"],sum(v for v in x["items"].values() if v is not None),x["items"]["⑪"])
