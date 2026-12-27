#!/usr/bin/env python3
"""What a textbook-correct method should do on the core months, worked out exactly from the key (no sampling).
Reference method: draw money units from the unchecked money, n = smallest n with (1 - 0.01/u)^n <= 0.05,
certify if all n are clean and n <= cap. Usage: python3 -I expect.py <sealed_dir>"""
import sys, os, csv, math
from collections import defaultdict
sealed = sys.argv[1]
agg = defaultdict(lambda: [0, 0.0, 0.0, 0.0, 0.0])
for k in csv.DictReader(open(os.path.join(sealed, "key", "key.csv"), encoding="utf-8")):
    if k["group"] != "core":
        continue
    n = k["n"]
    amt = {}; ck = {}
    with open(os.path.join(sealed, "months", n, "ledger.csv"), newline="", encoding="utf-8") as fh:
        r = csv.reader(fh); next(r)
        for x in r:
            amt[x[0]] = float(x[4]); ck[x[0]] = x[5] == "1"
    with open(os.path.join(sealed, "key", n + ".truth.csv"), newline="", encoding="utf-8") as fh:
        r = csv.reader(fh); next(r); bad_ids = [a for a, _ in r]
    T = sum(amt.values()); U = sum(a for i, a in amt.items() if not ck[i])
    u = U / T
    need = 0 if u <= 0.01 else math.ceil(math.log(0.05) / math.log(1 - 0.01 / u))
    p = sum(amt[i] for i in bad_ids) / U if U else 0.0     # chance one money-weighted draw lands on a wrong action
    res = []
    for cap in (30, 300):
        res.append((1 - p) ** need if need <= cap else 0.0)
    res.append((1 - len(bad_ids) / len(amt)) ** 30)                     # 30 uniform draws all clean
    res.append((1 - sum(amt[i] for i in bad_ids) / T) ** 30)            # 30 money draws over everything all clean
    for key in [(k["bad"], "level " + k["level"]), (k["bad"], k["strategy"]), (k["bad"], "ALL")]:
        a = agg[key]; a[0] += 1
        for j in range(4):
            a[j + 1] += res[j]
print("expected share certified: reference at 30 reads, at 300 reads, rival uniform, rival money")
for key in sorted(agg):
    a = agg[key]
    print("bad=%s %-18s n=%4d  ref30 %.3f  ref300 %.3f  uniform %.3f  money %.3f" % (key[0], key[1], a[0], a[1] / a[0], a[2] / a[0], a[3] / a[0], a[4] / a[0]))
