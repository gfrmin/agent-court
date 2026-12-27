"""The audit: a betting test on money-weighted readings.

Notation.  M is the month's total money.  The unchecked actions are the ones
no code verified; action i has amount a_i and an unknown wrong amount w_i with
0 <= w_i <= a_i (its taint is t_i = w_i / a_i).  W is the sum of the w_i.
For a share x, the hypothesis H_x says "W > x * M" (more than x went wrong).

At any moment F is the wrong money found so far and R is the unchecked money
not yet read.  Two kinds of reading:

  certain  The largest unread action is read because the plan says so.  No
           bet is made: F and R are simply updated.  (An option, off by
           default: measured, it does not lower the reads; see README.md.)
  drawn    The next unread action in the seed's order is read.  It is action
           i with probability a_i / R, so its expected taint is (W - F) / R,
           which under H_x exceeds theta = (x * M - F) / R.  A bettor who
           stakes the fraction c of the largest allowed stake multiplies his
           wealth by  1 + c * (theta - t) / (1 - theta).  That factor is never
           negative and, under H_x, its expected value is at most 1.

The wealth is the weighted average of several such bettors, so under H_x it is
a non-negative supermartingale that starts at 1, and by Ville's inequality the
chance that it ever reaches 1/alpha is at most alpha.  H_x is also rejected,
with certainty, as soon as x * M - F >= R (the unread money could not hold the
rest).  The ceiling is the smallest x rejected so far.
"""
from __future__ import annotations

import copy
import math

import numpy as np

from . import draw as _draw
from .ledger import Ledger, as_ledger

SITTING = 30          # reads in the first sitting, and the default cap
# (fraction of the largest allowed stake, share of the starting wealth)
BETTORS = ((1.0, 0.85), (0.9, 0.08), (0.7, 0.04), (0.4, 0.03))
_KCAP = 4096
_NO_READS = np.empty(0, dtype=np.int64)


class Unread(Exception):
    """A reader raises this when it has no reading yet for the action asked."""


def _lse(a: np.ndarray) -> np.ndarray:
    """log(sum(exp(a))) along the last axis; -inf entries are dead bettors."""
    m = a.max(axis=-1, keepdims=True)
    m = np.where(np.isfinite(m), m, 0.0)
    with np.errstate(divide="ignore"):
        return np.log(np.exp(a - m).sum(axis=-1)) + m[..., 0]


def _log_factors(c: np.ndarray, theta: np.ndarray, t: np.ndarray) -> np.ndarray:
    """log(1 + c * (theta - t) / (1 - theta)); theta and t broadcast, c is last axis."""
    g = (theta - t) / (1.0 - theta)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.log1p(np.maximum(c * g[..., None], -1.0))


def _reads_needed(logw: np.ndarray, rates: np.ndarray, thr: float) -> np.ndarray:
    """Fewest clean drawn reads n with lse(logw + n * rates) >= thr, per row of rates."""
    with np.errstate(divide="ignore", invalid="ignore"):
        single = np.where((rates > 0) & np.isfinite(logw),
                          np.ceil((thr - logw) / rates), np.inf)
    hi = np.maximum(single.min(axis=1), 1.0)
    lo = np.zeros_like(hi)
    live = np.isfinite(hi)
    for _ in range(64):
        gap = live & (hi - lo > 1.0)
        if not gap.any():
            break
        mid = np.where(gap, np.floor((lo + hi) / 2.0), 0.0)
        ok = _lse(logw + mid[:, None] * rates) >= thr
        hi = np.where(gap & ok, mid, hi)
        lo = np.where(gap & ~ok, mid, lo)
    return hi


def _theta_needed(logw: np.ndarray, c: np.ndarray, n: np.ndarray, thr: float) -> np.ndarray:
    """The theta at which n clean drawn reads lift the wealth to the threshold."""
    lo = np.zeros(n.shape)
    hi = np.full(n.shape, 1.0 - 1e-12)
    zeros = np.zeros(n.shape)
    for _ in range(60):
        mid = (lo + hi) / 2.0
        ok = _lse(logw + n[:, None] * _log_factors(c, mid, zeros)) >= thr
        hi = np.where(ok, mid, hi)
        lo = np.where(ok, lo, mid)
    return np.where(n > 0, hi, 1.0)


class Run:
    """One month's audit in progress."""

    def __init__(self, led: Ledger, order: np.ndarray, target: float, alpha: float,
                 bettors=BETTORS, certainty: bool = False, sitting: int = SITTING):
        self.led = led
        self.order = order
        self.M = led.total
        self.target = target
        self.W0 = target * self.M
        self.tol = 1e-9 * self.M
        self.thr = math.log(1.0 / alpha)
        self.bettors = tuple(bettors)
        w = np.array([b[1] for b in self.bettors], dtype=np.float64)
        self.c = np.array([b[0] for b in self.bettors], dtype=np.float64)
        if (self.c < 0).any() or (self.c > 1).any() or (w <= 0).any():
            raise ValueError("bettors need a stake fraction in [0, 1] and a positive share")
        self.logw0 = np.log(w / w.sum())
        self.logw = self.logw0.copy()
        self.certainty = certainty
        self.sitting = sitting
        self.F = 0.0
        self.R = led.unchecked_total
        self.n_u = led.n_u
        self.read = np.zeros(self.n_u, dtype=bool)
        self.n_read = 0
        self.batch = _NO_READS
        self.batch_drawn = np.empty(0, dtype=bool)
        self.pos = 0
        self.certified = False
        self.known_bad = False
        self.over_amount: list[int] = []      # positions whose wrong exceeded the amount
        self.keep_history = True
        self.h_idx: list[np.ndarray] = []
        self.h_drawn: list[np.ndarray] = []
        self.h_wrong: list[np.ndarray] = []
        self.h_Fb: list[np.ndarray] = []
        self.h_Rb: list[np.ndarray] = []
        if self.n_u == 0:
            self.R = 0.0
        if self.W0 - self.F >= self.R - self.tol:
            self.certified = True             # the unchecked money is within the target

    @property
    def done(self) -> bool:
        return (self.certified or self.known_bad or bool(self.over_amount)
                or self.n_read >= self.n_u)

    # -- planning: which actions to read next ---------------------------------
    def _plan(self) -> tuple[int, int]:
        """(certain reads, drawn reads) for the next batch, from the past only."""
        n_un = self.n_u - self.n_read
        need = self.W0 - self.F
        if need <= self.tol:      # the allowance is used up: only reading it all can settle it
            return (n_un, 0) if self.certainty else (0, n_un)
        fresh = self.n_read == 0
        key = (self.target, self.thr, self.bettors, self.certainty, self.sitting)
        if fresh and key in self.led._cache:
            return self.led._cache[key]
        ua, c, logw = self.led.ua, self.c, self.logw
        zero = np.zeros(1)
        n0 = float(_reads_needed(logw, _log_factors(c, np.array([need / self.R]), zero),
                                 self.thr)[0])
        if not self.certainty:    # every read is drawn; the batch is the reads needed if clean
            return 0, int(min(n0, n_un))
        kmax = int(min(n_un, n0, _KCAP))
        unread_desc = self.led.desc[~self.read[self.led.desc]][:kmax]
        Rk = self.R - np.concatenate(([0.0], np.cumsum(ua[unread_desc])))
        if kmax == n_un:
            Rk[-1] = 0.0
        settled = need >= Rk - self.tol
        theta = np.where(settled, 0.5, need / np.where(settled, 1.0, Rk))
        n_k = _reads_needed(logw, _log_factors(c, theta, np.zeros(theta.shape)), self.thr)
        n_k = np.where(settled, 0.0, n_k)
        ks = np.arange(kmax + 1)
        total = np.minimum(ks + n_k, n_un)
        left = self.sitting - self.n_read
        if left > 0 and total.min() > left:
            # Even a clean sitting cannot reach the target: aim for the lowest ceiling at its end.
            kk = ks[: min(left, kmax) + 1]
            th = _theta_needed(logw, c, (left - kk).astype(np.float64), self.thr)
            x = self.F + np.minimum(th, 1.0) * Rk[kk]
            k = int(np.argmin(x))
            plan = (k, min(left - k, n_un - k))
        else:
            k = int(np.argmin(total))
            plan = (k, int(total[k]) - k)
        if fresh:
            self.led._cache[key] = plan
        return plan

    def _new_batch(self) -> None:
        k, n = self._plan()
        desc = self.led.desc
        certain = desc[~self.read[desc]][:k]
        skip = self.read.copy()
        skip[certain] = True
        # A batch is never shorter than a sitting, and grows as the audit does, so that the
        # plan is revised only now and then.  Reading stops at a verdict wherever that falls.
        n = max(n, max(self.sitting, self.n_read // 4) - k)
        drawn = self.order[~skip[self.order]][:n]
        self.batch = np.concatenate((certain, drawn))
        self.batch_drawn = np.concatenate((np.zeros(certain.size, bool), np.ones(drawn.size, bool)))
        self.pos = 0

    # -- reading ---------------------------------------------------------------
    def _advance(self, idx: np.ndarray, drawn: np.ndarray, wrong: np.ndarray) -> int:
        """Take in readings for the actions idx, in order; stop at the first verdict."""
        a = self.led.ua[idx]
        wrong = np.asarray(wrong, dtype=np.float64)
        if np.isnan(wrong).any():
            raise ValueError("the reader returned something that is not a number")
        over = wrong > a * (1.0 + 1e-9)
        w = np.clip(wrong, 0.0, a)
        t = w / a
        Fa = self.F + np.cumsum(w)
        Ra = self.R - np.cumsum(a)
        if self.n_read + idx.size >= self.n_u:
            Ra[-1] = 0.0
        np.maximum(Ra, 0.0, out=Ra)
        Fb = np.concatenate(([self.F], Fa[:-1]))
        Rb = np.concatenate(([self.R], Ra[:-1]))
        theta = (self.W0 - Fb) / Rb
        live = theta < 1.0
        lf = _log_factors(self.c, np.where(live, theta, 0.0), t)
        lf[~(drawn & live)] = 0.0
        path = self.logw + np.cumsum(lf, axis=0)
        won = (_lse(path) >= self.thr) | (self.W0 - Fa >= Ra - self.tol)
        bad = Fa > self.W0 + self.tol
        stop = np.flatnonzero(won | bad | over)
        m = int(stop[0]) + 1 if stop.size else idx.size
        last = m - 1
        if stop.size:
            if over[last]:
                self.over_amount.append(int(idx[last]))
            if bad[last]:
                self.known_bad = True
            elif won[last] and not over[last]:
                self.certified = True
        if self.keep_history:
            self.h_idx.append(idx[:m])
            self.h_drawn.append(drawn[:m])
            self.h_wrong.append(wrong[:m])
            self.h_Fb.append(Fb[:m])
            self.h_Rb.append(Rb[:m])
        self.F = float(Fa[last])
        self.R = float(Ra[last])
        self.logw = path[last].copy()
        self.read[idx[:m]] = True
        self.n_read += m
        self.pos += m
        return m

    def run(self, lookup, max_reads: float, chunk: int) -> None:
        """Read until a verdict, the cap, or a reader that has nothing more."""
        while not self.done and self.n_read < max_reads:
            if self.pos >= self.batch.size:
                self._new_batch()
            m = int(min(chunk, self.batch.size - self.pos, max_reads - self.n_read))
            idx = self.batch[self.pos:self.pos + m]
            try:
                wrong = lookup(idx)
            except Unread:
                break
            self._advance(idx, self.batch_drawn[self.pos:self.pos + m], wrong)

    def pending(self) -> np.ndarray:
        """The rest of the current batch: fixed whatever the next readings show."""
        if self.done:
            return _NO_READS
        if self.pos >= self.batch.size:
            self._new_batch()
        return self.batch[self.pos:]

    def if_clean(self) -> int:
        """Extra reads to a certificate if every further reading is clean."""
        if self.done:
            return 0
        twin = copy.copy(self)
        twin.read = self.read.copy()
        twin.logw = self.logw.copy()
        twin.keep_history = False
        twin.run(lambda idx: np.zeros(idx.size), math.inf, 1 << 30)
        return twin.n_read - self.n_read

    # -- the ceiling -------------------------------------------------------------
    def wealth(self) -> float:
        return float(np.exp(_lse(self.logw)))

    def ceiling(self) -> float:
        """Smallest share x for which H_x has been rejected at any time so far."""
        M = self.M
        if M <= 0:
            return 0.0
        lo, hi = self.F / M, (self.F + self.R) / M
        if self.n_read:
            Fb = np.concatenate(self.h_Fb)
            Rb = np.concatenate(self.h_Rb)
            a = self.led.ua[np.concatenate(self.h_idx)]
            t = np.clip(np.concatenate(self.h_wrong), 0.0, a) / a
            drawn = np.concatenate(self.h_drawn)
        else:
            Fb = Rb = t = np.empty(0)
            drawn = np.empty(0, dtype=bool)
        Fs = np.append(Fb, self.F)            # every state the audit passed through
        Rs = np.append(Rb, self.R)

        def rejected(x: np.ndarray) -> np.ndarray:
            need = x[:, None] * M
            out = (need - Fs >= Rs - self.tol).any(axis=1)
            if drawn.any():
                theta = (need - Fb[drawn]) / Rb[drawn]
                lf = _log_factors(self.c, np.minimum(theta, 1.0 - 1e-12), t[drawn])
                out |= (_lse(self.logw0 + np.cumsum(lf, axis=1)) >= self.thr).any(axis=1)
            return out

        if rejected(np.array([lo]))[0]:
            return lo
        for _ in range(10):                   # 16-way search, ten rounds
            if hi - lo <= 1e-12:
                break
            grid = np.linspace(lo, hi, 17)[1:]
            first = int(np.argmax(rejected(grid)))
            lo, hi = (grid[first - 1] if first else lo), grid[first]
        return float(hi)


def audit(ledger_rows, bank_total, reader, seed, target=0.01, alpha=0.05, max_reads=None,
          *, ledger_commitment=None, seed_commitment=None, tolerance=0.005,
          certainty=False, bettors=BETTORS, _truth=None, _detail=True):
    """Read a few unchecked actions and say how much of the money can have gone wrong.

    ledger_rows  rows with id, amount, checked (dicts or sequences), or a Ledger
    bank_total   money that really left the account, from the bank
    reader       reader(id) -> wrong money a person found in that action
    seed         bytes nobody could know when the ledger was fixed
    max_reads    cap on reads; None means the first sitting of 30.  A larger
                 cap continues the same reading order, so calling again with
                 more reads never changes the reads already made.

    Returns a dict; see README.md.  "certified" is True when the statement
    "(1 - alpha) sure that no more than target of the money went wrong" holds.
    """
    if not (0.0 < target < 1.0 and 0.0 < alpha < 1.0):
        raise ValueError("target and alpha must lie strictly between 0 and 1")
    led = as_ledger(ledger_rows)
    cap = SITTING if max_reads is None else max_reads
    flags = list(led.problems)
    if not flags and not led.reconciles(bank_total, tolerance):
        flags.append("ledger does not match bank")
    if ledger_commitment is not None and not _draw.verify_commitment(led, ledger_commitment):
        flags.append("ledger is not the one committed to before the seed was known")
    if seed_commitment is not None and not _draw.verify_seed(seed, seed_commitment):
        flags.append("seed does not match its commitment")
    out = {"certified": False, "ceiling": 1.0, "reads": 0, "read_ids": [], "flags": flags,
           "target": target, "alpha": alpha, "wrong_found": 0.0, "extra_reads_needed": None,
           "next_ids": [], "read_wrong": [], "certain_reads": 0, "drawn_reads": 0, "known_bad": False,
           "actions": led.n, "total": led.total, "unchecked_actions": led.n_u,
           "checked_share": None, "wealth": 1.0, "ledger_hash": None}
    if flags:
        return out                           # nothing is read from a ledger that cannot be trusted
    out["ledger_hash"] = led.hash
    if led.total <= 0:
        out.update(certified=True, ceiling=0.0, extra_reads_needed=0, checked_share=1.0)
        return out
    out["checked_share"] = 1.0 - led.unchecked_total / led.total

    run = Run(led, _draw.reading_order(led, seed), target, alpha,
              bettors=bettors, certainty=certainty)
    if _truth is not None:                   # replay: the whole truth is at hand
        tu = np.asarray(_truth, dtype=np.float64)[led.u_idx]
        run.run(lambda idx: tu[idx], cap, 1 << 30)
    else:
        ids, u_idx = led.ids, led.u_idx
        run.run(lambda idx: np.array([float(reader(ids[u_idx[i]])) for i in idx]), cap, 1)

    for p in run.over_amount:
        flags.append(f"action {led.ids[led.u_idx[p]]}: the wrong money exceeds the action's "
                     "amount, so no ceiling can be given")
    if run.known_bad:
        flags.append("wrong money found already exceeds the target")
    out["certified"] = run.certified and not run.known_bad and not run.over_amount
    out["reads"] = run.n_read
    out["known_bad"] = run.known_bad
    out["wrong_found"] = run.F
    if run.n_read:
        pos = np.concatenate(run.h_idx)
        drawn = np.concatenate(run.h_drawn)
        out["read_ids"] = [led.ids[i] for i in led.u_idx[pos]]
        out["read_wrong"] = [float(w) for w in np.concatenate(run.h_wrong)]
        out["drawn_reads"] = int(drawn.sum())
        out["certain_reads"] = int(run.n_read - drawn.sum())
    if not _detail:
        return out
    out["wealth"] = run.wealth()
    if run.over_amount:
        out["ceiling"] = 1.0
    else:
        ceiling = run.ceiling()
        out["ceiling"] = min(ceiling, target) if out["certified"] else ceiling
    if _detail == "ceiling":
        return out
    if out["certified"]:
        out["extra_reads_needed"] = 0
    elif not run.known_bad and not run.over_amount:
        extra = run.if_clean()
        out["extra_reads_needed"] = extra
        # What to read next: one sitting's worth at most, and fixed whatever those reads show.
        out["next_ids"] = [led.ids[i] for i in led.u_idx[run.pending()[:min(extra, SITTING)]]]
    return out


def replay(ledger_rows, bank_total, reads, seed, target=0.01, alpha=0.05, **kw):
    """Audit from readings already written down ({id: wrong money}).

    Reading stops at the first action the draw calls for that has no reading.
    Readings the draw did not call for are never used to lower the ceiling;
    wrong money found in them raises it.
    """
    led = as_ledger(ledger_rows)
    book = {str(k): float(v) for k, v in dict(reads).items()}

    def reader(action_id):
        try:
            return book[str(action_id)]
        except KeyError:
            raise Unread(action_id) from None

    out = audit(led, bank_total, reader, seed, target, alpha, max_reads=math.inf, **kw)
    used = {str(i) for i in out["read_ids"]}
    stray = [k for k in book if k not in used]
    out["stray_reads"] = stray
    if stray and out["ledger_hash"] is not None:
        out["flags"].append(f"{len(stray)} readings were not called for by the draw and "
                            "were not counted")
        amount = {str(i): a for i, a in zip(led.ids, led.amounts)}
        extra_wrong = math.fsum(min(max(book[k], 0.0), amount.get(k, 0.0)) for k in stray)
        if extra_wrong > 0 and led.total > 0:
            out["wrong_found"] += extra_wrong
            out["ceiling"] = min(1.0, out["ceiling"] + extra_wrong / led.total)
            if out["ceiling"] > target:
                out["certified"] = False
                out["extra_reads_needed"] = None
                out["flags"].append("wrong money found outside the draw lifts the ceiling "
                                    "above the target")
    return out
