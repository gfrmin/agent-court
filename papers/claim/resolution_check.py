"""Check the freshness stream's resolutions against the timestamp each one quotes (read only).

Usage, from any checkout of renavondata/jack:
  python3 resolution_check.py --rev f57906b [--flip SEQ]

A freshness forecast claims that a dataset's public page, fetched after the window, "shows a
last-updated instant at or after" the window's start. Most resolutions quote that instant in
their evidence ("<dataset> last updated <instant> ... against window ..."). For each of those,
this compares the quoted instant with the instant the claim's own words name ("at or after
<instant>"; in 18 later forecasts that differs from the window in the forecast's arguments), and lists the
resolutions whose entered outcome is not the one the quoted instant gives. A resolution whose
evidence quotes no instant (a bare hash) cannot be checked this way and is counted apart.

Counts are printed for the record up to --seq (default 7809, the paper's observation) and after it.
With --flip, it prints log.jsonl to standard output up to SEQ with those outcomes corrected, for
`block_on_log.py` to read in a scratch checkout; such a log no longer verifies, and is for the
sensitivity run only.
"""

import sys, json, re, subprocess, collections, datetime as dt

args = sys.argv[1:]
def opt(name, default=None):
    if name in args:
        i = args.index(name); v = args[i + 1]; del args[i:i + 2]; return v
    return default
REV, SEQ, FLIP = opt("--rev"), int(opt("--seq", "7809")), opt("--flip")
text = (subprocess.run(["git", "show", f"{REV}:log.jsonl"], capture_output=True, check=True).stdout.decode()
        if REV else open("log.jsonl").read())
lines = [l for l in text.splitlines() if l]
log = [json.loads(l) for l in lines]

def instant(s):
    s = s.replace(" ", "T")
    d = dt.datetime.fromisoformat(s[:-1] + "+00:00" if s.endswith("Z") else s)
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)

CLAIMED = re.compile(r"at or after (\d{4}-\d\d-\d\dT[\d:]+Z)")
QUOTED = re.compile(r"last updated (\d{4}-\d\d-\d\d[T ][\d:.]+(?:[+-]\d\d:\d\d|Z)?)")
total, bare, wrong, differ, listed = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter(), []
for seq, e in enumerate(log):
    if e["type"] != "resolution":
        continue
    f = log[e["body"]["forecast"]]["body"]
    a = f.get("args", {})
    if f.get("type") != "world.renavon" or a.get("stream") != "freshness":
        continue
    when = "by" if seq <= SEQ else "after"
    total[when] += 1
    m = QUOTED.search(e["body"].get("evidence", ""))
    if not m:
        bare[when] += 1
        continue
    start = CLAIMED.search(f["claim"]).group(1)
    differ[when] += start != a["window_utc"][0]
    if int(instant(m.group(1)) >= instant(start)) != e["body"]["outcome"]:
        wrong[when, e["body"]["outcome"]] += 1
        listed.append((seq, a["dataset"], m.group(1), start, e["body"]["outcome"]))

if FLIP:
    cut = int(FLIP)
    for seq, line in enumerate(lines[:cut + 1]):
        if any(seq == w[0] for w in listed):
            y = log[seq]["body"]["outcome"]
            new = re.sub(r'("outcome": ?)%d' % y, lambda m: m.group(1) + str(1 - y), line)
            assert json.loads(new)["body"]["outcome"] == 1 - y
            line = new
        print(line)
else:
    for when in ("by", "after"):
        print(f"{when} seq {SEQ}: freshness resolutions {total[when]}; quoting an instant {total[when] - bare[when]}; "
              f"outcome against the quoted instant {wrong[when, 1] + wrong[when, 0]} "
              f"(entered 1: {wrong[when, 1]}; entered 0: {wrong[when, 0]}); "
              f"claims naming another instant than their arguments' window: {differ[when]}")
    for row in listed:
        print(*row)
