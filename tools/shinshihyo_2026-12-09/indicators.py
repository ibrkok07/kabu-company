"""新しい指標の候補(2026-12-09 成績検証担当 検見 正)。
**結果を見る前に固定した定義。** このファイルの指紋(SHA-256)を out/freeze.txt に残し、固定後は変えない。

各指標は「日足の i 本目(その日の終値時点)」で計算する。使うのは終値・高値・安値・出来高だけ(未来の値は使わない)。
GOOD: +1 = 値が大きいほど良いと考える / -1 = 値が小さいほど良いと考える(向きは文献・一般的な考え方で先に決めた)。
rows: [(date, open, close, high, low, volume)] (tools/yuisei_2026-12-08/tech.py と同じ形)
tret: 同じ日付どうしの TOPIX(1306)の日次騰落率を引く辞書 {date: 前の行の日付からの騰落率} を作るための 1306 の rows
"""
import statistics as st

def _sma(C, i, n):
    return sum(C[i-n+1:i+1]) / n

# (キー, 日本語名, 計算式の説明, GOOD, 必要な本数)
SPEC = [
 ("MOM12_1", "12か月の強さ(直近1か月を除く)", "21営業日前の終値 ÷ 252営業日前の終値 − 1", +1, 253),
 ("MOM6",    "6か月騰落率",                 "終値 ÷ 126営業日前の終値 − 1",          +1, 127),
 ("MOM3",    "3か月騰落率",                 "終値 ÷ 63営業日前の終値 − 1",           +1, 64),
 ("HI52",    "52週高値からの距離",           "終値 ÷ 直近252営業日(当日含む)の最高値 − 1(0に近いほど高値に近い)", +1, 252),
 ("REV5",    "直近5日の騰落率",             "終値 ÷ 5営業日前の終値 − 1",            -1, 6),
 ("REV20",   "直近20日の騰落率",            "終値 ÷ 20営業日前の終値 − 1",           -1, 21),
 ("DEV25",   "25日線からの乖離",            "終値 ÷ 25日移動平均 − 1",               -1, 25),
 ("VOL60",   "値動きの荒さ(60日)",          "直近60日の日次騰落率の標準偏差",        -1, 61),
 ("MAX20",   "直近20日の最大の1日上昇率",     "直近20日の日次騰落率の最大値",           -1, 21),
 ("VRATIO",  "出来高の増え方",              "直近20日の平均出来高 ÷ 直近120日の平均出来高", -1, 120),
 ("SLOPE200","200日線の傾き",               "200日移動平均 ÷ 20営業日前の200日移動平均 − 1", +1, 220),
 ("MA25_75", "25日線と75日線の並び",         "25日移動平均 ÷ 75日移動平均 − 1(プラス=25日線が上)", +1, 75),
 ("BETA",    "TOPIXに対する感応度(ベータ)",   "直近250組の日次騰落率で、銘柄とTOPIX(1306)の共分散 ÷ TOPIXの分散", -1, 251),
]
KEYS = [s[0] for s in SPEC]
NAME = {s[0]: s[1] for s in SPEC}
GOOD = {s[0]: s[3] for s in SPEC}
NEED = {s[0]: s[4] for s in SPEC}

def topix_ret(trows):
    """1306 の日付 → 前営業日からの騰落率"""
    out = {}
    for k in range(1, len(trows)):
        out[trows[k][0]] = (trows[k][0], trows[k-1][0], trows[k][2] / trows[k-1][2] - 1)
    return out

def indicators(rows, i, tr):
    D = [r[0] for r in rows]; C = [r[2] for r in rows]; H = [r[3] for r in rows]; V = [r[5] for r in rows]
    o = {}
    if i >= 252: o["MOM12_1"] = C[i-21] / C[i-252] - 1
    if i >= 126: o["MOM6"] = C[i] / C[i-126] - 1
    if i >= 63:  o["MOM3"] = C[i] / C[i-63] - 1
    if i >= 251: o["HI52"] = C[i] / max(H[i-251:i+1]) - 1
    if i >= 5:   o["REV5"] = C[i] / C[i-5] - 1
    if i >= 20:  o["REV20"] = C[i] / C[i-20] - 1
    if i >= 24:  o["DEV25"] = C[i] / _sma(C, i, 25) - 1
    if i >= 60:
        r = [C[k] / C[k-1] - 1 for k in range(i-59, i+1)]
        o["VOL60"] = st.pstdev(r)
    if i >= 20:
        o["MAX20"] = max(C[k] / C[k-1] - 1 for k in range(i-19, i+1))
    if i >= 119:
        a = sum(V[i-119:i+1]) / 120
        if a > 0: o["VRATIO"] = (sum(V[i-19:i+1]) / 20) / a
    if i >= 219: o["SLOPE200"] = _sma(C, i, 200) / _sma(C, i-20, 200) - 1
    if i >= 74:  o["MA25_75"] = _sma(C, i, 25) / _sma(C, i, 75) - 1
    if i >= 250:
        xs = []; ys = []
        for k in range(i-249, i+1):
            t = tr.get(D[k])
            # 銘柄の前の行の日付と TOPIX の前の日付が同じときだけ組にする(売買のない日をまたがない)
            if t and t[1] == D[k-1]:
                xs.append(t[2]); ys.append(C[k] / C[k-1] - 1)
        if len(xs) >= 200:
            mx = st.mean(xs); my = st.mean(ys)
            vx = sum((x-mx)**2 for x in xs)
            if vx > 0: o["BETA"] = sum((x-mx)*(y-my) for x, y in zip(xs, ys)) / vx
    return o

def s6_v4(dev):
    """採点表 v4 の⑥(22点満点)"""
    if dev < -20: return 18
    if dev < 0: return 22
    if dev < 5: return 20
    if dev < 10: return 18
    if dev < 15: return 13
    if dev < 20: return 9
    if dev < 30: return 4
    return 2
