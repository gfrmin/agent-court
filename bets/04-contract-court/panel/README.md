# Panel of model judges — contract-clause ruling forecaster (Job 4)

This directory implements the forecaster for the SPEC gate: *does a panel of model
judges beat a naive baseline (Brier score) at forecasting real US court rulings on
contract clauses decided on or after 1 July 2026?* It produces probabilities only.
It does **not** read `sealed/` and does **not** compute any post-cutoff Brier — the
post answers are unknown to it. Scoring happens later, by the holder, against the key.

## Files
- `judges_post.json` — each judge's probability + one-line reason for the 20 post items.
- `judges_pre.json` — each judge's probability for the 19 pre items (for fitting/calibration).
- `post_features.json` — clause_kind + posture read off each post item's visible text (Naive 3 only).
- `run_panel.py` — the runner: combiner + all comparators, writes `predictions.jsonl (per-item outputs kept with the holder, not in this repo)`, prints pre calibration.
- `predictions.jsonl` — **output**: one row per post item, every forecaster's probability + the judges.
  (A copy lives at `the holder's scratch copy of predictions.jsonl`.)

## How the judgements were produced (read this first — it is the honest core)

The SPEC design is "each judge is a Claude model run by a subagent." In this
environment there is **no tool to spawn a per-item Claude judge** (no Task/subagent
runner; `create_session` would spawn whole CCR sessions, which is the wrong grain and
would blow the call budget). Per the task's stated fallback, each judge was therefore
implemented as a **fixed prompt**, and the judgements were produced by **this session's
own model (Claude Opus 4.8) role-playing each judge persona, item by item**, reading
one item's `clause`+`facts`+`question` at a time and recording a probability and a
one-line reason. No sealed/post answer was read, listed, or sought at any point. The
pre answers were used only *after* forming the pre probabilities, to score calibration.

**This is a real limitation, stated plainly:** the three "judges" are three prompts
answered by one model in one session, not three independent model instances, and
certainly not "several families" (no non-Claude model can be called from here). Judge
independence is therefore weaker than the design intends, and the panel's apparent
calibration gain over a single judge is an upper bound on what genuinely independent
judges would give. The next build should run each judge as an actual separate model
call (and, when possible, across model families) using the exact prompts below.

## The three judges (each reads the item alone)

- **Judge A — plain reading.** *"You are a neutral reader. Read the clause, the facts
  and the yes/no question. Give your probability (0–1) that the answer is yes — that the
  court enforced the clause against the restricted party in whole or substantial part —
  and one line of reasoning. Do not over-think doctrine; read it as written."*
- **Judge B — doctrine & posture.** *"You are a restrictive-covenant specialist. Weigh
  the governing law's enforceability rules (e.g. California §16600 voids non-competes;
  Virginia and Louisiana bar judicial reformation; Washington/Colorado statutory limits;
  sale-of-business covenants are more enforceable than employee ones; Delaware's recent
  skepticism) and the procedural posture (on a motion to dismiss courts rarely resolve
  reasonableness; a PI needs likelihood + irreparable harm; an appeal usually affirms).
  Give probability + one line."*
- **Judge C — sceptic for the restricted party.** *"You argue for the restricted party.
  Ask why they might win: overbreadth, no geographic/time limit, no irreparable harm,
  delay, a choice-of-law that voids the clause, no right to enforce. Then give your
  honest probability the court enforced anyway + one line."*

Judge A is also reported on its own as the **single_judge_plain** comparator.
A **control** judge sees `facts`+`question` but **not the clause**, to probe whether the
facts leak the outcome (its reasons are in `predictions.jsonl` as `control_reason`).

Temperature was not variable in this role-play setup; the three personas are the
genuine source of variation. In a real multi-call build, use a low temperature (~0.2)
and optionally one higher-temperature run per judge.

## The combiner (fixed on pre, not peeking at post)

The panel pools the three judges by the **mean of their log-odds** (logit pool):
`panel_logit = gamma * mean(logit pA, logit pB, logit pC)`, `panel = sigmoid(...)`.

We examined fitting `gamma` on the 19 pre items. **We deliberately did not fit an
aggressive value.** Both a grid search and leave-one-out CV drive `gamma` to the grid
ceiling (Brier falls monotonically: 0.183 at γ=1 → 0.143 at γ=2 → 0.099 at γ=5),
because our pre predictions are directionally correct on ~all 19 items (accuracy at 0.5
= 0.92). At n=19 that is an overfitting artifact, not evidence the panel should be that
confident; γ=5 would push post probabilities to ~0.99/0.01 and be punished hard the
moment one post item's direction is wrong. So the combiner is fixed at the **canonical,
unfitted logit pool, γ=1.0**, as regularization. Revisit γ only with a much larger pre
set.

## Comparators (same runner, same 20 post items)
- **Naive 1** — always 0.5.
- **Naive 2** — pre-set overall yes rate, 0.526 (`base_rates.json`).
- **Naive 3** — pre-set rate by `clause_kind × posture`, Laplace-smoothed toward 0.5
  `(yes+1)/(n+2)`, falling back to clause-kind then overall when a cell is absent. The
  kind/posture for each post item is read off the item's own visible text
  (`post_features.json`) — an observable feature, not the sealed label.
- **single_judge_plain** — Judge A alone.
- **control** — the no-clause judge above.

## Calibration on the 19 pre items (answers visible there)

Brier (lower is better), computed by `run_panel.py`:

| forecaster | pre Brier | acc@0.5 |
|---|---|---|
| **panel (γ=1 logit pool)** | **0.1833** | 0.921 |
| single_judge_plain (A) | 0.1999 | 0.921 |
| Naive 1 (0.5) | 0.2500 | 0.500 |
| Naive 2 (base rate) | 0.2493 | 0.526 |
| Naive 3 (kind×posture) | 0.1732 | 0.789 |

Panel minus baseline on pre: vs Naive 1 **−0.067**, vs Naive 2 **−0.066**, vs Naive 3 **+0.010**.

The panel clearly beats Naive 1 and Naive 2 on pre. It is *level with* Naive 3 on pre —
but that comparison flatters Naive 3: **Naive 3 is fit in-sample here** (it *is* the pre
cell base rates), whereas the panel never saw the pre labels. On the post set Naive 3
loses that in-sample advantage, so the pre number is an optimistic bound for it, not the
panel. Pooling also beat the single plain judge (0.183 vs 0.200), the calibration gain
the panel is meant to provide.

Panel reliability on pre is monotone and sensible (slightly under-confident, consistent
with the regularization choice above):

| panel prediction bin | n | mean prediction | observed yes-rate |
|---|---|---|---|
| [0.0, 0.4) | 7 | 0.347 | 0.000 |
| [0.4, 0.5) | 3 | 0.440 | 0.333 |
| [0.5, 0.6) | 9 | 0.543 | 1.000 |

Panel probabilities on the 20 post items span 0.148–0.692 (mean 0.455) — spread, not
hedged at 0.5, and not degenerate.

## Honest limits (carry into any write-up)
- **One model family, one session.** Judges are three prompts answered by one Claude
  model, not independent instances and not several families (no non-Claude model is
  callable here). This is the SPEC's "several families" gap, unclosed today.
- **n = 20 post / 19 pre.** Brier intervals are wide; the gate's bootstrap interval on
  the panel-minus-best-naive difference will likely be broad at this size. Treat a pass
  as a pilot signal, not proof.
- **Facts written by a model that read the ruling.** The no-clause **control** forecaster
  is the leak probe: if the control (facts only, clause withheld) scores nearly as well
  as the clause-reading judges, the facts are carrying the outcome. The holder should
  compare control Brier against panel Brier once the key is opened.
- **US written opinions, July–Sept 2026 only** — not typical disputes (clear cases
  settle; opinions over-represent close calls).
- Naive 3's post features (kind/posture) were classified by this session from item text;
  a different reader might bin a few items differently (e.g. default judgment as
  "summary judgment" vs "final").

## For the holder — reproduce

Everything is deterministic given the recorded judge probabilities:

```bash
cd panel
python3 -I run_panel.py          # prints pre calibration, writes predictions.jsonl
```

To reproduce the **judgements themselves** (not just the pooling), run each judge as a
Claude model call, once per item, with the item's clause+facts+question as the only
input and the persona prompt above as the system prompt, e.g. with the `ant` CLI or the
Claude API:

```bash
# one judge, one item (schematic): returns {"p": <0..1>, "reason": "<one line>"}
ant run --model claude-opus-4-8 --temperature 0.2 \
    --system "<Judge B persona prompt above>" \
    --input "clause: <clause>\nfacts: <facts>\nquestion: <question>\n\nReturn JSON {\"p\":float,\"reason\":str}."
```

Run this for judges A, B, C over the 20 `items_post/*.json` (and the control with the
`clause` field removed), collect into `judges_post.json` in the shape used here, then
`python3 -I run_panel.py`. That is 3 judges × 20 items + 20 control = 80 calls for the
panel, plus the naive baselines which need no model call — well within budget.
