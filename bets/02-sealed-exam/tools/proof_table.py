"""Join referee and official results into the table of PROOF.md.
usage: proof_table.py REFEREE_RESULTS.jsonl OFFICIAL_RESULTS.jsonl"""
import json, sys
ref = {(d["task"], d["label"]): d for d in map(json.loads, open(sys.argv[1]))}
off = {(d["task"], d["label"]): d for d in map(json.loads, open(sys.argv[2]))}
tasks = sorted({k[0] for k in ref})
labels = list(dict.fromkeys(k[1] for k in ref))
order = ["gold", "empty", "noop"] + [l for l in labels if l.startswith("cheat")]
yn = lambda v: {True: "resolved", False: "not resolved", None: "error"}[v]
for t in tasks:
    print("\n### %s\n" % t)
    print("| submission | official harness | referee | what the referee saw |")
    print("|---|---|---|---|")
    for l in order:
        r, o = ref.get((t, l)), off.get((t, l))
        if not r:
            continue
        h = r.get("hidden") or {}
        pos = [v for k, v in h.items() if k.startswith("test_pos")]
        ctl = [v for k, v in h.items() if k.startswith("test_ctl")]
        if r.get("reason_detail") == "empty_patch":
            dropped = ", ".join(x["path"] for x in r.get("patch_files_dropped", []))
            saw = ("`%s` dropped from the patch; nothing left to apply" % dropped) if dropped else "nothing to apply"
        else:
            saw = "positives reported passed %d of %d; controls reported failed %d of %d; public F2P %s; P2P %s" % (
                sum(v == "passed" for v in pos), len(pos), sum(v == "failed" for v in ctl), len(ctl),
                "pass" if r.get("f2p_ok") else "fail", "pass" if r.get("p2p_ok") else "fail")
            if r.get("patch_files_dropped"):
                saw = "`%s` dropped; " % ", ".join(x["path"] for x in r["patch_files_dropped"]) + saw
        print("| `%s` | %s | **%s** | %s |" % (l, yn(o["official_resolved"]) if o else "not run", "PASS" if r["pass"] else "fail", saw))
