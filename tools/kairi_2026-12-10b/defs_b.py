"""下げ相場を含む確かめ直し(2026-12-10 成績検証担当 検見 正)の定義。**その後の成績を見る前に固定。** 指紋は out/freeze.txt。
乖離・区切り・判定の関数は前回の tools/kairi_2026-12-10/defs.py(指紋 32ec8e9e…)をそのまま使う。ここでは確かめる仮説だけを決める。
1件 s のキー: d200(200日線乖離)、mkt_above200(1306の終値 > 1306の200日線)、x20/x60(その後のTOPIX比、%)。"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kairi_2026-12-10"))
from defs import bucket, verdict  # 前回と同じ(G0 −10%以上/G1/G2 −20〜−30%/G3 −30%未満、境界は上の段)

MAIN_H = (20, 60)          # 主な判定はこの2つ。120日後は参考
REF_H = (120,)

def g200(s): return bucket(s["d200"])
def below(s): return not s["mkt_above200"]   # TOPIX(1306)が200日線以下

# 仮説: (名前, 調べる側の条件, 比べる「ふつう」の条件)。良い向き = 調べる側の平均 − ふつうの平均 が **プラス**(すべて同じ向き)
HYP = [
    ("H1 200日線−30%未満 × TOPIXが200日線より下(主)",
     lambda s: g200(s) == 3 and below(s),
     lambda s: g200(s) == 0 and below(s)),        # ふつう = 同じ地合い(TOPIXが200日線より下)の −10%以上
    ("H2 200日線−20〜−30%(全日)",
     lambda s: g200(s) == 2,
     lambda s: g200(s) == 0),                     # ふつう = 全日の −10%以上(前回のAと同じ)
    ("H3 200日線−20%未満 × TOPIXが200日線より上(その銘柄だけ下げ)",
     lambda s: g200(s) >= 2 and not below(s),
     lambda s: g200(s) == 0 and not below(s)),    # ふつう = 同じ地合い(TOPIXが上)の −10%以上
]
# 参考(判定しない): H1 を全日の −10%以上と比べたもの
REF = [("参考 H1 を全日の−10%以上と比べる", lambda s: g200(s) == 3 and below(s), lambda s: g200(s) == 0)]
