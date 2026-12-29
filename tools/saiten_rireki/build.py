"""data/採点履歴.csv を作り直す(何度実行しても同じ結果になる)。

1. reports/screening_*.md の付録から本採点の全銘柄を読む(parse_reports.py)
2. reports/審査_*.md の最後の判定が「承認」「条件付き承認」の日だけ入れる
3. corrections.csv(審査・再審査・社長メモで直った点)を当てる
4. out/prices_kabutan.csv(fetch_kabutan.py で取った株探の終値)から、採点日終値と
   5・20・60営業日後の終値・騰落率、同期間の TOPIX(1306 で代用)騰落率を埋める。
   まだ日数がたっていない欄・株価が取れていない欄は空欄のまま(前回入っていた値は消さない)。
   終値の欄は全部「その日の実際の値」。間に株式分割(splits.csv)があれば、騰落率の計算のときだけそろえる。

使い方:python3 tools/saiten_rireki/build.py [--from 2026-12-05] [--to 2026-12-11]
"""
import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import parse_reports  # noqa: E402
import splits as sp  # noqa: E402

CSV_PATH = ROOT / "data" / "採点履歴.csv"
ITEMS = parse_reports.ITEMS
HEADER = (["採点日", "採点表の版", "コード", "銘柄名", "市場", "総合点", "ランク", "区分", "入口", "F", "T"] + ITEMS
          + ["減点", "保留数", "採点日終値", "5営業日後終値", "20営業日後終値", "60営業日後終値",
             "5日後騰落率%", "20日後騰落率%", "60日後騰落率%",
             "同期間TOPIX5日騰落率%", "同期間TOPIX20日騰落率%", "同期間TOPIX60日騰落率%",
             "オーナーが買ったか", "出典レポート"])
PRICE_COLS = HEADER[HEADER.index("採点日終値"):HEADER.index("オーナーが買ったか")]
TOPIX = "1306"


def shinsa_result(date):
    p = ROOT / "reports" / f"審査_{date}.md"
    if not p.exists():
        return None
    res = re.findall(r"【(?:再)?審査結果】\S+\s*(?:[((][^))]*[))])?\s*→\s*(\S+?)(?:[((]|$)",
                     p.read_text(encoding="utf-8"), re.M)
    return res[-1] if res else None


def load_corrections():
    out = {}
    with (HERE / "corrections.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault((r["採点日"], r["コード"]), []).append(r)
    return out


GOT = {}
APPROX = {}  # 分割後の値から戻した「実際の値」(端数の分だけずれうる)。{(コード, 日付): (株探の値, 比率)}


def load_prices(splits):
    """終値を「その日の実際の値」にそろえて読む。"""
    px = {}
    p = HERE / "out" / "prices_kabutan.csv"
    if p.exists():
        with p.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                k = (r["コード"], r["日付"])
                ratio = sp.tag_ratio(splits.get(k[0], []), r.get(sp.TAG))
                px.setdefault(k[0], {})[k[1]] = float(r["終値"]) * ratio
                GOT[k] = r["取得日時"]
                if ratio != 1:
                    APPROX[k] = (float(r["終値"]), ratio)
    for code, ss in splits.items():  # 点検:分割前日の値が splits.csv の実際の値と合うか(基準の取り違えを止める)
        for s in ss:
            v = px.get(code, {}).get(s["prev"])
            if v is None or s["raw"] is None:
                continue
            if abs(v - s["raw"]) > (sp.tol(APPROX[(code, s["prev"])][1]) if (code, s["prev"]) in APPROX else 0.05):
                raise ValueError(f"{code} {s['prev']} の終値 {v:g} が splits.csv の実際の値 {s['raw']:g} と合わない")
    return px


def holdings():
    text = (ROOT / "portfolio" / "保有銘柄.md").read_text(encoding="utf-8")
    hold = set(re.findall(r"^\| ([0-9A-Z]{4}) \|", text.split("## 社長メモ")[0], re.M))
    sold = set(re.findall(r"^\| \d{4}-\d{2}-\d{2} \| ([0-9A-Z]{4}) \|", text, re.M))
    return hold, sold


def pct(a, b):
    return f"{(b / a - 1) * 100:.2f}"


def fmt(x):
    return "" if x is None else f"{x:g}"


def main(d_from="2026-12-05", d_to="9999-12-31"):
    dates = sorted(p.stem.split("_")[1] for p in (ROOT / "reports").glob("screening_*.md"))
    dates = [d for d in dates if d_from <= d <= d_to]
    splits = sp.load_splits()
    corr, px, (hold, sold) = load_corrections(), load_prices(splits), holdings()
    cal = sorted(px.get(TOPIX, {}))  # 営業日の暦は 1306 の日足で決める
    old = {}
    if CSV_PATH.exists():
        with CSV_PATH.open(encoding="utf-8") as f:
            old = {(r["採点日"], r["コード"]): r for r in csv.DictReader(f)}

    out, skipped, report = [], [], {}
    for d in dates:
        res = shinsa_result(d)
        if res not in ("承認", "条件付き承認"):
            skipped.append((d, res))
            continue
        rows = parse_reports.parse(d)
        report[d] = len(rows)
        for r in rows:
            notes = [f"screening_{d}.md 付録(採点表{r['採点表の版']})", f"審査_{d}.md(最終判定:{res})"]
            for c in corr.get((d, r["コード"]), []):
                if c["項目"] not in ("-", ""):
                    v = c["直した値"]
                    r[c["項目"]] = int(v) if re.fullmatch(r"-?\d+", v) else v
                if c["出典メモ"]:
                    notes.append(c["出典メモ"])
            # ランクは直した総合点から付け直す(採点表:80以上A/70〜79 B+/60〜69 B/50〜59 C/49以下 D)
            t = r["総合点"]
            r["ランク"] = "A" if t >= 80 else "B+" if t >= 70 else "B" if t >= 60 else "C" if t >= 50 else "D"
            assert sum(r[i] for i in ITEMS) + r["減点"] == t, (d, r["コード"])

            code, p = r["コード"], px.get(r["コード"], {})
            c0, ss = p.get(d), splits.get(code, [])
            if (code, d) in APPROX and r.get("報告書の終値") is not None \
                    and abs(c0 - r["報告書の終値"]) <= sp.tol(APPROX[(code, d)][1]):
                c0 = r["報告書の終値"]  # 分割後の値から戻した値は端数がずれるので、報告書の当時の値を使う
            r["採点日終値"] = c0
            if c0 is not None:
                same = r.get("報告書の終値") is not None and abs(c0 - r["報告書の終値"]) < 1e-6
                notes.append(f"採点日終値:株探 kabutan.jp/stock/kabuka?code={code}(取得 {GOT[(code, d)]}"
                             + ("、報告書の値と一致)" if same else f"、報告書の値{r.get('報告書の終値')}と違う)")
                             + (f"(株探は分割後の値 {APPROX[(code, d)][0]:g}円。当時の実際の値に戻した)" if (code, d) in APPROX else ""))
            later = [x for x in cal if x > d]
            for n in (5, 20, 60):
                if len(later) >= n:
                    dn = later[n - 1]
                    cn = p.get(dn)
                    r[f"{n}営業日後終値"] = cn
                    if cn is not None and c0 is not None:
                        r[f"{n}日後騰落率%"] = pct(c0 / sp.factor(ss, d, dn), cn)
                    if cn is not None:
                        notes.append(f"{n}営業日後終値({dn}):株探 kabutan.jp/stock/kabuka?code={code}"
                                     f"(取得 {GOT[(code, dn)]})、TOPIXは1306 の同じ日の終値で代用"
                                     + (f"(株探は分割後の値 {APPROX[(code, dn)][0]:g}円。当時の値に戻した約の値)" if (code, dn) in APPROX else "")
                                     + (f"。騰落率は分割({'、'.join(s['ex'] + '権利落ち ' + s['label'] for s in ss if d < s['ex'] <= dn)})を"
                                        f"そろえ、採点日終値{c0:g}円を{c0 / sp.factor(ss, d, dn):.2f}円に直して計算"
                                        if c0 is not None and sp.factor(ss, d, dn) != 1 else ""))
                    t0, tn = px[TOPIX].get(d), px[TOPIX].get(dn)
                    if t0 and tn:
                        r[f"同期間TOPIX{n}日騰落率%"] = pct(t0 / sp.factor(splits.get(TOPIX, []), d, dn), tn)
            if code in hold:
                r["オーナーが買ったか"] = "保有中(保有銘柄.md。採点後の新規購入・買い増しの記録なし)"
            elif code in sold:
                r["オーナーが買ったか"] = "売却済み(保有銘柄.md 売却記録)"
            else:
                r["オーナーが買ったか"] = "いいえ(保有銘柄.md に記録なし)"
            r["出典レポート"] = " / ".join(notes)

            row = {k: (fmt(r.get(k)) if isinstance(r.get(k), float) else r.get(k, "")) for k in HEADER}
            row = {k: ("" if v is None else str(v)) for k, v in row.items()}
            prev = old.get((d, code))
            if prev:  # 前回入っていた株価は、今回取れなくても消さない
                for k in PRICE_COLS:
                    if not row[k] and prev.get(k):
                        row[k] = prev[k]
                if prev.get("出典レポート"):
                    # 値が前回と同じ株価の出典の文(取得日時を含む)は前回のまま残す(2026-12-23 検見)。
                    # 株価以外のメモ(corrections.csv など)は今の内容にする(2026-12-29)
                    old_seg = {s.split(":")[0].split("(")[0]: s
                               for s in prev["出典レポート"].split(" / ")
                               if s.startswith("採点日終値:") or "営業日後終値(" in s}
                    col_of = {"採点日終値": "採点日終値", "5営業日後終値": "5営業日後終値",
                              "20営業日後終値": "20営業日後終値", "60営業日後終値": "60営業日後終値"}
                    segs = row["出典レポート"].split(" / ")
                    for i, s in enumerate(segs):
                        key = s.split(":")[0].split("(")[0]
                        if key in col_of and key in old_seg and row[col_of[key]] == prev.get(col_of[key], ""):
                            segs[i] = old_seg[key]
                    have = {s.split(":")[0].split("(")[0] for s in segs}
                    segs += [s for k, s in old_seg.items() if k not in have]  # 今回取れなかった株価の出典も残す
                    row["出典レポート"] = " / ".join(segs)
            out.append(row)

    # 対象外の日付で、前の CSV にあった行は残す
    keep = [v for k, v in old.items() if k[0] not in report]
    allrows = sorted(keep + out, key=lambda x: (x["採点日"], -int(x["総合点"]), x["コード"]))
    with CSV_PATH.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(allrows)
    print("書き入れた件数:", report, "合計", sum(report.values()))
    if skipped:
        print("審査で承認されていないため入れなかった日:", skipped)
    blanks = [(x["採点日"], x["コード"], x["銘柄名"]) for x in out if not x["採点日終値"]]
    print("採点日終値が取れなかった行:", blanks)


if __name__ == "__main__":
    a = sys.argv[1:]
    kw = {}
    if "--from" in a:
        kw["d_from"] = a[a.index("--from") + 1]
    if "--to" in a:
        kw["d_to"] = a[a.index("--to") + 1]
    main(**kw)
