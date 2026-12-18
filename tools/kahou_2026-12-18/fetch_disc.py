"""要確認の修正(out/need_check.txt)について、株探の開示一覧(月ごと、ページ送り)を取り、同じ日の題名を記録し、
業績予想の修正の PDF(tdnet-pdf.kabutan.jp)を取る。各リクエスト3秒以上あける。
使い方: python3 -I fetch_disc.py → out/disc/ (ページ)、out/pdf/(PDF)、out/disc_titles.json、out/fetch_disc_log.txt"""
import os, re, gzip, json, time, subprocess, datetime, html as H
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
for d in ("disc", "pdf"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
LOG = open(os.path.join(OUT, "fetch_disc_log.txt"), "a")
def log(s):
    s = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ ") + s; print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
def get(url, path):
    for k in range(3):
        r = subprocess.run(["curl", "-s", "-m", "40", "-w", "%{http_code}", "-A", UA, url, "-o", path], capture_output=True, text=True); time.sleep(3)
        if r.stdout == "200" and os.path.getsize(path) > 0: return True
        log(f"失敗 {url} status={r.stdout} 再試行{k+1}"); time.sleep(20)
    return False
need = [l.split("\t") for l in open(os.path.join(OUT, "need_check.txt")).read().splitlines() if l]
TP = os.path.join(OUT, "disc_titles.json")
T = json.load(open(TP)) if os.path.exists(TP) else {}
LINK = re.compile(r'<time datetime="(\d{4}-\d\d-\d\d)T(\d\d:\d\d)[^"]*".*?href="https://kabutan\.jp/disclosures/pdf/(\d{8})/(\d+)/"[^>]*>([^<]*)<', re.S)
pages = {}
log(f"開始 件数={len(need)}")
for c, date, cls in need:
    key = f"{c}_{date}"
    if key in T: continue
    ym = date[:7].replace("-", "") + "00"; items = []; ok = True
    for pg in range(1, 9):
        pk = f"{c}_{ym}_p{pg}"; path = os.path.join(OUT, "disc", pk + ".html.gz")
        if not os.path.exists(path):
            url = f"https://kabutan.jp/stock/news?code={c}&nmode=3&date={ym}" + (f"&page={pg}" if pg > 1 else "")
            tmp = os.path.join(OUT, "disc", "_t.html")
            if not get(url, tmp): ok = False; break
            gzip.open(path, "wt").write(open(tmp, encoding="utf-8", errors="replace").read())
        h = gzip.open(path, "rt").read()
        i = h.find("<!-- news start -->"); j = h.rfind("<!-- news end -->"); seg = h[i:j] if i >= 0 else ""
        rows = [(m.group(1), m.group(2), m.group(3), m.group(4), H.unescape(m.group(5)).strip()) for tr in re.findall(r"<tr>.*?</tr>", seg, re.S) for m in [LINK.search(tr)] if m]
        items += rows
        if not rows or min(r[0] for r in rows) < date or f"page={pg+1}" not in h: break
    same = [r for r in items if r[0] == date]
    pdfs = []
    for d, tm, d8, id_, title in same:
        if "業績予想" in title and "修正" in title and "訂正" not in title:
            pp = os.path.join(OUT, "pdf", f"{c}_{d8}_{id_}.pdf")
            if not os.path.exists(pp):
                if not get(f"https://tdnet-pdf.kabutan.jp/{d8}/{id_}.pdf", pp): log(f"PDF失敗 {c} {d8}/{id_}"); continue
            pdfs.append(os.path.basename(pp))
    T[key] = dict(ok=ok, titles=[[r[0], r[1], r[4]] for r in same], pdfs=pdfs, cls=cls)
    json.dump(T, open(TP, "w"), ensure_ascii=False, indent=0)
    log(f"{key} ok={ok} 同日の開示={len(same)} PDF={len(pdfs)}")
log("終了")
