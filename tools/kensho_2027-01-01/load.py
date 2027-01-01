import re,csv,glob,os
R=re.compile(r'<time datetime="(\d{4}-\d{2}-\d{2})">[^<]*</time></th>\s*<td>([\d,.]+)</td>\s*<td>([\d,.]+)</td>\s*<td>([\d,.]+)</td>\s*<td>([\d,.]+)</td>')
S='./'  # html/ を置いたフォルダ
P={}
for f in glob.glob(S+'html/*.html'):
    h=open(f,encoding='utf-8',errors='replace').read()
    P[os.path.basename(f)[:-5]]={m[0]:tuple(float(x.replace(',','')) for x in m[1:]) for m in R.findall(h)}
CAL=sorted(P['1306'])
ROWS=list(csv.DictReader(open('/home/user/kabu-company/data/採点履歴.csv',encoding='utf-8-sig')))
K='①②③④⑤⑥⑦⑧⑨⑩⑪⑫'
