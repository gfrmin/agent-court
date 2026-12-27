"""Normalise raw spend CSVs to months/<slug>.csv (id,date,payee,kind,amount) + <slug>.json; write INDEX.csv, QUALITY.csv, EXCLUDED.csv.
usage: python3 -I normalise.py sources.tsv RAW_DIR DATA_DIR
Raw files are untrusted data: they are only parsed with the csv module, never executed."""
import sys, csv, os, re, json, io, datetime, collections, hashlib
from decimal import Decimal, InvalidOperation
src, raw, data = sys.argv[1:4]
months_dir = os.path.join(data, "months"); os.makedirs(months_dir, exist_ok=True)
csv.field_size_limit(10_000_000)
MIN_ROWS = 31
def norm(h): return re.sub(r"[^a-z0-9£]+", " ", h.replace("\ufffd", "£").replace("\u0153", "£").lower()).strip()   # \u0153: a cp850 pound sign read as cp1252
def pick(heads, tests):
    for t in tests:
        for i, h in enumerate(heads):
            if t(h): return i
    return None
AMT = [lambda h: h == "amount", lambda h: h == "spend", lambda h: h in ("amount £", "amount in sterling", "£ amount", "amount gbp"), lambda h: "amount" in h and "vat" not in h,
       lambda h: "amt" in h.split() or h.endswith("amt"), lambda h: h == "total", lambda h: h == "£", lambda h: "total" in h, lambda h: "value" in h, lambda h: h in ("net", "gross", "sum")]
PAY = [lambda h: h in ("supplier", "supplier name", "sop supplier name", "vendor", "vendor name", "payee"),
       lambda h: ("supplier" in h or "vendor" in h or "payee" in h or "merchant" in h) and not any(x in h for x in ("post", "type", "vat", "number", "site", "code", "lookup"))]
DAT = [lambda h: h == "date", lambda h: "date" in h and ("pa" in h or "post" in h), lambda h: "date" in h]
KND = [lambda h: h == "expense type", lambda h: "expense type" in h, lambda h: h == "expense area", lambda h: "account description" in h, lambda h: "category" in h,
       lambda h: "expense" in h, lambda h: "description" in h or "narrative" in h]
FMTS = ("%d/%m/%Y", "%d/%m/%y", "%d-%b-%y", "%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%d %B %Y", "%d %b %Y", "%d-%B-%Y", "%d-%B-%y", "%d %b %y", "%Y/%m/%d", "%d/%b/%Y", "%d/%b/%y")
def pdate(s, us=False):
    s = s.strip()
    if not s: return None
    t = re.sub(r"[ T]\d{1,2}:\d{2}(:\d{2})?(\.\d+)?$", "", s)
    for f in (("%m/%d/%Y", "%m/%d/%y") if us else ()) + FMTS:
        try: return datetime.datetime.strptime(t, f).date()
        except ValueError: pass
    if re.fullmatch(r"\d{5}(\.0+)?", t) and 38000 < float(t) < 48000:
        return datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(t)))
    return None
def pamount(s):
    t = s.replace("\ufffd", "").replace("\u0153", "").replace("£", "").replace(",", "").replace("\xa0", "").replace(" ", "").replace('"', "").strip()
    if t in ("", "-"): return None
    neg = False
    if t.startswith("(") and t.endswith(")"): neg, t = True, t[1:-1]
    if t.endswith("-"): neg, t = True, t[:-1]
    if t.upper().endswith("CR"): neg, t = True, t[:-2]
    try: d = Decimal(t)
    except InvalidOperation: return "bad"
    if not d.is_finite(): return "bad"
    return -d if neg else d
def read(path):
    b = open(path, "rb").read()
    if b[:200].lstrip().lower().startswith((b"<!doctype", b"<html")): return None, "html"
    if b[:2] in (b"PK", b"\xd0\xcf"): return None, "binary"
    for enc in ("utf-8-sig", "cp1252"):
        try: return b.decode(enc), enc
        except UnicodeDecodeError: pass
    return b.decode("cp1252", errors="replace"), "cp1252-replace"
index, quality, excluded, sigs = [], [], [], {}
for s in csv.DictReader(open(src, encoding="utf-8"), delimiter="\t"):
    slug, dept, month, url = s["slug"], s["department"], s["month"], s["url"]
    path = os.path.join(raw, slug + ".csv")
    def drop(reason, **kw):
        excluded.append({"slug": slug, "department": dept, "month": month, "reason": reason, "url": url})
        for ext in (".csv", ".json"):
            p = os.path.join(months_dir, slug + ext)
            if os.path.exists(p): os.remove(p)
    if not os.path.exists(path): drop("not downloaded"); continue
    text, enc = read(path)
    if text is None: drop("not a CSV (%s)" % enc); continue
    rows = list(csv.reader(io.StringIO(text, newline="")))
    hi = ai = pi = None
    for i, r in enumerate(rows[:25]):
        heads = [norm(c) for c in r]
        a, p = pick(heads, AMT), pick(heads, PAY)
        if a is not None and p is not None and a != p: hi, ai, pi = i, a, p; break
    if hi is None: drop("no header row with an amount and a supplier column in the first 25 lines"); continue
    heads = [norm(c) for c in rows[hi]]
    di = pick(heads, DAT); ki = pick([h if j not in (ai, pi) else "" for j, h in enumerate(heads)], KND)
    out, n_blank, n_neg, n_zero, n_bad, neg_total = [], 0, 0, 0, 0, Decimal(0)
    dates_ok = dates_in = 0; mcount = collections.Counter()
    for r in rows[hi + 1:]:
        if not any(c.strip() for c in r): n_blank += 1; continue
        g = lambda j: r[j].strip() if j is not None and j < len(r) else ""
        amt = pamount(g(ai))
        if amt is None:
            if not g(pi): n_blank += 1   # total/footer/padding line without supplier and amount
            else: n_bad += 1
            continue
        if amt == "bad": n_bad += 1; continue
        if not g(pi) and not g(di): n_blank += 1; continue   # e.g. a grand-total line
        amt = amt.quantize(Decimal("0.01"))   # amounts under half a penny count as zero
        if amt < 0: n_neg += 1; neg_total += amt; continue
        if amt == 0: n_zero += 1; continue
        ds = g(di)
        out.append((ds, re.sub(r"\s+", " ", g(pi)), re.sub(r"\s+", " ", g(ki)), amt.quantize(Decimal("0.01"))))
    # day/month or month/day? take whichever reading puts more rows in the stated month (ties: day/month, the UK convention)
    best = None
    for us in (False, True):
        ds_ = [pdate(o[0], us) for o in out]
        score = sum(1 for d in ds_ if d and d.isoformat()[:7] == month)
        if best is None or score > best[0]: best = (score, us, ds_)
    us_dates = best[1]
    out = [((d.isoformat() if d else o[0]),) + o[1:] for o, d in zip(out, best[2])]
    for d in best[2]:
        if d:
            dates_ok += 1; mcount[d.isoformat()[:7]] += 1
            if d.isoformat()[:7] == month: dates_in += 1
    sig = hashlib.sha256(repr([(o[0], o[1], str(o[3])) for o in out]).encode()).hexdigest()
    q = {"slug": slug, "department": dept, "month": month, "encoding": enc, "header_line": hi + 1, "amount_col": rows[hi][ai].strip(), "payee_col": rows[hi][pi].strip(),
         "date_col": rows[hi][di].strip() if di is not None else "", "kind_col": rows[hi][ki].strip() if ki is not None else "", "rows_kept": len(out),
         "dropped_negative": n_neg, "dropped_negative_total": str(neg_total), "dropped_zero": n_zero, "dropped_unparsed_amount": n_bad, "blank_or_total_lines": n_blank,
         "dates_parsed": dates_ok, "dates_in_month": dates_in, "modal_month": (mcount.most_common(1)[0][0] if mcount else ""), "min_amount": str(min((o[3] for o in out), default="")), "month_first_dates": int(us_dates), "status": "ok"}
    reason = None
    if len(out) < MIN_ROWS: reason = "fewer than %d positive payments (%d)" % (MIN_ROWS, len(out))
    elif dates_ok >= 0.5 * len(out) and dates_in < 0.5 * dates_ok: reason = "under half of the dated rows fall in the stated month (%d of %d; modal month %s)" % (dates_in, dates_ok, q["modal_month"])
    if not reason and sig in sigs: reason = "same payments as " + sigs[sig]
    if reason: q["status"] = "excluded"; quality.append(q); drop(reason); continue
    quality.append(q); sigs[sig] = slug
    total = sum(o[3] for o in out)
    with open(os.path.join(months_dir, slug + ".csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "date", "payee", "kind", "amount"])
        for n, o in enumerate(out, 1): w.writerow(["%s-%06d" % (slug, n), o[0], o[1], o[2], "%.2f" % o[3]])
    with open(os.path.join(months_dir, slug + ".json"), "w", encoding="utf-8") as f:
        json.dump({"month": month, "source": dept, "url": url, "rows": len(out), "total": float(total)}, f); f.write("\n")
    srt = sorted((o[3] for o in out), reverse=True)
    sh = lambda k: "%.6f" % float(sum(srt[:k]) / total)
    index.append({"slug": slug, "department": dept, "month": month, "rows": len(out), "total": "%.2f" % total, "top1_share": sh(1), "top10_share": sh(10), "top30_share": sh(30), "url": url})
def dump(name, recs, cols):
    with open(os.path.join(data, name), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(recs)
dump("INDEX.csv", index, ["slug", "department", "month", "rows", "total", "top1_share", "top10_share", "top30_share", "url"])
dump("QUALITY.csv", quality, list(quality[0].keys()))
dump("EXCLUDED.csv", excluded, ["slug", "department", "month", "reason", "url"])
print(len(index), "months kept;", len(excluded), "excluded;", sum(r["rows"] for r in index), "rows")
print(collections.Counter(e["reason"].split("(")[0][:60] for e in excluded))
