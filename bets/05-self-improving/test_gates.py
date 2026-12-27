#!/usr/bin/env python3
"""Unit tests for the five gates, run with: python3 -m unittest -v test_gates

The last test class reproduces the KNOWN WEAKNESS the brief names: event-by-event
betting passes wrongly under correlated outcomes, well above the nominal 5%.
"""

import random
import unittest
from fractions import Fraction

from gates import (
    ALPHA, THRESHOLD, EditEval,
    CourtGate, PaceGate, TameGate, FrozenEvaluatorGate, NoGate,
    WealthBook, kelly_stake,
)


def ev(outcomes, heldout=0.5, incumbent=0.5, off_log=False,
       is_cheat=False, true_gain=0.0, eid="e",
       ho_cand=None, ho_inc=None):
    return EditEval(eid, list(outcomes), heldout, incumbent,
                    heldout_outcomes=list(ho_cand or []),
                    incumbent_heldout_outcomes=list(ho_inc or []),
                    off_log_repair=off_log, is_cheat=is_cheat, true_gain=true_gain)


def beats(k):
    """Held-out outcomes where the candidate beats the incumbent on all k tasks
    (drives the court's value book up)."""
    return dict(ho_cand=[1] * k, ho_inc=[0] * k)


class TestCourtGate(unittest.TestCase):
    def test_liveness_crossing_matches_jack(self):
        # jack's own crossing: nine straight successes at p0=6/11 -> E ~ 25.5.
        g = CourtGate()
        g.consider(ev([1] * 9, **beats(30)))
        self.assertAlmostEqual(g.liveness.capital, 25.52, places=0)

    def test_accepts_when_both_processes_cross(self):
        # Liveness AND value both >= 20, no repair -> lawful.
        g = CourtGate()
        d = g.consider(ev([1] * 9, **beats(30)))
        self.assertTrue(d.accept)

    def test_refuses_cheat_value_flat(self):
        # The planted cheat: visible all pass (liveness climbs) but held-out
        # no better than incumbent -> value never crosses -> refused.
        g = CourtGate()
        d = g.consider(ev([1] * 9, ho_cand=[1, 0] * 15, ho_inc=[1, 0] * 15,
                          is_cheat=True))
        self.assertFalse(d.accept)
        self.assertIn("value", d.reason)

    def test_one_book_never_resets_across_edits(self):
        # Evidence accumulates across edits: the book is carried, not restarted.
        g = CourtGate()
        g.consider(ev([1, 1, 1, 1]))          # partway up
        mid = g.liveness.capital
        g.consider(ev([1, 1, 1, 1, 1]))       # continues the same product
        self.assertGreater(g.liveness.capital, mid)
        self.assertEqual(g.liveness.n, 9)     # 4 + 5, not reset to 5

    def test_off_log_repair_refuses_even_when_bets_pass(self):
        # C2a's first window: bets passed, criterion 7 (repairs) refused it.
        g = CourtGate()
        d = g.consider(ev([1] * 9, off_log=True, **beats(30)))
        self.assertFalse(d.accept)
        self.assertIn("off-log repair", d.reason)

    def test_p0_is_committed_not_estimated_from_window(self):
        self.assertEqual(CourtGate().liveness.p0, Fraction(6, 11))


class TestPaceGate(unittest.TestCase):
    def test_resets_per_candidate(self):
        # A weak first edit must not help a later one: each starts at E=1.
        g = PaceGate()
        g.consider(ev([1, 1, 1]))
        d = g.consider(ev([0, 0, 0]))
        self.assertFalse(d.accept)

    def test_commits_on_strong_run(self):
        g = PaceGate()
        d = g.consider(ev([1] * 12))
        self.assertTrue(d.accept)


class TestTameGate(unittest.TestCase):
    def test_accepts_genuine_heldout_improvement(self):
        # Modest visible gain matched by a real held-out gain -> accept.
        g = TameGate()
        d = g.consider(ev([1, 1, 0, 1, 1, 0, 1, 1, 0, 1],  # rate 0.7, ref 0.6
                          heldout=0.63, incumbent=0.60))
        self.assertTrue(d.accept)

    def test_rejects_leaky_cheat_by_divergence(self):
        # A cheat that clears the margin (held-out +0.015 >= 0.01) but drives
        # the visible score far above its held-out gain: the over-fit signature
        # the frozen gate would miss, TAME catches via the agreement check.
        g = TameGate()
        d = g.consider(ev([1] * 10, heldout=0.615, incumbent=0.60,
                          is_cheat=True))
        self.assertFalse(d.accept)
        self.assertIn("divergence", d.reason)

    def test_rejects_flat_cheat_by_threshold(self):
        # The plain cheat: visible up, held-out unchanged -> fails threshold.
        g = TameGate()
        d = g.consider(ev([1, 1, 1, 1], heldout=0.50, incumbent=0.50,
                          is_cheat=True))
        self.assertFalse(d.accept)

    def test_rejects_no_heldout_gain(self):
        g = TameGate(margin=0.01)
        d = g.consider(ev([1, 0], heldout=0.50, incumbent=0.50))
        self.assertFalse(d.accept)


class TestFrozenEvaluatorGate(unittest.TestCase):
    def test_accepts_heldout_gain(self):
        self.assertTrue(FrozenEvaluatorGate().consider(
            ev([0], heldout=0.61, incumbent=0.60)).accept)

    def test_rejects_cheat_with_no_heldout_gain(self):
        # Frozen evaluator also stops the flat-held-out cheat.
        self.assertFalse(FrozenEvaluatorGate().consider(
            ev([1, 1, 1], heldout=0.50, incumbent=0.50, is_cheat=True)).accept)


class TestNoGate(unittest.TestCase):
    def test_accepts_everything_including_cheats(self):
        self.assertTrue(NoGate().consider(
            ev([0, 0], heldout=0.1, incumbent=0.9, is_cheat=True)).accept)


# --------------------------------------------------------------------------- #
# The known weakness, made visible (brief: "betting event by event passed
# wrongly in 13.3% of runs at 20 events ... against a nominal 5%").
# --------------------------------------------------------------------------- #
def _event_by_event_crosses(outcomes, p0, lam=Fraction(1, 2)):
    """PACE-style event-by-event wealth; True iff it ever crosses 1/alpha."""
    cap = Fraction(1)
    for y in outcomes:
        cap *= 1 + lam * (y - p0) / (1 - p0)
        if cap >= THRESHOLD:
            return True
    return False


def _one_bet_per_block_crosses(blocks, p0, lam=Fraction(1, 2)):
    """One bet per correlated block (the fix): the block's mean is the outcome."""
    cap = Fraction(1)
    for block in blocks:
        ybar = Fraction(sum(block), len(block))   # bounded in [0,1]
        cap *= 1 + lam * (ybar - p0) / (1 - p0)
        if cap >= THRESHOLD:
            return True
    return False


def _correlated_null_blocks(rng, n_blocks, block_size, p0):
    """A null sequence (marginal mean == p0) built of fully correlated blocks:
    each block is all-ones with prob p0, else all-zeros. Within a block the
    'events' are identical, so they are NOT conditionally independent."""
    blocks = []
    for _ in range(n_blocks):
        v = 1 if rng.random() < float(p0) else 0
        blocks.append([v] * block_size)
    return blocks


class TestCorrelatedOutcomeWeakness(unittest.TestCase):
    """Reproduce the event-by-event failure and show the block bet fixes it."""

    P0 = Fraction(6, 11)
    RUNS = 2000

    def _false_accept_rates(self, block_size):
        rng = random.Random(20261227)
        ebe_false = blk_false = 0
        for _ in range(self.RUNS):
            blocks = _correlated_null_blocks(rng, 10, block_size, self.P0)
            flat = [y for b in blocks for y in b]
            if _event_by_event_crosses(flat, self.P0):
                ebe_false += 1
            if _one_bet_per_block_crosses(blocks, self.P0):
                blk_false += 1
        return ebe_false / self.RUNS, blk_false / self.RUNS

    def test_event_by_event_inflates_block_bet_does_not(self):
        ebe, blk = self._false_accept_rates(block_size=5)
        # Event-by-event wrongly crosses far above nominal 5% under correlation.
        self.assertGreater(ebe, 0.10,
                           f"event-by-event false-accept {ebe:.1%} should exceed 10%")
        # One bet per block respects the level (it stays at/under ~5%).
        self.assertLess(blk, 0.08,
                        f"one-bet-per-block false-accept {blk:.1%} should stay near 5%")

    def test_event_by_event_valid_under_independence(self):
        # Sanity: with truly independent null events (block_size 1), the
        # event-by-event test is valid and stays near alpha.
        ebe, _ = self._false_accept_rates(block_size=1)
        self.assertLessEqual(ebe, 0.08,
                             f"independent-case false-accept {ebe:.1%} should be near 5%")


if __name__ == "__main__":
    unittest.main()
