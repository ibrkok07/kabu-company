"""保存した株探の元ページ(out/kabutan_html/*.html.gz)を、直した parse_kabutan.py で読み直す(2026-12-12 追記1)。"""
import os, glob, gzip, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(HERE, "out")
ch = 0; n = 0
for p in sorted(glob.glob(os.path.join(O, "kabutan_html", "*.html.gz"))):
    c = os.path.basename(p).split(".")[0]
    if "FAILED" in p: continue
    tmp = os.path.join(O, "_tmp", "r.html"); open(tmp, "w").write(gzip.open(p, "rt").read())
    r = subprocess.run(["python3", "-I", os.path.join(HERE, "parse_kabutan.py"), tmp, c], capture_output=True, text=True).stdout
    jp = os.path.join(O, "kabutan", c + ".json"); old = open(jp).read() if os.path.exists(jp) else ""
    if '"ok": true' in r:
        if r != old: ch += 1
        open(jp, "w").write(r); n += 1
print("読み直し", n, "変わった", ch)
