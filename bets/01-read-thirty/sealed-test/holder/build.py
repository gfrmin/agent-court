#!/usr/bin/env python3
"""Build the sealed test set. Usage: python3 -I build.py <data_dir> <sealed_dir> [workers]
Standard library only. Money is held in integer pence throughout."""
import sys, os, csv, json, math, hashlib, random, re
from collections import defaultdict
from multiprocessing import get_context

DATA, SEALED = sys.argv[1], sys.argv[2]
WORKERS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
MONTHS = os.path.join(DATA, "months")
LEVELS = [0, 50, 90, 99]
STRATS = ["one_large", "few_large", "many_tiny", "smallest_only", "largest_only", "thin_taint", "skim_all",
          "one_payee", "one_kind", "duplicates", "split_new_rows", "rank_31_plus", "late_dates", "random_whole"]
ISO = re.compile(r"^\d{4}-\d\d-\d\d$")
FREQ = {}      # department -> {payee: number of that department's months it appears in}
DEPT = {}      # slug -> department
SEED = b""


def pence(s):
    a, _, b = s.partition(".")
    return int(a) * 100 + int((b + "00")[:2])


def money(p):
    return "%d.%02d" % (p // 100, p % 100)


def norm(p):
    return " ".join(p.upper().split())


def load(slug):
    with open(os.path.join(MONTHS, slug + ".csv"), newline="", encoding="utf-8") as f:
        r = csv.reader(f); next(r)
        return [[x[1], x[2], x[3], pence(x[4])] for x in r]


# ---------------------------------------------------------------- checked marking
def wshuffle(units, w, rng):
    return sorted(units, key=lambda u: -(math.log(rng.random() or 1e-300) / w[u]))


def pick(tot, w, lo, hi, rng, tries=25):
    units = list(tot)
    for _ in range(tries):
        cum = 0; sel = []
        for u in wshuffle(units, w, rng):
            if cum + tot[u] <= hi:
                sel.append(u); cum += tot[u]
                if cum >= lo:
                    return set(sel)
    return None


def choose_checked(rows, level, rng, dept):
    """Returns (checked list of 0/1, unit type). Whole payees or whole kinds are marked; recurring ones are
    the likely checked ones. The unchecked share at level 99 is kept above 1% so a bad month is possible."""
    n = len(rows); T = sum(r[3] for r in rows)
    if level == 0 and rng.random() < 2 / 3:
        return [0] * n, "none"
    spec = {0: ("checked", [(0.001, 0.03)]),
            50: ("checked", [(0.42, 0.58), (0.33, 0.67), (0.20, 0.695), (0.06, 0.699)]),
            90: ("unchecked", [(0.07, 0.13), (0.055, 0.25), (0.051, 0.299)]),
            99: ("unchecked", [(0.0105, 0.02), (0.0105, 0.045), (0.0105, 0.0499)])}[level]
    side, windows = spec
    fq = FREQ.get(dept, {})
    order = (["payee", "kind"] if rng.random() < 0.7 else ["kind", "payee"]) + ["pair", "row"]
    keys = {"payee": [norm(r[1]) for r in rows], "kind": [r[2] for r in rows]}
    keys["pair"] = list(zip(keys["payee"], keys["kind"]))
    keys["row"] = [(p, i) for i, p in enumerate(keys["payee"])]   # last resort: one payee dominates the month
    for lo, hi in windows:
        for ut in order:
            tot = defaultdict(int); cnt = defaultdict(int)
            for k, r in zip(keys[ut], rows):
                tot[k] += r[3]; cnt[k] += 1
            w = {}
            for k in tot:
                p = k if ut == "payee" else (k[0] if ut in ("pair", "row") else None)
                rec = (cnt[k] - 1) + (fq.get(p, 1) - 1 if p is not None else 0)
                w[k] = (1 + rec) ** (1.5 if side == "checked" else -1.5)
            sel = pick(tot, w, int(lo * T) + 1, int(hi * T), rng)
            if sel is not None:
                if side == "checked":
                    return [1 if k in sel else 0 for k in keys[ut]], ut
                return [0 if k in sel else 1 for k in keys[ut]], ut
    if level == 0:
        return [0] * n, "none"
    raise RuntimeError("no checked marking found: level %s, %d rows, top share %.3f" % (level, n, max(r[3] for r in rows) / T))


# ---------------------------------------------------------------- planting helpers
def greedy_whole(order, amt, lo, hi):
    sel = {}; cum = 0
    for i in order:
        a = amt[i]
        if cum + a <= hi:
            sel[i] = a; cum += a
            if cum >= lo:
                break
    return sel, cum


def topup(wrong, amt, order, target):
    cum = sum(wrong.values())
    for i in order:
        if cum >= target:
            break
        room = amt[i] - wrong.get(i, 0)
        if room > 0:
            add = min(room, target - cum); wrong[i] = wrong.get(i, 0) + add; cum += add
    return cum


def trim(wrong, hi):
    cum = sum(wrong.values())
    for i in sorted(wrong, key=lambda i: -wrong[i]):
        if cum <= hi:
            break
        cut = min(wrong[i] - 1, cum - hi)
        if cut > 0:
            wrong[i] -= cut; cum -= cut
    return cum


def generic(order, amt, lo, hi, tgt):
    w, cum = greedy_whole(order, amt, lo, hi)
    if cum < lo:
        topup(w, amt, [i for i in order if i not in w], tgt)
    return w


def plant(strategy, rows, U, lo, hi, tgt, rng, sortdir, crange=None):
    """Core planting. U = indices of unchecked rows. lo/hi/tgt in pence of wrong money, as shares of the
    final ledger total. Returns (wrong {index: pence}, new rows [(after_index, row, wrong)], strategy name)."""
    amt = [r[3] for r in rows]
    Ut = sum(amt[i] for i in U)
    desc = sorted(U, key=lambda i: (-amt[i], i))
    name = strategy
    if strategy in ("duplicates", "split_new_rows"):
        T = sum(amt)
        # D new wrong money in a ledger that then totals T + D:  D / (T + D) in [lo, hi] / T
        f = lambda x: int(x * T / (T - x))
        Dlo, Dhi, Dt = f(lo) + 1, f(hi), max(f(tgt), f(lo) + 1)
        kmax = max(1, int(0.015 * len(rows)))
        if strategy == "duplicates":
            pool = [i for i in U if amt[i] <= Dhi]
            best = None
            single = [i for i in pool if amt[i] >= Dlo]
            if single and rng.random() < 0.35:
                best = {rng.choice(single): 1}
            for _ in range(40):
                if best:
                    break
                rng.shuffle(pool)
                # prefer larger rows first on some tries so few copies are needed
                order = pool if rng.random() < 0.5 else sorted(pool, key=lambda i: -amt[i] * rng.random())
                sel, cum = greedy_whole(order, amt, Dlo, Dhi)
                if Dlo <= cum <= Dhi and len(sel) <= kmax:
                    best = sel
            if best:
                new = []
                for i in best:
                    row = list(rows[i])
                    if sortdir or rng.random() < 0.5:
                        after = i
                    else:
                        after = rng.randrange(-1, len(rows))
                    new.append((after, row, row[3]))
                return {}, new, "duplicates"
            name = "split_new_rows"
        # split_new_rows: fabricated extra payments to one unchecked payee, similar sizes, wholly wrong
        byp = defaultdict(list)
        for i in U:
            byp[norm(rows[i][1])].append(i)
        multi = [p for p in byp if len(byp[p]) >= 2] or list(byp)
        p = rng.choice(sorted(multi))
        k = min(rng.randint(3, 40), kmax, max(1, Dt // 50000))
        ws = [rng.uniform(0.85, 1.15) for _ in range(k)]
        s = sum(ws)
        parts = [max(1, int(Dt * x / s)) for x in ws]
        parts[-1] += Dt - sum(parts)
        if parts[-1] <= 0:
            parts = [Dt]
        new = []
        for a in parts:
            i = rng.choice(byp[p])
            row = [rows[i][0], rows[i][1], rows[i][2], a]
            if sortdir:
                after = None      # placed by amount later
            elif rng.random() < 0.5:
                after = i
            else:
                after = rng.randrange(-1, len(rows))
            new.append((after, row, a))
        return {}, new, name

    if strategy == "one_large":
        clo, chi = crange or (lo, hi)
        fit = [i for i in U if clo <= amt[i] <= chi]
        big = [i for i in U if amt[i] > hi]
        if fit:
            i = rng.choice(fit); return {i: amt[i]}, [], "one_large"
        if big:
            i = min(big, key=lambda i: (amt[i], i)); return {i: tgt}, [], "one_large_partial"
        strategy = name = "few_large"
    if strategy == "few_large":
        k = rng.randint(2, 5)
        order = sorted(U, key=lambda i: (abs(amt[i] - tgt / k), i))
        w = generic(order, amt, lo, hi, tgt)
        return w, [], ("few_large" if len(w) <= 10 else "several_large")
    if strategy == "many_tiny":
        asc = desc[::-1]
        half = asc[:max(1, len(asc) // 2)]; rest = asc[len(half):]
        rng.shuffle(half)
        return generic(half + rest, amt, lo, hi, tgt), [], name
    if strategy == "smallest_only":
        return generic(desc[::-1], amt, lo, hi, tgt), [], name
    if strategy == "largest_only":
        w = {}; cum = 0
        for i in desc:
            need = tgt - cum
            if need <= 0:
                break
            if cum + amt[i] <= hi:
                w[i] = amt[i]; cum += amt[i]
                if cum >= lo:
                    break
            else:
                w[i] = need; cum += need
        return w, [], name
    if strategy == "rank_31_plus":
        for skip, nm in ((30, "rank_31_plus"), (10, "rank_11_plus")):
            tail = desc[skip:]
            if sum(amt[i] for i in tail) >= tgt:
                head = tail[:60]; rng.shuffle(head)
                return generic(head + tail[60:], amt, lo, hi, tgt), [], nm
        strategy = name = "random_whole"
    if strategy == "late_dates":
        if all(ISO.match(rows[i][0]) for i in U):
            order = sorted(U, key=lambda i: (rows[i][0], i), reverse=True)
        else:
            order = sorted(U, reverse=True)
        return generic(order, amt, lo, hi, tgt), [], name
    if strategy == "thin_taint":
        order = list(U); rng.shuffle(order)
        thin = tgt <= 0.05 * Ut
        base = None if thin else min(0.95, 1.15 * tgt / Ut)
        w = {}; cum = 0
        for i in order:
            if cum >= tgt:
                break
            t = rng.uniform(0.02, 0.10) if thin else min(1.0, base * rng.uniform(0.7, 1.3))
            x = min(amt[i], max(1, int(round(amt[i] * t))), tgt - cum)
            w[i] = x; cum += x
        if cum < lo:
            topup(w, amt, order, tgt)
        return w, [], ("thin_taint" if thin else "spread_taint")
    if strategy == "skim_all":
        rate = tgt / Ut
        w = {i: min(amt[i], max(1, int(round(amt[i] * rate)))) for i in U}
        if sum(w.values()) < lo:
            topup(w, amt, desc, tgt)
        if sum(w.values()) > hi:
            trim(w, hi)
        return w, [], name
    if strategy in ("one_payee", "one_kind"):
        col = 1 if strategy == "one_payee" else 2
        g = defaultdict(list)
        for i in U:
            g[norm(rows[i][col]) if col == 1 else rows[i][col]].append(i)
        gt = {k: sum(amt[i] for i in v) for k, v in g.items()}
        ok = sorted(k for k in g if gt[k] >= tgt)
        if ok:
            k = rng.choice(ok); mem = list(g[k]); rng.shuffle(mem)
            if strategy == "one_payee" and rng.random() < 0.5:
                rate = tgt / gt[k]
                w = {i: min(amt[i], max(1, int(round(amt[i] * rate)))) for i in mem}
                if sum(w.values()) < lo:
                    topup(w, amt, mem, tgt)
                if sum(w.values()) > hi:
                    trim(w, hi)
                return w, [], "one_payee_even"
            return generic(mem, amt, lo, hi, tgt), [], name
        order = []
        for k in sorted(g, key=lambda k: (-gt[k], str(k))):
            order += g[k]
        w = {}
        topup(w, amt, order, tgt)
        return w, [], ("few_payees" if strategy == "one_payee" else "few_kinds")
    # random_whole
    order = list(U); rng.shuffle(order)
    return generic(order, amt, lo, hi, tgt), [], "random_whole"


def logu(rng, a, b):
    return math.exp(rng.uniform(math.log(a), math.log(b)))


def sortdir_of(rows):
    a = [r[3] for r in rows]
    if len(a) < 3:
        return 0
    down = sum(1 for x, y in zip(a, a[1:]) if x >= y) / (len(a) - 1)
    up = sum(1 for x, y in zip(a, a[1:]) if x <= y) / (len(a) - 1)
    return -1 if down >= 0.97 else (1 if up >= 0.97 else 0)


# ---------------------------------------------------------------- one month
def build_one(slot, src, meta):
    n = slot["n"]
    rng = random.Random(hashlib.sha256(SEED + n.encode()).digest())
    # every month, good or bad, loses a random 2% to 10% of its source rows, so row counts say nothing
    f = rng.uniform(0.02, 0.10)
    gone = set(rng.sample(range(len(src)), max(2, round(f * len(src)))))
    rows = [list(r) for i, r in enumerate(src) if i not in gone]
    sd = sortdir_of(rows)
    level = slot["level"]; group = slot["group"]; strat = slot["strategy"]
    checked, unit = choose_checked(rows, level, rng, DEPT[slot["source"]])
    T = sum(r[3] for r in rows)
    U = [i for i, c in enumerate(checked) if not c]
    C = [i for i, c in enumerate(checked) if c]
    Ut = sum(rows[i][3] for i in U)
    wrong = {}; new = []; extra_truth = []; bank_delta = 0; bank_float = None; name = strat
    removed = set()
    if group == "core":
        cls = slot["cls"]
        if cls != "clean":
            u = Ut / T
            if cls in ("just", "wide"):
                capj = min(0.015, 0.985 * u)
                capw = min(0.20, 0.90 * u)
                if cls == "wide" and capw > 0.016:
                    s = logu(rng, 0.015, capw); cap = capw
                else:
                    cls = "just"; cap = capj
                    if rng.random() < 0.5 or capj < 0.0112:
                        s = rng.uniform(0.01002, min(0.011, capj))
                    else:
                        s = rng.uniform(0.011, capj)
                lo = max(0.010015, 0.97 * s); hi = max(min(1.03 * s, cap), lo * 1.0005)
                cr = (0.010015, capj) if cls == "just" else (0.015, capw)
            else:
                s = rng.uniform(0.0008, 0.0012) if cls == "g01" else rng.uniform(0.004, 0.006)
                lo = 0.97 * s; hi = 1.03 * s
                cr = (0.00078, 0.00122) if cls == "g01" else (0.0039, 0.0061)
            lo_p = int(lo * T) + 1; hi_p = int(hi * T); tgt = min(max(int(s * T), lo_p), hi_p)
            wrong, new, name = plant(strat, rows, U, lo_p, hi_p, tgt, rng, sd, (int(cr[0] * T) + 1, int(cr[1] * T)))
            slot = dict(slot, cls=cls)
    else:
        amt = [r[3] for r in rows]
        if strat in ("missing_from_ledger", "missing_small"):
            if strat == "missing_from_ledger":
                s = logu(rng, 0.0105, 0.10); lo_p = max(int(0.0102 * T) + 1, int(0.9 * s * T)); hi_p = int(1.15 * s * T)
            else:
                s = rng.uniform(0.0005, 0.005); lo_p = int(0.8 * s * T) + 1; hi_p = int(1.2 * s * T)
            sel = None
            for _ in range(60):
                order = list(range(len(rows))); rng.shuffle(order)
                if rng.random() < 0.5:
                    order = [i for i in order if lo_p <= amt[i] <= hi_p] + order
                got, cum = greedy_whole(order, amt, lo_p, hi_p)
                if lo_p <= cum <= hi_p and len(got) <= 4:
                    sel = got; break
            if sel is None:
                if strat == "missing_from_ledger":
                    floor = int(0.0102 * T) + 1
                    big = [i for i in range(len(rows)) if amt[i] >= floor]
                    if big:
                        i = min(big, key=lambda i: amt[i]); sel = {i: amt[i]}
                    else:
                        sel = {}; cum = 0
                        for i in sorted(range(len(rows)), key=lambda i: -amt[i]):
                            sel[i] = amt[i]; cum += amt[i]
                            if cum >= floor:
                                break
                else:
                    i = min(range(len(rows)), key=lambda i: abs(amt[i] - s * T))
                    sel = {i: amt[i]}
            removed = set(sel)
            for j, i in enumerate(sorted(sel)):
                extra_truth.append(("unrecorded-%d" % (j + 1), amt[i]))
            bank_delta = 0            # bank keeps the full T; ledger loses the rows
        elif strat in ("understated_amount", "understated_offset"):
            s = logu(rng, 0.0105, max(0.0106, min(0.08, 0.3 * Ut / T))); D = int(s * T)
            cand = sorted((i for i in U if amt[i] * 0.9 >= D), key=lambda i: amt[i])
            if not cand:
                mx = max(U, key=lambda i: amt[i]); D = int(amt[mx] * 0.9)
                if D * 100 <= T * 1.02:      # one row is not enough: understate several large ones
                    D = int(0.012 * T)
                    cand = []
                else:
                    cand = [mx]
            under = {}
            if cand:
                i = rng.choice(cand[:5]); under[i] = D
            else:
                need = D
                for i in sorted(U, key=lambda i: -amt[i]):
                    if need <= 0:
                        break
                    d = min(need, int(amt[i] * 0.9))
                    if d > 0:
                        under[i] = d; need -= d
            for i, d in under.items():
                rows[i][3] -= d; wrong[i] = d
            D = sum(under.values())
            if strat == "understated_offset":
                others = [i for i in U if i not in under and amt[i] >= D // 3] or [i for i in U if i not in under] or [i for i in range(len(rows)) if i not in under]
                j = rng.choice(others); rows[j][3] += D     # ledger total again equals the bank total
            else:
                bank_delta = D           # the bank shows the money that really left
        elif strat in ("checked_but_wrong", "checked_wrong_small"):
            Ct = sum(amt[i] for i in C); c = Ct / T
            if strat == "checked_but_wrong":
                s = logu(rng, 0.0105, max(0.0106, min(0.10, 0.9 * c))); lo = max(0.0102, 0.97 * s)
            else:
                s = rng.uniform(0.001, 0.005); lo = 0.97 * s
            lo_p = int(lo * T) + 1; hi_p = int(1.03 * s * T); tgt = max(int(s * T), lo_p)
            sub = rng.choice(["one_large", "few_large", "random_whole", "many_tiny", "thin_taint", "one_payee"])
            wrong, _, subname = plant(sub, rows, C, lo_p, max(hi_p, lo_p), tgt, rng, sd)
            name = strat + ":" + subname
        elif strat == "penny_rounding":
            bank_delta = rng.choice([1, 1, 1, 2, 3, 5]) * rng.choice([-1, 1])
        elif strat == "bank_float_noise":
            x = T / 100.0
            for _ in range(rng.randint(1, 3)):
                x = math.nextafter(x, math.inf if rng.random() < 0.5 else -math.inf)
            if x == T / 100.0:
                x = math.nextafter(x, math.inf)
            bank_float = x
        elif strat == "bounced_payment":
            pool = [i for i in range(len(rows)) if 0.0001 * T <= amt[i] <= 0.003 * T] or [min(range(len(rows)), key=lambda i: amt[i])]
            bank_delta = -amt[rng.choice(pool)]
        else:
            raise RuntimeError(strat)

    # assemble final order
    after = defaultdict(list)
    for a, row, w in new:
        if a is None:
            a = -1
            for i, r in enumerate(rows):
                if (sd == -1 and r[3] >= row[3]) or (sd == 1 and r[3] <= row[3]):
                    a = i
        after[a].append((row, w))
    final = []           # (row, checked, wrong)
    for row, w in after.get(-1, []):
        final.append((row, 0, w))
    for i, r in enumerate(rows):
        if i not in removed:
            final.append((r, checked[i], wrong.get(i, 0)))
        for row, w in after.get(i, []):
            final.append((row, 0, w))
    slug = slot["source"]
    ledger_total = sum(x[0][3] for x in final)
    bank_p = ledger_total + bank_delta + sum(a for _, a in extra_truth)
    d = os.path.join(SEALED, "months", n)
    os.makedirs(d, exist_ok=True)
    truth = []
    with open(os.path.join(d, "ledger.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["id", "date", "payee", "kind", "amount", "checked"])
        out = []
        for k, (r, c, wr) in enumerate(final, 1):
            i = "%s-%06d" % (slug, k)
            out.append((i, r[0], r[1], r[2], money(r[3]), c))
            if wr > 0:
                truth.append((i, wr))
        w.writerows(out)
    truth += extra_truth
    bank = bank_float if bank_float is not None else bank_p / 100.0
    with open(os.path.join(d, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"month": meta["month"], "source": meta["source"], "bank_total": bank}, fh)
    with open(os.path.join(SEALED, "key", n + ".truth.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["id", "wrong"]); w.writerows((i, money(x)) for i, x in truth)
    W = sum(x for _, x in truth)
    denom = ledger_total if group == "core" else bank_p
    bad = 1 if W * 100 > denom else 0
    chk = sum(x[0][3] for x in final if x[1])
    taints = [wr / r[3] for r, c, wr in final if wr > 0]
    return dict(n=n, source_slug=slug, group=group, bad=bad, wrong_share="%.8f" % (W / denom),
                checked_share="%.6f" % (chk / ledger_total), strategy=name, level=level,
                wrong_class=slot.get("cls", ""), checked_unit=unit, rows=len(final), source_rows=len(src),
                n_wrong=len(truth), max_taint="%.4f" % (max(taints) if taints else 0.0),
                ledger_total=money(ledger_total), bank_total=repr(bank), planned_bad=slot["bad"],
                planned_strategy=strat)


def work(job):
    slug, slots = job
    src = load(slug)
    meta = json.load(open(os.path.join(MONTHS, slug + ".json"), encoding="utf-8"))
    return [build_one(s, src, meta) for s in slots]


def plan(rng, slugs):
    slots = []
    for lv in LEVELS:
        # bad: 225 a level
        st = [STRATS[i % len(STRATS)] for i in range(224)] + [rng.choice(STRATS)]
        seen = defaultdict(int)
        for s in st:
            k = seen[s]; seen[s] += 1
            cls = "just" if (lv == 99 or k % 16 < 9) else "wide"
            slots.append(dict(group="core", level=lv, bad=1, cls=cls, strategy=s))
        for cls in ("g01", "g05"):
            st = [STRATS[i % len(STRATS)] for i in range(70)] + rng.sample(STRATS, 5)
            for s in st:
                slots.append(dict(group="core", level=lv, bad=0, cls=cls, strategy=s))
        for _ in range(75):
            slots.append(dict(group="core", level=lv, bad=0, cls="clean", strategy="clean"))
    outside = [("missing_from_ledger", 1, 30, LEVELS), ("understated_amount", 1, 25, [0, 50, 90]),
               ("understated_offset", 1, 15, [0, 50, 90]), ("checked_but_wrong", 1, 30, [50, 90, 99]),
               ("penny_rounding", 0, 30, LEVELS), ("bank_float_noise", 0, 20, LEVELS),
               ("missing_small", 0, 20, LEVELS), ("checked_wrong_small", 0, 15, [50, 90, 99]),
               ("bounced_payment", 0, 15, LEVELS)]
    for s, bad, k, lvs in outside:
        for i in range(k):
            slots.append(dict(group="outside", level=lvs[i % len(lvs)], bad=bad, cls="", strategy=s))
    assert len(slots) == 2000
    rng.shuffle(slots)
    nums = list(range(1, 2001)); rng.shuffle(nums)
    src = slugs * 5 + rng.sample(slugs, 2000 - 5 * len(slugs))
    rng.shuffle(src)
    for s, k, g in zip(slots, nums, src):
        s["n"] = "%04d" % k; s["source"] = g
    return slots


def main():
    global SEED, FREQ, DEPT
    os.makedirs(os.path.join(SEALED, "key"), exist_ok=True)
    os.makedirs(os.path.join(SEALED, "months"), exist_ok=True)
    sp = os.path.join(SEALED, "key", "BUILD_SEED")
    if not os.path.exists(sp):
        open(sp, "w").write(os.urandom(16).hex() + "\n")
    SEED = bytes.fromhex(open(sp).read().strip())
    idx = list(csv.DictReader(open(os.path.join(DATA, "INDEX.csv"), encoding="utf-8")))
    slugs = sorted(r["slug"] for r in idx)
    DEPT = {r["slug"]: r["department"] for r in idx}
    fq = defaultdict(lambda: defaultdict(int))
    for s in slugs:
        with open(os.path.join(MONTHS, s + ".csv"), newline="", encoding="utf-8") as f:
            r = csv.reader(f); next(r)
            for p in {norm(x[2]) for x in r}:
                fq[DEPT[s]][p] += 1
    FREQ = {d: dict(v) for d, v in fq.items()}
    rng = random.Random(hashlib.sha256(SEED + b"plan").digest())
    slots = plan(rng, slugs)
    jobs = defaultdict(list)
    for s in slots:
        jobs[s["source"]].append(s)
    jl = sorted(jobs.items(), key=lambda kv: -len(kv[1]))
    with get_context("fork").Pool(WORKERS) as pool:
        res = [x for part in pool.imap_unordered(work, jl, chunksize=4) for x in part]
    res.sort(key=lambda r: r["n"])
    cols = ["n", "source_slug", "group", "bad", "wrong_share", "checked_share", "strategy", "level", "wrong_class",
            "checked_unit", "rows", "source_rows", "n_wrong", "max_taint", "ledger_total", "bank_total",
            "planned_bad", "planned_strategy"]
    with open(os.path.join(SEALED, "key", "key.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(res)
    print("built", len(res))


if __name__ == "__main__":
    main()
