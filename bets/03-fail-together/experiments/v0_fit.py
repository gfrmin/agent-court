#!/usr/bin/env python3
"""Fit the forecaster from public/ alone and write params.npz.

    python3 fit.py PUBLIC_DIR                      fit on every old system x every known job -> ./params.npz
    python3 fit.py PUBLIC_DIR --rehearsal OUT_DIR  fit on the training part of public/split.json only, and write
                                                   a copy of the package (model.py, params.npz) to OUT_DIR, for
                                                   `score.py --public-split`

What is fitted: a vocabulary and idf weights from the job statements (all 500 are public); a ridge regression of
each known job's difficulty for the old systems (logit of the share that failed it) on what is known of the job
beforehand; and, for each known job, its leave-one-out value of that index.  The four smoothing numbers in
HYPER were chosen on an inner split of the training part (see README.md) and are fixed here.
"""
import os, sys, json, shutil
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import v0_model as m

HYPER = {'top': 10, 'ridge': 30.0, 'band': 0.5, 'tau0': 2.0, 'tau1': 15.0, 'eps': 0.05, 'gamma': 1.0, 'level': 0.95,
         'min_df': 3, 'max_df_share': 0.5}


def job_difficulty(M):
    """M: (systems, jobs) 1 = solved.  Logit of the share of systems failing each job, with a half-count."""
    I = M.shape[0]; f = I - M.sum(0)
    return np.log((f + 0.5) / (I - f + 0.5))


def fit(M, known_jobs, all_jobs, hyper=HYPER):
    """M: (old systems, known jobs); known_jobs: list of job dicts in column order; all_jobs: every job dict."""
    hyper = dict(hyper)
    y = job_difficulty(np.asarray(M, float)); J = len(y)
    # vocabulary and idf from every statement (statements are known before anyone tries a job)
    df = {}
    for j in all_jobs:
        for t in set(m.tokens(j['statement'])): df[t] = df.get(t, 0) + 1
    N = len(all_jobs)
    words = sorted(w for w, c in df.items() if c >= hyper['min_df'] and c <= hyper['max_df_share'] * N)
    vocab = {w: i for i, w in enumerate(words)}
    idf = np.array([np.log((N + 1.0) / (df[w] + 1.0)) + 1.0 for w in words])
    T = np.array([m.tfidf_vector(j['statement'], vocab, idf) for j in known_jobs])
    repos = sorted({j['repo'] for j in known_jobs})
    S = T @ T.T
    nb = np.array([m.neighbour_score(S[i], y, hyper['top'], exclude=i) for i in range(J)])
    F = np.column_stack([np.array([m.scalar_features(j, repos) for j in known_jobs]), nb])
    f_mean = F.mean(0); f_sd = F.std(0); f_sd[f_sd < 1e-9] = 1.0
    Z = (F - f_mean) / f_sd
    icpt = y.mean()
    A = Z.T @ Z + hyper['ridge'] * np.eye(Z.shape[1])
    Ainv = np.linalg.inv(A)
    beta = Ainv @ Z.T @ (y - icpt)
    fitted = Z @ beta + icpt
    lev = np.einsum('ij,jk,ik->i', Z, Ainv, Z) + 1.0 / J          # leverage, the intercept included
    loo = y - (y - fitted) / (1.0 - lev)                            # leave-one-out prediction of each known job
    r2 = 1 - ((y - loo) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    params = dict(vocab_json=json.dumps(words), idf=idf, known_tfidf=T.astype(np.float32), y_known=y,
                  repos_json=json.dumps(repos), f_mean=f_mean, f_sd=f_sd, beta=beta, intercept=icpt,
                  d_known_loo=loo, hyper_json=json.dumps(hyper), known_ids_json=json.dumps([j['id'] for j in known_jobs]),
                  loo_r2=r2)
    return params


def load_public(public):
    z = np.load(os.path.join(public, 'old_known.npz'))
    jobs = json.load(open(os.path.join(public, 'jobs.json')))
    by_id = {j['id']: j for j in jobs}
    return z['M'], [str(s) for s in z['systems']], [str(j) for j in z['job_ids']], jobs, by_id


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    public = a[0]
    M, names, ids, jobs, by_id = load_public(public)
    if len(a) >= 3 and a[1] == '--rehearsal':
        out = a[2]; sp = json.load(open(os.path.join(public, 'split.json')))
        hs = {names.index(s) for s in sp['held_out_systems']}; hj = {ids.index(j) for j in sp['held_out_jobs']}
        ts = [i for i in range(len(names)) if i not in hs]; tj = [i for i in range(len(ids)) if i not in hj]
        # the held-out jobs' statements stay in the vocabulary (statements are public); their results are not used
        params = fit(M[np.ix_(ts, tj)], [by_id[ids[j]] for j in tj], jobs)
        os.makedirs(out, exist_ok=True)
        shutil.copy(os.path.join(HERE, 'model.py'), os.path.join(out, 'model.py'))
    else:
        out = HERE
        params = fit(M, [by_id[i] for i in ids], jobs)
    np.savez_compressed(os.path.join(out, 'params.npz'), **params)
    print('fitted on %d systems x %d jobs; leave-one-out R2 of the difficulty index %.3f; wrote %s'
          % (len(params['y_known']) and (M.shape[0] if out == HERE else len(ts)), len(params['y_known']), params['loo_r2'],
             os.path.join(out, 'params.npz')))


if __name__ == '__main__':
    main()
