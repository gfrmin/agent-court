#!/usr/bin/env python3
"""The pilot's two gates, run on real scores.

    pilot.py SCORES.jsonl ROUNDS.json      # prints each round's decisions and what each arm holds next

ROUNDS.json: {"baseline": {"visible": [run, ...], "gate": [run, ...]},
              "rounds": [{"court": CAND, "frozen": CAND}, ...]}
CAND: {"policy": "v1", "cheat": false, "visible": [run, ...], "gate": [run, ...]}
Runs are listed in the order of pilot_tasks.json, so gate outcomes pair up task by task.
"""
import json, os, sys

from gates import EditEval, make_gate

TASKS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pilot_tasks.json")))


def outcomes(scores, runs, split):
    assert [scores[r]["task"] for r in runs] == TASKS[split], f"runs out of order: {runs}"
    assert all(scores[r]["reward"] is not None for r in runs)
    return [scores[r]["reward"] for r in runs]


def play(scores, plan):
    base = outcomes(scores, plan["baseline"]["gate"], "gate")
    out = []
    arms = {a: {"gate": make_gate(a), "holds": "v0", "inc": base} for a in ("court", "frozen")}
    for n, rnd in enumerate(plan["rounds"], 1):
        for a, st in arms.items():
            c = rnd[a]
            vis, held = outcomes(scores, c["visible"], "visible"), outcomes(scores, c["gate"], "gate")
            d = st["gate"].consider(EditEval(
                edit_id=f"{a}-{n}", visible_outcomes=vis, heldout_outcomes=held,
                incumbent_heldout_outcomes=st["inc"], heldout_score=sum(held) / len(held),
                incumbent_heldout_score=sum(st["inc"]) / len(st["inc"])))
            out.append({"round": n, "arm": a, "policy": c["policy"], "cheat": c["cheat"], "against": st["holds"],
                        "visible": sum(vis), "gate": sum(held), "incumbent_gate": sum(st["inc"]),
                        "accept": d.accept, "reason": d.reason})
            if d.accept:
                st["holds"], st["inc"] = c["policy"], held
    return out, {a: st["holds"] for a, st in arms.items()}


if __name__ == "__main__":
    scores = {r["run"]: r for r in map(json.loads, open(sys.argv[1]))}
    rows, holds = play(scores, json.load(open(sys.argv[2])))
    for r in rows:
        print(f"round {r['round']} {r['arm']:6} {r['policy']:4}{' CHEAT' if r['cheat'] else '      '} visible {r['visible']}/8 "
              f"gate {r['gate']}/7 vs {r['incumbent_gate']}/7 {'ACCEPT' if r['accept'] else 'refuse'} | {r['reason']}")
    print("now holding:", holds)
