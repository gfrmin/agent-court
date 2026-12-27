"""Tests of stopping.py on made-up results.  They find bugs; they are not a measurement.

    python3 -m unittest discover -s tests        (from this folder; a few seconds)
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import stopping  # noqa: E402
from stopping import Comparison, Predictor  # noqa: E402


def made_up(systems=30, tasks=80, seed=0):
    rng = np.random.RandomState(seed)
    hard = rng.uniform(-2, 2, tasks)
    skill = rng.uniform(-1, 2, systems)
    return (rng.uniform(size=(systems, tasks)) < 1 / (1 + np.exp(hard - skill[:, None]))).astype(float)


def run(new, was, **kw):
    """was: the old version's results; kw['old'] says whether they are on file."""
    c = Comparison(len(new), **kw)
    while not c.done:
        i = c.next_task()
        c.record(i, new[i], was[i])
    return c


class Verdicts(unittest.TestCase):
    def setUp(self):
        M = made_up()
        self.past, self.old = M[:-1], M[-1]
        self.p = Predictor.fit(self.past, 3)

    def modes(self):
        return [dict(), dict(predictor=self.p), dict(predictor=self.p, old=self.old)]

    def test_clear_win_and_loss_stop_early(self):
        n = len(self.old)
        for kw in self.modes():
            better = run(np.ones(n), np.zeros(n), **{**kw, "old": None if "old" not in kw else np.zeros(n)})
            self.assertEqual(better.verdict.label, "better")
            self.assertLess(better.verdict.tasks_used, n / 2)
            worse = run(np.zeros(n), np.ones(n), **{**kw, "old": None if "old" not in kw else np.ones(n)})
            self.assertEqual(worse.verdict.label, "worse")
            self.assertLess(worse.verdict.tasks_used, n / 2)

    def test_same_results_are_within_the_margin_before_the_end(self):
        M = made_up(30, 400, seed=3)
        p, old = Predictor.fit(M[:-1], 3), M[-1]
        for kw in (dict(), dict(predictor=p), dict(predictor=p, old=old)):
            c = run(old, old, margin_points=4, **kw)
            self.assertEqual(c.verdict.label, "within")
            self.assertLess(c.verdict.tasks_used, 400)

    def test_without_a_margin_equal_scores_need_every_task(self):
        c = run(self.old, self.old)
        self.assertEqual(c.verdict, stopping.Verdict("tie", len(self.old), 0))

    def test_sign_run_also_logs_the_three_way_stop(self):
        M = made_up(30, 400, seed=3)
        c = run(M[-1], M[-1], margin_points=4, stop_on="sign")
        self.assertEqual(c.sign, (400, 0))
        self.assertEqual(c.three_way[1], 0)
        self.assertLess(c.three_way[0], 400)

    def test_plain_order_is_pinned(self):
        # Plain mode is integer draws and float products only: the same everywhere.
        rng = np.random.RandomState(1)
        old = (rng.uniform(size=200) < 0.5).astype(float)
        new = np.where(rng.uniform(size=200) < 0.25, 1.0, old)
        a, b = run(new, old, margin_points=4, seed=11), run(new, old, margin_points=4, seed=11)
        self.assertEqual(a.verdict, b.verdict)
        self.assertEqual(a.verdict.label, "better")
        self.assertEqual(run(new, old, margin_points=4, seed=12).verdict.label, "better")

    def test_other_generators_work(self):
        c = run(np.ones(50), np.zeros(50), rng=np.random.default_rng(4))
        self.assertEqual(c.verdict.label, "better")


class Guarantee(unittest.TestCase):
    """Wrong verdicts stay under the stated bound even when the predictor is wrong."""

    def wrong_share(self, runs=300, tasks=60, **kw):
        rng = np.random.RandomState(7)
        wrong = 0
        for s in range(runs):
            old = (rng.uniform(size=tasks) < 0.5).astype(float)
            new = rng.permutation(old)          # same score, different tasks: neither is better
            k = dict(kw)
            if k.pop("file", False):
                k["old"] = old
            wrong += run(new, old, seed=s, **k).verdict.code != 0
        return wrong / runs

    def test_plain(self):
        self.assertLessEqual(self.wrong_share(), 0.10 + 0.05)

    def test_misleading_predictor(self):
        past = made_up(20, 60, seed=5)
        p = Predictor.fit(past, 3)
        p.mean = p.mean + 0.5                   # believes every new system is far stronger
        self.assertLessEqual(self.wrong_share(predictor=p), 0.10 + 0.05)
        self.assertLessEqual(self.wrong_share(predictor=p, file=True), 0.10 + 0.05)

    def test_bet_is_fair_whatever_the_guesses(self):
        # Averaged over the draw, X is the full gap: here over 4,000 first draws.
        M = made_up(20, 40, seed=9)
        p = Predictor.fit(M[:-2], 2)
        p.mean = p.mean - 0.3
        new, old = M[-2], M[-1]
        xs = []
        for s in range(4000):
            c = Comparison(40, predictor=p, old=old, seed=s)
            pr = c._proposal
            xs.append(pr.base + (new[pr.task] - old[pr.task] - pr.f) / pr.q)
        gap = new.sum() - old.sum()
        self.assertLess(abs(np.mean(xs) - gap), 4 * np.std(xs) / np.sqrt(len(xs)))


class Misuse(unittest.TestCase):
    def test_errors(self):
        c = Comparison(10)
        t = c.next_task()
        with self.assertRaises(ValueError):
            c.record(t, True)                   # old result neither on file nor given
        with self.assertRaises(ValueError):
            c.record((t + 1) % 10, True, False)  # not the task that was asked for
        with self.assertRaises(ValueError):
            Comparison(10, stop_on="three-way")  # no margin
        with self.assertRaises(ValueError):
            Comparison(10, old=np.zeros(9))
        with self.assertRaises(ValueError):
            Predictor.fit(np.zeros((2, 10)))
        done = run(np.ones(30), np.zeros(30))
        self.assertIsNone(done.next_task())
        with self.assertRaises(RuntimeError):
            done.record(0, True, False)

    def test_predictor_round_trip(self):
        p = Predictor.fit(made_up(), 4)
        self.assertEqual(p.features.shape, (80, 6))
        with tempfile.TemporaryDirectory() as d:
            p.save(os.path.join(d, "p.npz"))
            q = Predictor.load(os.path.join(d, "p.npz"))
        np.testing.assert_array_equal(p.cov, q.cov)
        self.assertEqual(p.noise, q.noise)


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        M = made_up(8, 120, seed=2)
        self.tasks = ["t%03d" % i for i in range(120)]
        self.paths = []
        for s, row in enumerate(M):
            path = os.path.join(self.dir.name, f"s{s}.json")
            with open(path, "w") as fh:
                json.dump(dict(zip(self.tasks, map(bool, row))), fh)
            self.paths.append(path)
        self.new = os.path.join(self.dir.name, "new.json")
        with open(self.new, "w") as fh:   # SWE-bench's form: passes only
            json.dump({"resolved": self.tasks}, fh)
        self.listing = os.path.join(self.dir.name, "tasks.txt")
        with open(self.listing, "w") as fh:
            fh.write("\n".join(self.tasks))

    def call(self, *args, stdin=""):
        out, old = io.StringIO(), sys.stdin
        sys.stdin = io.StringIO(stdin)
        try:
            with contextlib.redirect_stdout(out):
                stopping.main(list(args))
        finally:
            sys.stdin = old
        return out.getvalue().splitlines()

    def test_replay(self):
        lines = self.call("--old", self.paths[0], "--past", *self.paths[1:], "--new", self.new,
                          "--tasks", self.listing)
        r = json.loads(lines[-1])
        self.assertEqual(r["verdict"], "better")
        self.assertEqual(r["order"], "predictor")
        self.assertEqual(r["wrong_verdicts_at_most"], 0.1)
        self.assertGreater(r["share_saved"], 0)

    def test_asking_task_by_task(self):
        lines = self.call("--old", self.paths[0], stdin="pass\n" * 120)
        r = json.loads(lines[-1])
        self.assertEqual(r["verdict"], "better")
        self.assertEqual(r["tasks_used"], len(lines) - 1)
        self.assertTrue(set(lines[:-1]) <= set(self.tasks))


if __name__ == "__main__":
    unittest.main()
