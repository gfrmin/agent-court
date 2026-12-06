#!/usr/bin/env python3
"""Regenerate data/counsel-forecasts.md from jack's log at a commit.

    python3 tools/counsel_forecasts.py --jack <clone> --commit <hash> [--note TEXT] > data/counsel-forecasts.md

The log is read with `git -C <clone> show <commit>:log.jsonl`; no worktree is made.
Every function but `read_log`, `commit_instant` and `main` is pure.
"""
import argparse
import json
import math
import subprocess
from datetime import datetime, timezone

PARTIES = ("counsel", "guy")
CLAIM_WIDTH = 80


def git_out(jack, *args):
    return subprocess.run(["git", "-C", jack, *args], capture_output=True, text=True, check=True).stdout


def read_log(jack, commit):
    return [json.loads(line) for line in git_out(jack, "show", f"{commit}:log.jsonl").splitlines() if line.strip()]


def commit_instant(jack, commit):
    stamp = int(git_out(jack, "show", "-s", "--format=%ct", commit).strip())
    return datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def first_resolutions(entries):
    """forecast seq -> (outcome, resolver principal) of the first resolution naming it."""
    def fold(acc, e):
        f = e["body"].get("forecast")
        return acc if e["type"] != "resolution" or f in acc else {**acc, f: (e["body"]["outcome"], e["proposer"])}
    return fold_all(fold, entries, {})


def fold_all(f, xs, acc):
    for x in xs:
        acc = f(acc, x)
    return acc


def loss(p_mille, outcome):
    return -math.log((p_mille if outcome else 1000 - p_mille) / 1000)


def row(e, resolutions):
    b = e["body"]
    claim = " ".join(b["claim"].split())[:CLAIM_WIDTH].replace("|", "\\|")
    kind = b["type"] if isinstance(b.get("type"), str) else "free"
    y, by = resolutions.get(e["seq"], (None, None))
    cells = [str(e["seq"]), kind, claim, str(b["p"]), b["resolves_by"],
             "" if y is None else str(y), "" if y is None else f"{loss(b['p'], y):.3f}", by or ""]
    return {"cells": cells, "loss": None if y is None else loss(b["p"], y)}


def section(party, entries, resolutions):
    rows = [row(e, resolutions) for e in entries if e["type"] == "forecast" and e["proposer"] == party]
    losses = [r["loss"] for r in rows if r["loss"] is not None]
    total = sum(losses)
    mean = f"{total / len(losses):.3f}" if losses else "n/a"
    head = f"## {party}: {len(losses)} resolved, total log-loss {total:.3f}, mean {mean}"
    table = ["| seq | type | claim | p‰ | resolves_by | Y | loss | resolved by |",
             "|---|---|---|---:|---|---:|---:|---|"]
    return [head, "", *table, *("| " + " | ".join(r["cells"]) + " |" for r in rows)]


def header(commit, instant, note):
    return ("# Counsel's and the sovereign's forecasts on jack's ledger, scored\n\n"
            f"*The author's recomputation from `log.jsonl` at `{commit}` ({instant}): every `forecast` by principal "
            "`counsel` or `guy`, its per-mille `p`, the outcome of its first `resolution` and the log-loss −ln p(Y). "
            "Unresolved forecasts carry no loss. This table is recomputed, never copied from counsel's reports; "
            "`jack score` at the same commit gives the per-type means." + (f" {note}" if note else "") + "*\n")


def render(entries, commit, instant, note=""):
    resolutions = first_resolutions(entries)
    sections = [line for party in PARTIES for line in (*section(party, entries, resolutions), "")]
    return "\n".join([header(commit, instant, note), *sections]) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jack", required=True, help="path to a clone of jack")
    ap.add_argument("--commit", required=True)
    ap.add_argument("--note", default="", help="one sentence appended to the header")
    a = ap.parse_args(argv)
    print(render(read_log(a.jack, a.commit), a.commit, commit_instant(a.jack, a.commit), a.note), end="")


if __name__ == "__main__":
    main()
