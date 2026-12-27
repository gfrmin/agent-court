"""The three rivals of SPEC.md.  Same interface as the model:
    forecast(audit, systems_meta, jobs_meta) -> {'count_pmf': (k, n+1), 'total_ceiling_95': float, 'total_pmf': (n*k+1,)}
Fitted only on public/ (old systems x known jobs).  numpy only.

  independence     each agent fails at its own audit rate (half-count added); independent across agents and jobs.
  hard_jobs        Rasch model with a random job difficulty: P(agent i solves job j) = sigmoid(theta_i - b_j).
                   The distribution of b is a mixture of Gaussians fitted by marginal maximum likelihood (EM, the
                   integral over b done numerically on a grid) on old systems x known jobs.  A new agent's theta is
                   the value that maximises the likelihood of its audit, each known job's difficulty integrated
                   against its posterior from the old systems.  An unseen job's difficulty is a fresh draw; given
                   it, agents fail independently.  No job features, no system families.
  three_scenarios  base = independence; with probability 5% a bad day on which every agent's failure rate is
                   doubled (capped at 1); with probability 1% all fail.  The scenario is one draw per job for the
                   per-job count and one draw for the whole book for the total (a "day" covers the book).
"""
import os, numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, 'public')


def pb_pmf(q):
    """Poisson-binomial pmf.  q: (..., n) failure probabilities -> (..., n+1) pmf of the number of failures."""
    q = np.asarray(q, float); n = q.shape[-1]
    out = np.zeros(q.shape[:-1] + (n + 1,)); out[..., 0] = 1.0
    for i in range(n):
        qi = q[..., i:i + 1]
        nxt = out * (1 - qi); nxt[..., 1:] += out[..., :-1] * qi; out = nxt
    return out


def conv_power(p, k):
    """Distribution of the sum of k independent copies of a variable with pmf p."""
    result = np.array([1.0]); base = np.asarray(p, float); e = int(k)
    while e:
        if e & 1: result = np.convolve(result, base)
        e >>= 1
        if e: base = np.convolve(base, base)
    result = np.clip(result, 0, None)
    return result / result.sum()


def ceiling95(total_pmf, level=0.95):
    """Smallest c with P(total > c) <= 1 - level."""
    cdf = np.cumsum(total_pmf)
    return float(np.searchsorted(cdf, level - 1e-12))


def _sig(x): return 1.0 / (1.0 + np.exp(-x))
def _logsig(x): return -np.logaddexp(0.0, -x)


class Rivals:
    def __init__(self, M_train, n_comp=3, grid=np.linspace(-14, 14, 225), iters=300):
        """M_train: (old systems, known jobs) 0/1, 1 = solved.  Columns in the order the audit will use."""
        self.M = np.asarray(M_train, float); self.g = np.asarray(grid, float); self.n_comp = n_comp
        self._fit(iters)

    # ---- hard jobs: marginal maximum likelihood, EM over the gridded difficulty ----------------------------
    def _fit(self, iters):
        X = self.M; I, J = X.shape; g = self.g
        s = X.sum(1); theta = np.log((s + 0.5) / (J - s + 0.5))
        pj = (X.sum(0) + 0.5) / (I + 1); b0 = theta.mean() - np.log(pj / (1 - pj))
        K = self.n_comp
        mu = np.quantile(b0, (np.arange(K) + 0.5) / K); sd = np.full(K, b0.std() / K + 0.5); pi = np.full(K, 1.0 / K)
        dg = g[1] - g[0]; prev = -np.inf
        for it in range(iters):
            comp = pi[:, None] * np.exp(-0.5 * ((g[None] - mu[:, None]) / sd[:, None]) ** 2) / sd[:, None]   # (K, G)
            w = comp.sum(0); w /= w.sum()
            A = _logsig(theta[:, None] - g[None]); B = _logsig(g[None] - theta[:, None])                   # (I, G)
            L = X.T @ A + (1 - X).T @ B + np.log(w + 1e-300)[None]                                           # (J, G)
            mx = L.max(1, keepdims=True); post = np.exp(L - mx); norm = post.sum(1, keepdims=True); post /= norm
            ll = float((mx[:, 0] + np.log(norm[:, 0])).sum())
            # M-step, difficulty mixture
            r = comp / (comp.sum(0, keepdims=True) + 1e-300)             # (K, G) share of each component at each grid point
            m = post.sum(0)                                              # (G,) expected number of jobs at each grid point
            nk = (r * m).sum(1) + 1e-9
            pi = nk / nk.sum(); mu = (r * m * g).sum(1) / nk
            sd = np.sqrt((r * m * (g[None] - mu[:, None]) ** 2).sum(1) / nk); sd = np.maximum(sd, 2 * dg)
            # M-step, abilities (Newton, with a very weak N(0, 10^2) prior so that all-fail rows stay finite)
            for _ in range(3):
                P = _sig(theta[:, None] - g[None])
                grad = s - P @ m - theta / 100.0; hess = -(P * (1 - P)) @ m - 1 / 100.0
                theta = np.clip(theta - grad / hess, g[0] + 1, g[-1] - 1)
            if abs(ll - prev) < 1e-7 * abs(ll): break
            prev = ll
        comp = pi[:, None] * np.exp(-0.5 * ((g[None] - mu[:, None]) / sd[:, None]) ** 2) / sd[:, None]
        self.w = comp.sum(0) / comp.sum(); self.pi, self.mu, self.sd = pi, mu, sd
        self.theta_old = theta; self.loglik = ll; self.post = post
        # for abilities of new agents: P(solve known job j | theta_t), difficulty integrated against its posterior
        self.tgrid = np.linspace(g[0] + 1, g[-1] - 1, 1301)
        Pjt = np.clip(post @ _sig(self.tgrid[None] - g[:, None]), 1e-12, 1 - 1e-12)                          # (J, T)
        self.logP, self.log1P = np.log(Pjt), np.log(1 - Pjt)

    def ability(self, audit):
        a = np.asarray(audit, float)
        ll = a @ self.logP + (1 - a) @ self.log1P - self.tgrid[None] ** 2 / 200.0
        return self.tgrid[np.argmax(ll, 1)]

    # ---- the three forecasters -----------------------------------------------------------------------------
    @staticmethod
    def _pack(count, k, total):
        return {'count_pmf': np.tile(count[None], (k, 1)), 'total_ceiling_95': ceiling95(total), 'total_pmf': total}

    @staticmethod
    def _own_rate(audit):
        a = np.asarray(audit, float); J = a.shape[1]
        return ((J - a.sum(1)) + 0.5) / (J + 1.0)

    def independence(self, audit, systems_meta=None, jobs_meta=None):
        k = len(jobs_meta); count = pb_pmf(self._own_rate(audit))
        return self._pack(count, k, conv_power(count, k))

    def hard_jobs(self, audit, systems_meta=None, jobs_meta=None):
        k = len(jobs_meta); theta = self.ability(audit)
        q = 1.0 - _sig(theta[None] - self.g[:, None])        # (G, n) failure probability at each difficulty
        count = self.w @ pb_pmf(q)                           # numerical integral over the difficulty
        count = np.clip(count, 0, None); count /= count.sum()
        return self._pack(count, k, conv_power(count, k))

    def three_scenarios(self, audit, systems_meta=None, jobs_meta=None):
        k = len(jobs_meta); q = self._own_rate(audit); n = len(q)
        base = pb_pmf(q); bad = pb_pmf(np.minimum(1.0, 2 * q)); allf = np.zeros(n + 1); allf[n] = 1.0
        count = 0.94 * base + 0.05 * bad + 0.01 * allf
        tall = np.zeros(n * k + 1); tall[-1] = 1.0
        total = 0.94 * conv_power(base, k) + 0.05 * conv_power(bad, k) + 0.01 * tall
        return self._pack(count, k, total)

    def all(self):
        return {'independence': self.independence, 'hard_jobs': self.hard_jobs, 'three_scenarios': self.three_scenarios}


_default = None
def default():
    """The rivals fitted on public/old_known.npz (all old systems x the 300 known jobs)."""
    global _default
    if _default is None:
        _default = Rivals(np.load(os.path.join(PUBLIC, 'old_known.npz'))['M'])
    return _default

def forecast_independence(audit, systems_meta, jobs_meta): return default().independence(audit, systems_meta, jobs_meta)
def forecast_hard_jobs(audit, systems_meta, jobs_meta): return default().hard_jobs(audit, systems_meta, jobs_meta)
def forecast_three_scenarios(audit, systems_meta, jobs_meta): return default().three_scenarios(audit, systems_meta, jobs_meta)
forecast = forecast_hard_jobs
