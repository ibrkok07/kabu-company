"""株探の決算ページと Yahoo!ファイナンスの月足を取る(2026-12-12 成績検証担当 検見 正)。
使い方: python3 -I fetch.py 種類(kabutan|yahoo|both) 打ち切り分数 コード一覧ファイル
- 1リクエストごとに3秒あける。Yahoo の「現在表示できません」は180秒待って取り直す(最大8回)。
- 打ち切り分数(既定105分=1時間45分)を過ぎたら、その銘柄の前で自分から止まる。続きは次の実行で、取れていない銘柄から始める。
- 株探: out/kabutan/コード.json(取り出した表)と out/kabutan_html/コード.html.gz(元のページ)
- Yahoo: 月足 2023-11〜2026-12(timeFrame=m、ページ送り)→ out/yahoo_m/コード.csv(code,date,open,high,low,close,volume,adjclose)、完了印 .done
- 取得の記録: out/fetch_log.txt"""
import sys, os, time, subprocess, gzip, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out")
kind, limit_min, listf = sys.argv[1], float(sys.argv[2]), sys.argv[3]
codes = open(listf).read().split()
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
T0 = time.time()
for d in ("kabutan", "kabutan_html", "yahoo_m", "_tmp"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
LOG = open(os.path.join(OUT, "fetch_log.txt"), "a")
def log(s):
    s = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ ") + s; print(s, flush=True); LOG.write(s + "\n"); LOG.flush()
def get(url, path):
    subprocess.run(["curl", "-s", "-m", "40", "-A", UA, url, "-o", path]); time.sleep(3)
    return open(path, encoding="utf-8", errors="replace").read() if os.path.exists(path) else ""
log(f"開始 kind={kind} 銘柄数={len(codes)} 打ち切り={limit_min}分")
for c in codes:
    if (time.time() - T0) / 60 > limit_min:
        log(f"打ち切り(時間)。次は {c} から"); break
    if kind in ("kabutan", "both") and c != "1306" and not os.path.exists(os.path.join(OUT, "kabutan", c + ".json")):
        tmp = os.path.join(OUT, "_tmp", "k.html")
        h = get(f"https://kabutan.jp/stock/finance?code={c}", tmp)
        r = subprocess.run(["python3", "-I", os.path.join(HERE, "parse_kabutan.py"), tmp, c], capture_output=True, text=True)
        if h and r.returncode == 0 and '"ok": true' in r.stdout:
            open(os.path.join(OUT, "kabutan", c + ".json"), "w").write(r.stdout)
            gzip.open(os.path.join(OUT, "kabutan_html", c + ".html.gz"), "wt").write(h)
            log(f"kabutan {c} ok")
        else:
            gzip.open(os.path.join(OUT, "kabutan_html", c + ".FAILED.html.gz"), "wt").write(h)
            log(f"kabutan {c} 失敗(表が取れない) size={len(h)}")
    if kind in ("yahoo", "both") and not os.path.exists(os.path.join(OUT, "yahoo_m", c + ".done")):
        rows = []; p = 1; ok = False
        while p <= 6:
            tmp = os.path.join(OUT, "_tmp", "y.html"); tries = 0
            while True:
                h = get(f"https://finance.yahoo.co.jp/quote/{c}.T/history?from=20231101&to=20261211&timeFrame=m&page={p}", tmp)
                if "現在表示できません" in h and tries < 8:
                    tries += 1; log(f"yahoo {c} p={p} 表示できません 再試行{tries}"); time.sleep(180); continue
                break
            r = subprocess.run(["python3", "-I", os.path.join(HERE, "..", "v4an_2026-12-08", "parse_yahoo.py"), tmp, c], capture_output=True, text=True)
            rows += r.stdout.splitlines()
            if r.stderr.startswith("hasNext=True"): p += 1; continue
            ok = r.stderr.startswith("hasNext=False") and len(rows) > 0; break
        open(os.path.join(OUT, "yahoo_m", c + ".csv"), "w").write("\n".join(rows) + "\n")
        if ok: open(os.path.join(OUT, "yahoo_m", c + ".done"), "w").write("")
        log(f"yahoo {c} pages={p} rows={len(rows)} ok={ok}")
log("終了")
