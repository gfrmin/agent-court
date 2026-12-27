"""Job 3 forecaster: how many agents of a book fail an unseen job, and a 95% ceiling on the book's total failures.

    forecast(audit, systems_meta, jobs_meta) -> {'count_pmf', 'total_ceiling_95', 'total_pmf'}

The idea in one paragraph.  The audit already shows, for this very book, how many of its agents failed each known
job.  Known and unseen jobs are drawn from the same pool, so those counts are a sample of exactly the thing to be
forecast, with every kind of dependence between the agents already in it (hard jobs, several kinds of difficulty,
shared models).  The forecast for an unseen job is therefore a smoothed histogram of the book's own audit counts,
in which known jobs that looked about as hard beforehand (same repository, similar statement, as scored by a
difficulty index fitted on old systems) weigh more.  The ceiling is the 95% point of the sum of the per-job
distributions, widened for the fact that the histogram is itself estimated from a finite audit.

numpy and the standard library only.  Fitted numbers live in params.npz beside this file (written by fit.py).
"""
import os, re, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_P = None            # fitted parameters (lazy)
_CACHE = {}          # job id -> difficulty index

_TOKEN = re.compile(r'[a-z_][a-z0-9_]{1,30}')


# ------------------------------------------------------------------------------------------------------------
# What can be known of a job before anyone tries it
# ------------------------------------------------------------------------------------------------------------
def tokens(statement):
    return _TOKEN.findall(statement.lower())


def scalar_features(job, repos):
    """Repository one-hot (repos seen at fit time; any other repository is all zeros) and a few shape features."""
    s = job.get('statement') or ''
    low = s.lower()
    x = [1.0 if job.get('repo') == r else 0.0 for r in repos]
    lines = s.count('\n') + 1
    x += [np.log(len(s) + 1.0), np.log(lines), np.log(len(s) / lines + 1.0),
          1.0 if '```' in s else 0.0, np.log(s.count('```') / 2.0 + 1.0),
          1.0 if 'traceback' in low else 0.0,
          np.log(s.count('`') + 1.0),
          1.0 if ('http://' in low or 'https://' in low) else 0.0,
          1.0 if ('diff --git' in low or '\n+++ ' in s) else 0.0,
          1.0 if re.search(r'\bfile "', low) else 0.0,
          np.log(low.count('error') + 1.0),
          1.0 if ('expected' in low) else 0.0,
          1.0 if ('version' in low) else 0.0,
          np.log(len(re.findall(r'^\s*(>>>|In \[)', s, flags=re.M)) + 1.0)]
    return np.array(x, float)


def tfidf_vector(statement, vocab, idf):
    """L2-normalised sublinear tf-idf vector (dense, length len(vocab))."""
    v = np.zeros(len(idf))
    for t in tokens(statement):
        i = vocab.get(t)
        if i is not None: v[i] += 1.0
    nz = v > 0
    v[nz] = (1.0 + np.log(v[nz])) * idf[nz]
    nrm = np.sqrt((v * v).sum())
    return v / nrm if nrm > 0 else v


def neighbour_score(sim, y, top, exclude=None):
    """Similarity-weighted mean of y over the `top` most similar known jobs (shrunk to the overall mean)."""
    sim = np.array(sim, float)
    if exclude is not None: sim[exclude] = -1.0
    idx = np.argpartition(-sim, top)[:top]
    w = np.clip(sim[idx], 0, None) ** 2
    return float((w @ y[idx] + 0.05 * y.mean()) / (w.sum() + 0.05))


def _load():
    global _P
    if _P is None:
        z = np.load(os.path.join(HERE, 'params.npz'), allow_pickle=False)
        p = {k: z[k] for k in z.files}
        p['vocab'] = {w: i for i, w in enumerate(json.loads(str(p['vocab_json'])))}
        p['repos'] = json.loads(str(p['repos_json']))
        p['hyper'] = json.loads(str(p['hyper_json']))
        p['known_index'] = {j: i for i, j in enumerate(json.loads(str(p['known_ids_json'])))}
        _P = p
    return _P


def difficulty_index(job, p=None):
    """Expected difficulty of a job from what is known beforehand (higher = harder for the old systems)."""
    p = p or _load()
    jid = job.get('id')
    if jid in _CACHE: return _CACHE[jid]
    x = scalar_features(job, p['repos'])
    v = tfidf_vector(job.get('statement') or '', p['vocab'], p['idf'])
    sim = p['known_tfidf'] @ v
    nb = neighbour_score(sim, p['y_known'], int(p['hyper']['top']), exclude=p['known_index'].get(jid))
    f = np.concatenate([x, [nb]])
    d = float(((f - p['f_mean']) / p['f_sd']) @ p['beta'] + p['intercept'])
    if jid is not None: _CACHE[jid] = d
    return d


# ------------------------------------------------------------------------------------------------------------
# The forecast
# ------------------------------------------------------------------------------------------------------------
def count_kernel(n, eps):
    """(n+1, n+1) matrix: an observed count c is spread a little onto c-1 and c+1 (reflecting at 0 and n)."""
    K = np.eye(n + 1) * (1 - 2 * eps)
    for c in range(n + 1):
        K[c, max(c - 1, 0)] += eps; K[c, min(c + 1, n)] += eps
    return K


def job_pmfs(counts, n, d_known, d_unseen, h):
    """counts: (J,) failures of the book on each known job.  Returns (k, n+1) pmfs and the pooled pmf."""
    J = len(counts)
    K = count_kernel(n, h['eps'])
    onehot = K[counts]                                             # (J, n+1), lightly smoothed
    pooled = (onehot.sum(0) + h['tau0'] / (n + 1.0)) / (J + h['tau0'])
    z = (np.asarray(d_unseen)[:, None] - np.asarray(d_known)[None]) / h['band']
    W = np.exp(-0.5 * z * z)                                        # (k, J)
    pmf = (W @ onehot + h['tau1'] * pooled[None]) / (W.sum(1, keepdims=True) + h['tau1'])
    return pmf, pooled, W


def total_distribution(pmf, pooled, n, J, h):
    """Distribution of the book's total failures: sum over jobs, widened for the finite audit."""
    k = pmf.shape[0]
    tot = np.array([1.0])
    for row in pmf:
        tot = np.convolve(tot, row)
    # The per-job pmfs are estimated from J audited jobs; an error in their mean is shared by all k jobs.
    c = np.arange(n + 1.0)
    var1 = float(pooled @ c ** 2 - (pooled @ c) ** 2)
    extra_sd = h['gamma'] * k * np.sqrt(var1 / J)
    if extra_sd > 0.3:
        r = int(np.ceil(4 * extra_sd))
        g = np.exp(-0.5 * (np.arange(-r, r + 1) / extra_sd) ** 2); g /= g.sum()
        wide = np.convolve(tot, g)                                  # index shifted by r
        out = wide[r:r + n * k + 1].copy()
        out[0] += wide[:r].sum(); out[-1] += wide[r + n * k + 1:].sum()
        tot = out
    tot = np.clip(tot, 0, None)
    return tot / tot.sum()


def forecast(audit, systems_meta, jobs_meta):
    p = _load(); h = p['hyper']
    a = np.asarray(audit)
    n, J = a.shape
    counts = (n - a.sum(0)).astype(int)                             # failures on each known job
    d_known = p['d_known_loo']
    if len(d_known) != J:
        raise ValueError('audit has %d jobs, the fitted parameters expect %d' % (J, len(d_known)))
    d_unseen = np.array([difficulty_index(j, p) for j in jobs_meta])
    pmf, pooled, _ = job_pmfs(counts, n, d_known, d_unseen, h)
    total = total_distribution(pmf, pooled, n, J, h)
    cdf = np.cumsum(total)
    ceiling = float(np.searchsorted(cdf, h['level'] - 1e-12))
    return {'count_pmf': pmf, 'total_ceiling_95': ceiling, 'total_pmf': total}
