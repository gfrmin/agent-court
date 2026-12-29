#!/usr/bin/env python3
"""The holder's scorer for Job 3 (SPEC.md).

  python3 score.py <package_dir> <out.json>     the model in <package_dir>/model.py and the three rivals, on sealed data
  python3 score.py --rivals-only <out.json>     the three rivals alone, on sealed data
  python3 score.py --public-split <out.json> [package_dir]
        a rehearsal on public/ alone: newest quarter of the old systems held out as "new", a third of the known
        jobs held out as "unseen" (see public/split.json).  Rivals are refitted on the rest.  If a package is given
        its model.py `forecast` is scored as it stands (the scorer does not refit it: fit it on the split's training part first).

Before the sealed seed is read, <package_dir>/MODEL_SHA256SUMS must exist: one `sha256  relative/path` line for every
file in the package (other than itself and __pycache__), and every hash must match.  Otherwise the scorer refuses.

Scores (SPEC.md): 2,000 draws of n=20 new systems x k=20 unseen jobs; the whole book; 20 disjoint blocks.
 1. log loss of the count: mean over draws and jobs of -log count_pmf[j, observed failures on job j]
 2. ceiling: share of draws with observed total <= total_ceiling_95; mean ceiling as a share of n*k
 3. the same by disjoint blocks (jobs: 10 fixed blocks of 20; systems: 2 fixed halves)
Intervals: 95%, two-way bootstrap over jobs and systems in first-order form (forecasts are not recomputed), see boot().
"""
import sys, os, json, time, hashlib, importlib.util, multiprocessing as mp
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rivals as rivals_mod

N_DRAWS, N_AGENTS, N_JOBS, N_BOOT, FLOOR, PROCS = 2000, 20, 20, 1000, 1e-12, 4
F = {}          # name -> forecast callable (set before the pool forks)
DATA = {}       # audit, target, sys_meta, jobs_meta


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()


def check_hash_list(pkg):
    lst = os.path.join(pkg, 'MODEL_SHA256SUMS')
    if not os.path.isfile(lst):
        sys.exit('REFUSED: %s is missing. Hash the model files first (sha256sum of every file in the package).' % lst)
    listed = {}
    for line in open(lst):
        if line.strip():
            h, p = line.split(None, 1); listed[os.path.normpath(p.strip().lstrip('*'))] = h
    present = []
    for d, dirs, files in os.walk(pkg):
        dirs[:] = [x for x in dirs if x != '__pycache__']
        for f in files:
            rel = os.path.normpath(os.path.relpath(os.path.join(d, f), pkg))
            if rel != 'MODEL_SHA256SUMS': present.append(rel)
    bad = [p for p in present if p not in listed] + [p for p in present if p in listed and sha256(os.path.join(pkg, p)) != listed[p]]
    if 'model.py' not in present: sys.exit('REFUSED: no model.py in the package.')
    if bad: sys.exit('REFUSED: files not in the hash list, or changed since it was written: %s' % sorted(set(bad))[:10])
    return sha256(lst)


def load_model(pkg):
    spec = importlib.util.spec_from_file_location('builder_model', os.path.join(pkg, 'model.py'))
    mod = importlib.util.module_from_spec(spec); sys.path.insert(0, pkg); spec.loader.exec_module(mod)
    return mod.forecast


def one_book(args):
    """Forecast one book with every forecaster; return per-job losses, ceiling, timing."""
    sys_idx, job_idx = args
    audit = DATA['audit'][sys_idx]; obs = (1 - DATA['target'][np.ix_(sys_idx, job_idx)]).sum(0)   # failures per job
    smeta = [DATA['sys_meta'][i] for i in sys_idx]; jmeta = [DATA['jobs_meta'][j] for j in job_idx]
    n, k = len(sys_idx), len(job_idx); total = int(obs.sum()); out = {}
    for name, f in F.items():
        t = time.time(); r = f(audit.copy(), json.loads(json.dumps(smeta)), json.loads(json.dumps(jmeta))); dt = time.time() - t
        pmf = np.asarray(r['count_pmf'], float)
        if pmf.shape != (k, n + 1) or not np.all(np.isfinite(pmf)) or pmf.min() < -1e-9:
            raise ValueError('%s: count_pmf must be a finite, non-negative (%d, %d) array' % (name, k, n + 1))
        pmf = np.clip(pmf, 0, None); pmf = pmf / pmf.sum(1, keepdims=True)
        loss = -np.log(np.maximum(pmf[np.arange(k), obs], FLOOR))
        ceil = float(r['total_ceiling_95']); tl = None
        if r.get('total_pmf') is not None:
            tp = np.clip(np.asarray(r['total_pmf'], float), 0, None)
            if tp.shape == (n * k + 1,): tl = float(-np.log(max(tp[total] / tp.sum(), FLOOR)))
        out[name] = (loss, min(ceil, n * k), total <= ceil, dt, tl)
    return obs, total, out


def boot(loss, jobs, syss, held, U, N, rng, ref='independence'):
    """Two-way bootstrap over unseen jobs and new systems, in its first-order (influence) form, because forecasts
    cannot be recomputed for every resampled population.  A replicate redraws job counts w (multinomial over the U
    jobs) and system counts v (over the N systems).  A book that holds system i is as many times more likely in
    the resampled population as v_i, and a job's record weighs w_j, so to first order
        T* = T + sum_i (v_i - 1) dT/dv_i + sum_j (w_j - 1) dT/dw_j
    with the derivatives read off the 2,000 draws.  Ratios are ratios of the replicated numerator and denominator.
    The derivatives carry the Monte Carlo noise of the draws, which widens the intervals slightly."""
    names = list(loss); D, k = jobs.shape; B = N_BOOT
    A = np.zeros((D, N)); A[np.arange(D)[:, None], syss] = 1.0          # draw x system membership
    Bm = np.zeros((D, U)); Bm[np.arange(D)[:, None], jobs] = 1.0        # draw x job membership
    V = rng.multinomial(N, np.full(N, 1.0 / N), size=B) - 1.0; W = rng.multinomial(U, np.full(U, 1.0 / U), size=B) - 1.0
    ll, cov = {}, {}
    for m in names:
        T = loss[m].mean(); dS = A.T @ (loss[m].mean(1) - T) / D
        dJ = np.bincount(jobs.ravel(), weights=(loss[m] - T).ravel(), minlength=U) / (D * k)
        ll[m] = T + V @ dS + W @ dJ
        C = held[m].mean(); cov[m] = np.clip(C + V @ (A.T @ (held[m] - C) / D) + W @ (Bm.T @ (held[m] - C) / D), 0, 1)
    ci = lambda x: [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
    res = {m: {'log_loss_ci95': ci(ll[m]), 'ceiling_held_share_ci95': ci(cov[m])} for m in names}
    for m in names:
        res[m]['log_loss_ratio_to_%s_ci95' % ref] = ci(ll[m] / ll[ref])
        if 'hard_jobs' in ll: res[m]['log_loss_ratio_to_hard_jobs_ci95'] = ci(ll[m] / ll['hard_jobs'])
    return res


def evaluate(audit, target, sys_meta, jobs_meta, forecasters, seed, n_blocks_jobs=10):
    """audit: (N, known) 0/1 solved; target: (N, U) 0/1 solved on the unseen jobs."""
    F.clear(); F.update(forecasters); DATA.update(audit=audit, target=target, sys_meta=sys_meta, jobs_meta=jobs_meta)
    N, U = target.shape; rng = np.random.default_rng(seed); names = list(F)
    n, k = min(N_AGENTS, N), min(N_JOBS, U)
    draws = [(np.sort(rng.choice(N, n, replace=False)), np.sort(rng.choice(U, k, replace=False))) for _ in range(N_DRAWS)]
    jperm = rng.permutation(U); sperm = rng.permutation(N); kb = U // n_blocks_jobs
    halves = [np.sort(sperm[:N // 2]), np.sort(sperm[N // 2:])]
    blocks = [(h, np.sort(jperm[b * kb:(b + 1) * kb])) for h in halves for b in range(n_blocks_jobs)]
    whole = [(np.arange(N), np.arange(U))]
    t0 = time.time()
    with mp.get_context('fork').Pool(PROCS) as pool:
        r_draws = pool.map(one_book, draws, chunksize=25); r_blocks = pool.map(one_book, blocks, chunksize=1)
    r_whole = one_book(whole[0])
    res = {'setup': {'n_systems': int(N), 'n_unseen_jobs': int(U), 'n_known_jobs': int(audit.shape[1]), 'draws': N_DRAWS, 'n': n, 'k': k,
                     'blocks': '%d job blocks of %d x 2 system halves (%d, %d)' % (n_blocks_jobs, kb, len(halves[0]), len(halves[1])),
                     'pmf_floor': FLOOR, 'bootstrap_reps': N_BOOT, 'seconds': None},
           'observed': {'draws_mean_failure_share': float(np.mean([r[1] for r in r_draws]) / (n * k)),
                        'whole_book_failures': int(r_whole[1]), 'whole_book_failure_share': float(r_whole[1] / (N * U)),
                        'whole_book_share_of_jobs_where_90pct_fail': float(np.mean(r_whole[0] >= 0.9 * N))}}
    loss = {m: np.array([r[2][m][0] for r in r_draws]) for m in names}
    held = {m: np.array([r[2][m][2] for r in r_draws], float) for m in names}
    jobs = np.array([d[1] for d in draws]); syss = np.array([d[0] for d in draws])
    bt = boot(loss, jobs, syss, held, U, N, np.random.default_rng(seed + 1))
    brng = np.random.default_rng(seed + 2); wrng = np.random.default_rng(seed + 3)
    bidx = brng.integers(0, len(blocks), (N_BOOT, len(blocks))); widx = wrng.integers(0, U, (N_BOOT, U))
    ci = lambda x: [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
    out = {}
    for m in names:
        d = {'draws': {'log_loss': float(loss[m].mean()), 'ceiling_held_share': float(held[m].mean()),
                       'mean_ceiling_share_of_nk': float(np.mean([r[2][m][1] for r in r_draws]) / (n * k)),
                       'log_loss_ratio_to_independence': float(loss[m].mean() / loss['independence'].mean()),
                       'log_loss_ratio_to_hard_jobs': float(loss[m].mean() / loss['hard_jobs'].mean()),
                       'share_of_job_forecasts_at_floor': float(np.mean(loss[m] >= -np.log(FLOOR) - 1e-9)),
                       'max_seconds_per_call': float(max(r[2][m][3] for r in r_draws)), **bt[m]}}
        tl = [r[2][m][4] for r in r_draws]
        if all(x is not None for x in tl): d['draws']['log_loss_of_total'] = float(np.mean(tl))
        bl = np.array([r[2][m][0].mean() for r in r_blocks]); bh = np.array([r[2][m][2] for r in r_blocks], float)
        bi = np.array([r[2]['independence'][0].mean() for r in r_blocks])
        d['blocks'] = {'books': len(blocks), 'log_loss': float(bl.mean()), 'log_loss_ci95': ci(bl[bidx].mean(1)),
                       'log_loss_ratio_to_independence': float(bl.mean() / bi.mean()),
                       'log_loss_ratio_to_independence_ci95': ci(bl[bidx].mean(1) / bi[bidx].mean(1)),
                       'ceiling_held': int(bh.sum()), 'ceiling_held_share': float(bh.mean()), 'ceiling_held_share_ci95': ci(bh[bidx].mean(1)),
                       'mean_ceiling_share_of_nk': float(np.mean([r[2][m][1] / (len(b[0]) * len(b[1])) for r, b in zip(r_blocks, blocks)]))}
        wl = r_whole[2][m][0]; wi = r_whole[2]['independence'][0]
        d['whole_book'] = {'log_loss': float(wl.mean()), 'log_loss_ci95_over_jobs': ci(wl[widx].mean(1)),
                           'log_loss_ratio_to_independence': float(wl.mean() / wi.mean()),
                           'log_loss_ratio_to_independence_ci95_over_jobs': ci(wl[widx].mean(1) / wi[widx].mean(1)),
                           'ceiling': float(r_whole[2][m][1]), 'ceiling_share_of_nk': float(r_whole[2][m][1] / (N * U)),
                           'ceiling_held': bool(r_whole[2][m][2]), 'seconds': float(r_whole[2][m][3])}
        d['targets'] = {'log_loss_at_least_20pct_below_independence': bool(d['draws']['log_loss_ratio_to_independence'] <= 0.8),
                        'ceiling_held_90_to_98pct': bool(0.90 <= d['draws']['ceiling_held_share'] <= 0.98),
                        'every_call_under_10s': bool(max(d['draws']['max_seconds_per_call'], d['whole_book']['seconds']) < 10)}
        out[m] = d
    res['setup']['seconds'] = round(time.time() - t0, 1); res['forecasters'] = out
    return res


def public_split():
    """Rehearsal data from public/ alone: newest quarter of old systems x a random third of the known jobs."""
    z = np.load(os.path.join(HERE, 'public', 'old_known.npz')); M = z['M']
    sysm = json.load(open(os.path.join(HERE, 'public', 'systems_old.json')))
    jobs = {j['id']: j for j in json.load(open(os.path.join(HERE, 'public', 'jobs.json')))}
    sp = json.load(open(os.path.join(HERE, 'public', 'split.json')))
    names = list(z['systems']); ids = list(z['job_ids'])
    hs = np.array([names.index(s) for s in sp['held_out_systems']]); hj = np.array([ids.index(j) for j in sp['held_out_jobs']])
    ts = np.setdiff1d(np.arange(len(names)), hs); tj = np.setdiff1d(np.arange(len(ids)), hj)
    return dict(train=M[np.ix_(ts, tj)], audit=M[np.ix_(hs, tj)], target=M[np.ix_(hs, hj)], sys_meta=[sysm[i] for i in hs],
                jobs_meta=[{k: jobs[ids[j]][k] for k in ('id', 'repo', 'statement')} for j in hj], seed=sp['draw_seed'])


def main():
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    out_path = a[1]; pkg = None; info = {}
    if a[0] == '--public-split':
        d = public_split(); R = rivals_mod.Rivals(d['train']); fs = R.all(); info['mode'] = 'public split (rehearsal, no sealed data)'
        if len(a) > 2: fs = {'model': load_model(a[2]), **fs}
        res = evaluate(d['audit'], d['target'], d['sys_meta'], d['jobs_meta'], fs, d['seed'], n_blocks_jobs=5)
    else:
        fs = dict(rivals_mod.default().all())
        if a[0] != '--rivals-only':
            pkg = os.path.abspath(a[0]); info['model_hash_list_sha256'] = check_hash_list(pkg)   # before any sealed file is opened
            fs = {'model': load_model(pkg), **fs}
        S = os.path.join(HERE, 'sealed')
        seed = json.load(open(os.path.join(S, 'seed.json')))['draw_seed']
        nk = np.load(os.path.join(S, 'new_known.npz')); au = np.load(os.path.join(S, 'all_unseen.npz'))
        new = au['is_new']; assert list(au['systems'][new]) == list(nk['systems'])
        sysm = json.load(open(os.path.join(S, 'systems_new.json'))); assert [s['name'] for s in sysm] == list(nk['systems'])
        jobs = {j['id']: j for j in json.load(open(os.path.join(HERE, 'public', 'jobs.json')))}
        jm = [{k: jobs[j][k] for k in ('id', 'repo', 'statement')} for j in au['job_ids']]
        info['mode'] = 'sealed: new systems x unseen jobs'
        res = evaluate(nk['M'], au['M'][new], sysm, jm, fs, seed)
    res['info'] = info
    json.dump(res, open(out_path, 'w'), indent=1)
    print('wrote', out_path, 'in', res['setup']['seconds'], 's')


if __name__ == '__main__':
    main()
