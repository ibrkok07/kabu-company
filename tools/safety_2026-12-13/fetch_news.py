"""株探(kabutan.jp)の 決算速報の見出し(nmode=2)と開示一覧(nmode=3)を取る。2026-12-13 成績検証担当 検見 正
使い方: python3 -I fetch_news.py 打ち切り分数  (out/tasks.txt の順。n3 → n2main → n2 の順に回す)
- 1リクエストごとに3秒以上あける。打ち切り分数(105分)を過ぎたら自分から止まる。続きは取れていないものから。
- 元のページ: out/news/コード_種類_日付.html.gz。決算短信PDFのURLは out/pdf_queue.txt に追記。記録: out/fetch_log.txt"""
import sys, os, time, subprocess, gzip, datetime, re, html as H
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
limit = float(sys.argv[1]); T0 = time.time()
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
os.makedirs(os.path.join(OUT, "news"), exist_ok=True); os.makedirs(os.path.join(OUT, "_tmp"), exist_ok=True)
LOG = open(os.path.join(OUT, "fetch_log.txt"), "a")
def log(s):
    s = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ ") + "news " + s; print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
last = [0.0]
def get(url):
    w = 3.0 - (time.time() - last[0])
    if w > 0: time.sleep(w)
    tmp = os.path.join(OUT, "_tmp", "n.html")
    if os.path.exists(tmp): os.remove(tmp)
    r = subprocess.run(["curl", "-s", "-m", "40", "-w", "%{http_code}", "-A", UA, url, "-o", tmp], capture_output=True, text=True)
    last[0] = time.time()
    h = open(tmp, encoding="utf-8", errors="replace").read() if os.path.exists(tmp) else ""
    return r.stdout.strip(), h
tasks = [l.split() for l in open(os.path.join(OUT, "tasks.txt")).read().splitlines() if l.strip()]
rank = {"n3": 0, "n2main": 1, "n2": 2}
tasks.sort(key=lambda t: rank[t[1]])   # 安定ソート:種類ごとに、銘柄の順はそのまま
Q = open(os.path.join(OUT, "pdf_queue.txt"), "a")
log(f"開始 項目数={len(tasks)} 打ち切り={limit}分")
done = 0
for t in tasks:
    c, kind = t[0], t[1]
    name = f"{c}_{kind}" + (f"_{t[2]}" if len(t) > 2 else "")
    path = os.path.join(OUT, "news", name + ".html.gz")
    if os.path.exists(path): continue
    if (time.time() - T0) / 60 > limit:
        log(f"打ち切り(時間)。次は {name} から"); break
    if kind == "n2main": url = f"https://kabutan.jp/stock/news?code={c}&nmode=2"
    else: url = f"https://kabutan.jp/stock/news?code={c}&nmode={kind[1]}&date={t[2]}"
    ok = False
    for k in range(3):
        st, h = get(url)
        if st == "200" and "news_contents" in h: ok = True; break
        log(f"{name} 失敗 status={st} size={len(h)} 再試行{k+1}"); time.sleep(30)
    if not ok:
        gzip.open(os.path.join(OUT, "news", name + ".FAILED.html.gz"), "wt").write(h); continue
    gzip.open(path, "wt").write(h); done += 1
    if kind == "n3":
        ann = t[3]; want = ann.replace("-", "")
        cand = []; hh = h; pg = 1
        while not any("決算短信" in H.unescape(x) and not re.search(r"四半期|中間|訂正", H.unescape(x)) for x in re.findall(r'href="https://kabutan\.jp/disclosures/pdf/\d{8}/\d+/"[^>]*>([^<]*)<', hh)) and f"page={pg+1}" in hh and pg < 6:
            pg += 1
            st, h2 = get(url + f"&page={pg}")
            if st != "200": break
            gzip.open(os.path.join(OUT, "news", name + f"_p{pg}.html.gz"), "wt").write(h2); hh = h2; h += h2
        for m in re.finditer(r'href="https://kabutan\.jp/disclosures/pdf/(\d{8})/(\d+)/"[^>]*>([^<]*)<', h):
            d, id_, title = m.group(1), m.group(2), H.unescape(m.group(3))
            if "決算短信" in title and not re.search(r"四半期|中間|訂正", title):
                cand.append((abs(int(d) - int(want)), d, id_, title))
        if cand:
            cand.sort(); _, d, id_, title = cand[0]
            Q.write(f"{c}\t{ann}\t{d}\t{id_}\t{title}\n"); Q.flush()
            log(f"{name} ok 短信 {d}/{id_} {title}")
        else:
            log(f"{name} ok 短信が見つからない")
    else:
        log(f"{name} ok")
log(f"終了 今回 {done}件")
