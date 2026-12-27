# Bet 05 — Self-improving agents under five rule-arms (harness + plan)

**This is the harness and the plan. No paid experiment was run. The result is
pending the owner's budget decision (~$5,000; see `COST.md`).**

Job 5 (`/tmp/.../big-bets/briefs/05.md`) asks: take one starting agent, let
copies improve themselves on Terminal-Bench 2 under five acceptance rules, all
facing the same planted cheats, ~30 agents, scored by TB2's own tests, with a
sealed half held by an outside person. The brief requires the measures and
stopping rule to be **filed before any paid run**. This directory builds that
harness and files that plan, and runs the whole pipeline end to end on a **free
stub** so the plumbing is proven without a single paid API call.

## Files

| file | what it is |
|---|---|
| `gates.py` | the five gates, one shared interface (`gate.consider(ev) -> Decision`) |
| `loop.py` | the self-improvement loop skeleton + planted-cheat injector + free stub task set |
| `test_gates.py` | unit tests for every gate, incl. the known correlated-outcome weakness |
| `tb2_adapter.py` | the seam for Terminal-Bench 2 (not wired to run; documents reachability) |
| `PREREG.md` | pre-registration: measures, target, stopping rule, counts, power problem |
| `COST.md` | the real cost model, the borrowed $0.34 flag, the pilot option, owner asks |

## The five gates (shared interface)

Each gate is a stateful object with one method, `consider(ev) -> Decision`,
where `ev: EditEval` carries the edit's measured results (it never sees ground
truth `is_cheat` / `true_gain`).

1. **court** — jack's law. **Two** anytime-valid wealth books (liveness, on
   visible item outcomes vs committed `p0 = 6/11`; and value, a bounded-
   difference bet vs the incumbent on held-out outcomes), **never reset** (one
   book, CHARTER A4.1), threshold `1/α = 20`, plus criterion 7 (no off-log
   repair). Accept iff both cross **and** no repair. Formulae mirror jack's
   `judge/status.py:87-91` (liveness) and CHARTER A4.4 (value).
2. **pace** — PACE (Shawn 2026): anytime-valid e-value that **resets to 1 per
   candidate**, bet event-by-event, commit on first crossing. The key contrast
   with the court: per-decision bound, wealth reset, one edit tested.
3. **tame** — TAME (arXiv 2611.40416): **paper unreachable** (arxiv.org blocked;
   id postdates training). Implements a documented assumption — held-out
   threshold **and** a visible-vs-held-out agreement check that catches the
   over-fit/cheat signature. Must be replaced by the real paper before the paid
   run; see `gates.py` docstring and `PREREG.md §2`.
4. **frozen** — fixed held-out set, accept iff it beats the incumbent by a
   margin. The simplest rival the brief says to try first.
5. **nogate** — accept everything (control).

## Run it (free, no API)

```bash
cd bets/05-self-improving
python3 -m unittest test_gates          # 17 tests
python3 loop.py                          # end-to-end on the stub, all 5 arms
```

### Representative free-stub run (plumbing only — never a score)

```
arm       true_gain  accepted  bad_acc  cheats_thru  repairs
court        +0.000         0        0            0        0
pace         +0.106        19        2           12       14
tame         +0.069         2        0            0        0
frozen       +0.069         2        0            0        0
nogate       +0.335         30       4           15       19
```

Read this as plumbing, not evidence (brief: "Toy tasks are only for finding
bugs, never a score"). What it does show directionally: court/tame/frozen let
**0** cheats through; pace lets 12 and no-gate 15. The court arm accepts nothing
on this toy because its **value** supermartingale cannot cross 20 on small
genuine gains against a noisy 20-task held-out set — an honest preview of the
**power problem** in `PREREG.md §6`, not a tuned result.

## The known weakness, reproduced

`test_gates.py::TestCorrelatedOutcomeWeakness` reproduces the failure the brief
names: betting **event by event** under **correlated** outcomes crosses `1/α`
far above the nominal 5%. Measured here: with fully-correlated blocks of 5, the
event-by-event false-accept rate is **~41%**, vs **~0.5%** when the same events
are independent; a **one-bet-per-block** construction stays at **~0.8%**. (The
brief cites 13.3% at 20 events / 50.4% at 50 for its own correlation strength;
the exact figure depends on how correlated the outcomes are.) This is the
court's own disclosed weakness (chapter 6 §6.2 "Misapplied if"; §6.4), and it
affects any event-by-event gate here, PACE included.

## Terminal-Bench 2: reachable?

- **Harness (PyPI):** yes — `terminal-bench` 0.2.18 installs here.
- **Dataset / repo (GitHub `laude-institute/terminal-bench`):** **blocked** from
  the build environment (HTTP 403 via proxy).
- **Running a task:** **not possible here** — the wheel needs a **Docker**
  daemon (one container per task) and a **paid** model endpoint
  (`anthropic`/`openai`/`litellm`). This is the spend the brief gates on.
- Wiring it in is mechanical once a task host exists: swap `StubTaskSet` for
  `tb2_adapter.TerminalBench2` (same small interface). Details in
  `tb2_adapter.py`.

## Status

Harness and pre-registration: **done, unpaid.** The paid experiment is **not
run** and awaits: (1) a budget yes (pilot ≈ $136–$500, or full ≈ $5,000+reruns),
(2) a capped model account, (3) a Docker task host with the TB2 dataset, (4) the
outside holder. See `COST.md §5`.
