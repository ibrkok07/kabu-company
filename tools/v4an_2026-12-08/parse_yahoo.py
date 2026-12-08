"""Yahoo!ファイナンス時系列ページ(HTML)から日足を取り出す。
使い方: python3 -I parse_yahoo.py ページ.html コード >> 出力.csv
標準出力: code,date,open,high,low,close,volume,adjclose
標準エラー: hasNext=True/False 件数"""
import sys,re
t=open(sys.argv[1],encoding='utf-8',errors='replace').read()
code=sys.argv[2]
i=t.find('\\"histories\\":[')
if i<0:
    print("hasNext=False 0 (histories なし)",file=sys.stderr); sys.exit(0)
j=t.find('\\"pager\\"',i)
seg=t[i:j]
num=lambda s: s.replace(',','')
n=0
for d,vals in re.findall(r'\\"date\\":\\"(\d{4}-\d\d-\d\d)\\",\\"values\\":\[(.*?)\]\}',seg):
    v=re.findall(r'\\"value\\":\\"([^\\"]*)\\"',vals)
    if len(v)<6 or not all(v[:6]): continue
    print(",".join([code,d]+[num(x) for x in v[:6]])); n+=1
m=re.search(r'\\"hasNext\\":(true|false)',t[j:j+200])
print(f"hasNext={m.group(1)=='true' if m else False} {n}",file=sys.stderr)
