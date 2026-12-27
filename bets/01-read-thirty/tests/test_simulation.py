"""The measured claims, on made-up months.  About half a minute on four cores.

Every simulated month goes through readthirty.audit, the code a real month
goes through.  Seeds are fixed, so the run is the same every time.
"""
import math
import unittest

import numpy as np

from readthirty import simulate as sim

BAD_PER_CELL = 240          # x 84 kinds of bad month = 20,160 months
GOOD_PER_CELL = 25
WORKERS = 4


def limit(n, p=0.05, sds=3.0):
    """Largest observed share consistent with a true rate of p over n months."""
    return p + sds * math.sqrt(p * (1 - p) / n)


class Simulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cells = sim.run_cells(sim.bad_tasks(BAD_PER_CELL) + sim.good_tasks(GOOD_PER_CELL)
                              + sim.certainty_tasks(GOOD_PER_CELL)
                              + sim.ceiling_tasks(GOOD_PER_CELL), WORKERS)
        cls.bad = [c for c in cells if c["kind"] == "bad"]
        cls.good = [c for c in cells if c["kind"] == "good"]
        cls.certainty = [c for c in cells if c["kind"] == "certainty"]
        cls.ceiling = [c for c in cells if c["kind"] == "ceiling"]

    def test_bad_months_are_certified_at_most_one_time_in_twenty(self):
        everything = sim.pool_by(self.bad)[()]
        self.assertGreaterEqual(everything["n"], 20_000)
        rate = everything["cert_ever"] / everything["n"]
        self.assertLessEqual(rate, limit(everything["n"]), f"overall {rate:.4f}")
        self.assertLessEqual(everything["cert30"], everything["cert_ever"])
        for key in ("share", "placement", "dist"):
            for name, g in sim.pool_by(self.bad, key).items():
                if g["n"]:
                    self.assertLessEqual(g["cert_ever"] / g["n"], limit(g["n"]),
                                         f"{key} {name}: {g['cert_ever']} of {g['n']}")

    def test_every_kind_of_bad_month_was_tried(self):
        by = sim.pool_by(self.bad, "share", "placement", "dist")
        for share in (0.0, 0.5, 0.9):
            for placement in sim.PLACEMENTS:
                for dist in sim.DISTS:
                    self.assertEqual(by[(share, placement, dist)]["n"], BAD_PER_CELL)
        # With 99% of the money checked the unchecked 1% cannot hold a loss above 1%.
        self.assertEqual(sim.pool_by(self.bad, "share")[(0.99,)]["n"], 0)

    def test_good_months_are_certified(self):
        by = sim.pool_by(self.good, "share", "wrong")
        for g in by.values():
            self.assertEqual(g["cert_ever"], g["n"])            # always, if reading goes on
        self.assertGreaterEqual(by[(0.9, 0.0)]["cert30"] / by[(0.9, 0.0)]["n"], 0.99)
        self.assertGreater(by[(0.9, 0.001)]["cert30"] / by[(0.9, 0.001)]["n"], 0.6)
        for level in sim.GOOD_LEVELS:
            self.assertEqual(by[(0.99, level)]["cert30"], by[(0.99, level)]["n"])
            self.assertEqual(max(by[(0.99, level)]["reads"]), 0)
        # Nothing checked: fewer reads than the 299 of drawing with replacement.
        self.assertLess(np.mean(by[(0.0, 0.0)]["reads"]), 299)
        self.assertEqual(by[(0.0, 0.0)]["cert30"], 0)
        # Errors cost reads, and more errors cost more.
        for share in (0.0, 0.5, 0.9):
            means = [np.mean(by[(share, level)]["reads"]) for level in sim.GOOD_LEVELS]
            self.assertEqual(means, sorted(means))

    def test_the_rivals_pass_most_bad_months(self):
        g = sim.pool_by(self.bad)[()]
        self.assertGreater(g["uniform"] / g["n"], 0.25)
        self.assertGreater(g["money"] / g["n"], 0.25)
        clean = sim.pool_by(self.good, "wrong")[(0.0,)]
        self.assertEqual(clean["uniform"], clean["n"])
        self.assertEqual(clean["money"], clean["n"])

    def test_reading_the_largest_for_certain_does_not_save_reads(self):
        by = sim.pool_by(self.certainty, "certainty")
        drawn, certain = np.mean(by[(False,)]["reads"]), np.mean(by[(True,)]["reads"])
        self.assertGreater(by[(True,)]["certain"], 0)
        self.assertLessEqual(drawn, certain * 1.005)

    def test_the_ceiling_is_above_the_truth_at_least_nineteen_times_in_twenty(self):
        for (cap,), g in sim._sum(self.ceiling, "cap").items():
            self.assertGreater(g["n"], 250)
            self.assertGreaterEqual(g["covered"] / g["n"], 1 - limit(g["n"]), f"stopping at {cap}")


if __name__ == "__main__":
    unittest.main()
