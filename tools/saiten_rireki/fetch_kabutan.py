"""株探の時系列ページ(https://kabutan.jp/stock/kabuka?code=XXXX&ashi=day&page=N)から日足の終値を取る。

- 取ったHTMLは out/html/ に保存しない(毎回取り直す)。結果は out/prices_kabutan.csv に追記・上書きする
  (列:コード,日付,終値,取得日時,出典URL)。
- 使い方:python3 tools/saiten_rireki/fetch_kabutan.py 3252 1306 ...  (ページ数は --pages N、既定1=約30営業日)
"""
import csv
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "out" / "prices_kabutan.csv"
ROW_RE = re.compile(
    r'<time datetime="(\d{4}-\d{2}-\d{2})">[^<]*</time></th>\s*'
    r"<td>([\d,.]+)</td>\s*<td>([\d,.]+)</td>\s*<td>([\d,.]+)</td>\s*<td>([\d,.]+)</td>"
)


def fetch(code, page=1):
    url = f"https://kabutan.jp/stock/kabuka?code={code}&ashi=day&page={page}"
    html = subprocess.run(
        ["curl", "-s", "--max-time", "30", "-A", "Mozilla/5.0", url],
        capture_output=True, check=True,
    ).stdout.decode("utf-8", "replace")
    return url, [(d, float(c.replace(",", ""))) for d, o, h, l, c in ROW_RE.findall(html)]


def load():
    data = {}
    if OUT.exists():
        with OUT.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                data[(r["コード"], r["日付"])] = r
    return data


def save(data):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["コード", "日付", "終値", "取得日時", "出典URL"])
        w.writeheader()
        for k in sorted(data):
            w.writerow(data[k])


def update(codes, pages=1):
    data = load()
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M JST")
    failed = []
    for code in codes:
        got = 0
        for p in range(1, pages + 1):
            try:
                url, rows = fetch(code, p)
            except subprocess.CalledProcessError:
                rows = []
            for d, c in rows:
                prev = data.get((code, d))
                if prev and prev.get("終値") == f"{c:g}":
                    continue  # 同じ値なら最初に取った日時と出典を残す(過去の行の出典を書き換えない)
                data[(code, d)] = {"コード": code, "日付": d, "終値": f"{c:g}", "取得日時": now, "出典URL": url}
            got += len(rows)
        if got == 0:
            failed.append(code)
    save(data)
    return failed


if __name__ == "__main__":
    args = sys.argv[1:]
    pages = 1
    if "--pages" in args:
        i = args.index("--pages")
        pages = int(args[i + 1])
        del args[i:i + 2]
    print("取れなかったコード:", update(args, pages))
