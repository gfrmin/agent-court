import unittest

from readthirty import rival_money, rival_uniform
from tests.helpers import make_rows, truth_reader


class Rivals(unittest.TestCase):
    def setUp(self):
        self.rows = make_rows(800, seed=9, share=0.9)
        self.amount = {r["id"]: float(r["amount"]) for r in self.rows}

    def test_thirty_distinct_reads_and_a_pass_when_clean(self):
        for rival in (rival_uniform, rival_money):
            log = []
            r = rival(self.rows, truth_reader({}, log), b"seed")
            self.assertTrue(r["certified"])
            self.assertEqual(r["reads"], 30)
            self.assertEqual(len(set(r["read_ids"])), 30)
            self.assertEqual(log, r["read_ids"])
            self.assertEqual(r["flags"], [])
            self.assertAlmostEqual(r["ceiling"], 1 - 0.05 ** (1 / 30))
            self.assertEqual(rival(self.rows, lambda i: 0.0, b"seed")["read_ids"], r["read_ids"])
            self.assertNotEqual(rival(self.rows, lambda i: 0.0, b"other")["read_ids"], r["read_ids"])

    def test_any_error_read_fails_the_month(self):
        for rival in (rival_uniform, rival_money):
            seen = rival(self.rows, lambda i: 0.0, b"seed")["read_ids"]
            r = rival(self.rows, truth_reader({seen[17]: 0.01}), b"seed")
            self.assertFalse(r["certified"])
            self.assertEqual(r["reads"], 30)
            unseen = next(i for i in self.amount if i not in seen)
            self.assertTrue(rival(self.rows, truth_reader({unseen: self.amount[unseen]}), b"seed")["certified"])

    def test_they_ignore_checked_and_differ_in_weighting(self):
        checked = {r["id"] for r in self.rows if r["checked"] == "1"}
        mean_all = sum(self.amount.values()) / len(self.amount)
        uniform, money, n_checked = [], [], 0
        for s in range(200):
            seed = s.to_bytes(2, "big")
            u = rival_uniform(self.rows, lambda i: 0.0, seed)["read_ids"]
            m = rival_money(self.rows, lambda i: 0.0, seed)["read_ids"]
            uniform += [self.amount[i] for i in u]
            money += [self.amount[i] for i in m]
            n_checked += sum(i in checked for i in m)
        self.assertGreater(n_checked, 0.5 * len(money))        # most money is checked; it is read anyway
        self.assertLess(abs(sum(uniform) / len(uniform) / mean_all - 1), 0.15)
        self.assertGreater(sum(money) / len(money), 2 * mean_all)

    def test_short_and_broken_ledgers(self):
        rows = self.rows[:12]
        for rival in (rival_uniform, rival_money):
            r = rival(rows, lambda i: 0.0, b"seed")
            self.assertEqual(r["reads"], 12)
            self.assertTrue(r["certified"])
            bad = [dict(x) for x in rows]
            bad[0]["amount"] = "-1"
            r = rival(bad, lambda i: 0.0, b"seed")
            self.assertFalse(r["certified"])
            self.assertTrue(r["flags"])


if __name__ == "__main__":
    unittest.main()
