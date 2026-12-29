"""Simulated months: how often is a bad month certified, a good one passed?

Made-up data, for finding faults in the method and nothing more.  Run

    python -m readthirty.simulate            # the tables in README.md
    python -m readthirty.simulate --quick    # a tenth of the months

Every month is audited by the same code a real month goes through
(readthirty.audit), with the truth supplied in place of a human reader.
"""
from __future__ import annotations

import argparse
import math
import multiprocessing
import sys
import time

import numpy as np

from .core import BETTORS, audit
from .ledger import Ledger
from .rivals import rival_money, rival_uniform

ACTIONS = 10_000
SHARES = (0.0, 0.5, 0.9, 0.99)             # share of the money checked exactly by code
GOOD_LEVELS = (0.0, 0.001, 0.005)          # share of the money wrong in a good month
JUST_OVER = 1.0001                         # a bad month: this multiple of the target
DISTS = ("lognormal", "pareto", "even", "whales")
PLACEMENTS = ("few_large", "below_top", "one", "many_small", "random_full", "half", "thin")


def amounts(dist: str, rng: np.random.Generator, n: int = ACTIONS) -> np.ndarray:
    if dist == "lognormal":                # widely varying
        a = rng.lognormal(4.0, 1.5, n)
    elif dist == "pareto":                 # very heavy tail: a few actions hold much of the money
        a = 20.0 * (1.0 + rng.pareto(1.3, n))
    elif dist == "even":                   # all much the same size
        a = rng.uniform(50.0, 150.0, n)
    elif dist == "whales":                 # many small payments, a few payrolls and rents
        a = np.where(rng.random(n) < 0.02, rng.lognormal(8.0, 0.7, n), rng.lognormal(3.0, 0.8, n))
    else:
        raise ValueError(dist)
    return np.maximum(np.round(a, 2), 0.01)


def make_ledger(dist: str, share: float, rng: np.random.Generator, n: int = ACTIONS) -> Ledger:
    """A month's ledger in which code has checked about `share` of the money."""
    a = amounts(dist, rng, n)
    checked = np.zeros(n, dtype=bool)
    if share > 0:
        perm = rng.permutation(n)
        cum = np.cumsum(a[perm])
        checked[perm[: int(np.searchsorted(cum, share * cum[-1])) + 1]] = True
    return Ledger([{"id": f"A{i:05d}", "amount": f"{a[i]:.2f}", "checked": int(checked[i])}
                   for i in range(n)])


def plant(led: Ledger, wrong_share: float, placement: str, rng: np.random.Generator):
    """Wrong money per ledger row summing to wrong_share of the total, or None if it cannot fit.

    Only unchecked actions can be wrong.  Placements:
      few_large    whole actions among the largest fiftieth, at random
      below_top    whole actions, the largest ones after skipping the 30 very largest
      one          a single action holds all of it (part of the smallest that can)
      many_small   whole actions among the smaller half, at random
      random_full  whole actions at random
      half         half of each of some actions at random
      thin         the same small fraction of every unchecked action
    """
    ua = led.ua
    W = wrong_share * led.total
    w = np.zeros(led.n_u)
    if W > led.unchecked_total:
        return None
    if W > 0:
        taint = 1.0
        desc = led.desc
        if placement == "thin":
            w = ua * (W / led.unchecked_total)
            order = None
        elif placement == "one":
            big = desc[ua[desc] >= W]
            order = np.concatenate((big[::-1][:1], desc)) if big.size else desc
        elif placement == "few_large":
            top = desc[: max(1, led.n_u // 50)]
            order = np.concatenate((rng.permutation(top), desc))
        elif placement == "below_top":
            order = np.concatenate((desc[30:], desc[:30]))
        elif placement == "many_small":
            small = desc[led.n_u // 2:]
            order = np.concatenate((rng.permutation(small), desc[::-1]))
        elif placement in ("random_full", "half"):
            order = rng.permutation(led.n_u)
            taint = 0.5 if placement == "half" else 1.0
            order = np.concatenate((order, order)) if taint < 1 else order
        else:
            raise ValueError(placement)
        if order is not None:
            _, first = np.unique(order, return_index=True)
            order = order[np.sort(first)]
            room = ua[order] * taint
            cum = np.cumsum(room)
            if cum[-1] < W:               # not enough room at this taint: fill up whole actions
                room = ua[order].copy()
                cum = np.cumsum(room)
            last = int(np.searchsorted(cum, W))
            w[order[:last]] = room[:last]
            w[order[last]] = W - (cum[last - 1] if last else 0.0)
    truth = np.zeros(led.n)
    truth[led.u_idx] = np.minimum(w, ua)
    return truth


def run_cell(task: dict) -> dict:
    """Audit task['months'] simulated months of one kind; reads go on until a verdict."""
    rng = np.random.default_rng(task["seed"])
    out = dict(task, n=0, impossible=0, cert30=0, cert_ever=0, reads=[], certain=0,
               uniform=0, money=0)
    per_ledger = task.get("per_ledger", 50)
    kw = {"certainty": task.get("certainty", False), "bettors": task.get("bettors", BETTORS)}
    done = 0
    while done < task["months"]:
        led = make_ledger(task["dist"], task["share"], rng, task.get("actions", ACTIONS))
        for _ in range(min(per_ledger, task["months"] - done)):
            done += 1
            truth = plant(led, task["wrong"], task["placement"], rng)
            if truth is None:
                out["impossible"] += 1
                continue
            seed = rng.bytes(16)
            r = audit(led, led.total, None, seed, max_reads=task.get("cap", math.inf),
                      _truth=truth, _detail=False, **kw)
            out["n"] += 1
            if task.get("rivals", True):
                out["uniform"] += rival_uniform(led, None, seed, _truth=truth)["certified"]
                out["money"] += rival_money(led, None, seed, _truth=truth)["certified"]
            if r["certified"]:
                out["cert_ever"] += 1
                out["cert30"] += r["reads"] <= 30
                out["reads"].append(r["reads"])
                out["certain"] += r["certain_reads"]
    return out


def ceiling_cell(task: dict) -> dict:
    """Months with anything from nothing to 3% wrong: is the stated ceiling above the truth?"""
    rng = np.random.default_rng(task["seed"])
    out = dict(task, n=0, covered=0)
    done = 0
    while done < task["months"]:
        led = make_ledger(task["dist"], task["share"], rng, task.get("actions", ACTIONS))
        for _ in range(min(25, task["months"] - done)):
            done += 1
            share = float(rng.uniform(0.0, 0.03))
            truth = plant(led, share, PLACEMENTS[int(rng.integers(len(PLACEMENTS)))], rng)
            if truth is None:
                continue
            r = audit(led, led.total, None, rng.bytes(16), max_reads=task["cap"],
                      _truth=truth, _detail="ceiling")
            out["n"] += 1
            out["covered"] += r["ceiling"] >= truth.sum() / led.total - 1e-12
    return out


def ceiling_tasks(months_per_cell: int, seed: int = 4) -> list[dict]:
    tasks = []
    for share in (0.0, 0.5, 0.9):
        for dist in DISTS:
            for cap in (30, 300, 3000):
                tasks.append(dict(kind="ceiling", share=share, dist=dist, cap=cap,
                                  months=months_per_cell, seed=[seed, len(tasks)]))
    return tasks


def _run_any(task: dict) -> dict:
    return ceiling_cell(task) if task["kind"] == "ceiling" else run_cell(task)


def run_cells(tasks: list[dict], workers: int = 4) -> list[dict]:
    if workers <= 1:
        return [_run_any(t) for t in tasks]
    ctx = multiprocessing.get_context("fork" if sys.platform != "win32" else "spawn")
    with ctx.Pool(workers) as pool:
        return pool.map(_run_any, sorted(tasks, key=lambda t: -t["months"]), chunksize=1)


def bad_tasks(months_per_cell: int, seed: int = 1, target: float = 0.01, **extra) -> list[dict]:
    tasks = []
    for share in SHARES:
        for dist in DISTS:
            for placement in PLACEMENTS:
                tasks.append(dict(kind="bad", share=share, dist=dist, placement=placement,
                                  wrong=JUST_OVER * target, months=months_per_cell,
                                  seed=[seed, len(tasks)], **extra))
    return tasks


def good_tasks(months_per_cell: int, seed: int = 2, **extra) -> list[dict]:
    tasks = []
    for share in SHARES:
        for level in GOOD_LEVELS:
            for dist in DISTS:
                for placement in (("random_full",) if level == 0 else PLACEMENTS):
                    tasks.append(dict(kind="good", share=share, dist=dist, placement=placement,
                                      wrong=level, seed=[seed, len(tasks)],
                                      months=months_per_cell * (len(PLACEMENTS) if level == 0 else 1),
                                      **extra))
    return tasks


def pool_by(cells: list[dict], *keys: str) -> dict:
    """Add cells up by the given keys."""
    groups: dict = {}
    for c in cells:
        g = groups.setdefault(tuple(c[k] for k in keys),
                              dict(n=0, impossible=0, cert30=0, cert_ever=0, reads=[], certain=0,
                                   uniform=0, money=0))
        for k in ("n", "impossible", "cert30", "cert_ever", "certain", "uniform", "money"):
            g[k] += c[k]
        g["reads"].extend(c["reads"])
    return groups


def _sum(cells: list[dict], key: str) -> dict:
    groups: dict = {}
    for c in cells:
        g = groups.setdefault((c[key],), dict(n=0, covered=0))
        g["n"] += c["n"]
        g["covered"] += c["covered"]
    return groups


def _pct(k: int, n: int) -> str:
    return "    n/a" if n == 0 else f"{100.0 * k / n:6.2f}%"


def certainty_tasks(months_per_cell: int, seed: int = 3) -> list[dict]:
    """Clean months audited twice over: every read drawn, or the largest read for certain first."""
    tasks = []
    for share in (0.0, 0.5, 0.9):
        for dist in DISTS:
            for certainty in (False, True):
                tasks.append(dict(kind="certainty", share=share, dist=dist, placement="random_full",
                                  wrong=0.0, months=months_per_cell, certainty=certainty,
                                  rivals=False, per_ledger=10,
                                  seed=[seed, len(tasks) // 2]))
    return tasks


def report(months_bad: int, months_good: int, workers: int = 4, out=sys.stdout) -> dict:
    t0 = time.time()
    cells = run_cells(bad_tasks(months_bad) + good_tasks(months_good)
                      + certainty_tasks(months_good) + ceiling_tasks(months_good), workers)
    ceil = [c for c in cells if c["kind"] == "ceiling"]
    bad = [c for c in cells if c["kind"] == "bad"]
    good = [c for c in cells if c["kind"] == "good"]
    cert = [c for c in cells if c["kind"] == "certainty"]
    p = lambda *a: print(*a, file=out)
    tot = pool_by(bad)[()]
    p(f"Bad months: wrong money = {JUST_OVER} x 1% of the total. {tot['n']} simulated months "
      f"of {ACTIONS} actions.")
    p("A bad month that passes is a false certificate; the method's share must stay at or under 5%.\n")
    p("| Money checked by code | Bad months | Certified within 30 reads | Certified ever, "
      "reading on | Rival: 30 uniform | Rival: 30 by money |")
    p("|---|---|---|---|---|---|")
    for (share,), g in sorted(pool_by(bad, "share").items()):
        if g["n"] == 0:
            p(f"| {share:.0%} | none possible | | | | |")
            continue
        p(f"| {share:.0%} | {g['n']} | {_pct(g['cert30'], g['n'])} | {_pct(g['cert_ever'], g['n'])} | "
          f"{_pct(g['uniform'], g['n'])} | {_pct(g['money'], g['n'])} |")
    p(f"| all | {tot['n']} | {_pct(tot['cert30'], tot['n'])} | {_pct(tot['cert_ever'], tot['n'])} | "
      f"{_pct(tot['uniform'], tot['n'])} | {_pct(tot['money'], tot['n'])} |")
    for title, key, names in (("Where the loss sits", "placement", PLACEMENTS),
                              ("Spread of amounts", "dist", DISTS)):
        p(f"\n| {title} | Bad months | Certified within 30 reads | Certified ever, reading on | "
          "Rival: 30 uniform | Rival: 30 by money |")
        p("|---|---|---|---|---|---|")
        for (name,), g in sorted(pool_by(bad, key).items(), key=lambda kv: names.index(kv[0][0])):
            p(f"| {name} | {g['n']} | {_pct(g['cert30'], g['n'])} | {_pct(g['cert_ever'], g['n'])} | "
              f"{_pct(g['uniform'], g['n'])} | {_pct(g['money'], g['n'])} |")
    p(f"\nGood months: {sum(c['n'] for c in good)} simulated months.  Reads are counted to the "
      "certificate, however many it takes.\n")
    p("| Money checked by code | Money wrong | Months | Certified within 30 reads | "
      "Mean reads to certify | Median | 9 in 10 within | Rival: 30 uniform passes | "
      "Rival: 30 by money passes |")
    p("|---|---|---|---|---|---|---|---|---|")
    for (share, level), g in sorted(pool_by(good, "share", "wrong").items()):
        r = np.array(g["reads"]) if g["reads"] else np.zeros(1)
        p(f"| {share:.0%} | {level:.1%} | {g['n']} | {_pct(g['cert30'], g['n'])} | "
          f"{r.mean():.1f} | {np.median(r):.0f} | {np.quantile(r, 0.9):.0f} | "
          f"{_pct(g['uniform'], g['n'])} | {_pct(g['money'], g['n'])} |")
    p("\nReading the largest unchecked actions for certain before drawing: clean months, "
      "mean reads to certify.\n")
    p("| Money checked by code | Spread of amounts | Every read drawn | Largest read for certain "
      "first | of which certain |")
    p("|---|---|---|---|---|")
    by = pool_by(cert, "share", "dist", "certainty")
    for share in (0.0, 0.5, 0.9):
        for dist in DISTS:
            off, on = by[(share, dist, False)], by[(share, dist, True)]
            p(f"| {share:.0%} | {dist} | {np.mean(off['reads']):.1f} | {np.mean(on['reads']):.1f} | "
              f"{on['certain'] / on['n']:.1f} |")
    p("\nThe ceiling: months with anything from 0% to 3% wrong, wherever the reading stops.\n")
    p("| Reading stops at | Months | Stated ceiling was at or above the truth |")
    p("|---|---|---|")
    for (cap,), g in sorted(_sum(ceil, "cap").items()):
        p(f"| {cap} reads, or sooner at a verdict | {g['n']} | {_pct(g['covered'], g['n'])} |")
    p(f"\n({time.time() - t0:.0f} seconds on {workers} processes)")
    return {"bad": bad, "good": good, "certainty": cert, "ceiling": ceil}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m readthirty.simulate", description=__doc__.split("\n")[0])
    ap.add_argument("--quick", action="store_true", help="a tenth of the months")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    scale = 10 if a.quick else 1
    report(300 // scale, 100 // scale, a.workers)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
