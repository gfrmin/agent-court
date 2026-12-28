#!/usr/bin/env python3
"""
run_panel.py  --  Job 4 contract-court forecaster runner.

Produces, for every forecaster, a probability of "yes" (the court enforced the
clause against the restricted party) on each of the 20 post-cutoff items, and
writes panel/predictions.jsonl. It also fits the panel combiner on the 19 pre
items and prints the pre-set calibration (Brier of the panel vs the naive
baselines), where the pre answers are visible.

It does NOT read sealed/ and never computes a post-cutoff Brier (the answers are
unknown to it).

Forecasters written per item:
  panel              - logit pool of judges A,B,C, shrunk by gamma fitted on pre
  single_judge_plain - judge A alone (one plain-reading judge)
  control            - a judge given facts+question but NOT the clause (leak probe)
  naive1             - always 0.5
  naive2             - pre-set overall yes rate (base_rates.json)
  naive3             - pre-set rate by clause_kind x posture (Laplace-smoothed)
Plus the three judges' individual probabilities and reasons.

Usage:
  python3 -I run_panel.py            # from panel/, uses sibling data files
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.environ.get("BUILD_DIR", os.path.join(HERE, "build"))  # the holder's items; not in this repo

def load_json(p):
    with open(p) as f:
        return json.load(f)

def logit(p):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return math.log(p / (1 - p))

def inv_logit(x):
    return 1.0 / (1.0 + math.exp(-x))

def pool(judges, gamma):
    """Shrunk mean-of-log-odds of judges A,B,C."""
    m = sum(logit(judges[k]) for k in ("A", "B", "C")) / 3.0
    return inv_logit(gamma * m)

def brier(preds, ys):
    return sum((p - y) ** 2 for p, y in zip(preds, ys)) / len(ys)

# ---- load data -------------------------------------------------------------
base = load_json(os.path.join(BUILD, "base_rates.json"))
jpre = load_json(os.path.join(HERE, "judges_pre.json"))
jpost = load_json(os.path.join(HERE, "judges_post.json"))
pfeat = load_json(os.path.join(HERE, "post_features.json"))

def read_items(d):
    out = {}
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".json"):
            it = load_json(os.path.join(d, fn))
            out[it["id"]] = it
    return out

pre_items = read_items(os.path.join(BUILD, "items_pre"))
post_items = read_items(os.path.join(BUILD, "items_post"))

NAIVE2 = base["naive2_overall_yes_rate"]

def naive3(kind, posture):
    """Pre-set rate by kind x posture, falling back kind -> overall, Laplace-smoothed toward 0.5."""
    kp = base["naive3_by_clause_kind_and_posture"]
    k = base["naive3_by_clause_kind"]
    key = f"{kind} | {posture}"
    if key in kp:
        cell = kp[key]
    elif kind in k:
        cell = k[kind]
    else:
        cell = base["naive2_overall"]
    return (cell["yes"] + 1.0) / (cell["n"] + 2.0)   # Laplace -> pulls thin cells to 0.5

# ---- combiner selection ----------------------------------------------------
# The combiner is a shrink/sharpen gamma on the mean of the judges' log-odds:
#   panel_logit = gamma * mean(logit A, logit B, logit C).
# We checked whether to FIT gamma on pre. Both a plain grid search and
# leave-one-out CV pin gamma at the grid ceiling (>=5), monotonically lowering
# pre Brier. That is an overfitting artifact: our pre predictions are
# directionally correct on ~all 19 items (acc@0.5 = 0.92), so at n=19 any
# amount of sharpening keeps "winning", even out-of-sample within this set.
# Sharpening to gamma=5 would drive post probabilities to ~0.99/0.01 and be
# punished hard if a single post item's direction is wrong. We therefore
# DELIBERATELY DO NOT fit an aggressive gamma; we fix the combiner to the
# canonical unfitted mean-of-log-odds (gamma=1.0) as regularization. See
# README for the full curve. (Change GAMMA only with a larger pre set.)
pre_ids = sorted(pre_items)
ys = [pre_items[i]["answer"] for i in pre_ids]
GAMMA = 1.0
best = (GAMMA, brier([pool(jpre[i], GAMMA) for i in pre_ids], ys))

# ---- pre-set calibration report -------------------------------------------
panel_pre = [pool(jpre[i], GAMMA) for i in pre_ids]
n2_pre = [NAIVE2] * len(pre_ids)
n1_pre = [0.5] * len(pre_ids)
n3_pre = [naive3(pre_items[i]["clause_kind"], pre_items[i]["posture"]) for i in pre_ids]
sjp_pre = [jpre[i]["A"] for i in pre_ids]

def acc50(preds, ys):
    c = 0
    for p, y in zip(preds, ys):
        if p == 0.5:
            c += 0.5
        elif (p > 0.5) == (y == 1):
            c += 1
    return c / len(ys)

print(f"combiner: unfitted mean-of-log-odds, gamma = {GAMMA}   pre-set Brier of panel = {best[1]:.4f}")
print("pre-set Brier (lower is better, n=19):")
for name, preds in [("panel", panel_pre), ("single_judge_plain(A)", sjp_pre),
                    ("naive1 (0.5)", n1_pre), ("naive2 (base rate)", n2_pre),
                    ("naive3 (kind x posture)", n3_pre)]:
    print(f"  {name:28s} Brier={brier(preds, ys):.4f}  acc@0.5={acc50(preds, ys):.3f}")

# ---- predictions on the 20 post items --------------------------------------
rows = []
for iid in sorted(post_items):
    j = jpost[iid]
    judges = {k: j[k]["p"] for k in ("A", "B", "C")}
    feat = pfeat[iid]
    row = {
        "id": iid,
        "forecasters": {
            "panel": round(pool(judges, GAMMA), 4),
            "single_judge_plain": round(judges["A"], 4),
            "control": round(j["control"]["p"], 4),
            "naive1": 0.5,
            "naive2": round(NAIVE2, 4),
            "naive3": round(naive3(feat["clause_kind"], feat["posture"]), 4),
        },
        "judges": {
            "A_plain": {"p": judges["A"], "reason": j["A"]["reason"]},
            "B_doctrinal": {"p": judges["B"], "reason": j["B"]["reason"]},
            "C_sceptical": {"p": judges["C"], "reason": j["C"]["reason"]},
        },
        "control_reason": j["control"]["reason"],
        "features_for_naive3": feat["clause_kind"] + " | " + feat["posture"],
        "combiner": f"unfitted mean-of-log-odds of A,B,C (gamma={GAMMA})",
    }
    rows.append(row)

outp = os.path.join(HERE, "predictions.jsonl")
with open(outp, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(f"\nwrote {len(rows)} post predictions -> {outp}")
