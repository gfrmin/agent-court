"""Job 3 forecaster: how many agents of a book fail an unseen job, and a 95% ceiling on the book's total failures.

    forecast(audit, systems_meta, jobs_meta) -> {'count_pmf', 'total_ceiling_95', 'total_pmf'}

Two parts, blended.

1. The book's own audit.  The audit shows, for this very book, how many of its agents failed each known job.
   Known and unseen jobs come from the same pool, so those counts are a sample of exactly the thing to be forecast,
   with every kind of dependence between the agents already in it (hard jobs, more than one kind of difficulty,
   agents that share a model).  A lightly smoothed histogram of them is the first part.
2. A hard-jobs model (one hidden difficulty per job, Rasch), fitted on old systems, as the prior that steadies the
   histogram.  It is the same kind of model as the "hard jobs" rival, refitted here by fit.py.

The blend is a Dirichlet posterior mean: (histogram counts + TAU0 x prior) / (jobs audited + TAU0).  Every unseen
job gets the same distribution: nothing known of a job beforehand (repository, statement) predicted its difficulty
on the public data, so `jobs_meta` is used only for its length.  `systems_meta` is not used.

The ceiling is the 95% point of the sum of k such counts, widened for the fact that the per-job distribution is
itself estimated from a finite audit (an error in its mean is shared by every job in the book).

numpy and the standard library only.  Fitted numbers live in params.npz beside this file (written by fit.py).
"""
import os, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_P = None            # fitted parameters (lazy)


def _load():
    global _P
    if _P is None:
        z = np.load(os.path.join(HERE, 'params.npz'), allow_pickle=False)
        p = {k: z[k] for k in z.files}
        p['hyper'] = json.loads(str(p['hyper_json']))
        _P = p
    return _P


def pb_pmf(q):
    """Poisson-binomial pmf.  q: (..., n) failure probabilities -> (..., n+1) pmf of the number of failures."""
    q = np.asarray(q, float); n = q.shape[-1]
    out = np.zeros(q.shape[:-1] + (n + 1,)); out[..., 0] = 1.0
    for i in range(n):
        qi = q[..., i:i + 1]
        nxt = out * (1 - qi); nxt[..., 1:] += out[..., :-1] * qi; out = nxt
    return out


def conv_power(pmf, k):
    """Distribution of the sum of k independent copies of a variable with this pmf."""
    result = np.array([1.0]); base = np.asarray(pmf, float); e = int(k)
    while e:
        if e & 1: result = np.convolve(result, base)
        e >>= 1
        if e: base = np.convolve(base, base)
    result = np.clip(result, 0, None)
    return result / result.sum()


def ability(audit, p):
    """Each agent's ability: the value that makes its audit most likely under the hard-jobs prior."""
    a = np.asarray(audit, float)
    ll = a @ p['logP'] + (1 - a) @ p['log1P'] - p['tgrid'][None] ** 2 / 200.0
    return p['tgrid'][np.argmax(ll, 1)]


def prior_pmf(audit, p):
    """Count distribution for an unseen job under the hard-jobs prior."""
    theta = ability(audit, p)
    q = 1.0 / (1.0 + np.exp(theta[None] - p['g'][:, None]))          # (G, n) failure probability at each difficulty
    pmf = np.clip(p['w'] @ pb_pmf(q), 0, None)
    return pmf / pmf.sum()


def count_kernel(n, eps):
    """(n+1, n+1) matrix: an observed count c is spread a little onto c-1 and c+1 (reflecting at 0 and n)."""
    K = np.eye(n + 1) * (1 - 2 * eps)
    for c in range(n + 1):
        K[c, max(c - 1, 0)] += eps; K[c, min(c + 1, n)] += eps
    return K


def blended_pmf(counts, n, prior, h):
    """counts: (J,) failures of the book on each audited job; prior: (n+1,).  Dirichlet posterior mean."""
    hist = count_kernel(n, h['eps'])[np.asarray(counts, int)].sum(0)
    return (hist + h['tau0'] * prior) / (len(counts) + h['tau0'])


def total_distribution(pmf, n, k, J, h):
    """Distribution of the book's total failures over k jobs, widened for the finite audit."""
    tot = conv_power(pmf, k)
    c = np.arange(n + 1.0)
    var1 = float(pmf @ c ** 2 - (pmf @ c) ** 2)
    extra_sd = h['gamma'] * k * np.sqrt(var1 / (J + h['tau0']))      # sd of k x (error of the estimated mean count)
    if extra_sd > 0.3:
        r = int(np.ceil(4 * extra_sd))
        g = np.exp(-0.5 * (np.arange(-r, r + 1) / extra_sd) ** 2); g /= g.sum()
        wide = np.convolve(tot, g)                                   # index shifted by r
        out = wide[r:r + n * k + 1].copy()
        out[0] += wide[:r].sum(); out[-1] += wide[r + n * k + 1:].sum()
        tot = out
    tot = np.clip(tot, 0, None)
    return tot / tot.sum()


def forecast(audit, systems_meta, jobs_meta):
    p = _load(); h = p['hyper']
    a = np.asarray(audit)
    n, J = a.shape; k = len(jobs_meta)
    if p['logP'].shape[0] != J:
        raise ValueError('audit has %d jobs, the fitted parameters expect %d' % (J, p['logP'].shape[0]))
    counts = (n - a.sum(0)).astype(int)                              # failures on each audited job
    pmf = blended_pmf(counts, n, prior_pmf(a, p), h)
    total = total_distribution(pmf, n, k, J, h)
    ceiling = float(np.searchsorted(np.cumsum(total), h['level'] - 1e-12))
    return {'count_pmf': np.tile(pmf[None], (k, 1)), 'total_ceiling_95': ceiling, 'total_pmf': total}
