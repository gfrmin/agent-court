#!/usr/bin/env python3
"""Fit the forecaster from public/ alone and write params.npz.

    python3 fit.py PUBLIC_DIR                      fit on every old system x every known job -> ./params.npz
    python3 fit.py PUBLIC_DIR --rehearsal OUT_DIR  fit on the training part of public/split.json only, and write
                                                   a copy of the package (model.py, params.npz) to OUT_DIR, for
                                                   `score.py --public-split`

What is fitted: the hard-jobs prior.  P(agent i solves job j) = sigmoid(theta_i - b_j); the distribution of the
job difficulty b is a mixture of three Gaussians fitted by marginal maximum likelihood (EM, b integrated on a
grid).  This follows the holder's `rivals.py` (class Rivals, `_fit`) step for step, so that the prior is the
"hard jobs" rival and the model's only addition is the book's own audit histogram.  Reads only old_known.npz
(and split.json for a rehearsal).  The numbers in HYPER were chosen on an inner split of the training part of
split.json (README.md) and are fixed here.
"""
import os, sys, json, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

HYPER = {'tau0': 300.0,    # weight of the prior, in audited jobs
         'eps': 0.10,      # share of each audited count spread onto each neighbouring count
         'gamma': 1.0,     # 1 = widen the total for the finite audit by the textbook amount; 0 = not at all
         'level': 0.95}


def _sig(x): return 1.0 / (1.0 + np.exp(-x))
def _logsig(x): return -np.logaddexp(0.0, -x)


def fit(M, n_comp=3, grid=None, iters=300, hyper=HYPER):
    """M: (old systems, known jobs) 0/1, 1 = solved, columns in the order the audit will use."""
    X = np.asarray(M, float); I, J = X.shape
    g = np.linspace(-14, 14, 225) if grid is None else np.asarray(grid, float)
    s = X.sum(1); theta = np.log((s + 0.5) / (J - s + 0.5))
    pj = (X.sum(0) + 0.5) / (I + 1); b0 = theta.mean() - np.log(pj / (1 - pj))
    K = n_comp
    mu = np.quantile(b0, (np.arange(K) + 0.5) / K); sd = np.full(K, b0.std() / K + 0.5); pi = np.full(K, 1.0 / K)
    dg = g[1] - g[0]; prev = -np.inf
    for it in range(iters):
        comp = pi[:, None] * np.exp(-0.5 * ((g[None] - mu[:, None]) / sd[:, None]) ** 2) / sd[:, None]     # (K, G)
        w = comp.sum(0); w /= w.sum()
        A = _logsig(theta[:, None] - g[None]); B = _logsig(g[None] - theta[:, None])                     # (I, G)
        L = X.T @ A + (1 - X).T @ B + np.log(w + 1e-300)[None]                                             # (J, G)
        mx = L.max(1, keepdims=True); post = np.exp(L - mx); norm = post.sum(1, keepdims=True); post /= norm
        ll = float((mx[:, 0] + np.log(norm[:, 0])).sum())
        r = comp / (comp.sum(0, keepdims=True) + 1e-300)
        m = post.sum(0)
        nk = (r * m).sum(1) + 1e-9
        pi = nk / nk.sum(); mu = (r * m * g).sum(1) / nk
        sd = np.sqrt((r * m * (g[None] - mu[:, None]) ** 2).sum(1) / nk); sd = np.maximum(sd, 2 * dg)
        for _ in range(3):      # abilities: Newton steps, with a very weak N(0, 10^2) prior
            P = _sig(theta[:, None] - g[None])
            grad = s - P @ m - theta / 100.0; hess = -(P * (1 - P)) @ m - 1 / 100.0
            theta = np.clip(theta - grad / hess, g[0] + 1, g[-1] - 1)
        if abs(ll - prev) < 1e-7 * abs(ll): break
        prev = ll
    comp = pi[:, None] * np.exp(-0.5 * ((g[None] - mu[:, None]) / sd[:, None]) ** 2) / sd[:, None]
    w = comp.sum(0) / comp.sum()
    # for the abilities of new agents: P(solve known job j | theta), the job's difficulty integrated against its posterior
    tgrid = np.linspace(g[0] + 1, g[-1] - 1, 1301)
    Pjt = np.clip(post @ _sig(tgrid[None] - g[:, None]), 1e-12, 1 - 1e-12)                                 # (J, T)
    return dict(g=g, w=w, tgrid=tgrid, logP=np.log(Pjt), log1P=np.log(1 - Pjt), mix_pi=pi, mix_mu=mu, mix_sd=sd,
                loglik=ll, n_systems=I, theta_old=theta, post=post.astype(np.float32),
                hyper_json=json.dumps(hyper))


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    public = a[0]
    z = np.load(os.path.join(public, 'old_known.npz')); M = z['M']
    names = [str(s) for s in z['systems']]; ids = [str(j) for j in z['job_ids']]
    if len(a) >= 3 and a[1] == '--rehearsal':
        out = a[2]; sp = json.load(open(os.path.join(public, 'split.json')))
        hs = {names.index(s) for s in sp['held_out_systems']}; hj = {ids.index(j) for j in sp['held_out_jobs']}
        ts = [i for i in range(len(names)) if i not in hs]; tj = [i for i in range(len(ids)) if i not in hj]
        M = M[np.ix_(ts, tj)]
        os.makedirs(out, exist_ok=True)
        shutil.copy(os.path.join(HERE, 'model.py'), os.path.join(out, 'model.py'))
    else:
        out = HERE
    params = fit(M)
    np.savez_compressed(os.path.join(out, 'params.npz'), **params)
    print('fitted on %d systems x %d jobs; wrote %s' % (M.shape[0], M.shape[1], os.path.join(out, 'params.npz')))


if __name__ == '__main__':
    main()
