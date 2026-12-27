#!/usr/bin/env python3
"""Write forecast_next.json: for a book of the next 20 systems submitted to SWE-bench Verified after 27 December
2026, the distribution of how many of the 20 fail each of the 300 known jobs.

    python3 forecast_next.py PUBLIC_DIR

Uses catmodel/params.npz (fitted on all of public/: 116 old systems x 300 known jobs).  The systems do not exist
yet, so there is no audit and the audit-histogram half of the model cannot be used.  What is left is the hard-jobs
half: each known job's difficulty as the old systems saw it, and an ASSUMED ability for the 20 systems.
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MADE = '2026-12-27'
N = 20
# Assumed ability of the 20 systems, on the fitted scale (old systems: median 1.48 in the three months to
# 3 August 2025, best 2.73; the median rose by about 2.6 a year over the eighteen months before that).
# Centre of the book = 1.48 + (share of that trend that continues) x 2.6 x 1.5 years.
SCENARIOS = [('trend slows to a quarter', 0.30, 1.48 + 0.25 * 2.6 * 1.5),
             ('trend halves', 0.40, 1.48 + 0.50 * 2.6 * 1.5),
             ('trend continues', 0.30, 1.48 + 1.00 * 2.6 * 1.5)]
SPREAD = 1.3          # sd of ability between the 20 systems (the old systems' scatter about their trend was 1.35)
UNIFORM = 0.05        # share of every job's forecast spread evenly over 0..20, against a model that is plainly wrong


def binom_pmf(n, q):
    """q: (G,) -> (G, n+1)."""
    from math import comb
    c = np.arange(n + 1); co = np.array([comb(n, int(i)) for i in c], float)
    q = np.clip(q, 1e-15, 1 - 1e-15)[:, None]
    return co[None] * q ** c[None] * (1 - q) ** (n - c[None])


def main():
    public = sys.argv[1]
    z = np.load(os.path.join(HERE, 'catmodel', 'params.npz'))
    g, w, post = z['g'], z['w'], z['post'].astype(float)                 # post: (300 jobs, G) difficulty posterior
    ids = [str(j) for j in np.load(os.path.join(public, 'old_known.npz'))['job_ids']]
    assert json.load(open(os.path.join(public, 'known_ids.json'))) == ids and post.shape[0] == len(ids)
    nodes, wts = np.polynomial.hermite_e.hermegauss(21); wts = wts / wts.sum()
    pmf = np.zeros((len(ids), N + 1)); scen = []
    for name, weight, centre in SCENARIOS:
        theta = centre + SPREAD * nodes                                  # (21,)
        qbar = (1.0 / (1.0 + np.exp(theta[None] - g[:, None]))) @ wts    # (G,) chance that one such system fails
        B = binom_pmf(N, qbar)                                           # (G, N+1)
        pj = post @ B
        pmf += weight * pj
        scen.append({'name': name, 'weight': weight, 'centre_of_ability': round(centre, 3),
                     'implied_mean_share_of_the_300_jobs_solved': round(float(1 - (post @ qbar).mean()), 4),
                     'implied_share_solved_on_a_fresh_job': round(float(1 - w @ qbar), 4)})
    pmf = (1 - UNIFORM) * pmf + UNIFORM / (N + 1.0)
    pmf /= pmf.sum(1, keepdims=True)
    c = np.arange(N + 1.0)
    out = {
        'made': MADE,
        'by': 'bets/03-fail-together/forecast_next.py with catmodel/params.npz (116 old systems to 2025-08-03 x 300 known jobs)',
        'what': 'For each of the 300 known SWE-bench Verified jobs: the probability that 0, 1, ..., 20 of the book fail it.',
        'book': 'The first 20 systems, in order of the date prefix of their folder under evaluation/verified in the public '
                'SWE-bench/experiments repository, whose date prefix is later than 20261227 and which publish per-task results; '
                'ties on a date broken by folder name, A to Z.  If fewer than 20 exist when it is scored, the forecast is not scored.',
        'fail': 'A system fails a job if the job id is not in its list of resolved tasks.',
        'score': 'Mean over the 300 jobs of -log(count_pmf[job][number of the 20 that failed it]), natural log.  '
                 'Compare with reference_log_loss.  Also report the mean failures per job against expected_mean_failures_per_job.',
        'assumption': 'No audit of these systems exists, so their ability is assumed: three scenarios for the centre of the book on '
                      'the fitted ability scale, abilities spread about it with sd %.1f, jobs keep the difficulty the old systems '
                      'showed, and failures are independent given a job\'s difficulty.  %d%% of each forecast is spread evenly.'
                      % (SPREAD, round(100 * UNIFORM)),
        'scenarios': scen,
        'reference_log_loss': {'uniform_over_0_to_20': round(float(np.log(N + 1)), 4)},
        'expected_mean_failures_per_job': round(float((pmf @ c).mean()), 3),
        'expected_share_of_jobs_where_at_least_18_of_20_fail': round(float(pmf[:, 18:].sum(1).mean()), 4),
        'expected_share_of_jobs_where_none_fail': round(float(pmf[:, 0].mean()), 4),
        'expected_own_log_loss_if_the_forecast_is_right': round(float(-(pmf * np.log(pmf)).sum(1).mean()), 4),
        'job_ids': ids,
        'count_pmf': [[round(float(x), 6) for x in row] for row in pmf],
    }
    json.dump(out, open(os.path.join(HERE, 'forecast_next.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ('job_ids', 'count_pmf')}, indent=1))


if __name__ == '__main__':
    main()
