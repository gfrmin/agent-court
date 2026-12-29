#!/usr/bin/env python3
"""Rebuild the early-stopping measurement from the public SWE-bench/experiments repository.

    python3 reproduce.py                    # clones the repository at the pinned commit
    python3 reproduce.py --repo CHECKOUT    # or reads a local checkout

Data: evaluation/verified/*/results/results.json, one file per submitted
system, listing the tasks it resolved out of the 500 of SWE-bench Verified.
Systems that resolved 10% or less, or whose results repeat an earlier system's
exactly, are dropped.  The rest are ordered by the date in their name; all but
the 45 newest fit the predictor and the 45 newest are compared with each
other, every ordered pair (new, old) once.  "Truth" is the verdict from all
500 tasks.

Prints four tables; README.md explains them.  About a minute on four cores.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stopping import Comparison, Predictor  # noqa: E402

URL = "https://github.com/SWE-bench/experiments.git"
COMMIT = "40f164d5b8f1d249bf95a6df8b74b577fd8e519d"   # 3 September 2026
WANTED = "/evaluation/verified/*/results/results.json"
N_TASKS = 500
HELD_OUT = 45
MARGIN_POINTS = 4
CLOSE_POINTS = 5
BINS = [(0, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 20), (20, 99)]


# ---- data -------------------------------------------------------------------
def clone(dest):
    """Fetch only the result files of the pinned commit (a few megabytes)."""
    def git(*a):
        subprocess.run(["git", *a], check=True)
    git("clone", "--quiet", "--filter=blob:none", "--no-checkout", URL, dest)
    git("-C", dest, "sparse-checkout", "set", "--no-cone", WANTED)
    git("-C", dest, "checkout", "--quiet", COMMIT)
    return dest


def head_of(repo):
    try:
        return subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], check=True,
                              capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def load(repo, split="verified", n_tasks=N_TASKS):
    """Returns (names, systems x tasks 0/1 matrix), systems ordered oldest first.

    Columns are the tasks any system ever resolved, in sorted order, then
    all-zero columns for the tasks nobody resolved (their names are not in
    these files and are not needed)."""
    solved = {}
    for path in sorted(glob.glob(os.path.join(repo, "evaluation", split, "*", "results", "results.json"))):
        try:
            with open(path) as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            print("unreadable, skipped:", path, file=sys.stderr)
            continue
        solved[path.split(os.sep)[-3]] = set(d.get("resolved", []))
    if not solved:
        raise SystemExit(f"no results under {repo}/evaluation/{split}")
    ids = sorted(set().union(*solved.values()))
    if len(ids) > n_tasks:
        raise SystemExit(f"{len(ids)} task names, more than the exam's {n_tasks}")
    col = {t: i for i, t in enumerate(ids)}
    M = np.zeros((len(solved), n_tasks), np.int8)
    for s, won in enumerate(solved.values()):
        for t in won:
            M[s, col[t]] = 1
    names = np.array(list(solved))
    keep = M.mean(1) > 0.1
    names, M = names[keep], M[keep]
    first = np.sort(np.unique(M, axis=0, return_index=True)[1])   # drop exact repeats
    names, M = names[first], M[first]
    order = np.argsort([n[:8] for n in names], kind="stable")     # names start YYYYMMDD
    return names[order], M[order]


# ---- sequential runs (in worker processes) ----------------------------------
_W = {}


def _init(old_systems, new_systems):
    _W["targ"] = new_systems.astype(float)
    _W["p3"] = Predictor.fit(old_systems, 3)
    _W["p6"] = Predictor.fit(old_systems, 6)


def _run(A, B, seed, **kw):
    c = Comparison(len(A), seed=seed, **kw)
    while not c.done:
        i = c.next_task()
        c.record(i, A[i], B[i])
    return c


def release_job(arg):
    """The method as packaged: three-way question, 4-point margin, three ways of running it."""
    i, j = arg
    A, B = _W["targ"][i], _W["targ"][j]
    seed = i * 50 + j
    kw = dict(margin_points=MARGIN_POINTS, stop_on="sign")   # run on to better/worse; log the three-way stop
    out = [A.sum() - B.sum()]
    for extra in (dict(),                                    # plain random order, no predictor
                  dict(predictor=_W["p6"]),                  # predictor, old version's results not used
                  dict(predictor=_W["p6"], old=B)):          # predictor and old version's results on file
        c = _run(A, B, seed, **kw, **extra)
        out += [*c.sign, *c.three_way]
    return out


def first_job(arg):
    """The first held-out measurement: 'which is better?', no predictor-sized stake."""
    i, j, s = arg
    A, B = _W["targ"][i], _W["targ"][j]
    seed = 1000 * s + i * 50 + j
    out = [A.sum() - B.sum()]
    for extra in (dict(),
                  dict(predictor=_W["p3"]),
                  dict(predictor=_W["p6"], old=B)):
        out += [*_run(A, B, seed, kelly=0.0, **extra).sign]
    return out


# ---- fixed random subsets ----------------------------------------------------
def fixed_sign(targ, n=100, draws=200, seed=5):
    """How often the sign of the gap on n random tasks equals its sign on all tasks."""
    rng = np.random.default_rng(seed)
    N = targ.shape[1]
    gaps, agree = [], []
    for i in range(len(targ)):
        for j in range(i + 1, len(targ)):
            D = targ[i].astype(int) - targ[j].astype(int)
            if D.sum():
                K = np.array([rng.permutation(N) for _ in range(draws)])
                part = np.cumsum(D[K], 1)[:, n - 1]
                gaps.append(abs(D.sum()) / N * 100)
                agree.append((np.sign(part) == np.sign(D.sum())).mean())
    return np.array(gaps), np.array(agree)


def fixed_three_way(targ, n=100, draws=200, seed=7):
    """Three-way verdict read straight off n random tasks: within if the gap on
    them is under the margin, else its sign.  Counted wrong as the sequential
    verdicts are.  Not in the original notes."""
    rng = np.random.default_rng(seed)
    N = targ.shape[1]
    gaps, wrong = [], []
    for i in range(len(targ)):
        for j in range(len(targ)):
            g = int(targ[i].sum()) - int(targ[j].sum())
            if i < j and abs(g) / N * 100 < CLOSE_POINTS:
                D = targ[i].astype(int) - targ[j].astype(int)
                K = np.array([rng.permutation(N) for _ in range(draws)])
                part = np.cumsum(D[K], 1)[:, n - 1] * 100.0 / n      # points
                v = np.where(abs(part) < MARGIN_POINTS, 0, np.sign(part))
                gaps.append(g)
                wrong.append(is_wrong(v, g, N).mean())
    return np.array(gaps), np.array(wrong)


def is_wrong(verdict, gap, n_tasks=N_TASKS):
    """verdict +1 better, -1 worse, 0 within the margin; gap in tasks on the full exam."""
    return ((verdict == 0) & (abs(gap) >= MARGIN_POINTS * n_tasks / 100)) | \
           ((verdict != 0) & (verdict != np.sign(gap)))


# ---- report -----------------------------------------------------------------
def pct(x):
    return "%.1f%%" % (100 * x)


def report(R1, R2, fs, f3, N=N_TASKS, out=print):
    R1 = np.array(R1, float)
    g = R1[:, 0]
    pts = abs(g) / N * 100
    close = pts < CLOSE_POINTS
    names = ("old version on file + predictor", "predictor only (old results unused)", "plain random order")
    cols = (2, 1, 0)

    out(f"\nTable 1. Better, worse or within {MARGIN_POINTS} points? Pairs under {CLOSE_POINTS} points apart "
        f"({int(close.sum())} runs)")
    out("  %-38s %12s %12s %8s" % ("", "tasks saved", "(median)", "wrong"))
    for name, k in zip(names, cols):
        T, v = R1[close, 3 + 4 * k], R1[close, 4 + 4 * k]
        out("  %-38s %12s %12s %8s" % (name, pct(1 - T.mean() / N), pct(1 - np.median(T) / N),
                                       pct(is_wrong(v, g[close], N).mean())))
    out("  %-38s %12s %12s %8s   (rule added here, not in the notes)"
        % ("fixed random 100 tasks", pct(1 - 100 / N), pct(1 - 100 / N), pct(f3[1].mean())))

    out(f"\nTable 2. The same three-way question by size of the true gap, all {len(R1)} runs: tasks saved (wrong)")
    out("  %-9s %5s  %-16s %-16s %-16s" % ("gap, pts", "runs", "old on file", "predictor only", "plain"))
    for lo, hi in BINS + [(0, 99)]:
        m = (pts >= lo) & (pts < hi)
        row = "  %-9s %5d " % ("all" if hi - lo == 99 else f"{lo}-{hi}" if hi < 99 else f"{lo}+", m.sum())
        for k in cols:
            T, v = R1[m, 3 + 4 * k], R1[m, 4 + 4 * k]
            row += " %-16s" % ("%s (%s)" % (pct(1 - T.mean() / N), pct(is_wrong(v, g[m], N).mean())))
        out(row)

    out("\nTable 3. Fixed random 100 tasks: how often the better system on them is the better on all 500")
    out("  " + "   ".join("%s pts: %.0f%%" % (f"{lo}-{hi}" if hi < 99 else f"{lo}+",
                                             100 * fs[1][(fs[0] >= max(lo, 0.01)) & (fs[0] < hi)].mean())
                          for lo, hi in BINS))

    if R2 is not None:
        R2 = np.array(R2, float)
        g2 = R2[:, 0]
        p2 = abs(g2) / N * 100
        out("\nTable 4. Which is better? Share of the 500 tasks NEEDED, mean, by true gap "
            f"({int((g2 != 0).sum())} runs, 3 orders a pair,")
        out("         first held-out measurement: no predictor-sized stake).  Wrong verdicts in brackets.")
        out("  %-9s %5s  %-14s %-14s %-14s" % ("gap, pts", "runs", "plain", "predictor", "old on file"))
        for lo, hi in BINS + [(0, 99)]:
            m = (p2 >= max(lo, 0.01)) & (p2 < hi)
            row = "  %-9s %5d " % ("all" if hi - lo == 99 else f"{lo}-{hi}" if hi < 99 else f"{lo}+", m.sum())
            for k in range(3):
                T, v = R2[m, 1 + 2 * k], R2[m, 2 + 2 * k]
                row += " %-14s" % ("%.0f%% (%s)" % (100 * T.mean() / N, pct((v != np.sign(g2[m])).mean())))
            if hi - lo == 99:
                row += " medians " + " / ".join("%.0f%%" % (100 * np.median(R2[m, 1 + 2 * k]) / N) for k in range(3))
            out(row)


def measure(M, workers=4, first=True, held_out=HELD_OUT, progress=None):
    pool_m, targ = M[:len(M) - held_out], M[len(M) - held_out:]
    n = len(targ)
    with Pool(workers, initializer=_init, initargs=(pool_m, targ)) as p:
        R1 = p.map(release_job, [(i, j) for i in range(n) for j in range(n) if i != j], chunksize=20)
        if progress:
            progress("three-way runs done")
        R2 = p.map(first_job, [(i, j, s) for i in range(n) for j in range(i + 1, n) for s in range(3)],
                   chunksize=20) if first else None
    return R1, R2, fixed_sign(targ), fixed_three_way(targ)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", help="local checkout of SWE-bench/experiments (default: clone the pinned commit)")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--skip-first", action="store_true", help="leave out table 4 (halves the time)")
    a = ap.parse_args(argv)
    t0 = time.time()
    tmp = None
    if a.repo:
        repo, head = a.repo, head_of(a.repo)
        if head != COMMIT:
            print(f"warning: {repo} is at {head}, the measurement was made at {COMMIT}", file=sys.stderr)
    else:
        tmp = tempfile.TemporaryDirectory(prefix="swe-bench-experiments-")
        repo = clone(os.path.join(tmp.name, "experiments"))
        head = COMMIT
    names, M = load(repo)
    if tmp:
        tmp.cleanup()
    S = len(M)
    print(f"SWE-bench/experiments at {head}")
    print(f"{S} systems x {M.shape[1]} tasks; predictor fitted on the {S - HELD_OUT} oldest "
          f"({names[0][:8]} to {names[S - HELD_OUT - 1][:8]}), tested on the {HELD_OUT} newest "
          f"({names[S - HELD_OUT][:8]} to {names[-1][:8]})")
    R1, R2, fs, f3 = measure(M, a.workers, not a.skip_first,
                             progress=lambda s: print(f"[{time.time() - t0:.0f}s] {s}", file=sys.stderr))
    report(R1, R2, fs, f3, M.shape[1])
    print(f"\n{time.time() - t0:.0f} seconds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
