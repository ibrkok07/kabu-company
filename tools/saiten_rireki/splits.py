"""株式分割の調整(splits.csv)。fetch_kabutan.py と build.py が使う(2026-12-29 社長指示)。

考え方:
- 「その日の実際の値」= その日に取引所で付いた、分割で直していない終値。採点履歴.csv の終値の欄は全部これ。
- 株探は権利落ち日から、過去の日足を全部分割後の値に直す。そこで prices_kabutan.csv の各行に
  「織り込み済みの分割」の列を持ち、その値にもう織り込まれている分割の権利落ち日を書く
  (空欄=その日の実際の値。2つ以上は「;」でつなぐ)。どちらの基準かは値の大きさから推測せず、この列で決める。
- 騰落率は、採点日の実際の値を「採点日より後、比べる日まで」に権利落ちした分割の比率で割ってから比べる。
"""
import csv
from pathlib import Path

PATH = Path(__file__).resolve().parent / "splits.csv"
TAG = "織り込み済みの分割"


def load_splits():
    """{コード: [{ex, ratio, prev, raw}, …(権利落ち日の古い順)]}"""
    out = {}
    if PATH.exists():
        with PATH.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                raw = r["前営業日の実際の終値"]
                out.setdefault(r["コード"], []).append({
                    "ex": r["権利落ち日"], "ratio": float(r["分割後の株数"]) / float(r["分割前の株数"]),
                    "label": f"{r['分割前の株数']}→{r['分割後の株数']}株",
                    "prev": r["前営業日"], "raw": float(raw) if raw else None})
    for code, ss in out.items():
        ss.sort(key=lambda s: s["ex"])
        if len({s["ex"] for s in ss}) != len(ss):
            raise ValueError(f"splits.csv:{code} の同じ権利落ち日の行が二重")
        for s in ss:
            if s["ratio"] <= 0 or s["ratio"] == 1 or (s["prev"] and s["prev"] >= s["ex"]):
                raise ValueError(f"splits.csv:{code} {s['ex']} の比率か前営業日がおかしい")
    return out


def factor(ss, d_from, d_to):
    """d_from より後、d_to までに権利落ちした分割の比率の積。"""
    f = 1.0
    for s in ss:
        if d_from < s["ex"] <= d_to:
            f *= s["ratio"]
    return f


def tag_ratio(ss, tag):
    """「織り込み済みの分割」の列に書かれた分割の比率の積。splits.csv に無い日付なら止める。"""
    f, known = 1.0, {s["ex"]: s["ratio"] for s in ss}
    for ex in filter(None, (tag or "").split(";")):
        if ex not in known:
            raise ValueError(f"織り込み済みの分割 {ex} が splits.csv に無い")
        f *= known[ex]
    return f


def tol(ratio):
    """分割後の値を実際の値に戻すときの端数の幅(株探は1円未満を切り捨てることがある)。"""
    return max(ratio, 1.0) * 1.01


def applied_on_page(ss, page):
    """株探の1回の取得分 page={日付: 終値} に織り込み済みの分割の権利落ち日の集合を返す。

    権利落ち日の前営業日の終値を、splits.csv の実際の終値と比べて決める。決められなければ止める。
    """
    applied, later = set(), 1.0
    for s in reversed(ss):
        if not page or max(page) < s["ex"] or min(page) >= s["ex"]:
            continue  # まだ権利落ち前(未調整)、または権利落ち前の行が無い(調整が関係ない)
        v = page.get(s["prev"])
        if v is None or s["raw"] is None:
            raise ValueError(f"権利落ち日 {s['ex']} の前営業日の終値が無く、分割前後のどちらか決められない")
        if abs(v * later * s["ratio"] - s["raw"]) <= tol(later * s["ratio"]):
            applied.add(s["ex"])
            later *= s["ratio"]
        elif abs(v * later - s["raw"]) > (tol(later) if later != 1 else 0.05):
            raise ValueError(f"{s['prev']} の終値 {v:g} が、実際の値 {s['raw']:g} にも分割後の値にも合わない")
    return applied


def tag_for(applied, date):
    """その日の値に織り込まれている分割(その日より後に権利落ちしたものだけ)。"""
    return ";".join(sorted(ex for ex in applied if ex > date))
