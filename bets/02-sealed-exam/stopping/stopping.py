#!/usr/bin/env python3
"""Stop an exam early once the verdict on a new version is clear.

An exam is a fixed list of N tasks, each passed or failed.  The old version's
result on every task is on file.  The new version's results arrive one task at
a time, in an order this library chooses.  After each result the library says
either "run this task next" or "stop: the new version is better / worse /
within the margin", and the share of wrong verdicts is bounded in advance.

How it works, in four steps.

1. Tasks are drawn at random without replacement.  Before each draw the
   library writes down, for every task left, a guess f_i of (new - old) on it
   and a probability q_i of drawing it.  After drawing task I and seeing its
   result d_I = new_I - old_I it forms

       X = (gap seen so far) + (sum of f_i over tasks left) + (d_I - f_I) / q_I

   Averaged over the draw, X equals the full-exam gap exactly, whatever the
   guesses are.  Good guesses make X less noisy; bad ones cost tasks, never
   validity.

2. For a claim such as "the full gap is at most c" it places bets that lose
   money on average if the claim is true.  If the stake is multiplied by
   1/alpha, the claim is rejected.  A true claim is rejected with probability
   at most alpha (Ville's inequality), however long the exam runs and whenever
   it stops.

3. Six such claims are tested at once: gap <= 0, gap >= 0, gap <= -m,
   gap >= -m, gap <= +m, gap >= +m.  "Better" needs gap <= 0 rejected,
   "worse" needs gap >= 0 rejected, "within the margin" needs both gap <= -m
   and gap >= +m rejected.  A wrong verdict needs a true claim rejected; at
   most two true claims can lead to one, so the share of wrong verdicts is at
   most 2 * alpha, and at most alpha when the true gap is not zero and lies
   strictly inside the margin.

4. The guesses come from a small factor model of which tasks systems pass,
   fitted on past systems (Predictor), updated after every result, and, when
   the old version's results are on file, from those results too.

The randomness in the guarantee is the order of the tasks only.  It says
nothing about what a second run of the same system would score.

Needs Python 3.9 or later and numpy.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import namedtuple

import numpy as np

__all__ = ["Predictor", "Comparison", "Verdict", "STAKES"]

# Fixed shares of the stake bet on each draw; the wealth is their average.
STAKES = np.array([0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.7, 0.9])

Verdict = namedtuple("Verdict", "label tasks_used code")
Verdict.__doc__ = """label: 'better', 'worse', 'within' (the margin) or 'tie'
(equal scores, known only after every task); tasks_used: results seen when the
verdict was reached; code: +1, -1 or 0."""

_Proposal = namedtuple("_Proposal", "task base lo hi q f spread left")


class Predictor:
    """A factor model of which tasks a system passes, learned from past systems.

    features: N x k, one row per task (a constant, the past pass rate, and
    `factors` directions from a singular value decomposition).  A system is a
    weight vector w with pass probability features @ w; `mean` and `cov` are
    the mean and covariance of the past systems' weights and `noise` the
    residual variance.
    """

    def __init__(self, features, mean, cov, noise):
        self.features = np.asarray(features, float)
        self.mean = np.asarray(mean, float)
        self.cov = np.asarray(cov, float)
        self.noise = float(noise)

    @classmethod
    def fit(cls, past, factors=6):
        """past: systems x tasks array of 0/1, from systems OTHER than the two compared."""
        P = np.asarray(past, float)
        if P.ndim != 2 or P.shape[0] < 3:
            raise ValueError("need results of at least 3 past systems")
        k = max(0, min(int(factors), P.shape[0] - 2))
        N = P.shape[1]
        p = P.mean(0)
        _, _, V = np.linalg.svd(P - p, full_matrices=False)
        Phi = np.c_[np.ones(N), p, V[:k].T * np.sqrt(N)]
        W = np.linalg.lstsq(Phi, P.T, rcond=None)[0].T
        mean = W.mean(0)
        cov = np.cov(W.T) + 1e-4 * np.eye(k + 2)
        noise = np.mean((P - W @ Phi.T) ** 2) * 1.15
        return cls(Phi, mean, cov, noise)

    def save(self, path):
        np.savez(path, features=self.features, mean=self.mean, cov=self.cov, noise=self.noise)

    @classmethod
    def load(cls, path):
        z = np.load(path)
        return cls(z["features"], z["mean"], z["cov"], float(z["noise"]))


class Comparison:
    """One exam of a new version against an old one.

        c = Comparison(500, old=old_results, predictor=p, margin_points=4)
        while not c.done:
            task = c.next_task()
            c.record(task, passed=run(task))
        print(c.verdict)

    n_tasks        number of tasks in the exam.
    old            the old version's 0/1 result on every task, if on file.
                   Without it, pass old_passed to record().
    predictor      a Predictor fitted on past systems, or None for a plain
                   uniformly random order with no guesses.
    margin_points  m, in points of the score (4 means 4 points of 100).  With
                   a margin the question is three-way: better, worse or within
                   m points.  Without one it is "which is better?".
    alpha          error rate of each one-sided test (see module docstring).
    explore        share of the draw probability spread evenly over all tasks.
    kelly          weight of the predictor-sized stake (0 turns it off).
    stop_on        'three-way' or 'sign'.  With a margin and 'sign' the exam
                   runs until better/worse is decided, and .three_way records
                   when the three-way verdict would have stopped it.
    seed, rng      the order is random; fix the seed before the exam starts.
                   rng needs .random() and .randint(n) or .integers(n).
    """

    def __init__(self, n_tasks, *, old=None, predictor=None, margin_points=None,
                 alpha=0.05, explore=0.5, kelly=1.0, stop_on=None, seed=0, rng=None):
        N = self.n_tasks = int(n_tasks)
        if N < 1:
            raise ValueError("an exam needs at least one task")
        if not 0 < alpha < 1:
            raise ValueError("alpha must be between 0 and 1")
        if not 0 < explore <= 1:
            raise ValueError("explore must be in (0, 1]: every task needs a chance of being drawn")
        self.alpha, self.explore, self.kelly = float(alpha), float(explore), float(kelly)
        self._old = None if old is None else np.asarray(old, float)
        if self._old is not None and self._old.shape != (N,):
            raise ValueError("old must hold one result per task")
        # Legacy generator by default: the same stream as the published measurement.
        self._rng = rng if rng is not None else np.random.RandomState(seed)
        if margin_points is None:
            self.margin = None
            self._c = np.array([0.0])
        else:
            if margin_points <= 0:
                raise ValueError("margin_points must be positive")
            self.margin = margin_points * N / 100.0   # in tasks
            self._c = np.array([0.0, -self.margin, self.margin])
        self.stop_on = stop_on or ("sign" if self.margin is None else "three-way")
        if self.stop_on not in ("sign", "three-way") or (self.stop_on == "three-way" and self.margin is None):
            raise ValueError("stop_on is 'sign', or 'three-way' with a margin")
        T = len(self._c)
        self._up = np.ones((T, len(STAKES)))     # wealth against "gap <= c"
        self._down = np.ones((T, len(STAKES)))   # wealth against "gap >= c"
        self._kup, self._kdown = np.ones(T), np.ones(T)
        self._when = np.full(T, -1)
        self._what = np.zeros(T, int)
        self.sign = None        # (tasks used, code) for "which is better?"
        self.three_way = None   # (tasks used, code) for the three-way question
        self.used = 0
        self._gap = 0.0         # new passes minus old passes, on tasks seen
        self._left = np.ones(N, bool)
        self._model = predictor is not None
        if self._model:
            Phi = predictor.features
            if Phi.shape[0] != N:
                raise ValueError("predictor was fitted on a different number of tasks")
            k = Phi.shape[1]
            known = self._old is not None
            kk = k + (1 if known else 0)
            self._F = np.zeros((N, kk))
            self._F[:, :k] = Phi
            self._mA = np.zeros(kk)
            self._mA[:k] = predictor.mean
            self._PA = np.zeros((kk, kk))
            self._PA[:k, :k] = predictor.cov
            self._mB, self._PB = self._mA.copy(), self._PA.copy()
            if known:   # one more feature: how far the old version departs from the model
                self._F[:, k] = self._old - Phi @ predictor.mean
                self._PA[k, k] = 0.04
            self._noise = predictor.noise
        else:
            self._order = list(range(N))
        self._proposal = None
        self._propose()
        self._judge()

    # ---- public ---------------------------------------------------------
    @property
    def done(self):
        return (self.sign if self.stop_on == "sign" else self.three_way) is not None

    @property
    def verdict(self):
        """None while the exam should go on, else a Verdict."""
        r = self.sign if self.stop_on == "sign" else self.three_way
        if r is None:
            return None
        zero = "tie" if self.stop_on == "sign" else "within"
        return Verdict({1: "better", -1: "worse", 0: zero}[r[1]], r[0], r[1])

    @property
    def error_bound(self):
        """Largest share of wrong verdicts, over the random order of tasks."""
        return min(1.0, 2 * self.alpha)

    def next_task(self):
        """Index of the task to run next, or None once the verdict is in."""
        if self.done or self._proposal is None:
            return None
        return self._proposal.task

    def record(self, task, passed, old_passed=None):
        """Report the new version's result on the task next_task() named."""
        p = self._proposal
        if self.done or p is None:
            raise RuntimeError("the exam is over")
        if task != p.task:
            raise ValueError(f"expected the result of task {p.task}, got task {task}")
        if self._old is not None:
            b = self._old[task]
        elif old_passed is None:
            raise ValueError("old results are not on file: pass old_passed")
        else:
            b = float(bool(old_passed))
        a = float(bool(passed))
        d = a - b
        c = self._c
        X = p.base + ((d - p.f) / p.q if self._model else d * p.left) - c
        live = self._when < 0
        with np.errstate(divide="ignore", invalid="ignore"):
            up = 1 + (STAKES[None, :] * X[:, None]) / (-p.lo)[:, None]
            down = 1 - (STAKES[None, :] * X[:, None]) / p.hi[:, None]
        self._up[live & (p.lo < 0)] *= up[live & (p.lo < 0)]
        self._down[live & (p.hi > 0)] *= down[live & (p.hi > 0)]
        mix = self._model and self.kelly > 0
        if mix:   # one more bet, sized by the predictor's own estimate of the gap
            for j in np.flatnonzero(live):
                e = p.base - c[j]
                lam = self.kelly * e / (e * e + p.spread)
                lo, hi = p.lo[j], p.hi[j]
                if lam > 0:
                    self._kup[j] *= 1 + min(lam, 0.9 / -lo if lo < 0 else lam) * X[j]
                else:
                    self._kdown[j] *= 1 - min(-lam, 0.9 / hi if hi > 0 else -lam) * X[j]
        self._gap += d
        self._left[task] = False
        self.used += 1
        wu, wd = self._up.mean(1), self._down.mean(1)
        if mix:
            wu, wd = 0.5 * wu + 0.5 * self._kup, 0.5 * wd + 0.5 * self._kdown
        rest = self.n_tasks - self.used
        for j in np.flatnonzero(live):
            if wu[j] >= 1 / self.alpha:
                self._decide(j, 1)
            elif wd[j] >= 1 / self.alpha:
                self._decide(j, -1)
            elif self._gap - rest > c[j]:     # certain whatever the rest does
                self._decide(j, 1)
            elif self._gap + rest < c[j]:
                self._decide(j, -1)
            elif rest == 0:
                self._decide(j, 0)
        if self._model:
            x = self._F[task]
            self._mA, self._PA = _kalman(self._mA, self._PA, x, a, self._noise)
            if self._old is None:
                self._mB, self._PB = _kalman(self._mB, self._PB, x, b, self._noise)
        self._propose()
        self._judge()

    # ---- internals ------------------------------------------------------
    def _decide(self, j, code):
        self._when[j], self._what[j] = self.used, code

    def _judge(self):
        if self._when[0] >= 0:
            first = (int(self._when[0]), int(self._what[0]))
            self.sign = self.sign or first
            if self.margin is not None:
                self.three_way = self.three_way or first
        elif self.margin is not None and self.three_way is None \
                and self._when[1] >= 0 and self._what[1] == 1 \
                and self._when[2] >= 0 and self._what[2] == -1:
            self.three_way = (int(max(self._when[1], self._when[2])), 0)

    def _randbelow(self, n):
        r = self._rng
        return int(r.randint(n) if hasattr(r, "randint") else r.integers(n))

    def _propose(self):
        """Choose the next task and fix, before its result is seen, everything the bet uses."""
        N, n = self.n_tasks, self.n_tasks - self.used
        self._proposal = None
        if n == 0 or (self._when >= 0).all():
            return
        if not self._model:
            task = self._order.pop(self._randbelow(n))
            base, lo, hi, q, f, spread = self._gap, -float(n), float(n), None, 0.0, 0.0
        else:
            left = self._left
            w = left.astype(float)
            pA = np.minimum(np.maximum(self._F @ self._mA, 0.03), 0.97)
            if self._old is not None:
                pB, v = self._old, pA * (1 - pA)
                dlo, dhi = -pB, 1.0 - pB
            else:
                pB = np.minimum(np.maximum(self._F @ self._mB, 0.03), 0.97)
                v = pA * (1 - pA) + pB * (1 - pB)
                dlo, dhi = -1.0, 1.0
            fi = pA - pB
            qi = np.sqrt(v) * w
            total = np.cumsum(qi)[-1]
            base = self._gap + np.cumsum(fi * w)[-1]
            u = self._rng.random()
            qi = ((1 - self.explore) * qi / total + self.explore / n) * w
            task = int(np.searchsorted(np.cumsum(qi), u, side="right"))
            if task >= N:   # rounding at the very end of the range
                task = int(np.flatnonzero(left)[-1])
            qs = np.where(left, qi, 1.0)
            lo = np.min(np.where(left, (dlo - fi) / qs, np.inf))
            hi = np.max(np.where(left, (dhi - fi) / qs, -np.inf))
            spread = np.cumsum(v / qs * w)[-1]
            q, f = qi[task], fi[task]
        lo = base + lo - self._c   # the smallest and largest X this draw can give
        hi = base + hi - self._c
        for j in np.flatnonzero(self._when < 0):
            if lo[j] > 0:
                self._decide(j, 1)
            elif hi[j] < 0:
                self._decide(j, -1)
        self._proposal = _Proposal(task, base, lo, hi, q, f, spread, n)


def _kalman(m, P, x, y, noise):
    Px = P @ x
    de = noise + x @ Px
    return m + Px * ((y - x @ m) / de), P - np.outer(Px, Px) / de


# ---- command line -----------------------------------------------------------
def read_results(path, tasks=None):
    """A results file is JSON: {"task": true/false, ...}, or SWE-bench's
    {"resolved": ["task", ...]} (tasks not listed failed)."""
    with open(path) as fh:
        d = json.load(fh)
    if isinstance(d, dict) and isinstance(d.get("resolved"), list):
        if tasks is None:
            raise SystemExit(f"{path} lists only passes: give --tasks")
        won = set(d["resolved"])
        return {t: t in won for t in tasks}
    if not isinstance(d, dict):
        raise SystemExit(f"{path}: expected a JSON object")
    return {t: bool(v) for t, v in d.items()}


def _vector(res, tasks, path):
    missing = [t for t in tasks if t not in res]
    if missing:
        raise SystemExit(f"{path}: no result for {len(missing)} tasks, e.g. {missing[0]}")
    return np.array([res[t] for t in tasks], float)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Run an exam task by task and stop when the verdict on the new version is clear.")
    ap.add_argument("--old", required=True, help="the old version's results (JSON)")
    ap.add_argument("--tasks", help="file with one task id per line (default: the keys of --old)")
    ap.add_argument("--past", nargs="*", default=[], help="results of other, earlier systems, to fit the predictor")
    ap.add_argument("--new", help="the new version's full results: replay them instead of asking")
    ap.add_argument("--margin", type=float, default=4.0, help="points within which the two count as equal; 0 for none")
    ap.add_argument("--alpha", type=float, default=0.05, help="error rate of each one-sided test")
    ap.add_argument("--seed", type=int, default=0, help="fixes the order of tasks; choose it before the exam")
    a = ap.parse_args(argv)

    tasks = None
    if a.tasks:
        with open(a.tasks) as fh:
            tasks = [ln.strip() for ln in fh if ln.strip()]
    old_res = read_results(a.old, tasks)
    tasks = tasks or sorted(old_res)
    old = _vector(old_res, tasks, a.old)
    predictor = None
    if len(a.past) >= 3:
        predictor = Predictor.fit(np.array([_vector(read_results(p, tasks), tasks, p) for p in a.past]))
    elif a.past:
        print("fewer than 3 past systems: using a plain random order", file=sys.stderr)
    new = _vector(read_results(a.new, tasks), tasks, a.new) if a.new else None
    c = Comparison(len(tasks), old=old, predictor=predictor, margin_points=a.margin or None,
                   alpha=a.alpha, seed=a.seed)
    while not c.done:
        i = c.next_task()
        if new is not None:
            passed = bool(new[i])
        else:
            print(tasks[i], flush=True)
            line = sys.stdin.readline()
            if not line:
                raise SystemExit("input ended before the verdict")
            word = line.strip().lower()
            if word not in ("1", "0", "pass", "fail", "true", "false"):
                raise SystemExit(f"expected pass or fail, got {word!r}")
            passed = word in ("1", "pass", "true")
        c.record(i, passed)
    v = c.verdict
    print(json.dumps({
        "verdict": v.label,
        "tasks_used": v.tasks_used,
        "tasks": len(tasks),
        "share_saved": round(1 - v.tasks_used / len(tasks), 4),
        "margin_points": a.margin or None,
        "wrong_verdicts_at_most": c.error_bound,
        "order": "predictor" if predictor is not None else "plain random",
        "seed": a.seed,
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
