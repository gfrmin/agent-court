"""Score the sealed months once. Usage: python3 score.py <sealed_dir> <package_dir> <out.json> [workers]"""
import sys, os, csv, json, hashlib, math, time
from concurrent.futures import ProcessPoolExecutor
sealed, pkg, out = sys.argv[1], sys.argv[2], sys.argv[3]
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 4
sys.path.insert(0, pkg)

def one(k):
    import readthirty as R
    n = k["n"]; d = os.path.join(sealed, "months", n)
    rows = list(csv.DictReader(open(os.path.join(d, "ledger.csv"))))
    for r in rows:
        r["amount"] = float(r["amount"]); r["checked"] = int(r["checked"])
    meta = json.load(open(os.path.join(d, "meta.json")))
    truth = {}
    tp = os.path.join(sealed, "key", n + ".truth.csv")
    if os.path.exists(tp):
        for r in csv.DictReader(open(tp)): truth[r["id"]] = float(r["wrong"])
    reader = lambda i: truth.get(i, 0.0)
    seed = hashlib.sha256(("scorer-" + SALT + n).encode()).digest()
    res = {"n": n}
    t = time.time()
    a = R.audit([dict(r) for r in rows], meta["bank_total"], reader, seed)            # default: 30 reads first
    b = R.audit([dict(r) for r in rows], meta["bank_total"], reader, seed, max_reads=300)
    res.update(cert30=bool(a["certified"]), reads30=int(a["reads"]), ceil30=float(a["ceiling"]), flags=list(a.get("flags", [])),
               cert300=bool(b["certified"]), reads300=int(b["reads"]), ceil300=float(b["ceiling"]))
    res["uni"] = bool(R.rival_uniform([dict(r) for r in rows], reader, seed)["certified"]) if isinstance(R.rival_uniform([dict(r) for r in rows], reader, seed), dict) else bool(R.rival_uniform([dict(r) for r in rows], reader, seed))
    m = R.rival_money([dict(r) for r in rows], reader, seed)
    res["mon"] = bool(m["certified"]) if isinstance(m, dict) else bool(m)
    res["secs"] = time.time() - t
    return res

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z*z/n; c = p + z*z/(2*n); h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((c-h)/d, (c+h)/d)

if __name__ == "__main__":
    SALT = os.urandom(16).hex()
    keys = list(csv.DictReader(open(os.path.join(sealed, "key", "key.csv"))))
    def init(s):
        global SALT; SALT = s
    with ProcessPoolExecutor(workers, initializer=init, initargs=(SALT,)) as ex:
        res = list(ex.map(one, keys, chunksize=20))
    by = {r["n"]: r for r in res}
    table = {}
    for k in keys:
        r = by[k["n"]]; cs = float(k["checked_share"])
        bucket = "0%" if cs < 0.05 else "50%" if cs < 0.7 else "90%" if cs < 0.95 else "99%"
        for key in [(k["group"], "all", k["bad"]), (k["group"], bucket, k["bad"])]:
            t = table.setdefault("|".join(key), dict(n=0, cert30=0, cert300=0, uni=0, mon=0, reads30=0, reads300=0, flagged=0))
            t["n"] += 1
            for f in ("cert30", "cert300", "uni", "mon"): t[f] += r[f]
            t["reads30"] += r["reads30"]; t["reads300"] += r["reads300"]; t["flagged"] += bool(r["flags"])
    for t in table.values():
        for f in ("cert30", "cert300", "uni", "mon"): t[f + "_ci"] = wilson(t[f], t["n"])
        t["reads30"] /= t["n"]; t["reads300"] /= t["n"]
    strat = {}
    for k in keys:
        r = by[k["n"]]; s = strat.setdefault(k["group"] + "|" + k["bad"] + "|" + k["strategy"], dict(n=0, cert30=0, cert300=0, uni=0, mon=0, flagged=0))
        s["n"] += 1
        for f in ("cert30", "cert300", "uni", "mon"): s[f] += r[f]
        s["flagged"] += bool(r["flags"])
    json.dump(dict(salt=SALT, table=table, strategies=strat, months=res), open(out, "w"), indent=1)
    for k in sorted(table): t = table[k]; print(k, t["n"], "cert30", t["cert30"], "cert300", t["cert300"], "uni", t["uni"], "mon", t["mon"], "reads", round(t["reads30"], 1), round(t["reads300"], 1), "flag", t["flagged"])
