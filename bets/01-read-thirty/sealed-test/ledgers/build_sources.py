"""Build sources.tsv (slug, department, month, url) from search hits and URL lists found on GitHub.
usage: python3 -I build_sources.py search_hits.txt LEADS_DIR sources.tsv"""
import sys, re, json, csv, os
hits, leads, out = sys.argv[1:4]
MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
RX = re.compile(r"(?<![a-z])(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*[\s_\-+.]*((?:20)?[0-2]\d)(?!\d)", re.I)
def month_of(text):
    m = RX.search(text)
    if not m: return None
    y = int(m.group(2)); y = y + 2000 if y < 100 else y
    if not 2010 <= y <= 2026: return None
    return "%04d-%02d" % (y, MON[m.group(1).lower()])
rows, seen, skipped = [], set(), []
def add(dept, month, url, origin):
    url = url.strip()
    if url.endswith("/preview"): url = url[:-8]
    if not url.startswith("https://assets.publishing.service.gov.uk/") or not url.lower().endswith(".csv"):
        skipped.append((origin, url, "not an asset csv")); return
    if not month: skipped.append((origin, url, "no month in title/filename")); return
    slug = re.sub(r"[^a-z0-9]+", "-", dept.lower()).strip("-") + "-" + month
    if slug in seen: skipped.append((origin, url, "duplicate department-month " + slug)); return
    seen.add(slug); rows.append((slug, dept, month, url, origin))
for line in open(hits, encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"): continue
    dept, title, url = line.split("|", 2)
    add(dept, month_of(title), url, "websearch")
p = os.path.join(leads, "ho_manifest.json")
if os.path.exists(p):
    for x in json.load(open(p, encoding="utf-8")):
        t, u = str(x.get("title", "")), str(x.get("url", ""))
        if u.lower().endswith(".csv") and (t.strip().lower().startswith("home office spending over") or t.strip().lower().startswith("home office:")):
            add("Home Office", month_of(t), u, "github:tompickup23/asylumstats data/raw/ho_spend/_manifest.json")
p = os.path.join(leads, "dft_manifest.csv")
if os.path.exists(p):
    for x in csv.DictReader(open(p, encoding="utf-8")):
        m = x.get("month", "")
        add("DfT", m if re.fullmatch(r"20\d\d-\d\d", m) else None, x.get("publisher_url", ""), "github:PaddyGilliland1/applied-machine-learning-project dft_originals/MANIFEST.csv")
for fn, origin in (("amd.txt", "github:amd/ai-pc-evals knowledgework/build_fixtures.py"), ("dwp_refresh.txt", "github:karankirtisharma/Profitlens scripts/datasets/dwp_refresh.py"),
                   ("fa_sources.toml", "github:Dicklesworthstone/franken_accounting tools/public-data/sources.toml"), ("fa_readme.md", "github:Dicklesworthstone/franken_accounting tools/public-data/README.md")):
    p = os.path.join(leads, fn)
    if not os.path.exists(p): continue
    for u in sorted(set(re.findall(r"https://assets\.publishing\.service\.gov\.uk/media/[0-9a-f]{24}/[A-Za-z0-9_.+\-]+\.csv", open(p, encoding="utf-8", errors="replace").read()))):
        name = u.rsplit("/", 1)[1].lower()
        if "epcs" in name or "over_500" in name or "over-500" in name: dept = None
        elif name.startswith("hmrc_spending_over_25000"): dept = "HMRC"
        elif name.startswith("dwp-spending-over"): dept = "DWP"
        elif name.startswith("dft-spending-25k") or name.startswith("dft-spending-over-25000"): dept = "DfT"
        else: dept = None
        if dept: add(dept, month_of(name), u, origin)
        else: skipped.append((origin, u, "department not identifiable from filename, or not an over-25k ledger"))
rows.sort()
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t"); w.writerow(["slug", "department", "month", "url", "found_via"]); w.writerows(rows)
with open(out + ".skipped", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, delimiter="\t"); w.writerows(skipped)
import collections
c = collections.Counter(r[1] for r in rows)
print(len(rows), "sources;", dict(c)); print(len(skipped), "skipped;", dict(collections.Counter(s[2].split(" ")[0] for s in skipped)))
