#!/usr/bin/env python3
"""Discrete-event market simulation for ARIA's Scaling Trust Arena (job 9).

An "autonomous business" agent trades with partners while some partners cheat.
We score five trading strategies head-to-head on PROFIT, over cheat levels and
season lengths, with and without cheats-who-rename.

ALL numbers here are INVENTED INPUTS to a toy model. They find which rule
dominates and WHEN; they are NOT a real-world forecast and NOT an Arena score.
There are no language-model calls and no real market.

The five strategies
-------------------
1. trust_all  : accept every deal at full size, no protection.
2. cash       : small capped deals, payment-before-delivery (no principal at
                risk), so a cheat can never steal; margin only on the cap.
3. drop1      : accept full size, but drop a partner forever after one default.
4. bet        : the court's anytime-valid e-value (betting) test on each
                partner's record; drop when wealth crosses 1/alpha.
5. bet_id     : the betting test keyed to a partner's SIGNED identity, so
                renaming does not reset the record (the court's intended edge
                against name-changers).

The betting test (mirrors renavondata/jack judge/value.py in spirit)
--------------------------------------------------------------------
Null H0: this partner is acceptable, i.e. its default rate <= P0.
Each deal outcome is a bet. Wealth W starts at 1 and is multiplied by a bounded
likelihood-ratio factor: on a default (bad outcome) by P1/P0, on a clean deal
by (1-P1)/(1-P0), for a fixed simple alternative rate P1>P0. Under H0, W is a
non-negative supermartingale (E[W]<=1), so by Ville's inequality
P(ever W>=1/alpha) <= alpha. We drop the partner the first time W>=1/alpha.
This is anytime-valid: we may peek after every deal without inflating error.

Run:  python3 sim.py --seeds 200 --out <dir>
"""
import argparse
import hashlib
import json
import math
import os
import random
import statistics

# ---- invented model constants (toy; not calibrated to any real market) ----
N_PARTNERS = 80
MARGIN = 0.25            # gross margin on a completed deal
GLITCH_PROB = 0.005      # honest logistics failure rate (noise), any partner
GLITCH_LOSS = 0.20       # fraction of deal size lost on a glitch
CAP = 800.0             # cash strategy: per-deal cap (small cash deals)
SIZE_MEDIAN = 1000.0     # deal size ~ lognormal
SIZE_SIGMA = 0.90
GREED_MEDIAN = 2000.0    # a cheat steals once a fronted deal reaches ~this size
GREED_SIGMA = 0.40

# betting-test (e-value) parameters
P0 = 0.05                # null: acceptable default rate
P1 = 0.50                # simple alternative: a bad partner
LR_BAD = P1 / P0                  # factor on a default
LR_OK = (1 - P1) / (1 - P0)       # factor on a clean deal
ALPHA = 0.05
THRESH = 1.0 / ALPHA              # drop when wealth >= 20

SEASONS = {"short": 25, "long": 125}   # deals per partner (avg)

STRATS = ["trust_all", "cash", "drop1", "bet", "bet_id"]


def make_partners(rng, cheat_frac):
    cheat, greed = [], []
    for _ in range(N_PARTNERS):
        is_cheat = rng.random() < cheat_frac
        cheat.append(is_cheat)
        greed.append(rng.lognormvariate(math.log(GREED_MEDIAN), GREED_SIGMA))
    return cheat, greed


def make_stream(rng, n_deals):
    out = []
    for _ in range(n_deals):
        pid = rng.randrange(N_PARTNERS)
        size = rng.lognormvariate(math.log(SIZE_MEDIAN), SIZE_SIGMA)
        glitch = rng.random() < GLITCH_PROB
        out.append((pid, size, glitch))
    return out


def run_strategies(cheat, greed, stream, rename):
    """Run all five strategies over one common deal stream. Returns {name: profit}."""
    profit = dict.fromkeys(STRATS, 0.0)
    dropped = {s: set() for s in ("drop1", "bet", "bet_id")}
    wealth = {s: {} for s in ("bet", "bet_id")}
    # rename_count[strat][pid]: how many names this cheat has burned vs this strat.
    rename_count = {s: [0] * N_PARTNERS for s in ("drop1", "bet")}

    for pid, size, glitch in stream:
        is_cheat = cheat[pid]
        g = greed[pid]
        for s in STRATS:
            # identity this strategy currently sees for the partner
            if s == "bet_id":
                key = pid                      # signed identity; rename-proof
            elif s in rename_count and rename:
                key = (pid, rename_count[s][pid])
            else:
                key = pid

            # dropped partners yield no deal (lost throughput / opportunity cost)
            if s in dropped and key in dropped[s]:
                continue

            risk = (s != "cash")               # cash fronts no principal
            s_eff = size if risk else min(size, CAP)

            theft = risk and is_cheat and size >= g
            if theft:
                profit[s] -= size              # lose the fronted principal
                default = True
            elif glitch:
                profit[s] -= GLITCH_LOSS * s_eff
                default = True
            else:
                profit[s] += MARGIN * s_eff
                default = False

            # strategy state updates
            if s == "drop1" and default:
                dropped[s].add(key)
            elif s in ("bet", "bet_id"):
                w = wealth[s].get(key, 1.0) * (LR_BAD if default else LR_OK)
                wealth[s][key] = w
                if w >= THRESH:
                    dropped[s].add(key)

            # a cheat who steals burns the name it used with this strategy
            if theft and rename and s in rename_count:
                rename_count[s][pid] += 1
    return profit


def simulate(seeds, verbose=False):
    """Returns results[season][cheat_frac][rename][strat] = list of profits."""
    results = {}
    for season, dpp in SEASONS.items():
        n_deals = dpp * N_PARTNERS
        results[season] = {}
        for cheat_frac in (0.0, 0.20, 0.40):
            results[season][cheat_frac] = {}
            for rename in (False, True):
                acc = {s: [] for s in STRATS}
                for seed in range(seeds):
                    # deterministic, reproducible per (scenario, seed)
                    mix = f"{season}|{cheat_frac}|{rename}|{seed}".encode()
                    seed32 = int.from_bytes(hashlib.sha256(mix).digest()[:4], "big")
                    rng = random.Random(seed32)
                    cheat, greed = make_partners(rng, cheat_frac)
                    stream = make_stream(rng, n_deals)
                    p = run_strategies(cheat, greed, stream, rename)
                    for s in STRATS:
                        acc[s].append(p[s])
                results[season][cheat_frac][rename] = acc
            if verbose:
                print(f"  done {season} cheat={cheat_frac}")
    return results


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return 0.0
    k = (len(xs) - 1) * q
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return xs[int(k)]
    return xs[lo] * (hi - k) + xs[hi] * (k - lo)


def summarize(results):
    out = {}
    for season in results:
        out[season] = {}
        for cf in results[season]:
            out[season][f"{cf}"] = {}
            for rename in results[season][cf]:
                acc = results[season][cf][rename]
                out[season][f"{cf}"][str(rename)] = {
                    s: {
                        "median": round(statistics.median(acc[s])),
                        "p10": round(pct(acc[s], 0.10)),
                        "p90": round(pct(acc[s], 0.90)),
                    }
                    for s in STRATS
                }
    return out


def fmt(n):
    return f"{int(round(n)):,}"


def print_tables(summ):
    for season in ("short", "long"):
        print(f"\n===== {season.upper()} season ({SEASONS[season]} deals/partner) =====")
        for rename in ("False", "True"):
            print(f"\n  rename cheats = {rename}   (median profit; [p10..p90])")
            header = "  cheats | " + " | ".join(f"{s:>22}" for s in STRATS)
            print(header)
            for cf in ("0.0", "0.2", "0.4"):
                row = [f"  {cf:>5}  "]
                for s in STRATS:
                    d = summ[season][cf][rename][s]
                    row.append(f"{fmt(d['median']):>10} [{fmt(d['p10'])}..{fmt(d['p90'])}]".rjust(22))
                print(" | ".join(row))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=int, default=200)
    ap.add_argument("--out", default=".")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()

    print(f"Simulating {a.seeds} seeds x 2 seasons x 3 cheat levels x 2 rename "
          f"conditions x 5 strategies ...")
    results = simulate(a.seeds, a.verbose)
    summ = summarize(results)
    print_tables(summ)

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "summary.json"), "w") as f:
        json.dump({"seeds": a.seeds, "constants": {
            "N_PARTNERS": N_PARTNERS, "MARGIN": MARGIN, "GLITCH_PROB": GLITCH_PROB,
            "GLITCH_LOSS": GLITCH_LOSS, "CAP": CAP, "SIZE_MEDIAN": SIZE_MEDIAN,
            "SIZE_SIGMA": SIZE_SIGMA, "GREED_MEDIAN": GREED_MEDIAN,
            "P0": P0, "P1": P1, "ALPHA": ALPHA, "THRESH": THRESH,
            "SEASONS": SEASONS}, "summary": summ}, f, indent=1)
    print(f"\nWrote {os.path.join(a.out, 'summary.json')}")


if __name__ == "__main__":
    main()
