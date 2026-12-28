"""reports/screening_YYYY-MM-DD.md の付録(本採点の12項目の内訳)を読み、1銘柄1行の辞書にする。

使い方(単体で確かめるとき):
    python3 tools/saiten_rireki/parse_reports.py 2026-12-11
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ITEMS = ["①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧", "⑨", "⑩", "⑪", "⑫"]

HEAD_RE = re.compile(
    r"^### 付録\d+\.\s*(?P<name>.+?)[((](?P<code>[0-9A-Z]{4})[))]\s*総合(?P<total>\d+)点"
    r"[((]F(?P<F>\d+)・T(?P<T>\d+)(?:・減点(?P<gen>[-−]?\d+))?(?:・保留(?P<hor>\d+))?(?:[・、][^))]*)?[))]\s*(?:ランク(?P<rank>[A-D]\+?))?"
)
VER_RE = re.compile(r"使用した採点表[::].*?版(v\d+)")
CLOSE_RE = re.compile(r"株価の基準[::]\s*(\d{4}-\d{2}-\d{2})\s*終値\s*([\d,]+(?:\.\d+)?)円")


def _score(cell):
    cell = cell.strip()
    if cell.startswith("保留"):
        return 0
    m = re.match(r"-?\d+", cell)
    return int(m.group()) if m else None


def parse(date):
    path = ROOT / "reports" / f"screening_{date}.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    text = "\n".join(lines)
    ver = VER_RE.search(text).group(1)

    # 1章のランキング表(市場・区分・入口を取る)。列の位置は見出し行で決める
    # (2026-12-14 から「入口」列が増えたため、固定の位置では区分がずれる)
    # 2026-12-18 から付録の見出しに減点・保留・ランクが無い形があるため、
    # (2026-12-21 から「F・T・減点」だけで保留が無い見出しもある)
    # (2026-12-28 から見出しの後ろに「暫定・幅79〜85」「審査で77→76」などの説明が付く形もある)
    # 保留数とランクは1章の表から、減点は付録の「| 減点 |」の行から取る
    market, kubun, iriguchi, horyu, rank = {}, {}, {}, {}, {}
    col = {"市場": 4, "区分": 10}
    for ln in lines:
        c = [x.strip() for x in ln.split("|")]
        if len(c) > 2:
            c[2] = c[2].strip("*")  # コードが太字の行(2026-12-28 の 3153)も読む
        if len(c) > 2 and c[1] == "順位":
            col = {name: i for i, name in enumerate(c) if name}
            continue
        if len(c) > 11 and re.fullmatch(r"\d+", c[1] or "") and re.fullmatch(r"[0-9A-Z]{4}", c[2]):
            market.setdefault(c[2], c[col["市場"]])
            kubun.setdefault(c[2], c[col["区分"]])
            if "入口" in col:
                iriguchi.setdefault(c[2], c[col["入口"]])
            if "保留数" in col and re.fullmatch(r"\d+", c[col["保留数"]]):
                horyu.setdefault(c[2], int(c[col["保留数"]]))
            if "総合" in col:
                mr = re.search(r"[((]([A-D]\+?)[))]", c[col["総合"]])
                if mr:
                    rank.setdefault(c[2], mr.group(1))

    rows, cur, in_app = [], None, False
    for ln in lines:
        if ln.startswith("## "):
            in_app = ln.startswith("## 付録")
            cur = None
            continue
        if not in_app:
            continue
        m = HEAD_RE.match(ln)
        if m:
            cur = {
                "採点日": date, "採点表の版": ver, "コード": m["code"], "銘柄名": m["name"].strip(),
                "市場": market.get(m["code"], ""), "総合点": int(m["total"]),
                "ランク": m["rank"] or rank.get(m["code"], ""),
                "区分": kubun.get(m["code"], ""), "入口": iriguchi.get(m["code"], ""),
                "F": int(m["F"]), "T": int(m["T"]),
                "減点": int(m["gen"].replace("−", "-")) if m["gen"] is not None else None,
                "保留数": int(m["hor"]) if m["hor"] is not None else horyu.get(m["code"]),
            }
            rows.append(cur)
            continue
        if ln.startswith("### "):
            if re.match(r"### 付録\d+\..*総合\d+点", ln):  # 銘柄の見出しなのに読めない→黙って抜かさず止める
                raise ValueError(f"{date} 付録の見出しが読めない: {ln}")
            cur = None
            continue
        if cur is None:
            continue
        mi = re.match(r"^- 入口[::]\s*([A-F](?:・[A-F])*)\s*$", ln)
        if mi and not cur["入口"]:
            cur["入口"] = mi.group(1)
        mc = CLOSE_RE.search(ln)
        if mc and "報告書の終値" not in cur:
            cur["報告書の終値"] = float(mc.group(2).replace(",", ""))
            cur["報告書の終値の日付"] = mc.group(1)
        c = [x.strip() for x in ln.split("|")]
        if len(c) > 3 and c[1] == "減点" and cur["減点"] is None:
            mg = re.fullmatch(r"[-−]?\d+", c[3])
            if mg:
                cur["減点"] = int(c[3].replace("−", "-"))
        if len(c) > 3 and c[1][:1] in ITEMS and c[1][:1] not in cur:
            cur[c[1][:1]] = _score(c[3])
    # 点検:12項目そろっているか、F・Tの合計が合うか
    for r in rows:
        miss = [i for i in ITEMS + ["減点", "保留数"] if r.get(i) is None]
        if miss:
            raise ValueError(f"{date} {r['コード']} 項目が読めない: {miss}")
        f, t = sum(r[i] for i in ITEMS[:5]), sum(r[i] for i in ITEMS[5:])
        if (f, t) != (r["F"], r["T"]) or f + t + r["減点"] != r["総合点"]:
            raise ValueError(f"{date} {r['コード']} 合計が合わない F{f}/{r['F']} T{t}/{r['T']}")
    return rows


if __name__ == "__main__":
    for r in parse(sys.argv[1]):
        print(r)
