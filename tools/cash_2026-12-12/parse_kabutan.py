"""株探 決算ページ(kabutan.jp/stock/finance?code=XXXX)の HTML から、通期の実績を取り出す。
使い方: python3 -I parse_kabutan.py ページ.html コード  → 標準出力に JSON 1行
取り出すもの:
  head: 市場・時価総額(億円、取得時点)・株価(取得時点)
  pl  : 業績推移(通期)の 決算期・売上高・営業益・最終益(百万円)・発表日   ※「予」の行は除く
  cf  : キャッシュフロー推移(通期)の 決算期・営業CF・投資CF・フリーCF・現金等残高(百万円)
  bs  : 財務【実績】の 決算期・1株純資産(円)・総資産・自己資本(百万円)・有利子負債倍率(倍、'－'は None)・発表日
株探の注記どおり、1株純資産は株式分割の換算修正をしていない(その期末の株数ベース)。"""
import sys, re, html, json
t = open(sys.argv[1], encoding="utf-8", errors="replace").read()
t = re.sub(r"<script.*?</script>", "", t, flags=re.S); t = re.sub(r"<style.*?</style>", "", t, flags=re.S)
t = re.sub(r"<[^>]+>", " ", t); t = html.unescape(t); t = re.sub(r"\s+", " ", t)
code = sys.argv[2]
def num(x):
    x = x.replace(",", "")
    try: return float(x)
    except: return None
out = {"code": code, "ok": False}
m = re.search(r"時価総額 (?:([\d,]+) 兆 )?([\d,\.]+) 億円", t)
if m:
    out["mcap_oku_now"] = (num(m.group(1)) * 10000 if m.group(1) else 0) + num(m.group(2))
m = re.search(r"株価15分ディレイ.*? %s \S+ (\S+) [\d:/]+ ([\d,\.]+)円" % code, t)
out["price_now"] = num(m.group(2)) if m else None
out["market_now"] = m.group(1) if m else None
def rows(seg, ncol):
    res = []
    for m in re.finditer(r"(?:^|(?<= ))((?:(?:連|単|U|I|変|予) )*)(\d{4}\.\d\d)\*? ((?:\S+ ){%d})" % ncol, seg):
        res.append((m.group(1), m.group(2), m.group(3).split()))
    return res
i = t.find("今期の業績予想 通期"); j = t.find("前期比", i)
pl = []
if i >= 0 and j > i:
    for fl, per, v in rows(t[i:j], 7):
        if "予" in fl: continue
        pl.append(dict(fy=per, acc=fl.strip(), sales=num(v[0]), op=num(v[1]), net=num(v[3]), ann=v[6]))
i = t.find("キャッシュフロー(CF＝現金収支)推移 通期"); j = t.find("業績・財務推移", i)
cf = []
if i >= 0 and j > i:
    for fl, per, v in rows(t[i:j], 7):
        cf.append(dict(fy=per, acc=fl.strip(), op=num(v[0]), fcf=num(v[1]), ocf=num(v[2]), icf=num(v[3]), fincf=num(v[4]), cash=num(v[5])))
i = t.find("財務 【実績】 決算期"); j = t.find("※単位について", i)
bs = []
if i >= 0 and j > i:
    for fl, per, v in rows(t[i:j], 7):
        bs.append(dict(fy=per, acc=fl.strip(), bps=num(v[0]), eqr=num(v[1]), ta=num(v[2]), eq=num(v[3]), de=num(v[5]), de_raw=v[5], ann=v[6]))
out.update(pl=pl, cf=cf, bs=bs, ok=bool(cf and bs))
print(json.dumps(out, ensure_ascii=False))
