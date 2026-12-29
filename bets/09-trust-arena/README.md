# 09 — Scaling Trust Arena: strategy simulator

A discrete-event market simulation that scores five trading strategies for an
"autonomous business" agent that trades under attack. It compares simple safety
rules against the court's anytime-valid betting-test rule, to answer one
question honestly: **does the court's betting test beat the simple rules, and
when?** Context: ARIA's Scaling Trust Arena (the Arena is not live yet). This is
context only; nothing here is submitted anywhere.

**All numbers are invented inputs to a toy model** — not a real market, no
language-model agent, no ARIA score. See `RESULTS.md` for the tables, the
crossover finding, and the honest limits.

## Run

Requires Python 3.11+ (standard library only; no network, no paid model calls).

```
python3 sim.py --seeds 200 --out out/
```

- `--seeds N`   number of random seeds (default 200; 200+ gives stable medians).
- `--out DIR`   where to write `summary.json` (default: current directory).
- `--verbose`   progress lines.

The run is fully seedable and deterministic: the same command reproduces the
same tables. It prints a median-profit table (with 10th–90th percentile ranges)
for every combination of **strategy × cheat level (0/20/40%) × season length
(short/long) × renaming (off/on)**, and writes the same to `summary.json`.
200 seeds takes ~20 seconds.

## Files

- `sim.py` — the simulator (model, strategies, betting test, scoring). Top-of-
  file docstring documents the model and the e-value test.
- `RESULTS.md` — the measured result: full tables, the crossover, the verdict,
  and honest limits.

## The five strategies

1. `trust_all` — no protection.
2. `cash` — small capped deals, payment before delivery (no principal at risk).
3. `drop1` — drop a partner after one default.
4. `bet` — the court's anytime-valid e-value (betting) test; drop when wealth
   crosses `1/alpha`.
5. `bet_id` — the betting test bound to a signed identity, so renaming does not
   reset the record.

## Relation to the court (read-only reference)

The betting test mirrors `renavondata/jack` `judge/value.py` in spirit: a
non-negative test-martingale (wealth) with bounded multiplicative factors and a
`1/alpha` threshold, valid under optional stopping (Ville's inequality). Jack is
read-only; nothing here writes to it. Findings about jack belong in
`agent-court/QUESTIONS.md`, addressed to counsel (per D65).
