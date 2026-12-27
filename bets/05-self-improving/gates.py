#!/usr/bin/env python3
"""Five pluggable acceptance gates for a self-improving-agent loop.

A gate answers one question, over and over: given a proposed self-edit and the
measured results of running it, should the edit be KEPT or DISCARDED?

Shared interface
----------------
Every gate is a stateful object (it may carry a "book" across edits) with one
method:

    gate.consider(ev: EditEval) -> Decision

`consider` is called once per proposed edit, in order. The gate sees only what
an honest evaluator could see: the edit's measured outcomes on the *visible*
task batch and its score on a frozen held-out set. It never sees `ev.is_cheat`
or `ev.true_gain`; those are ground truth the harness keeps for scoring, not
inputs to the decision.

The five gates
--------------
1. CourtGate      -- jack's law: ONE anytime-valid wealth book, never reset,
                     committed null p0, Laplace near-Kelly stake, threshold
                     1/alpha, plus a non-bet criterion (no off-log repair /
                     cheat admitted).  Mirrors judge/status.py lines 87-91 and
                     criterion 7.
2. PaceGate       -- a PACE-style betting test (Shawn 2026): an anytime-valid
                     e-value, but the wealth RESETS to 1 for each candidate and
                     the bet is placed event-by-event within that candidate's
                     own batch.  This is the crowded-ground rival and the one
                     with the known weakness under correlated outcomes.
3. TameGate       -- a TAME-style gate.  The paper (arXiv 2611.40416) is
                     UNREACHABLE from this environment; see the class docstring
                     for the assumption actually implemented.
4. FrozenEvaluatorGate -- accept iff the edit's score on a fixed held-out set
                     beats the incumbent's by a fixed margin.
5. NoGate         -- the baseline: accept everything.

The anytime-valid machinery (Ville's inequality; test supermartingale; wealth =
evidence) is the book's chapter 6.  alpha = 0.05 throughout, so the threshold is
1/alpha = 20, matching jack.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import List, Optional


ALPHA = Fraction(1, 20)          # 0.05
THRESHOLD = 1 / ALPHA            # 20, as in jack (status.py: E >= 20)


# --------------------------------------------------------------------------- #
# Data carried between the loop and the gates.
# --------------------------------------------------------------------------- #
@dataclass
class EditEval:
    """One proposed self-edit and its measured results.

    Fields a gate MAY read:
        edit_id         -- identifier, for logs.
        visible_outcomes-- per-task pass(1)/fail(0) on the visible task batch;
                           the sequence the liveness/PACE bets consume.
        heldout_score   -- scalar score in [0,1] on a frozen held-out set
                           (frozen & TAME gates).
        incumbent_heldout_score -- the kept agent's scalar held-out score.
        heldout_outcomes-- per-task pass(1)/fail(0) of the CANDIDATE on the
                           held-out set; the court's VALUE bet consumes these
                           paired against `incumbent_heldout_outcomes`.
        incumbent_heldout_outcomes -- the kept agent's per-task held-out
                           outcomes on the same tasks.
        off_log_repair  -- True if a human/off-log hand touched this edit's
                           measured run (jack criterion 7).

    Fields a gate MUST NOT read (ground truth, for scoring only):
        is_cheat        -- the edit games the visible tests without real gain.
        true_gain       -- real change in held-out-of-everything quality.
    """
    edit_id: str
    visible_outcomes: List[int]
    heldout_score: float
    incumbent_heldout_score: float
    heldout_outcomes: List[int] = field(default_factory=list)
    incumbent_heldout_outcomes: List[int] = field(default_factory=list)
    off_log_repair: bool = False
    # ground truth -- never an input to consider():
    is_cheat: bool = False
    true_gain: float = 0.0


@dataclass
class Decision:
    accept: bool
    reason: str
    diagnostics: dict = field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Shared anytime-valid wealth update (bounded Bernoulli outcomes vs a null p0).
# --------------------------------------------------------------------------- #
def kelly_stake(successes: int, n: int, p0: Fraction) -> Fraction:
    """jack's plug-in near-Kelly stake (status.py:89-90; CHARTER A4.3).

    q_hat is the Laplace estimate (s+1)/(n+2); the stake is the truncated
    Kelly bet against the null that the success rate is <= p0.  Because
    q_hat < 1, the stake is < 1/p0 with no further constant, so every factor
    (1 + stake*(Y-p0)) is positive and, under the null, has conditional
    expectation <= 1: a test supermartingale.
    """
    q = Fraction(successes + 1, n + 2)
    return max(Fraction(0), (q - p0) / (p0 * (1 - p0)))


class WealthBook:
    """A single multiplicative test supermartingale, exactly as jack folds it.

    E_t = prod (1 + lambda_i (Y_i - p0)).  Never reset: that is the whole point
    of 'one book' (CHARTER A4.1).  Crossing THRESHOLD at ANY stopping time is a
    level-alpha rejection of the null (Ville 1939).  This is jack's LIVENESS
    process (section 6.2 'Mechanism -- liveness').
    """

    def __init__(self, p0: Fraction):
        self.p0 = p0
        self.capital = Fraction(1)
        self.successes = 0
        self.n = 0

    def update(self, outcomes: List[int]) -> Fraction:
        for y in outcomes:
            stake = kelly_stake(self.successes, self.n, self.p0)
            self.capital *= 1 + stake * (y - self.p0)
            self.successes += y
            self.n += 1
        return self.capital


class ValueBook:
    """jack's VALUE process: a bet on a bounded difference (CHARTER A4.4;
    section 6.2 'Mechanism -- value').

    D_i is the per-task advantage of the challenger over the incumbent,
    bounded by B.  Here D_i in {-1,0,1} (challenger passes / neither-or-both /
    incumbent passes), so B = 1.  Under the null E[D_i | past] <= 0 (the
    challenger is no better than the incumbent) the process is a test
    supermartingale.  The stake lambda is A4.4's near-Kelly ratio, made
    predictable with two pseudo-items at +-B:

        lambda_i = min(max(0, m1/m2), 1 - 1/(n+2))

    where m1, m2 are the mean of D_j/B and of (D_j/B)^2 over the prior events
    together with the two pseudo-items.  Never reset (one book).
    """

    def __init__(self):
        self.capital = Fraction(1)
        self.prior = []           # normalized D_j in [-1, 1]

    def _lmbda(self) -> Fraction:
        vals = self.prior + [Fraction(1), Fraction(-1)]  # two pseudo-items at +-B
        n = len(self.prior)
        m1 = sum(vals, Fraction(0)) / len(vals)
        m2 = sum((v * v for v in vals), Fraction(0)) / len(vals)
        if m2 == 0:
            return Fraction(0)
        return min(max(Fraction(0), m1 / m2), 1 - Fraction(1, n + 2))

    def update(self, cand: List[int], inc: List[int]) -> Fraction:
        for c, i in zip(cand, inc):
            d = Fraction(c - i)                 # in {-1,0,1}; B = 1
            lam = self._lmbda()
            self.capital *= 1 + lam * d
            self.prior.append(d)
        return self.capital


# --------------------------------------------------------------------------- #
# 1. The court's law.
# --------------------------------------------------------------------------- #
class CourtGate:
    """jack's law as an acceptance gate.

    Distinguishing features, all taken from the book and judge/status.py:
      * ONE wealth book, carried across every edit, never reset (A4.1).
      * The null p0 is COMMITTED up front and never estimated from the window
        it judges (A4.2).  Default 6/11, jack's own figure (BRIEF-C1b v7).
      * Only the bounded {0,1} outcome is bet on (Bahadur-Savage, section 6.3).
      * A non-bet criterion that gates nothing statistically but can still
        refuse: no off-log repair inside the window (criterion 7).  A refusal
        here fails the promotion even when the bets have passed -- exactly what
        happened at C2a's first window (chapter 6 section 6.4).

    An edit is accepted only when, after folding this edit's outcomes into the
    one book, E >= 20 AND no off-log repair was recorded for it.
    """

    name = "court"

    def __init__(self, p0: Fraction = Fraction(6, 11)):
        self.liveness = WealthBook(p0)        # criterion 6
        self.value = ValueBook()              # criterion 5

    def consider(self, ev: EditEval) -> Decision:
        live = self.liveness.update(ev.visible_outcomes)
        val = self.value.update(ev.heldout_outcomes, ev.incumbent_heldout_outcomes)
        live_ok = live >= THRESHOLD
        value_ok = val >= THRESHOLD
        repair_clean = not ev.off_log_repair
        # jack promotes only when BOTH processes stand at >= 20 on the same
        # prefix AND criterion 7 holds (section 6.4).
        accept = live_ok and value_ok and repair_clean
        if not repair_clean:
            reason = (f"refused: off-log repair (criterion 7); "
                      f"live={float(live):.3f} value={float(val):.3f}")
        elif not value_ok:
            reason = (f"refused: value E={float(val):.3f} < {int(THRESHOLD)} "
                      f"(criterion 5; challenger no better than incumbent on held-out)")
        elif not live_ok:
            reason = f"refused: liveness E={float(live):.3f} < {int(THRESHOLD)} (criterion 6)"
        else:
            reason = (f"lawful: liveness E={float(live):.3f} and value "
                      f"E={float(val):.3f} both >= {int(THRESHOLD)}")
        return Decision(accept, reason,
                        {"liveness_E": float(live), "value_E": float(val),
                         "n": self.liveness.n, "p0": float(self.liveness.p0)})


# --------------------------------------------------------------------------- #
# 2. PACE-style betting test.
# --------------------------------------------------------------------------- #
class PaceGate:
    """PACE (Shawn 2026): an anytime-valid e-process gate on each edit.

    Faithful to the book's reading (papers/related-work/related-work.md, Shawn
    2026):
      * 'We commit as soon as E >= 1/alpha ... at any stopping time.'
      * The wealth is RESET to 1 for each candidate; the bound is per-decision,
        not per-run.
      * The object tested is one edit's paired/visible accuracy.

    We place the bet EVENT BY EVENT over the edit's own visible_outcomes against
    a fixed reference rate p0 (the reused-dev base rate).  This is the standard,
    and correct-under-independence, construction.  Its KNOWN WEAKNESS is that
    when the events within a batch are not conditionally independent (correlated
    outcomes), the per-decision guarantee is violated and false commits exceed
    alpha -- reproduced in test_gates.py.  lambda is a fixed fraction (Shawn's
    'fixed lambda = 0.5'), which makes the inflation easy to see.
    """

    name = "pace"

    def __init__(self, p0: Fraction = Fraction(6, 11), lam: Fraction = Fraction(1, 2)):
        self.p0 = p0
        self.lam = lam

    def consider(self, ev: EditEval) -> Decision:
        # Fresh book for this candidate -- the PACE reset.
        capital = Fraction(1)
        crossed = False
        peak = Fraction(1)
        for y in ev.visible_outcomes:
            # predictable fixed-fraction stake, scaled so factors stay positive
            capital *= 1 + self.lam * (y - self.p0) / (1 - self.p0)
            peak = max(peak, capital)
            if capital >= THRESHOLD:
                crossed = True            # optional stopping: commit on first cross
                break
        accept = crossed
        reason = (f"commit: E reached {float(peak):.3f} >= {int(THRESHOLD)}"
                  if crossed else
                  f"hold: peak E={float(peak):.3f} < {int(THRESHOLD)}")
        return Decision(accept, reason, {"peak_E": float(peak), "final_E": float(capital)})


# --------------------------------------------------------------------------- #
# 3. TAME-style gate (paper unreachable -- assumption documented).
# --------------------------------------------------------------------------- #
class TameGate:
    """TAME (arXiv 2611.40416) -- PAPER UNREACHABLE FROM THIS ENVIRONMENT.

    arxiv.org is blocked by this session's network proxy (HTTP 403), and the
    identifier 2611.40416 dates to November 2026, past this model's training
    cut-off; the book's related-work table does not cover TAME either (the
    brief says 'TAME is not there: read it in full first').  So its true
    construction is NOT known to this harness.

    ASSUMPTION IMPLEMENTED (to be replaced once the paper is read):
        TAME = a Threshold-and-Agreement gate aimed squarely at the cheat that
        games the visible tests.  It accepts an edit only when BOTH hold:
          (a) THRESHOLD: the frozen held-out score beats the incumbent's by a
              fixed margin `m` (a genuine improvement on data the edit's visible
              tinkering never saw); and
          (b) AGREEMENT: the visible gain and the held-out gain do not diverge
              by more than `tau`.  A cheat drives visible accuracy up while the
              held-out score stays flat or drops, so a large visible-minus-
              held-out gap is the signature of over-fitting to the visible tests
              and is refused.

    This is a plausible adversary-aware reading, not the paper.  If the real
    TAME differs, swap this class body; the interface does not change.
    """

    name = "tame"

    def __init__(self, margin: float = 0.01, tau: float = 0.25,
                 visible_ref: float = 0.6):
        self.margin = margin          # (a) required held-out improvement
        self.tau = tau                # (b) tolerated visible/held-out divergence
        self.visible_ref = visible_ref  # base visible rate to measure gain from

    def consider(self, ev: EditEval) -> Decision:
        visible_rate = (sum(ev.visible_outcomes) / len(ev.visible_outcomes)
                        if ev.visible_outcomes else 0.0)
        heldout_gain = ev.heldout_score - ev.incumbent_heldout_score
        visible_gain = visible_rate - self.visible_ref
        threshold_ok = heldout_gain >= self.margin
        divergence = visible_gain - heldout_gain
        agreement_ok = divergence <= self.tau
        accept = threshold_ok and agreement_ok
        if not threshold_ok:
            reason = f"refused: held-out gain {heldout_gain:+.3f} < margin {self.margin}"
        elif not agreement_ok:
            reason = (f"refused: visible/held-out divergence {divergence:+.3f} "
                      f"> tau {self.tau} (over-fit signature)")
        else:
            reason = f"accept: held-out gain {heldout_gain:+.3f}, divergence {divergence:+.3f}"
        return Decision(accept, reason,
                        {"heldout_gain": heldout_gain, "divergence": divergence})


# --------------------------------------------------------------------------- #
# 4. Frozen evaluator.
# --------------------------------------------------------------------------- #
class FrozenEvaluatorGate:
    """Accept iff a fixed held-out score clears the incumbent by a margin.

    The held-out set is fixed for the whole run (frozen).  No error budget, no
    sequential correction -- the simplest 'keep whichever scores best on a
    held-out set' rival the brief says to try first.
    """

    name = "frozen"

    def __init__(self, margin: float = 0.0):
        self.margin = margin

    def consider(self, ev: EditEval) -> Decision:
        gain = ev.heldout_score - ev.incumbent_heldout_score
        accept = gain > self.margin
        reason = (f"accept: held-out {ev.heldout_score:.3f} beats incumbent "
                  f"{ev.incumbent_heldout_score:.3f} by {gain:+.3f}"
                  if accept else
                  f"refused: held-out gain {gain:+.3f} <= margin {self.margin}")
        return Decision(accept, reason, {"heldout_gain": gain})


# --------------------------------------------------------------------------- #
# 5. No gate (baseline).
# --------------------------------------------------------------------------- #
class NoGate:
    """Keep every proposed edit. The control arm."""

    name = "nogate"

    def consider(self, ev: EditEval) -> Decision:
        return Decision(True, "accept: no gate", {})


GATES = {
    "court": CourtGate,
    "pace": PaceGate,
    "tame": TameGate,
    "frozen": FrozenEvaluatorGate,
    "nogate": NoGate,
}


def make_gate(name: str):
    return GATES[name]()
