"""取り足す銘柄と取得の順番を決める(成績を見る前。2026-12-10 成績検証担当 検見 正)。
対象 = 前回(tools/kairi_2026-12-10)の長い期間で使った103銘柄 + 段差ルールで除いた3350(確かめ用)。1306は最初に取る。
順番 = random.Random(202612102).shuffle(コード順)。時間切れで途中までになっても、元の72銘柄と足した銘柄が偏らないようにするため。
値動き・下げ幅では並べない。"""
import json, os, random
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, "..", "kairi_2026-12-10", "out", "long.json")))
codes = sorted([c for c, v in d["used"].items() if v] + list(d["jumps"].keys()))
random.Random(202612102).shuffle(codes)
open(os.path.join(HERE, "out", "fetch_order.txt"), "w").write("1306 " + " ".join(codes) + "\n")
print(len(codes), "銘柄 + 1306")
