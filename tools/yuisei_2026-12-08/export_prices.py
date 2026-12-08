# 取得した日足(kabutore.biz、2026-12-08 取得)を1つのCSVにまとめて残す
import sys,os,gzip; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from load import load; import universe as U
with gzip.open(sys.argv[1],"wt",encoding="utf-8") as f:
    f.write("# 出典 https://kabutore.biz/genzaikabuka/コード.html?d=20261208 取得 2026-12-08\ncode,date,open,close,high,low,volume\n")
    for c in ["1306"]+list(U.groups()):
        for r in load(c): f.write(c+","+",".join(str(x) for x in r)+"\n")
