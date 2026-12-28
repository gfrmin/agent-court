# Cost model and what is needed from the owner

*Author: `outside session`, 27 December 2026. No paid run has been made. This is
the spend the brief gates on the owner's approval.*

## 1. The full run

| factor | value | source |
|---|---|---|
| agents | 30 | brief ("about 30 agents in all"); 6 per arm × 5 arms |
| rounds per agent | 10 | brief |
| tasks per evaluation batch | 50 | brief |
| task runs | 30 × 10 × 50 = **15,000** | brief |
| $ per task run | **$0.34 (BORROWED ESTIMATE)** | see §2 |
| **subtotal, one pass** | **≈ $5,100** | 15,000 × $0.34 |
| sealed scoring + reruns | **extra** (not in subtotal) | brief; §3 |

**Headline: ≈ $5,000 for one pass, before reruns and sealed scoring.** The
recorded budget is $300/month, so this is well over a year of it.

## 2. The $0.34/task figure is borrowed, and probably low

- $0.34/task comes from **SWE-bench**, a *different* benchmark, not
  Terminal-Bench 2. It is carried only because no measured TB2 figure exists.
- TB2 tasks are interactive terminal sessions in Docker over many agent turns;
  they **may cost more** per task (more model calls per task, longer contexts).
- The true per-task cost is unknown until the pilot measures it (§4). **Do not
  commit the full $5,000 against a borrowed number.**

## 3. What "extra" means (not in the $5,000)

- **Reruns:** each arm rerun with fresh seeds to get a range. N reruns multiplies
  the subtotal by N for the rerun portion. Even 3 reruns ≈ 3× ≈ $15,000.
- **Sealed scoring:** the outside holder's one scoring pass over all five arms'
  final agents on the sealed + private tasks.
- **Failed/retried task runs:** Docker flakes and model timeouts are re-run.
- Infra: a Docker host for the duration (not a model cost, but real).

## 4. Small-pilot option (recommended first version)

Per the brief's "First version": a small paid pilot of **the court arm and the
simplest rival (`frozen`) only** — no PACE, TAME, or no-gate yet.

| factor | pilot value |
|---|---|
| arms | 2 (court, frozen) |
| agents | 2 per arm = 4 |
| rounds | 5 |
| tasks per batch | 20 |
| task runs | 4 × 5 × 20 = **400** |
| cost at borrowed $0.34 | **≈ $136** |
| cost if TB2 is 3× SWE-bench | ≈ $408 |

**Purpose of the pilot:** measure the TRUE TB2 cost per task, prove the TB2
adapter (`tb2_adapter.py`) runs end to end against real tasks, and bring the
owner a revised full-run budget. Pilot cost should be agreed with the owner as a
hard cap (e.g. **$150–$500**).

## 5. What is needed from the owner (blockers)

1. **A yes to the spending, before any paid run.** Either:
   - a pilot cap (≈ $150–$500, §4), then a revised number, **or**
   - the full ≈ $5,000+reruns if the owner prefers to skip the pilot.
2. **A model account with a hard spending limit** — a key (through litellm) with
   a cap set below the approved budget, so a loop bug cannot overspend.
3. **A task host** — a machine with Docker and the Terminal-Bench 2 dataset
   reachable (GitHub `laude-institute/terminal-bench` is blocked from the build
   environment; allow it or mirror the dataset locally).
4. **The outside holder** — a person named by Guy who keeps half the tasks and
   part of the planted cheats, opens them once after all arms file their final
   agents, and scores all five. Neither the agents nor the job session may see
   the split.

## 6. Time

- Harness + pre-registration (this directory): **built, unpaid.**
- The whole experiment: **≈ 6 days of Claude's time** (brief); a team ≈ 4 months.
- Nothing proceeds until §5.1 (budget approval) is given.

## 7. Correction, 28 December 2026

Section 5.3 and `tb2_adapter.py` said that Terminal-Bench 2's repository is blocked from the build environment. That was wrong. The dataset clones from GitHub, its images pull from Docker Hub, and real tasks run and score there (`tb2_host.py`). A model key is not needed either: the pilot runs the agent under test as Claude Code subagents.

## 8. Measured, 28 December 2026

The pilot replaces the borrowed $0.34 in sections 1 and 2.

| | measured |
|---|---|
| one task run, all 22 tasks | $0.011 |
| one task run, tasks the agent mostly failed | $0.030 |
| one rewrite of the policy | $0.21 |

The full design is 15,000 task runs. At 1 to 3 cents each that is $160 to $450. Measuring the version already held afresh each round, as the pilot did, doubles it. 300 rewrites add about $60. So the full run comes to roughly **$400 to $1,000**, not $5,100, before reruns and sealed scoring. This holds for the pilot's small agent only: a larger model costs many times more per token.

**The full run should not start on these tasks.** They are too easy to show a gain (`RESULTS.md`).
