"""raw/ のページを銘柄ごとの日足にまとめる(分割調整後)。out/prices.csv と取れた期間の一覧 out/coverage.txt を書く。"""
import os, glob, csv, sys
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "raw")
CODES = ["1306", "9984", "5803", "7011"]
RANGES = ["20150601-20201231", "20210101-20261216"]


def load(code):
    rows = {}
    for f in sorted(glob.glob(os.path.join(RAW, f"{code}_*_p*.csv"))):
        if not os.path.exists(f + ".ok"): continue
        for c, d, o, h, l, cl, v, adj in csv.reader(open(f)):
            o, h, l, cl, v, adj = map(float, (o, h, l, cl, v, adj))
            if cl <= 0: continue
            k = adj / cl
            rows[d] = (d, o * k, adj, h * k, l * k, v / k if k else v)
    return [rows[d] for d in sorted(rows)]


if __name__ == "__main__":
    cov = []
    with open(os.path.join(HERE, "out", "prices.csv"), "w") as f:
        f.write("# 出典 Yahoo!ファイナンス https://finance.yahoo.co.jp/quote/コード.T/history 日足 分割調整後 取得 2026-12-16 UTC\ncode,date,open,close,high,low,volume\n")
        for c in CODES:
            r = load(c)
            for x in r: f.write(c + "," + x[0] + "," + ",".join(f"{v:.4f}" for v in x[1:]) + "\n")
            done = [rg for rg in RANGES if os.path.exists(os.path.join(RAW, f"{c}_{rg}.done"))]
            # 20日以上あいた所(取れなかった所の目印)
            gaps = []
            from datetime import date
            for a, b in zip(r, r[1:]):
                da, db = date.fromisoformat(a[0]), date.fromisoformat(b[0])
                if (db - da).days > 10: gaps.append(f"{a[0]}→{b[0]}")
            cov.append(f"{c}: {len(r)}日 {r[0][0] if r else '-'}〜{r[-1][0] if r else '-'} 完了区間 {done} 10日超のすき間 {gaps}")
    open(os.path.join(HERE, "out", "coverage.txt"), "w").write("\n".join(cov) + "\n")
    print("\n".join(cov))
