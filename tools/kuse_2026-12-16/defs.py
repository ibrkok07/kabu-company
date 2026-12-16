"""くせの形・測り方の定義(株価を取る前に固定。plan.txt と同じ内容をコードにしたもの)。2026-12-16 チャート研究室
入力 rows: [(date, open, close, high, low, volume), ...] 日付順、分割調整後。"""
import math

COST = 0.002
HS = (1, 2, 3)
STOP = 0.95
PRE = ("2016-01-04", "2023-12-29")
POST_FROM = "2024-01-04"
NBOOT = 2000
SEED = 20261216
NSIM = 1000
PATTERNS = ["K01", "K02", "K03", "K04", "K05", "K06", "K07", "K08", "K09"]
NAMES = {
    "K01": "20日高値から−20%以下(初日)",
    "K02": "ボリンジャー−3σタッチ(安値、初日)",
    "K03": "25日線から−10%以下(初日)",
    "K04": "25日線から−15%以下(初日)",
    "K05": "RSI(14)20未満(初日)",
    "K06": "3日続落(3日目)",
    "K07": "4日続落(4日目)",
    "K08": "前日比−7%以下の急落",
    "K09": "大きな窓あけ下げ(始値−4%以下・窓が埋まらず)",
}


def _sma(C, i, n):
    return sum(C[i-n+1:i+1]) / n if i >= n - 1 else None


def _sd(C, i, n):
    if i < n - 1: return None
    m = _sma(C, i, n)
    return math.sqrt(sum((x - m) ** 2 for x in C[i-n+1:i+1]) / n)


def rsi14(C):
    """ワイルダー式 RSI(14)。最初の14日の上げ幅・下げ幅の平均から始め、以後 (前×13+今)/14"""
    out = [None] * len(C)
    if len(C) < 15: return out
    g = [max(C[k] - C[k-1], 0) for k in range(1, len(C))]
    l = [max(C[k-1] - C[k], 0) for k in range(1, len(C))]
    ag = sum(g[:14]) / 14; al = sum(l[:14]) / 14
    for k in range(14, len(C)):
        if k > 14:
            ag = (ag * 13 + g[k-1]) / 14; al = (al * 13 + l[k-1]) / 14
        out[k] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def raw_flags(rows):
    """形ごとに、その日に条件が成り立っているか(初日かどうかの前)を返す"""
    D, O, C, H, L = ([r[j] for r in rows] for j in range(5))
    n = len(rows); R = rsi14(C)
    f = {p: [False] * n for p in PATTERNS}
    streak = 0
    for i in range(n):
        if i >= 19:
            f["K01"][i] = C[i] <= max(C[i-19:i+1]) * 0.80
            f["K02"][i] = L[i] <= _sma(C, i, 20) - 3 * _sd(C, i, 20)
        if i >= 24:
            m = _sma(C, i, 25)
            f["K03"][i] = C[i] <= m * 0.90
            f["K04"][i] = C[i] <= m * 0.85
        f["K05"][i] = R[i] is not None and R[i] < 20
        if i >= 1:
            streak = streak + 1 if C[i] < C[i-1] else 0
            f["K06"][i] = streak == 3
            f["K07"][i] = streak == 4
            f["K08"][i] = C[i] <= C[i-1] * 0.93
            f["K09"][i] = O[i] <= C[i-1] * 0.96 and H[i] < L[i-1]
    return f


FIRST_DAY = {"K01", "K02", "K03", "K04", "K05"}


def signals(rows):
    """くせの日(間引き前)の番号の一覧を形ごとに。初日型は前日に当てはまっていない日だけ。助走のため2016-01-04より前は数えない"""
    f = raw_flags(rows); D = [r[0] for r in rows]
    out = {}
    for p in PATTERNS:
        s = []
        for i in range(len(rows)):
            if not f[p][i] or D[i] < PRE[0]: continue
            if p in FIRST_DAY and i >= 1 and f[p][i-1]: continue
            s.append(i)
        out[p] = s
    return out


def trade(rows, t, h):
    """t の翌日始値で買い t+h の終値で売る。戻り値 (成績, 損切り時の成績, 持っている間の最大の下げ) または None"""
    if t + h >= len(rows): return None
    buy = rows[t+1][1]
    if buy <= 0: return None
    ret = rows[t+h][2] / buy - 1 - COST
    stop = None
    for k in range(t+1, t+h+1):
        o, lo = rows[k][1], rows[k][4]
        if k > t+1 and o <= buy * STOP: stop = o / buy - 1 - COST; break
        if lo <= buy * STOP: stop = STOP - 1 - COST; break
    if stop is None: stop = ret
    mdd = min(rows[k][4] for k in range(t+1, t+h+1)) / buy - 1
    return ret, stop, mdd


def thin(idx, h):
    """前に数えた日から h 営業日以内の日は数えない"""
    out = []; last = -10**9
    for i in idx:
        if i - last > h: out.append(i); last = i
    return out


def period_of(d):
    if PRE[0] <= d <= PRE[1]: return "前"
    if d >= POST_FROM: return "後"
    return None


def verdict(pre, post):
    """pre/post: dict(n, mean, base, lo95)。plan.txt 7 のとおり"""
    if pre["n"] >= 15 and post["n"] >= 8:
        gp = pre["mean"] > pre["base"]; gq = post["mean"] > post["base"]
        if gp and gq and pre["lo95"] > 0: return "成り立つ"
        if not gp and not gq: return "成り立たない"
    return "まだ分からない"
