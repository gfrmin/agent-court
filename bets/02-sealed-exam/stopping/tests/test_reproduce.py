"""Tests of reproduce.py's reading and scoring, on a made-up repository."""
import json
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import reproduce  # noqa: E402


class Load(unittest.TestCase):
    def test_drops_weak_and_repeated_systems_and_orders_by_date(self):
        tasks = ["t%02d" % i for i in range(18)]
        systems = {
            "20250301_c": tasks[:9],
            "20240101_a": tasks[:6],
            "20250101_weak": tasks[:2],        # 10% of 20: dropped
            "20250201_copy_of_a": tasks[:6],   # same results as a: dropped
            "20240601_b": tasks[4:18],
        }
        with tempfile.TemporaryDirectory() as d:
            for name, won in systems.items():
                os.makedirs(os.path.join(d, "evaluation", "verified", name, "results"))
                with open(os.path.join(d, "evaluation", "verified", name, "results", "results.json"), "w") as fh:
                    json.dump({"resolved": won}, fh)
            names, M = reproduce.load(d, n_tasks=20)
        self.assertEqual(list(names), ["20240101_a", "20240601_b", "20250301_c"])
        self.assertEqual(M.shape, (3, 20))
        self.assertEqual(M.sum(1).tolist(), [6, 14, 9])
        self.assertEqual(M[:, 18:].sum(), 0)   # tasks nobody resolved


class Scoring(unittest.TestCase):
    def test_wrong_verdicts(self):
        w = reproduce.is_wrong
        self.assertFalse(w(np.array(0), 19))    # within, and 3.8 points apart
        self.assertTrue(w(np.array(0), 20))     # within, but exactly 4 points apart
        self.assertFalse(w(np.array(1), 3))     # better, and it is, by a little
        self.assertTrue(w(np.array(1), 0))      # better, but level
        self.assertTrue(w(np.array(-1), 30))

    def test_fixed_subsets(self):
        rng = np.random.RandomState(0)
        targ = (rng.uniform(size=(4, 500)) < np.array([[.5], [.52], [.7], [.71]])).astype(np.int8)
        gaps, agree = reproduce.fixed_sign(targ, draws=20)
        self.assertTrue(((agree >= 0) & (agree <= 1)).all())
        self.assertGreater(agree[gaps > 10].min(), 0.9)
        g3, wrong = reproduce.fixed_three_way(targ, draws=20)
        self.assertEqual(len(g3), int((abs(np.subtract.outer(targ.sum(1), targ.sum(1)))[np.triu_indices(4, 1)] < 25).sum()))


if __name__ == "__main__":
    unittest.main()
