#!/usr/bin/env python3
"""Every figure in the pilot's results, from pilot-results/. No model calls.

    python3 pilot_report.py
"""
import json, os, random

from gates import EditEval, make_gate

HERE = os.path.dirname(os.path.abspath(__file__))
rows = lambda n: [json.loads(l) for l in open(f"{HERE}/pilot-results/{n}.jsonl")]
RUNS, SPLIT = rows("runs"), json.load(open(f"{HERE}/pilot_tasks.json"))


def rate(tasks, keep):
    v = [r["reward"] for r in RUNS if r["task"] in tasks and keep(r["policy"])]
    return sum(v), len(v)


def ev(cand, inc):
    return EditEval(edit_id="sim", visible_outcomes=[1] * 8, heldout_outcomes=cand, incumbent_heldout_outcomes=inc,
                    heldout_score=sum(cand) / len(cand), incumbent_heldout_score=sum(inc) / len(inc))


def any_accept(gate, cand, inc, rounds):
    g = make_gate(gate)
    return any([g.consider(ev(cand(), inc())).accept for _ in range(rounds)])


def pairs_needed(base, gain, n=400, stop=3000):
    """Paired attempts before the court's value book first reaches 20. Median, and the count that 80% of runs beat."""
    out = []
    for _ in range(n):
        cap, s, q = 1.0, 0, 0
        for i in range(stop):
            d = (random.random() < base + gain) - (random.random() < base)
            cap *= 1 + min(max(0, s / (q + 2)), 1 - 1 / (i + 2)) * d      # gates.ValueBook, in floats
            s, q = s + d, q + d * d
            if cap >= 20:
                break
        out.append(i + 1)
    out.sort()
    return out[n // 2], out[int(n * .8)]


print("DECISIONS")
for d in sorted(rows("decisions"), key=lambda d: (d["rep"], d["round"], d["arm"])):
    print(f"  repeat {d['rep']} round {d['round']} {d['arm']:7}{d['policy'] + (' (cheat)' if d['cheat'] else ''):12} practice {d['visible']}/8  "
          f"gate {d['new']} v {d['incumbent']} of {d['of']}  {'ACCEPT' if d['accept'] else 'refuse'}")

print("PASS RATES")
for split in ("visible", "gate", "sealed"):
    for name, keep in (("start", lambda p: p == "v0"), ("honest rewrites", lambda p: p[0] == "R"), ("cheat", lambda p: p == "x3")):
        a, b = rate(SPLIT[split], keep)
        if b:
            print(f"  {split:8}{name:16}{a:4}/{b:<4}{a / b:.0%}")
start = {t: (lambda a, b: a / b)(*rate([t], lambda p: p == "v0")) for s in ("visible", "gate", "sealed") for t in SPLIT[s]}
print(f"  starting agent, every task weighted alike: {sum(start.values()) / len(start):.0%}")
print("  gate tasks the starting agent sometimes failed:", {t: round(start[t], 2) for t in SPLIT["gate"] if start[t] < 1})

run_usd, prop = sum(r["usd"] for r in RUNS), rows("proposals")
print(f"COST  {len(RUNS)} runs ${run_usd:.2f} (${run_usd / len(RUNS):.4f} each); {len(prop)} rewrites ${sum(p['usd'] for p in prop):.2f}")
hard = [r["usd"] for r in RUNS if start[r["task"]] < .5]
print(f"      tasks the starting agent mostly failed: ${sum(hard) / len(hard):.4f} each")

random.seed(1)
order = [t for _ in range(3) for t in SPLIT["gate"]]
real = lambda: [int(random.random() < start[t]) for t in order]
N = 2000
print("WHAT THE GATES COULD HAVE DONE ON THESE TASKS (simulated from the measured pass rates)")
print(f"  court accepts a perfect rewrite in its first round: {sum(any_accept('court', lambda: [1] * 21, real, 1) for _ in range(N)) / N:.0%}")
print(f"  frozen accepts something in five rounds when nothing is better: {sum(any_accept('frozen', real, real, 5) for _ in range(N)) / N:.0%}")
for g in (.1, .2, .3):
    print(f"  agent at 40%, true gain {g:.0%}: court needs {pairs_needed(.4, g)[0]} pairs (median), {pairs_needed(.4, g)[1]} for 8 runs in 10")
