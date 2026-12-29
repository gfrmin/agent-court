"""Side analysis of SPEC.md: is anything beyond hard jobs there?  Old systems x known jobs only (public/).
Writes public/SHARED-FAULT.md.  Method is in the text it writes."""
import json, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rivals
z = np.load(os.path.join(HERE, 'public', 'old_known.npz')); M = z['M'].astype(float); names = list(z['systems'])
meta = json.load(open(os.path.join(HERE, 'public', 'systems_old.json'))); assert [m['name'] for m in meta] == names
R = rivals.default(); g = R.g
I, J = M.shape
# Rasch residuals with the job's difficulty integrated against its posterior: p_ij = E[sigmoid(theta_i - b_j) | data]
P = np.clip(_ := (1 / (1 + np.exp(-(R.theta_old[:, None, None] - g[None, None, :]))) * R.post[None]).sum(2), 1e-6, 1 - 1e-6)
F = 1 - M; Q = 1 - P                                   # failures and their fitted probabilities
Z = (F - Q) / np.sqrt(Q * (1 - Q))                     # standardised residual of each attempt
use = (M.mean(1) > 0.05)                               # systems that solve almost nothing carry no signal
ex = [m['extracted'] for m in meta]
prim = [e['primary_model'] for e in ex]; maker = [e['primary_maker'] for e in ex]; nm = [e['n_models'] for e in ex]
def pair_stats(jobs=None):
    Zs = Z if jobs is None else Z[:, jobs]; Fs = F if jobs is None else F[:, jobs]; Qs = Q if jobs is None else Q[:, jobs]
    C = Zs @ Zs.T / Zs.shape[1]                        # residual correlation of each pair over jobs
    obs = Fs @ Fs.T; exp = Qs @ Qs.T                   # joint failures: observed, and expected given difficulty and ability
    return C, obs, exp
iu = np.triu_indices(I, 1)
valid = use[iu[0]] & use[iu[1]]
known = np.array([prim[a] is not None and prim[b] is not None for a, b in zip(*iu)])
same_model = np.array([prim[a] is not None and prim[a] == prim[b] for a, b in zip(*iu)])
same_maker = np.array([maker[a] is not None and maker[a] == maker[b] for a, b in zip(*iu)])
single = np.array([nm[a] == 1 and nm[b] == 1 for a, b in zip(*iu)])
groups = {'same model': valid & known & same_model,
          'same maker, different model': valid & known & same_maker & ~same_model,
          'different maker': valid & known & ~same_maker,
          'same model, both single-model systems': valid & known & same_model & single,
          'different model (all)': valid & known & ~same_model}
def summary(jobs=None, sysw=None):
    C, obs, exp = pair_stats(jobs); out = {}
    w = np.ones(len(iu[0])) if sysw is None else sysw[iu[0]] * sysw[iu[1]]
    for k, msk in groups.items():
        ww = w * msk
        out[k] = (float((ww * C[iu]).sum() / ww.sum()), float((ww * obs[iu]).sum() / (ww * exp[iu]).sum()), int(msk.sum()))
    return out
base = summary()
rng = np.random.default_rng(7); B = 1000; reps = {k: [] for k in list(groups) + ['diff corr', 'diff ratio']}
for b in range(B):
    jobs = rng.integers(0, J, J); sysw = rng.multinomial(I, np.full(I, 1.0 / I)).astype(float)   # jobs and systems both resampled
    s = summary(jobs, sysw)
    for k in groups: reps[k].append(s[k][:2])
    reps['diff corr'].append(s['same model'][0] - s['different model (all)'][0]); reps['diff ratio'].append(s['same model'][1] / s['different model (all)'][1])
ci = lambda x: (float(np.nanpercentile(x, 2.5)), float(np.nanpercentile(x, 97.5)))
# permutation check: shuffle the model labels among systems that have one
perm = []; idx = np.array([i for i in range(I) if prim[i] is not None and use[i]])
C0 = pair_stats()[0]
for b in range(2000):
    p = np.array(prim, dtype=object); p[idx] = p[rng.permutation(idx)]
    sm = np.array([p[a] is not None and p[a] == p[b2] for a, b2 in zip(*iu)]) & valid & known
    perm.append(C0[iu][sm].mean() - C0[iu][valid & known & ~sm].mean())
d0 = base['same model'][0] - base['different model (all)'][0]; pval = (np.sum(np.array(perm) >= d0) + 1) / (len(perm) + 1)
n_named = sum(p is not None for p in prim); from collections import Counter
big = [(k, v) for k, v in Counter(p for p in prim if p).most_common() if v >= 2]
L = ['# Is anything beyond hard jobs there?', '',
     'Old systems x known jobs only (%d systems x %d jobs). Nothing sealed was used.' % (I, J), '',
     '## Method',
     '1. Remove job difficulty and system ability: the hard-jobs rival (`rivals.py`: Rasch, P(solve) = sigmoid(ability - difficulty), difficulty distribution fitted by marginal maximum likelihood) gives each attempt a failure probability q, the job\'s difficulty integrated against its posterior.',
     '2. For each pair of systems: (a) the correlation over jobs of their standardised residuals (failure - q)/sqrt(q(1-q)); (b) jobs both fail, divided by the number expected if they failed independently given difficulty (sum of q_a q_b).',
     '3. Group the pairs by the underlying model extracted from the published metadata (`systems_old.json`, field `extracted.primary_model`: the first model the submission names). %d of %d old systems name a model; the %d that do not, and %d systems that solve under 5%% of jobs, are left out. Models with two or more systems: %s.' % (n_named, I, I - n_named, int((~use).sum()), ', '.join('%s (%d)' % kv for kv in big)),
     '4. Intervals: 95%, bootstrap resampling jobs and systems together (1,000 replicates). The p-value shuffles the model labels among the systems (2,000 shuffles).', '',
     '## Result', '', '| pairs | number of pairs | mean residual correlation (95% interval) | joint failures, observed / expected (95% interval) |', '|---|---|---|---|']
for k in groups:
    r = np.array(reps[k]); c = ci(r[:, 0]); q = ci(r[:, 1])
    L.append('| %s | %d | %.3f (%.3f to %.3f) | %.3f (%.3f to %.3f) |' % (k, base[k][2], base[k][0], c[0], c[1], base[k][1], q[0], q[1]))
dc = ci(reps['diff corr']); dr = ci(reps['diff ratio'])
L += ['', 'Same model minus different model, residual correlation: **%.3f (95%% interval %.3f to %.3f)**; label-shuffle p = %.4f.' % (d0, dc[0], dc[1], pval),
      'Joint-failure ratio, same model over different model: **%.3f (%.3f to %.3f)**.' % (base['same model'][1] / base['different model (all)'][1], dr[0], dr[1]), '',
      '## Reading it',
      '- A residual correlation of 0 and a ratio of 1 mean that difficulty and ability explain the joint failures. The different-maker row shows what the one-parameter model leaves even between unrelated systems (jobs are not hard on one scale only).',
      '- The same-model excess is the part that a shared underlying model adds on top of that. It is a correlation of residuals, not a count of catastrophes.',
      '- Limits: the model label is the first model named in the metadata; multi-model systems are counted under it; %d systems name none. Systems that share a model often share a date, a scaffold lineage and an ability level too, so this is association, not the effect of the model. One exam, each system run once.' % (I - n_named)]
open(os.path.join(HERE, 'public', 'SHARED-FAULT.md'), 'w').write('\n'.join(L) + '\n'); print('\n'.join(L[-14:]))
