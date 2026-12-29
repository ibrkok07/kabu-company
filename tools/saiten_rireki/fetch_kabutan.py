"""株探の時系列ページ(https://kabutan.jp/stock/kabuka?code=XXXX&ashi=day&page=N)から日足の終値を取る。

- 取ったHTMLは out/html/ に保存しない(毎回取り直す)。結果は out/prices_kabutan.csv に追記・上書きする
  (列:コード,日付,終値,取得日時,出典URL,織り込み済みの分割)。
- 株式分割(splits.csv)のあと株探の過去の値が分割後に直っても、すでにある「その日の実際の値」は書き換えない。
  新しく入る分割前の日付の行は、株探の値のまま入れて「織り込み済みの分割」に権利落ち日を書く。
- splits.csv に無い分割らしいずれ(前に取った値と全体に2%を超えて違う)があれば、そのコードは書き込まずに知らせる。
- 使い方:python3 tools/saiten_rireki/fetch_kabutan.py 3252 1306 ...  (ページ数は --pages N、既定1=約30営業日)
"""
import csv
import datetime as dt
import re
import statistics
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import splits as sp  # noqa: E402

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
        w = csv.DictWriter(f, fieldnames=["コード", "日付", "終値", "取得日時", "出典URL", sp.TAG], restval="")
        w.writeheader()
        for k in sorted(data):
            w.writerow(data[k])


def merge(data, code, got, ss, now):
    """取った値 got={日付: (終値, URL)} を data に入れる。基準が決められないときは ValueError(何も入れない)。"""
    page = {d: c for d, (c, _) in got.items()}
    applied = sp.applied_on_page(ss, page)
    new, ratios, had = {}, [], any(k[0] == code for k in data)
    for d, (c, url) in got.items():
        tag = sp.tag_for(applied, d)
        r_new = sp.tag_ratio(ss, tag)
        prev = data.get((code, d))
        if prev:
            old_tag = prev.get(sp.TAG) or ""
            r_old = sp.tag_ratio(ss, old_tag)
            old_raw = float(prev["終値"]) * r_old
            if c:
                ratios.append(old_raw / (c * r_new))
            if old_tag == tag and prev["終値"] == f"{c:g}":
                continue  # 同じ値なら最初に取った日時と出典を残す(過去の行の出典を書き換えない)
            if old_tag != tag:
                if abs(old_raw - c * r_new) <= sp.tol(max(r_old, r_new)):
                    continue  # 分割で直っただけ。前の行(実際の値)を残す
                raise ValueError(f"{d} の値が分割の比率で説明できない(前 {old_raw:g}、今回 {c:g}×{r_new:g})")
        new[(code, d)] = {"コード": code, "日付": d, "終値": f"{c:g}", "取得日時": now, "出典URL": url, sp.TAG: tag}
    if ratios and not 0.98 <= statistics.median(ratios) <= 1.02:
        raise ValueError(f"前に取った値が今回の約{statistics.median(ratios):.3g}倍。分割・併合らしいので splits.csv に足してから取り直す")
    if had and not ratios:
        raise ValueError("前に取った日付と重ならず、分割の有無を確かめられない。--pages を増やす")
    data.update(new)


def update(codes, pages=1):
    data, splits = load(), sp.load_splits()
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M JST")
    failed = []
    for code in codes:
        got = {}
        for p in range(1, pages + 1):
            try:
                url, rows = fetch(code, p)
            except subprocess.CalledProcessError:
                rows = []
            for d, c in rows:
                got.setdefault(d, (c, url))
        if not got:
            failed.append(code)
            continue
        try:
            merge(data, code, got, splits.get(code, []), now)
        except ValueError as e:
            print(f"★{code} は書き込まなかった:{e}")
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
