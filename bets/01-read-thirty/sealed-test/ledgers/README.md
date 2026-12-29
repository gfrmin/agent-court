# Real monthly payment ledgers: UK government spend-over-£25,000 transparency files

Every row is a real published payment line. Nothing is simulated, imputed or resampled. All files were downloaded from `https://assets.publishing.service.gov.uk/` (the official GOV.UK attachment host) on 2026-12-27.

## What is here

- **350 department-months**, **681830 payment rows**, **£525.7 bn** in total, from **15 departments/agencies**, months 2010-05 to 2026-09.
- `months/<slug>.csv`: `id,date,payee,kind,amount`. `id` = slug + row sequence in file order (unique in the file; the publishers' transaction numbers repeat across lines, so they are not used). `date` is ISO where it could be parsed, otherwise the original text. `kind` = the expense-type column (see QUALITY.csv for the column used in each file). `amount` in pounds, two decimals, always > 0.
- `months/<slug>.json`: `{month, source, url, rows, total}`.
- `INDEX.csv`: slug, department, month, rows, total, share of money in the largest 1, 10 and 30 payments, url.
- `QUALITY.csv`: per file, the columns chosen, encoding, rows dropped by reason, dates parsed and dates inside the stated month. `EXCLUDED.csv`: files not used and why.
- `raw/`: the downloaded files, untouched (`raw/_leads/` holds the URL lists found on GitHub; `raw/_fetch_log.tsv` the download log).

## By department

| department | months | rows | median rows/month | total £m | median top-30 share |
|---|---:|---:|---:|---:|---:|
| Home Office | 195 | 226131 | 1089 | 123381 | 51.1% |
| DfT | 54 | 190712 | 2586 | 187340 | 73.5% |
| DWP | 24 | 116493 | 1140 | 7265 | 50.4% |
| HMRC | 15 | 17571 | 1079 | 3473 | 32.9% |
| DHSC | 10 | 19167 | 1491 | 165252 | 92.9% |
| FCDO | 10 | 33185 | 3231 | 7568 | 67.9% |
| MOD | 10 | 24639 | 2252 | 7664 | 48.2% |
| Defra | 9 | 13623 | 1239 | 3650 | 33.1% |
| Cabinet Office | 6 | 3927 | 649 | 888 | 51.8% |
| PHE | 6 | 2650 | 399 | 262 | 67.5% |
| DESNZ | 5 | 2686 | 472 | 4910 | 89.9% |
| MOJ | 3 | 1335 | 379 | 329 | 48.3% |
| DfE | 1 | 27157 | 27157 | 10875 | 38.4% |
| MHCLG | 1 | 2475 | 2475 | 2829 | 47.0% |
| MHRA | 1 | 79 | 79 | 9 | 71.5% |

## Rows per month

min 79, 10th pct 764, 25th 961, median 1229, 75th 2020, 90th 2793, max 32478.

- 0 to 99 rows: 1 months
- 100 to 299 rows: 3 months
- 300 to 999 rows: 108 months
- 1000 to 2999 rows: 208 months
- 3000 to 9999 rows: 23 months
- 10000 or more rows: 7 months

## Concentration of money

Share of a month's money in its largest payments, median over the 350 months (10th to 90th percentile in brackets):

- largest 1: **9.2%** (4.5% to 21.0%)
- largest 10: **33.9%** (22.8% to 62.6%)
- largest 30: **52.4%** (37.4% to 76.6%)

Months where the largest 30 payments hold over half the money: 209 of 350; over 90%: 10; under 25%: 2.

## Rows dropped while normalising (kept months only)

- negative amounts (refunds, credit notes, reversals): **9390** rows, £2558.3 m
- zero amounts: **663** rows
- amount not a number (text in the amount cell, with a supplier present): **6** rows
- blank lines, padding lines and total lines (no supplier and no date, or no amount and no supplier): 16642 lines, not counted as payments

## Problems and exclusions

- **Sources tried: 351 files; kept 350; excluded 1.** Download failures: none.
  - excluded `home-office-2010-06`: under half of the dated rows fall in the stated month (0 of 1162; modal month 2012-01). https://assets.publishing.service.gov.uk/media/5a79aea740f0b63d72fc7ab2/25k-spend-june-2010.csv
- **URLs not used** when building the source list (8): may-2010.csv (duplicate department-month home-office-2010-05); dft-spending-over-25000-dec-23.csv (duplicate department-month dft-2023-12); dfts-spending-over-25000-for-april-2024.csv (duplicate department-month dft-2024-04); dfts-spending-over-25_000-for-may-2024.csv (duplicate department-month dft-2024-05); dfts-spending-over-25000-for-july-2024.csv (duplicate department-month dft-2024-07); HMRC_ePCS_spending_over_500_for_May_2026.csv (department not identifiable from filename, or not an over-25k ledger); HMRC_spending_over_25000_for_March_2025.csv (duplicate department-month hmrc-2025-03); dwp-spending-over-25000-january-2025.csv (duplicate department-month dwp-2025-01).
- **Coverage is what could be discovered, not a census.** www.gov.uk, data.gov.uk and the CKAN catalogue are blocked from this machine, so the publication pages could not be listed. Asset URLs came from (a) web search restricted to the asset host, about 10 hits per query (`scripts/search_hits.txt`), and (b) URL lists in public GitHub repositories, used only as lists of links (`found_via` column of `scripts/sources.tsv`): the Home Office manifest of tompickup23/asylumstats, the DfT manifest of PaddyGilliland1/applied-machine-learning-project, and HMRC/DWP links in amd/ai-pc-evals, karankirtisharma/Profitlens and Dicklesworthstone/franken_accounting. Gaps between months inside a department are discovery gaps.
- **Unbalanced set.** Home Office is 195 of 350 months and DfT 54; DfE has 1 month, MHCLG 1, MHRA 1. Weight or stratify by department if that matters.
- **NHS England: none.** It publishes on england.nhs.uk, which is not reachable; no file of it was found on the asset host. Public Health England (PHE, 2014 to 2018) and MHRA are the health agencies present besides DHSC.
- **A row is a published line, not always one bank payment.** Several departments publish invoice lines, so one invoice can appear as several rows and rows under £25,000 are common (Home Office, DWP, DfE, FCDO). Identical lines were kept as published; nothing was de-duplicated or aggregated.
- **The month is the publisher's label.** Per-file counts of dates inside the stated month are in QUALITY.csv. Files kept with under 80% of dated rows in the stated month: `home-office-2010-05` (1032 of 1991).
- **Date conventions.** Day/month is assumed; 2 files (`phe-2015-01`, `phe-2015-04`) are month/day and were read that way because that puts their rows in the stated month. Files with dates that could not be parsed for over 10% of rows: none.
- **Scope differs by file.** Home Office files include its agencies (for example the Disclosure and Barring Service) as extra entities in the same file; Defra files include the Environment Agency and other bodies; DfE includes its executive agencies. Thresholds differ too (some DfT files list much smaller payments). `source` is the publishing department, not the paying entity.
- **Encoding.** 179 files were not valid UTF-8 and were read as Windows-1252; pound signs inside amount cells (including mis-encoded ones) were stripped. Supplier names may carry odd characters. Redacted suppliers appear as the publisher wrote them (for example 'REDACTED').
- **Column choice is heuristic** (first header row with an amount-like and a supplier-like column; names seen: Amount, Spend, Total, £, Transparency Invoice Amount, Invoice.GBP.Line.AMT, Line Amount SUM and similar). The choice per file is in QUALITY.csv.
- The GitHub URL lists in `raw/_leads/` were fetched by hand from raw.githubusercontent.com (repository paths are in the `found_via` column); `sources.tsv` already holds every URL, so a rebuild does not need them.
- Minimum size to keep a month: 31 positive payments (no file fell below it).

## Rebuild

Scripts are in `scripts`. Run with `python3 -I`, paths as arguments:

```
S=scripts; D=data
python3 -I $S/build_sources.py $S/search_hits.txt $D/raw/_leads $S/sources.tsv   # optional: rebuild the URL list
python3 -I $S/fetch.py $S/sources.tsv $D/raw 400        # the fetch script; rerun until '0 left'
python3 -I $S/normalise.py $S/sources.tsv $D/raw $D
python3 -I $S/make_readme.py $S/sources.tsv $D
```

The fetch script is `scripts/fetch.py`; the list it downloads is `scripts/sources.tsv`.
