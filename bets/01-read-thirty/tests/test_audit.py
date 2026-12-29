import itertools
import unittest

import numpy as np

from readthirty import BETTORS, Ledger, audit, replay
from readthirty.core import Run
from tests.helpers import make_rows, total, truth_reader


class Contract(unittest.TestCase):
    def setUp(self):
        self.rows = make_rows(600, seed=2, share=0.9)
        self.total = total(self.rows)

    def test_result_has_what_the_spec_asks(self):
        log = []
        r = audit(self.rows, self.total, truth_reader({}, log), b"seed")
        self.assertIsInstance(r["certified"], bool)
        self.assertIsInstance(r["ceiling"], float)
        self.assertIsInstance(r["reads"], int)
        self.assertIsInstance(r["read_ids"], list)
        self.assertIsInstance(r["flags"], list)
        self.assertEqual(r["reads"], len(r["read_ids"]))
        self.assertEqual(log, r["read_ids"])               # one call per read, in order
        self.assertLessEqual(r["reads"], 30)

    def test_clean_month_with_most_money_checked_is_certified_within_30(self):
        r = audit(self.rows, self.total, lambda i: 0.0, b"seed")
        self.assertTrue(r["certified"])
        self.assertLessEqual(r["ceiling"], 0.01)
        self.assertEqual(r["flags"], [])
        self.assertEqual(r["extra_reads_needed"], 0)

    def test_nothing_checked_reports_ceiling_and_exact_extra_reads(self):
        rows = make_rows(3000, seed=3, share=0.0)
        tot = total(rows)
        r = audit(rows, tot, lambda i: 0.0, b"seed")
        self.assertFalse(r["certified"])
        self.assertEqual(r["reads"], 30)
        self.assertTrue(0.05 < r["ceiling"] < 0.11)        # textbook: 1 - 0.05**(1/30) = 9.5%
        extra = r["extra_reads_needed"]
        self.assertTrue(100 < extra < 299)
        self.assertEqual(len(r["next_ids"]), 30)
        short = audit(rows, tot, lambda i: 0.0, b"seed", max_reads=30 + extra - 1)
        full = audit(rows, tot, lambda i: 0.0, b"seed", max_reads=30 + extra)
        self.assertFalse(short["certified"])
        self.assertTrue(full["certified"])
        self.assertEqual(full["reads"], 30 + extra)
        self.assertEqual(full["read_ids"][:30], r["read_ids"])
        self.assertEqual(full["read_ids"][30:60], r["next_ids"])

    def test_more_reads_continue_the_same_order_whatever_was_found(self):
        rows = make_rows(1500, seed=4, share=0.5)
        tot = total(rows)
        rng = np.random.default_rng(0)
        wrong = {r["id"]: float(r["amount"]) * rng.choice([0, 0, 0, 0, 0.3, 1.0])
                 for r in rows if r["checked"] == "0"}
        runs = [audit(rows, tot, truth_reader(wrong), b"s", max_reads=m) for m in (5, 30, 80, 400)]
        for a, b in zip(runs, runs[1:]):
            self.assertEqual(b["read_ids"][: a["reads"]], a["read_ids"])

    def test_an_error_means_more_reads_not_failure(self):
        # The third action read is wholly wrong: no certificate at 30, but one after more reads.
        rows = make_rows(5000, seed=11, share=0.9)
        tot = total(rows)
        clean = audit(rows, tot, lambda i: 0.0, b"seed")
        self.assertTrue(clean["certified"])
        victim = clean["read_ids"][2]
        amount = next(float(r["amount"]) for r in rows if r["id"] == victim)
        self.assertLess(amount, 0.002 * tot)
        wrong = {victim: amount}
        r = audit(rows, tot, truth_reader(wrong), b"seed")
        self.assertFalse(r["certified"])
        self.assertFalse(r["known_bad"])
        self.assertEqual(r["reads"], 30)
        self.assertEqual(r["read_ids"][: clean["reads"]], clean["read_ids"])
        self.assertGreater(r["extra_reads_needed"], 0)
        self.assertGreater(r["wealth"], 0.0)               # the test is still alive
        self.assertLess(r["ceiling"], 0.05)
        more = audit(rows, tot, truth_reader(wrong), b"seed",
                     max_reads=30 + r["extra_reads_needed"])
        self.assertTrue(more["certified"])
        self.assertEqual(more["reads"], 30 + r["extra_reads_needed"])
        self.assertGreaterEqual(more["ceiling"], amount / tot)

    def test_a_whole_action_wrong_does_not_kill_the_test(self):
        r0 = audit(self.rows, self.total, lambda i: 0.0, b"seed")
        small = min(r0["read_ids"][:10],
                    key=lambda i: next(float(r["amount"]) for r in self.rows if r["id"] == i))
        amount = next(float(r["amount"]) for r in self.rows if r["id"] == small)
        self.assertLess(amount, 0.005 * self.total)
        r = audit(self.rows, self.total, truth_reader({small: amount}), b"seed", max_reads=10_000)
        self.assertTrue(r["certified"])
        self.assertGreater(r["reads"], r0["reads"])

    def test_wrong_money_over_the_target_is_never_certified(self):
        r0 = audit(self.rows, self.total, lambda i: 0.0, b"seed")
        wrong = {i: next(float(r["amount"]) for r in self.rows if r["id"] == i)
                 for i in r0["read_ids"]}
        self.assertGreater(sum(wrong.values()), 0.01 * self.total)
        r = audit(self.rows, self.total, truth_reader(wrong), b"seed", max_reads=10_000)
        self.assertFalse(r["certified"])
        self.assertTrue(r["known_bad"])
        self.assertTrue(any("exceeds the target" in f for f in r["flags"]))
        self.assertGreater(r["ceiling"], 0.01)
        self.assertLess(r["reads"], 600)                   # it stops once the matter is settled

    def test_wrong_above_the_amount_voids_the_ceiling(self):
        r0 = audit(self.rows, self.total, lambda i: 0.0, b"seed")
        victim = r0["read_ids"][0]
        amount = next(float(r["amount"]) for r in self.rows if r["id"] == victim)
        r = audit(self.rows, self.total, truth_reader({victim: 2 * amount}), b"seed")
        self.assertFalse(r["certified"])
        self.assertEqual(r["ceiling"], 1.0)
        self.assertTrue(any("exceeds the action's amount" in f for f in r["flags"]))

    def test_little_or_nothing_unchecked_needs_no_reads(self):
        rows = [dict(r, checked="1") for r in self.rows]
        r = audit(rows, self.total, None, b"seed")
        self.assertTrue(r["certified"])
        self.assertEqual((r["reads"], r["ceiling"]), (0, 0.0))
        rows = make_rows(600, seed=2, share=0.995)
        r = audit(rows, total(rows), None, b"seed")
        self.assertTrue(r["certified"])
        self.assertEqual(r["reads"], 0)
        self.assertAlmostEqual(r["ceiling"], 1.0 - r["checked_share"])

    def test_reading_everything_gives_the_exact_answer(self):
        rows = make_rows(40, seed=6, share=0.0)
        tot = total(rows)
        wrong = {rows[5]["id"]: float(rows[5]["amount"]) * 0.5}
        share = wrong[rows[5]["id"]] / tot
        r = audit(rows, tot, truth_reader(wrong), b"seed", target=share * 1.01, max_reads=1000)
        self.assertTrue(r["certified"])
        self.assertLessEqual(r["reads"], 40)
        self.assertGreaterEqual(r["ceiling"], share - 1e-12)
        r = audit(rows, tot, truth_reader(wrong), b"seed", target=share * 0.99, max_reads=1000)
        self.assertFalse(r["certified"])

    def test_reader_and_replay_paths_agree(self):
        rng = np.random.default_rng(7)
        for trial in range(25):
            rows = make_rows(300, seed=100 + trial, share=float(rng.choice([0.0, 0.6, 0.9])))
            led = Ledger(rows)
            truth = np.where(rng.random(led.n) < 0.02, led.amounts * rng.choice([0.2, 1.0]), 0.0)
            truth[led.checked] = 0.0
            wrong = dict(zip(led.ids, truth))
            seed = rng.bytes(16)
            cap = int(rng.choice([30, 120, 5000]))
            a = audit(led, led.total, truth_reader(wrong), seed, max_reads=cap)
            b = audit(led, led.total, None, seed, max_reads=cap, _truth=truth)
            for k in ("certified", "reads", "read_ids", "known_bad", "extra_reads_needed", "next_ids"):
                self.assertEqual(a[k], b[k], (trial, k))
            self.assertAlmostEqual(a["ceiling"], b["ceiling"], places=9)
            c = replay(led, led.total, {i: wrong[i] for i in a["read_ids"]}, seed)
            self.assertEqual(c["read_ids"], a["read_ids"])
            self.assertAlmostEqual(c["ceiling"], a["ceiling"], places=9)

    def test_ceiling_only_falls_while_reads_are_clean(self):
        rows = make_rows(2000, seed=8, share=0.3)
        tot = total(rows)
        last = 1.0
        for cap in (0, 1, 5, 30, 60, 200):
            r = audit(rows, tot, lambda i: 0.0, b"seed", max_reads=cap)
            self.assertLessEqual(r["ceiling"], last)
            last = r["ceiling"]
        self.assertAlmostEqual(audit(rows, tot, None, b"seed", max_reads=0)["ceiling"],
                               1.0 - audit(rows, tot, None, b"seed", max_reads=0)["checked_share"])

    def test_replay_does_not_count_readings_nobody_drew(self):
        r0 = audit(self.rows, self.total, lambda i: 0.0, b"seed")
        outsider = next(r for r in self.rows if r["checked"] == "0" and r["id"] not in r0["read_ids"])
        reads = {i: 0.0 for i in r0["read_ids"]}
        reads[outsider["id"]] = 0.0
        r = replay(self.rows, self.total, reads, b"seed")
        self.assertTrue(r["certified"])
        self.assertEqual(r["stray_reads"], [outsider["id"]])
        self.assertEqual(r["reads"], r0["reads"])
        reads[outsider["id"]] = float(outsider["amount"])
        big = max((r for r in self.rows if r["checked"] == "0" and r["id"] not in r0["read_ids"]),
                  key=lambda r: float(r["amount"]))
        reads[big["id"]] = float(big["amount"])
        r = replay(self.rows, self.total, reads, b"seed")
        self.assertGreaterEqual(r["ceiling"], float(big["amount"]) / self.total)

    def test_bad_arguments(self):
        for kw in ({"target": 0.0}, {"target": 1.0}, {"alpha": 0.0}, {"alpha": 1.5}):
            with self.assertRaises(ValueError):
                audit(self.rows, self.total, lambda i: 0.0, b"seed", **kw)
        with self.assertRaises(ValueError):
            audit(self.rows, self.total, lambda i: float("nan"), b"seed")


class TheMathsExactly(unittest.TestCase):
    """A population small enough to list every order the draw can take."""

    amounts = np.array([40.0, 25.0, 20.0, 10.0, 5.0])
    checked_money = 900.0

    def paths(self, wrong, target, **kw):
        """Every reading order with its probability and the audit's wealth along it."""
        rows = [{"id": i, "amount": a, "checked": 0} for i, a in enumerate(self.amounts)]
        rows.append({"id": "c", "amount": self.checked_money, "checked": 1})
        led = Ledger(rows)
        for order in itertools.permutations(range(len(self.amounts))):
            prob, left = 1.0, self.amounts.sum()
            for i in order:
                prob *= self.amounts[i] / left
                left -= self.amounts[i]
            run = Run(led, np.array(order), target, 0.05, **kw)
            wealth, certified = [], False
            for i in order:
                if not run.done:
                    run.run(lambda idx: wrong[idx], run.n_read + 1, 1)
                wealth.append(run.wealth())
                certified = certified or run.certified
            yield prob, wealth, certified

    def test_wealth_is_a_fair_bet_at_the_boundary_and_a_losing_one_beyond(self):
        M = self.amounts.sum() + self.checked_money
        wrong = np.array([0.0, 25.0, 4.0, 0.0, 5.0])          # 34 wrong of 1000
        for bettors in (BETTORS, ((1.0, 1.0),), ((0.5, 1.0),)):
            for target, fair in ((wrong.sum() / M, True), (0.030, False), (0.010, False)):
                exp = np.zeros(len(self.amounts))
                for prob, wealth, _ in self.paths(wrong, target, bettors=bettors):
                    exp += prob * np.array(wealth)
                # (once a run halts at a verdict its wealth is frozen, which keeps the bet fair)
                if fair:
                    np.testing.assert_allclose(exp, 1.0, rtol=1e-12)
                self.assertTrue((exp <= 1.0 + 1e-12).all(), (bettors, target, exp))
                self.assertTrue((np.diff(exp) <= 1e-12).all(), (bettors, target, exp))

    def test_bad_populations_are_certified_at_most_one_time_in_twenty(self):
        M = self.amounts.sum() + self.checked_money
        rng = np.random.default_rng(0)
        cases = [np.array([0.0, 0.0, 0.0, 10.0, 0.1]), np.array([0.0, 0.0, 0.0, 10.0, 5.0]),
                 np.array([4.0, 2.5, 2.0, 1.0, 0.6]), np.array([0.0, 0.0, 10.1, 0.0, 0.0]),
                 np.array([10.05, 0.0, 0.0, 0.0, 0.0])]
        cases += [np.round(self.amounts * rng.random(5) * (rng.random(5) < 0.5), 2) for _ in range(40)]
        tried = 0
        for wrong in cases:
            if wrong.sum() <= 0.01 * M:
                continue
            tried += 1
            p_cert = sum(prob for prob, _, cert in self.paths(wrong, 0.01) if cert)
            self.assertLessEqual(p_cert, 0.05 + 1e-12, wrong)
        self.assertGreater(tried, 20)

    def test_first_factor_by_hand(self):
        # 100 unchecked of 1000, target 1%: theta = 10/100.  A clean first read multiplies a
        # bettor staking fraction c by 1 + c * 0.1 / 0.9; a wholly wrong one by 1 - c.
        rows = [{"id": i, "amount": a, "checked": 0} for i, a in enumerate(self.amounts)]
        rows.append({"id": "c", "amount": self.checked_money, "checked": 1})
        led = Ledger(rows)
        w = np.array([b[1] for b in BETTORS]) / sum(b[1] for b in BETTORS)
        c = np.array([b[0] for b in BETTORS])
        run = Run(led, np.arange(5), 0.01, 0.05)
        run.run(lambda idx: np.zeros(idx.size), 1, 1)
        self.assertAlmostEqual(run.wealth(), float((w * (1 + c * 0.1 / 0.9)).sum()), places=12)
        run = Run(led, np.array([4, 0, 1, 2, 3]), 0.01, 0.05)
        run.run(lambda idx: led.ua[idx], 1, 1)                # action 4 (5.00) is wholly wrong
        self.assertAlmostEqual(run.wealth(), float((w * (1 - c)).sum()), places=12)
        self.assertGreater(run.wealth(), 0.0)


if __name__ == "__main__":
    unittest.main()
