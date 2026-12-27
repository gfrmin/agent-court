"""Write DATA_DIR/README.md from INDEX.csv, QUALITY.csv, EXCLUDED.csv and sources.tsv(.skipped).
usage: python3 -I make_readme.py sources.tsv DATA_DIR"""
import sys, csv, os, statistics as st, collections
src, data = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
rd = lambda p, **k: list(csv.DictReader(open(p, encoding="utf-8"), **k))
idx, qual, exc = rd(os.path.join(data, "INDEX.csv")), rd(os.path.join(data, "QUALITY.csv")), rd(os.path.join(data, "EXCLUDED.csv"))
srcs = rd(src, delimiter="\t"); skipped = [l.rstrip("\n").split("\t") for l in open(src + ".skipped", encoding="utf-8")]
ok = [q for q in qual if q["status"] == "ok"]
rows = sorted(int(r["rows"]) for r in idx); tot = [float(r["total"]) for r in idx]
def pct(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * (len(v) - 1) + 0.5))]
med = lambda k: st.median(float(r[k]) for r in idx)
L = []; A = L.append
A("# Real monthly payment ledgers: UK government spend-over-£25,000 transparency files\n")
A("Every row is a real published payment line. Nothing is simulated, imputed or resampled. All files were downloaded from "
  "`https://assets.publishing.service.gov.uk/` (the official GOV.UK attachment host) on 2026-12-27.\n")
A("## What is here\n")
A("- **%d department-months**, **%d payment rows**, **£%.1f bn** in total, from **%d departments/agencies**, months %s to %s." % (len(idx), sum(rows), sum(tot) / 1e9, len({r["department"] for r in idx}), min(r["month"] for r in idx), max(r["month"] for r in idx)))
A("- `months/<slug>.csv`: `id,date,payee,kind,amount`. `id` = slug + row sequence in file order (unique in the file; the publishers' transaction numbers repeat across lines, so they are not used). "
  "`date` is ISO where it could be parsed, otherwise the original text. `kind` = the expense-type column (see QUALITY.csv for the column used in each file). `amount` in pounds, two decimals, always > 0.")
A("- `months/<slug>.json`: `{month, source, url, rows, total}`.")
A("- `INDEX.csv`: slug, department, month, rows, total, share of money in the largest 1, 10 and 30 payments, url.")
A("- `QUALITY.csv`: per file, the columns chosen, encoding, rows dropped by reason, dates parsed and dates inside the stated month. `EXCLUDED.csv`: files not used and why.")
A("- `raw/`: the downloaded files, untouched (`raw/_leads/` holds the URL lists found on GitHub; `raw/_fetch_log.tsv` the download log).\n")
A("## By department\n\n| department | months | rows | median rows/month | total £m | median top-30 share |\n|---|---:|---:|---:|---:|---:|")
by = collections.defaultdict(list)
for r in idx: by[r["department"]].append(r)
for d, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
    A("| %s | %d | %d | %d | %.0f | %.1f%% |" % (d, len(v), sum(int(r["rows"]) for r in v), st.median(int(r["rows"]) for r in v), sum(float(r["total"]) for r in v) / 1e6, 100 * st.median(float(r["top30_share"]) for r in v)))
A("\n## Rows per month\n")
A("min %d, 10th pct %d, 25th %d, median %d, 75th %d, 90th %d, max %d.\n" % (rows[0], pct(rows, .1), pct(rows, .25), st.median(rows), pct(rows, .75), pct(rows, .9), rows[-1]))
for lo, hi in ((0, 100), (100, 300), (300, 1000), (1000, 3000), (3000, 10000), (10000, 10**9)):
    A("- %s rows: %d months" % ("%d to %d" % (lo, hi - 1) if hi < 10**9 else "%d or more" % lo, sum(1 for x in rows if lo <= x < hi)))
A("\n## Concentration of money\n")
A("Share of a month's money in its largest payments, median over the %d months (10th to 90th percentile in brackets):\n" % len(idx))
for k, n in (("top1_share", "largest 1"), ("top10_share", "largest 10"), ("top30_share", "largest 30")):
    v = [float(r[k]) for r in idx]
    A("- %s: **%.1f%%** (%.1f%% to %.1f%%)" % (n, 100 * st.median(v), 100 * pct(v, .1), 100 * pct(v, .9)))
v = [float(r["top30_share"]) for r in idx]
A("\nMonths where the largest 30 payments hold over half the money: %d of %d; over 90%%: %d; under 25%%: %d." % (sum(x > .5 for x in v), len(v), sum(x > .9 for x in v), sum(x < .25 for x in v)))
A("\n## Rows dropped while normalising (kept months only)\n")
A("- negative amounts (refunds, credit notes, reversals): **%d** rows, £%.1f m" % (sum(int(q["dropped_negative"]) for q in ok), -sum(float(q["dropped_negative_total"]) for q in ok) / 1e6))
A("- zero amounts: **%d** rows" % sum(int(q["dropped_zero"]) for q in ok))
A("- amount not a number (text in the amount cell, with a supplier present): **%d** rows" % sum(int(q["dropped_unparsed_amount"]) for q in ok))
A("- blank lines, padding lines and total lines (no supplier and no date, or no amount and no supplier): %d lines, not counted as payments" % sum(int(q["blank_or_total_lines"]) for q in ok))
A("\n## Problems and exclusions\n")
A("- **Sources tried: %d files; kept %d; excluded %d.** Download failures: none." % (len(srcs), len(idx), len(exc)))
for e in exc: A("  - excluded `%s`: %s. %s" % (e["slug"], e["reason"], e["url"]))
A("- **URLs not used** when building the source list (%d): %s." % (len(skipped), "; ".join("%s (%s)" % (s[1].rsplit("/", 1)[-1], s[2]) for s in skipped)))
A("- **Coverage is what could be discovered, not a census.** www.gov.uk, data.gov.uk and the CKAN catalogue are blocked from this machine, so the publication pages could not be listed. Asset URLs came from (a) web search restricted to the asset host, about 10 hits per query (`scripts/search_hits.txt`), and (b) URL lists in public GitHub repositories, used only as lists of links (`found_via` column of `scripts/sources.tsv`): the Home Office manifest of tompickup23/asylumstats, the DfT manifest of PaddyGilliland1/applied-machine-learning-project, and HMRC/DWP links in amd/ai-pc-evals, karankirtisharma/Profitlens and Dicklesworthstone/franken_accounting. Gaps between months inside a department are discovery gaps.")
A("- **Unbalanced set.** Home Office is %d of %d months and DfT %d; DfE has %d month, MHCLG %d, MHRA %d. Weight or stratify by department if that matters." % (len(by["Home Office"]), len(idx), len(by["DfT"]), len(by["DfE"]), len(by["MHCLG"]), len(by["MHRA"])))
A("- **NHS England: none.** It publishes on england.nhs.uk, which is not reachable; no file of it was found on the asset host. Public Health England (PHE, 2014 to 2018) and MHRA are the health agencies present besides DHSC.")
A("- **A row is a published line, not always one bank payment.** Several departments publish invoice lines, so one invoice can appear as several rows and rows under £25,000 are common (Home Office, DWP, DfE, FCDO). Identical lines were kept as published; nothing was de-duplicated or aggregated.")
A("- **The month is the publisher's label.** Per-file counts of dates inside the stated month are in QUALITY.csv. Files kept with under 80%% of dated rows in the stated month: %s." % (", ".join("`%s` (%s of %s)" % (q["slug"], q["dates_in_month"], q["dates_parsed"]) for q in ok if int(q["dates_parsed"]) and int(q["dates_in_month"]) < 0.8 * int(q["dates_parsed"])) or "none"))
A("- **Date conventions.** Day/month is assumed; %d files (%s) are month/day and were read that way because that puts their rows in the stated month. Files with dates that could not be parsed for over 10%% of rows: %s." % (
    sum(q["month_first_dates"] == "1" for q in ok), ", ".join("`%s`" % q["slug"] for q in ok if q["month_first_dates"] == "1"), ", ".join("`%s`" % q["slug"] for q in ok if int(q["dates_parsed"]) < 0.9 * int(q["rows_kept"])) or "none"))
A("- **Scope differs by file.** Home Office files include its agencies (for example the Disclosure and Barring Service) as extra entities in the same file; Defra files include the Environment Agency and other bodies; DfE includes its executive agencies. Thresholds differ too (some DfT files list much smaller payments). `source` is the publishing department, not the paying entity.")
A("- **Encoding.** %d files were not valid UTF-8 and were read as Windows-1252; pound signs inside amount cells (including mis-encoded ones) were stripped. Supplier names may carry odd characters. Redacted suppliers appear as the publisher wrote them (for example 'REDACTED')." % sum(q["encoding"] != "utf-8-sig" for q in ok))
A("- **Column choice is heuristic** (first header row with an amount-like and a supplier-like column; names seen: Amount, Spend, Total, £, Transparency Invoice Amount, Invoice.GBP.Line.AMT, Line Amount SUM and similar). The choice per file is in QUALITY.csv.")
A("- The GitHub URL lists in `raw/_leads/` were fetched by hand from raw.githubusercontent.com (repository paths are in the `found_via` column); `sources.tsv` already holds every URL, so a rebuild does not need them.")
A("- Minimum size to keep a month: 31 positive payments (no file fell below it).\n")
A("## Rebuild\n")
A("Scripts are in `%s`. Run with `python3 -I`, paths as arguments:\n" % here)
A("```\nS=%s; D=%s\npython3 -I $S/build_sources.py $S/search_hits.txt $D/raw/_leads $S/sources.tsv   # optional: rebuild the URL list\npython3 -I $S/fetch.py $S/sources.tsv $D/raw 400        # the fetch script; rerun until '0 left'\npython3 -I $S/normalise.py $S/sources.tsv $D/raw $D\npython3 -I $S/make_readme.py $S/sources.tsv $D\n```" % (here, os.path.abspath(data)))
A("\nThe fetch script is `%s`; the list it downloads is `%s`." % (os.path.join(here, "fetch.py"), os.path.join(here, "sources.tsv")))
open(os.path.join(data, "README.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L[:60]))
