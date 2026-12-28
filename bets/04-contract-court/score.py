#!/usr/bin/env python3
"""Score the judge panel and the rivals against the sealed answers. One shot.

usage: python3 score.py PREDICTIONS.jsonl SEALED_KEY_DIR OUT.json
PREDICTIONS.jsonl: one row per item id, each forecaster -> probability of "yes".
Computes Brier score per forecaster, bootstrap interval over items, the panel's
Brier minus each rival's with an interval, calibration in 5 bins, accuracy@0.5.
The gate (SPEC): the panel's Brier is below every naive baseline's AND the
interval of (panel - best naive) excludes zero.
"""
import json, sys, os, random, math

preds_path, key_dir, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
# answers
ans = {}
for f in os.listdir(key_dir):
    if f.endswith('.json'):
        d = json.load(open(os.path.join(key_dir, f)))
        ans[d['id']] = int(d['answer'])
# predictions
rows = [json.loads(l) for l in open(preds_path) if l.strip()]
rows = [{'id': r['id'], **r['forecasters']} if 'forecasters' in r else r for r in rows]
by_id = {r['id']: r for r in rows}
ids = sorted(i for i in ans if i in by_id)
missing = sorted(set(ans) - set(by_id))
# which forecasters
forecasters = set()
for r in rows:
    for k, v in r.items():
        if k != 'id' and isinstance(v, (int, float)):
            forecasters.add(k)
forecasters = sorted(forecasters)

def clip(p): return min(1 - 1e-6, max(1e-6, float(p)))

def brier(idlist, fc):
    return sum((clip(by_id[i][fc]) - ans[i]) ** 2 for i in idlist) / len(idlist)

random.seed(20261227)
def boot(fc, other=None, reps=5000):
    vals = []
    n = len(ids)
    for _ in range(reps):
        samp = [ids[random.randrange(n)] for _ in range(n)]
        if other is None:
            vals.append(brier(samp, fc))
        else:
            vals.append(brier(samp, fc) - brier(samp, other))
    vals.sort()
    lo, hi = vals[int(.025 * reps)], vals[int(.975 * reps)]
    return lo, hi

def calib(fc, bins=5):
    out = []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        sel = [i for i in ids if (lo <= clip(by_id[i][fc]) < hi) or (b == bins - 1 and clip(by_id[i][fc]) == 1)]
        if sel:
            out.append({'bin': f'{lo:.1f}-{hi:.1f}', 'n': len(sel),
                        'mean_p': round(sum(clip(by_id[i][fc]) for i in sel) / len(sel), 3),
                        'frac_yes': round(sum(ans[i] for i in sel) / len(sel), 3)})
    return out

def acc(fc):
    return sum((clip(by_id[i][fc]) >= .5) == bool(ans[i]) for i in ids) / len(ids)

res = {'n_items': len(ids), 'missing_items': missing, 'yes_rate': round(sum(ans[i] for i in ids) / len(ids), 3),
       'forecasters': {}}
for fc in forecasters:
    lo, hi = boot(fc)
    res['forecasters'][fc] = {'brier': round(brier(ids, fc), 4), 'brier_ci95': [round(lo, 4), round(hi, 4)],
                              'accuracy_at_0.5': round(acc(fc), 3), 'calibration': calib(fc)}
# panel vs naives
panel = next((f for f in forecasters if f.lower() in ('panel', 'panel_prob', 'combined')), None)
naives = [f for f in forecasters if f.lower().startswith('naive')]
if panel and naives:
    res['gate'] = {}
    diffs = {}
    for nv in naives:
        lo, hi = boot(panel, nv)
        diffs[nv] = {'panel_minus_rival': round(brier(ids, panel) - brier(ids, nv), 4),
                     'ci95': [round(lo, 4), round(hi, 4)]}
    res['gate']['panel_minus_naive'] = diffs
    best = min(naives, key=lambda nv: brier(ids, nv))
    lo, hi = boot(panel, best)
    res['gate']['best_naive'] = best
    res['gate']['panel_below_all_naives'] = all(brier(ids, panel) < brier(ids, nv) for nv in naives)
    res['gate']['beats_best_naive_ci_excludes_0'] = hi < 0
    res['gate']['PASS'] = bool(all(brier(ids, panel) < brier(ids, nv) for nv in naives) and hi < 0)
json.dump(res, open(out_path, 'w'), indent=1)
print(json.dumps(res, indent=1))
