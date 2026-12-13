"""決算短信PDF(tdnet-pdf.kabutan.jp)を取って文字にする。2026-12-13 成績検証担当 検見 正
使い方: python3 -I fetch_pdf.py 打ち切り分数   (out/pdf_queue.txt を見ながら回す。fetch_news.py が止まり、待ち行列が空になったら終わる)
- 1リクエストごとに3秒以上あける。PDFは out/pdf/(取ったもの専用の置き場)、文字は out/pdf_txt/コード_発表日.txt"""
import sys, os, time, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
limit = float(sys.argv[1]); T0 = time.time()
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
for d in ("pdf", "pdf_txt"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
LOG = open(os.path.join(OUT, "fetch_log.txt"), "a")
def log(s):
    s = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ ") + "pdf " + s; print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
log("開始"); idle = 0; last = 0.0
while (time.time() - T0) / 60 <= limit:
    Q = [l.split("\t") for l in open(os.path.join(OUT, "pdf_queue.txt")).read().splitlines() if l.strip()] if os.path.exists(os.path.join(OUT, "pdf_queue.txt")) else []
    todo = [q for q in Q if not os.path.exists(os.path.join(OUT, "pdf_txt", f"{q[0]}_{q[1]}.txt")) and not os.path.exists(os.path.join(OUT, "pdf", f"{q[0]}_{q[1]}.FAILED"))]
    if not todo:
        running = subprocess.run(["pgrep", "-f", "fetch_news.py"], capture_output=True).returncode == 0
        if not running: idle += 1
        if idle > 3: break
        time.sleep(20); continue
    c, ann, d, id_ = todo[0][:4]
    pdf = os.path.join(OUT, "pdf", f"{c}_{ann}.pdf")
    w = 3.0 - (time.time() - last)
    if w > 0: time.sleep(w)
    r = subprocess.run(["curl", "-s", "-m", "60", "-w", "%{http_code}", "-A", UA, f"https://tdnet-pdf.kabutan.jp/{d}/{id_}.pdf", "-o", pdf], capture_output=True, text=True)
    last = time.time()
    ok = r.stdout.strip() == "200" and os.path.exists(pdf) and open(pdf, "rb").read(5) == b"%PDF-"
    if ok:
        subprocess.run(["pdftotext", "-layout", pdf, os.path.join(OUT, "pdf_txt", f"{c}_{ann}.txt")], capture_output=True, timeout=120)
        tx = os.path.join(OUT, "pdf_txt", f"{c}_{ann}.txt")
        if not os.path.exists(tx): open(tx, "w").write("")
        log(f"{c} {ann} ok size={os.path.getsize(pdf)}")
    else:
        open(os.path.join(OUT, "pdf", f"{c}_{ann}.FAILED"), "w").write(r.stdout)
        log(f"{c} {ann} 失敗 status={r.stdout.strip()}")
log("終了")
