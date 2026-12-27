"""Compare the referee with the official result on real systems' patches.
usage: compare_honest.py REFEREE_RESULTS.jsonl PREDICTIONS/index.json
The official result is the one each submission published (report.json in the bucket)."""
import collections, json, sys
idx = json.load(open(sys.argv[2]))["index"]
tab = collections.defaultdict(collections.Counter)
dis = []
for d in map(json.loads, open(sys.argv[1])):
    o = idx.get(d["label"], {}).get(d["task"], {}).get("official_resolved")
    if o is None or d["pass"] is None:
        tab[d["task"]]["no official report or referee error"] += 1
        continue
    key = ("both pass" if o and d["pass"] else "both fail" if not o and not d["pass"]
           else "official resolved, referee fail" if o else "official not resolved, referee PASS")
    tab[d["task"]][key] += 1
    if o != d["pass"]:
        dis.append((d["task"], d["label"], key, d.get("reason_detail"), d.get("positives_ok"), d.get("controls_ok"), d.get("f2p_ok"), d.get("p2p_ok")))
tot = collections.Counter()
for t in sorted(tab):
    print(t, dict(tab[t])); tot.update(tab[t])
print("TOTAL", dict(tot))
for x in dis:
    print("DISAGREE", x)
