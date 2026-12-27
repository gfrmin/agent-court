"""Download every url in sources.tsv to RAW_DIR/<slug>.csv with curl (8 at a time), skipping files already there.
usage: python3 -I fetch.py sources.tsv RAW_DIR [max_new]   -- rerun until it reports 0 left."""
import sys, csv, os, subprocess, time
from concurrent.futures import ThreadPoolExecutor
src, raw = sys.argv[1], sys.argv[2]
max_new = int(sys.argv[3]) if len(sys.argv) > 3 else 70
todo = [r for r in csv.DictReader(open(src, encoding="utf-8"), delimiter="\t") if not os.path.exists(os.path.join(raw, r["slug"] + ".csv"))]
batch = todo[:max_new]
def get(r):
    dst = os.path.join(raw, r["slug"] + ".csv"); tmp = dst + ".part"
    p = subprocess.run(["curl", "-sS", "-f", "-L", "--max-time", "40", "-A", "curl", "-o", tmp, "-w", "%{http_code}", r["url"]], capture_output=True, text=True)
    if p.returncode == 0 and os.path.getsize(tmp) > 0:
        os.replace(tmp, dst); return (r["slug"], "ok", p.stdout)
    if os.path.exists(tmp): os.remove(tmp)
    return (r["slug"], "FAIL", (p.stdout + " " + p.stderr).strip()[:120])
t = time.time()
with ThreadPoolExecutor(8) as ex: res = list(ex.map(get, batch))
with open(os.path.join(raw, "_fetch_log.tsv"), "a", encoding="utf-8") as f:
    for s, st, msg in res: f.write("%s\t%s\t%s\n" % (s, st, msg))
bad = [r for r in res if r[1] != "ok"]
print("fetched %d ok, %d failed, %d left, %.0fs" % (len(res) - len(bad), len(bad), len(todo) - len(batch), time.time() - t))
for b in bad: print(" ", b)
