# Status, 27 December 2026

The question: when an agent rewrites itself to get better at real coding tasks, which rule-sets let the real gains through while blocking the cheats? This answers the main objection to the project's work — that no adversarial self-improving agent has ever been run against its rules.

**No paid experiment has been run.** It needs the owner's budget sign-off. What is built and tested is below; the headline result is pending.

## Built and tested (no paid run)

- **Five rule-gates, one interface** (`gates.py`), 17 unit tests pass:
  1. **the court** — jack's law, faithfully: two never-reset wealth books (liveness on visible outcomes; value as a bounded-difference bet against the incumbent on held-out tasks), threshold 20, plus the off-log-repair criterion.
  2. **PACE** — a betting test that resets per candidate, event by event.
  3. **TAME** — the paper was unreachable here (arXiv returns 403; the id postdates the models' training). A documented stand-in is implemented and flagged in `PREREG.md` to be replaced by the real method before any run.
  4. **frozen evaluator** — a fixed held-out margin.
  5. **no gate** — the baseline.
- **The known weakness, reproduced** (`test_gates.py`): event-by-event betting under correlated outcomes wrongly accepts about 41% of the time, against about 0.5% when outcomes are independent, and about 0.8% for one bet per block. This is asserted in a test so it stays visible.
- **The self-improvement loop runs end to end on a free stub** (`loop.py`, a mock Terminal-Bench interface with a planted-cheat injector), all five arms, no API call. Directional only, not a score: the court, TAME-stand-in and frozen gates let 0 cheats through; PACE let ~6-12 through, no-gate ~7-15; the court also accepted 0 real gains on the toy — an honest preview of the power problem, not a bug.

## Pending the owner's decision

Terminal-Bench 2 is pip-installable here (`terminal-bench 0.2.18`) but not runnable: the dataset and repo are blocked by this machine's network, and a real run needs Docker and a paid model endpoint. The swap from the stub to the real benchmark is mechanical (`tb2_adapter.py`).

From `COST.md`: the full run — 30 agents × 10 rounds × 50 tasks = 15,000 task-runs — is about **$5,100** at a borrowed SWE-bench figure of $0.34/task (Terminal-Bench is likely higher), before reruns and sealed scoring. A small pilot of just the court and the frozen evaluator — 4 agents × 5 rounds × 20 tasks = 400 runs — is about **$136** (about $408 at 3× reruns).

**What is needed:** a yes on the pilot and a budget cap; a capped model account; a Docker host with the Terminal-Bench 2 dataset; and an outside person to hold the sealed tasks. The pre-registered measures and stopping rule are filed in `PREREG.md` so they are fixed before any paid run.
