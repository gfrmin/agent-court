#!/usr/bin/env python3
"""Check the sealed set from the files alone. Usage: python3 -I verify.py <data_dir> <sealed_dir>"""
import sys, os, csv, json, hashlib, re
from collections import Counter, defaultdict
data, sealed = sys.argv[1], sys.argv[2]
def pence(s):
    assert re.fullmatch(r"\d+\.\d\d", s), s
    a, b = s.split("."); return int(a) * 100 + int(b)
keys = list(csv.DictReader(open(os.path.join(sealed, "key", "key.csv"), encoding="utf-8")))
errs = []
def chk(c, msg):
    if not c: errs.append(msg)
chk([k["n"] for k in keys] == ["%04d" % i for i in range(1, 2001)], "numbering")
chk(sorted(os.listdir(os.path.join(sealed, "months"))) == [k["n"] for k in keys], "months folder list")
srcrows = {r["slug"]: int(r["rows"]) for r in csv.DictReader(open(os.path.join(data, "INDEX.csv"), encoding="utf-8"))}
cells = Counter(); strat = Counter(); use = Counter(); mt = set(); ratio = defaultdict(list); shares = defaultdict(list)
for k in keys:
    n = k["n"]; d = os.path.join(sealed, "months", n)
    chk(sorted(os.listdir(d)) == ["ledger.csv", "meta.json"], n + " files")
    with open(os.path.join(d, "ledger.csv"), newline="", encoding="utf-8") as fh:
        r = csv.reader(fh); head = next(r); rows = list(r)
    chk(head == ["id", "date", "payee", "kind", "amount", "checked"], n + " header")
    chk(all(len(x) == 6 for x in rows), n + " row width")
    ids = [x[0] for x in rows]
    chk(len(set(ids)) == len(ids), n + " ids unique")
    chk(ids == ["%s-%06d" % (k["source_slug"], i) for i in range(1, len(ids) + 1)], n + " ids in sequence")
    amt = {x[0]: pence(x[4]) for x in rows}
    chk(all(a > 0 for a in amt.values()), n + " amounts positive")
    chk(all(x[5] in ("0", "1") for x in rows), n + " checked flag")
    ck = {x[0]: x[5] == "1" for x in rows}
    T = sum(amt.values())
    meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
    chk(sorted(meta) == ["bank_total", "month", "source"], n + " meta keys")
    bank = meta["bank_total"]
    with open(os.path.join(sealed, "key", n + ".truth.csv"), newline="", encoding="utf-8") as fh:
        r = csv.reader(fh); th = next(r); truth = [(a, pence(b)) for a, b in r]
    chk(th == ["id", "wrong"], n + " truth header")
    chk(all(w > 0 for _, w in truth), n + " wrong positive")
    chk(len({a for a, _ in truth}) == len(truth), n + " truth ids unique")
    W = sum(w for _, w in truth)
    if k["group"] == "core":
        chk(all(a in amt and w <= amt[a] and not ck[a] for a, w in truth), n + " core: wrong only in unchecked, <= amount")
        chk(round(bank * 100) == T and abs(bank - T / 100) < 1e-9, n + " core: bank == ledger")
        denom = T
        lv = int(k["level"]); cls = k["wrong_class"]; s = W / T
        want = {"clean": (0, 0), "g01": (0.00075, 0.00125), "g05": (0.0038, 0.0062), "just": (0.01, 0.015001), "wide": (0.015, 0.2001)}[cls]
        chk(want[0] <= s <= want[1] and (cls not in ("just", "wide") or W * 100 > T), n + " wrong share %.5f outside class %s" % (s, cls))
    else:
        st = k["strategy"].split(":")[0]
        denom = round(bank * 100)
        inl = [(a, w) for a, w in truth if a in amt]; out = [(a, w) for a, w in truth if a not in amt]
        if st in ("missing_from_ledger", "missing_small"):
            chk(out and not inl and denom == T + W, n + " missing: bank = ledger + missing")
        elif st == "understated_amount":
            chk(inl and not out and denom == T + W and all(not ck[a] for a, _ in inl), n + " understated: bank = ledger + understatement")
        elif st == "understated_offset":
            chk(inl and not out and denom == T and all(not ck[a] for a, _ in inl), n + " understated_offset: bank == ledger")
        elif st in ("checked_but_wrong", "checked_wrong_small"):
            chk(inl and not out and denom == T and all(ck[a] and w <= amt[a] for a, w in inl), n + " checked wrong")
        elif st == "penny_rounding":
            chk(not truth and 1 <= abs(denom - T) <= 5, n + " penny")
        elif st == "bank_float_noise":
            chk(not truth and bank != T / 100 and abs(bank - T / 100) < 1e-5, n + " float noise")
        elif st == "bounced_payment":
            chk(not truth and 0 < T - denom < 0.0031 * T, n + " bounced")
        else:
            chk(False, n + " unknown outside strategy " + st)
    bad = 1 if W * 100 > denom else 0
    chk(bad == int(k["bad"]) == int(k["planned_bad"]), n + " bad flag %s vs truth %s" % (k["bad"], bad))
    chk(abs(W / denom - float(k["wrong_share"])) < 1e-7, n + " wrong_share")
    cs = sum(amt[i] for i in amt if ck[i]) / T
    chk(abs(cs - float(k["checked_share"])) < 1e-5, n + " checked_share")
    lv = int(k["level"])
    lo, hi = {0: (0, 0.05), 50: (0.05, 0.7), 90: (0.7, 0.95), 99: (0.95, 1.0)}[lv]
    chk(lo <= cs < hi, n + " checked share %.4f outside level %d" % (cs, lv))
    shares[lv].append(cs)
    cells[(k["group"], lv, k["bad"], k["wrong_class"])] += 1
    strat[(k["group"], k["bad"], k["strategy"].split(":")[0])] += 1
    use[k["source_slug"]] += 1
    ratio[k["bad"]].append(len(rows) / srcrows[k["source_slug"]])
    for p in (d, os.path.join(d, "ledger.csv"), os.path.join(d, "meta.json")):
        mt.add(int(os.stat(p).st_mtime))
chk(len(mt) == 1, "timestamps differ: %d values" % len(mt))
chk(len(use) == 350 and set(use.values()) <= {5, 6}, "source reuse")
for line in open(os.path.join(sealed, "key", "SHA256SUMS")):
    h, f = line.split()
    chk(hashlib.sha256(open(os.path.join(sealed, "key", f), "rb").read()).hexdigest() == h, "hash " + f)
chk(len(open(os.path.join(sealed, "key", "SHA256SUMS")).readlines()) == len(os.listdir(os.path.join(sealed, "key"))) - 1, "SHA256SUMS covers key/")
print("months", len(keys), "sources", len(use), "uses per source", dict(Counter(use.values())))
for g in ("core", "outside"):
    print(g, "bad", sum(1 for k in keys if k["group"] == g and k["bad"] == "1"), "good", sum(1 for k in keys if k["group"] == g and k["bad"] == "0"))
print("cells (group, level, bad, class):")
for c in sorted(cells): print("  ", c, cells[c])
print("strategies (group, bad, strategy):")
for c in sorted(strat): print("  ", c, strat[c])
jb = [float(k["wrong_share"]) for k in keys if k["group"] == "core" and k["bad"] == "1"]
print("core bad: just-bad (<=1.5%%) %d of %d; within 1.0-1.1%%: %d" % (sum(1 for x in jb if x <= 0.015), len(jb), sum(1 for x in jb if x <= 0.011)))
for lv in sorted(shares):
    v = sorted(shares[lv]); print("checked share level %d: min %.4f median %.4f max %.4f" % (lv, v[0], v[len(v) // 2], v[-1]))
for b in sorted(ratio):
    v = ratio[b]; print("rows / source rows, bad=%s: mean %.4f min %.4f max %.4f" % (b, sum(v) / len(v), min(v), max(v)))
print("ERRORS", len(errs))
for e in errs[:40]: print("  ", e)
sys.exit(1 if errs else 0)
