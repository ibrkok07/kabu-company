"""乖離率検証の定義(2026-12-10 成績検証担当 検見 正)。**その後の成績を見る前に固定。** 指紋は out/freeze.txt。
rows: [(date, open, close, high, low, volume)]、i = その日の行番号(終値時点)。"""
import statistics as st, math
MAS = (25, 75, 200)           # 200・25が主、75は参考
HS = (20, 60, 120)            # その後の営業日数
CUTS = (-0.10, -0.20, -0.30)  # 生の乖離・TOPIX比の乖離の区切り
GNAME = ["G0 −10%以上", "G1 −10〜−20%", "G2 −20〜−30%", "G3 −30%未満"]

def sma(C, i, n):
    return sum(C[i-n+1:i+1]) / n

def dev(C, i, n):
    """乖離率 = 終値 ÷ n日移動平均(当日を含む)− 1"""
    return C[i] / sma(C, i, n) - 1

def sigma120(C, i):
    """前日までの120日(当日を含まない)の日次騰落率の標準偏差"""
    if i < 121: return None
    r = [C[k] / C[k-1] - 1 for k in range(i-120, i)]
    return st.pstdev(r)

def zdev(d, s, n):
    """荒さで割った乖離 = 乖離 ÷ (σ × √n)"""
    return d / (s * math.sqrt(n)) if s else None

def bucket(x, cuts=CUTS):
    """境界値は「以上」を上の段に含める。0=G0 … 3=G3"""
    if x >= cuts[0]: return 0
    if x >= cuts[1]: return 1
    if x >= cuts[2]: return 2
    return 3

def bucket6(d200):
    """採点表⑥と比べる3段(200日線)"""
    if d200 >= 0: return "0%以上"
    if d200 >= -0.20: return "−20%以上0%未満(⑥22点)"
    return "−20%未満(⑥18点)"

def topix_state(td):
    if td >= 0: return "TOPIX上(0%以上)"
    if td >= -0.05: return "TOPIXやや下(−5〜0%)"
    return "TOPIXも下げ(−5%未満)"

def knife_feats(C, V, i):
    """落ちるナイフの見分けに使う2つ(3つ目はTOPIXが200日線より下か)"""
    rev20 = C[i] / C[i-20] - 1
    a = sum(V[i-119:i+1]) / 120
    vr = (sum(V[i-19:i+1]) / 20) / a if a > 0 else None
    return rev20, vr

def match_cuts(zs, devs, cuts=CUTS):
    """生の乖離の各グループと同じ件数の割合になる z の区切りを返す(成績は使わない)"""
    n = len(devs); zs = sorted(zs)
    out = []
    for c in cuts:
        k = sum(1 for d in devs if d < c)        # 生で c 未満の件数
        out.append(zs[k] if k < len(zs) else zs[-1])  # z がこれ未満の件数が k 件になる値
    return tuple(out)

def verdict(diff, lo, hi, h1, h2, na, nb, sa, sb, minn=20, mins=10):
    """A・Bの判定。diff=平均の差、lo/hi=95%の幅、h1/h2=前半後半の差、na/nb=間引いた件数、sa/sb=銘柄数"""
    enough = na >= minn and nb >= minn and sa >= mins and sb >= mins
    if enough and diff > 0 and lo > 0 and h1 > 0 and h2 > 0: return "成り立つ"
    if enough and ((diff < 0 and h1 < 0 and h2 < 0) or ((h1 > 0) != (h2 > 0))): return "成り立たない"
    return "まだ分からない"
