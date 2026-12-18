"""件を作る(定義は defs.py で先に固定)。使い方: python3 -I build.py → out/samples.json, out/build_log.txt
1. 修正の向きを最終決定(revs.json + 開示一覧の題名 + PDF の読み取り(自動 pdf_parsed.json / 目で読んだ pdf_manual.json))
2. 日足(kabutore)を読み、分割の月・値幅を超える動きを調べる
3. 下方修正の件 D と、同じ買う日の比べる会社 N の成績を作る(H=20,60)"""
import os, re, sys, json, gzip, datetime, bisect
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "out"); sys.path.insert(0, HERE)
from defs import *
LOGL = []
def log(*a):
    s = " ".join(str(x) for x in a); print(s); LOGL.append(s)
REVS = json.load(open(os.path.join(OUT, "revs.json")))
DT = json.load(open(os.path.join(OUT, "disc_titles.json")))
PP = json.load(open(os.path.join(OUT, "pdf_parsed.json")))
MP = os.path.join(OUT, "pdf_manual.json"); PM = json.load(open(MP)) if os.path.exists(MP) else {}
SAFE_HL = json.load(open(os.path.join(HERE, "..", "safety_2026-12-13", "out", "headlines.json")))
sys.path.insert(0, os.path.join(HERE, "..", "safety_2026-12-13"))
import importlib.util
_s = importlib.util.spec_from_file_location("sdefs", os.path.join(HERE, "..", "safety_2026-12-13", "defs.py")); _sd = importlib.util.module_from_spec(_s); _s.loader.exec_module(_sd)
# ---------- 1. 向き ----------
fin = Counter(); how = Counter()
for c, rs in REVS.items():
    for r in rs:
        r["netdown"] = (r["cls"] == "net")
        ac = r["arr"]
        r["up"] = (r["ac"] is not None and r["ac"] != "down" and ("↑" in ac[1:3])) or (r["ac"] is None and _sd.rev_dir(r["hs"]) == "up")
        if r["src"] == "矢印" and r["cls"] == "net":      # 矢印で営業・経常は↓でない → 経常で判定 = 数えない
            r["final"] = "other"; how["矢印で決定(純利益だけ)"] += 1
        elif r["cls"] in ("down", "other"):
            r["final"] = r["cls"]; how[r["src"] + "で決定"] += 1
        else:
            t = DT.get(f"{c}_{r['date']}")
            res = None; src = "未確認"
            if t and t["ok"]:
                if t["pdfs"]:
                    rr = []
                    for f in t["pdfs"]:
                        v = PM.get(f, {}).get("res") or PP.get(f, {}).get("res")
                        rr.append(v)
                    if "down" in rr: res = "down"
                    elif rr and all(v == "other" for v in rr): res = "other"
                    src = "PDF" + ("(目で読んだ分あり)" if any(f in PM for f in t["pdfs"]) else "")
                else:
                    if any("決算短信" in x[2] for x in t["titles"]): res = None; src = "短信の中の修正(題名に出ない)"
                    elif t["titles"]: res = "other"; src = "題名に業績予想の修正なし"
                    else: res = None; src = "同じ日の開示が見つからない"
            r["final"] = res if res else ("net_unres" if r["cls"] == "net" else "unknown")
            how[src + "→" + r["final"]] += 1
        fin[r["final"]] += 1
log("修正(2025-03以降)の向き 最終:", dict(fin)); log("決め方:", dict(how))
# S6 見出しと矢印が両方ある件の一致
ag = Counter()
for c, rs in REVS.items():
    for r in rs:
        if r["ac"] and r["hc"]: ag[((r["ac"] == "down"), (r["hc"] == "down"))] += 1
log("S6 矢印と見出しの一致(矢印が下方, 見出しが下方):", {str(k): v for k, v in ag.items()})
# ---------- 2. 日足 ----------
PAT = re.compile(r'date\.push\( "([0-9-]+)" \);open\.push\( ([0-9.]+) \);close\.push\( ([0-9.]+) \);high\.push\( ([0-9.]+) \);low\.push\( ([0-9.]+) \);dekidaka\.push\( ([0-9.]+) \)')
def load_kt(c):
    p = os.path.join(OUT, "kt", c + ".html.gz")
    if not os.path.exists(p): return None
    rows = [(d, float(o), float(cl)) for d, o, cl, h, l, v in PAT.findall(gzip.open(p, "rt", errors="replace").read())]
    rows = [r for r in rows if r[0] <= LAST_DAY]; rows.sort()
    return rows or None
def split_months(c):
    p = os.path.join(HERE, "..", "cash_2026-12-12", "out", "yahoo_m", c + ".csv")
    if not os.path.exists(p): return None
    F = {}
    for line in open(p):
        v = line.strip().split(",")
        if len(v) >= 8 and float(v[5]) > 0: F[v[1][:7]] = float(v[7]) / float(v[5])
    ms = sorted(F); out = set()
    for a, b in zip(ms, ms[1:]):
        if abs(F[b] / F[a] - 1) > SPLIT_FACTOR_TOL: out.add(b)   # 調整係数が変わった月(この月の中で分割)
    return out
T = load_kt("1306"); TD = [r[0] for r in T]; TI = {d: k for k, d in enumerate(TD)}
P = {}; SM = {}; miss = []
for c in REVS:
    r = load_kt(c)
    if not r: miss.append(c); continue
    m = {d: (o, cl) for d, o, cl in r}
    P[c] = [m.get(d) for d in TD]       # 1306 の暦に合わせる(無い日は None)
    SM[c] = split_months(c) or set()
SM["1306"] = split_months("1306") or set(); P["1306"] = [(o, cl) for d, o, cl in T]
log("日足 取れた銘柄", len(P), "取れない", len(miss), miss[:20]); log("1306 の日足", TD[0], "〜", TD[-1], len(TD), "本")
log("分割の月がある銘柄(Yahoo月足の調整係数)", sum(1 for c in P if SM[c]))
def jump_bad(c, i0, i1):
    x = P[c]
    for k in range(max(i0, 1), i1 + 1):
        if x[k] is None or x[k - 1] is None: continue
        q = x[k][1] / x[k - 1][1]
        if q < JUMP_LO or q > JUMP_HI: return True
    return False
def ret(c, i, H, reason):
    """買う日 i の始値 → i+H-1 の終値、1306 比(%)。使えなければ None(理由を数える)"""
    j = i + H - 1
    if j >= len(TD): reason["期間が足りない"] += 1; return None
    x = P[c]
    if any(x[k] is None for k in range(i, j + 1)): reason["日足の欠け"] += 1; return None
    ms = {TD[k][:7] for k in range(i, j + 1)}
    if not os.environ.get("A1") and (ms & SM[c] or ms & SM["1306"]): reason["分割の月"] += 1; return None   # A1=1 は参考(plan_addendum 3)
    if jump_bad(c, i, j) or jump_bad("1306", i, j): reason["値幅を超える動き"] += 1; return None
    if x[i][0] <= 0: reason["始値0"] += 1; return None
    s = x[j][1] / x[i][0] - 1; t = T[j][2] / T[i][1] - 1
    return (s - t) * 100
def gap(c, i):
    x = P[c]
    if i < 1 or x[i] is None or x[i - 1] is None: return None
    return ((x[i][0] / x[i - 1][1] - 1) - (T[i][1] / T[i - 1][2] - 1)) * 100
def next_td(d):
    k = bisect.bisect_right(TD, d); return k if k < len(TD) else None
# ---------- 3. 件 ----------
def dd(s): return datetime.date.fromisoformat(s)
REVL = {c: sorted(rs, key=lambda r: r["date"]) for c, rs in REVS.items()}
def bad_recent(c, t_date, kinds):
    t0 = dd(t_date)
    for r in REVL.get(c, []):
        d = dd(r["date"])
        if t0 - datetime.timedelta(days=LOOKBACK_DAYS) <= d < t0 and kinds(r): return True
    return False
VARIANTS = {
    "main": dict(D=lambda r: r["final"] == "down", Nbad=lambda r: r["final"] in ("down", "net_unres", "unknown")),
    "S1_純利益だけも数える": dict(D=lambda r: r["final"] == "down" or r["netdown"] or r["final"] == "net_unres", Nbad=lambda r: r["final"] in ("down", "net_unres", "unknown") or r["netdown"]),
    "S2_分からないも数える": dict(D=lambda r: r["final"] in ("down", "net_unres", "unknown"), Nbad=lambda r: r["final"] in ("down", "net_unres", "unknown")),
    "S3_前期の修正を除く": dict(D=lambda r: r["final"] == "down" and not r["zenki"], Nbad=lambda r: r["final"] in ("down", "net_unres", "unknown")),
    "S4_比べる会社は修正なしだけ": dict(D=lambda r: r["final"] == "down", Nbad=lambda r: True),
    "S5_上方修正の件(参考)": dict(D=lambda r: r["up"] and r["final"] == "other", Nbad=lambda r: r["final"] in ("down", "net_unres", "unknown")),
}
OUTS = {}
for vn, V in VARIANTS.items():
    OUTS[vn] = {}
    for H in HS:
        reason = Counter(); ev = []; ncache = {}
        for c, rs in REVL.items():
            if c not in P: continue
            last_i = -10**9
            for r in rs:
                if not V["D"](r): continue
                i = next_td(r["date"])
                if i is None or TD[i] < FIRST_T: continue
                if i - last_i < H: reason["重なり(間引き)"] += 1; continue
                x = ret(c, i, H, reason)
                if x is None: continue
                last_i = i
                if i not in ncache:
                    vals = {}
                    rr = Counter()
                    for c2 in P:
                        if bad_recent(c2, TD[i], V["Nbad"]): continue
                        y = ret(c2, i, H, rr)
                        if y is not None: vals[c2] = y
                    ncache[i] = vals
                vals = {k: v for k, v in ncache[i].items() if k != c}
                if len(vals) < 20: reason["比べる会社が20社未満"] += 1; continue
                nm = sum(vals.values()) / len(vals)
                ev.append(dict(code=c, ann=r["date"], t=TD[i], x=x, nmean=nm, nmed=sorted(vals.values())[len(vals) // 2],
                               nwin=sum(1 for v in vals.values() if v > 0) / len(vals), nbig=sum(1 for v in vals.values() if v <= BIGDROP[H]) / len(vals),
                               nn=len(vals), gap=gap(c, i), src=r["src"], zenki=r["zenki"], hs=r["hs"][:1]))
        ncodes = set(); nsamp = 0
        for i, vals in ncache.items(): ncodes |= set(vals); nsamp += len(vals)
        OUTS[vn][str(H)] = dict(ev=ev, reason=dict(reason), n_ctrl_codes=len(ncodes), n_ctrl_samples=nsamp, n_dates=len(ncache))
        log(vn, H, "件", len(ev), "銘柄", len({e["code"] for e in ev}), "使わなかった理由", dict(reason), "比べる会社(のべ)", nsamp, "銘柄", len(ncodes))
SUF = "_a1" if os.environ.get("A1") else ""
json.dump(dict(outs=OUTS, revs=REVS), open(os.path.join(OUT, f"samples{SUF}.json"), "w"), ensure_ascii=False)
open(os.path.join(OUT, f"build_log{SUF}.txt"), "w").write("\n".join(LOGL) + "\n")
