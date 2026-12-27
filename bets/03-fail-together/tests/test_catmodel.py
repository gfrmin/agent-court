"""Tests for the Job 3 forecaster.  Run from bets/03-fail-together:  python3 -m unittest discover tests
Made-up data is used here only to find bugs, never as a score."""
import os, sys, time, json, hashlib, itertools, unittest
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(ROOT, 'catmodel')
sys.path.insert(0, PKG)
import model, fit


def simulate_audit(p, theta, rng):
    """An audit drawn from the fitted hard-jobs prior itself: agent t solves known job j with probability P[j, t]."""
    t = np.array([np.argmin(abs(p['tgrid'] - x)) for x in theta])
    P = np.exp(p['logP'][:, t]).T                                   # (n, J)
    return (rng.random(P.shape) < P).astype(int)


class Shapes(unittest.TestCase):
    def setUp(self):
        self.p = model._load(); self.rng = np.random.default_rng(1)
        self.J = self.p['logP'].shape[0]

    def test_output_shapes_and_sums(self):
        for n, k in ((20, 20), (30, 20), (59, 200), (1, 1)):
            a = simulate_audit(self.p, self.rng.normal(1, 1.5, n), self.rng)
            r = model.forecast(a, [{}] * n, [{'id': str(i)} for i in range(k)])
            self.assertEqual(r['count_pmf'].shape, (k, n + 1))
            self.assertTrue(np.all(r['count_pmf'] >= 0)); self.assertTrue(np.allclose(r['count_pmf'].sum(1), 1))
            self.assertEqual(r['total_pmf'].shape, (n * k + 1,)); self.assertAlmostEqual(r['total_pmf'].sum(), 1, places=9)
            self.assertTrue(0 <= r['total_ceiling_95'] <= n * k)
            # the ceiling is the smallest c with P(total > c) <= 5%
            c = int(r['total_ceiling_95']); cdf = np.cumsum(r['total_pmf'])
            self.assertGreaterEqual(cdf[c], 0.95 - 1e-9)
            if c > 0: self.assertLess(cdf[c - 1], 0.95)

    def test_wrong_audit_width_is_refused(self):
        with self.assertRaises(ValueError):
            model.forecast(np.zeros((5, self.J - 1), int), [{}] * 5, [{}] * 3)

    def test_fast(self):
        a = simulate_audit(self.p, self.rng.normal(1, 1.5, 20), self.rng)
        t = time.time(); model.forecast(a, [{}] * 20, [{}] * 20); self.assertLess(time.time() - t, 0.5)

    def test_all_fail_and_all_solve_books(self):
        for v in (0, 1):
            r = model.forecast(np.full((20, self.J), v), [{}] * 20, [{}] * 20)
            self.assertTrue(np.all(np.isfinite(r['count_pmf'])))
            self.assertGreater(r['count_pmf'][0, 0 if v else 20], 0.4)


class Parts(unittest.TestCase):
    def test_poisson_binomial_against_brute_force(self):
        q = np.array([0.1, 0.5, 0.8, 0.33])
        want = np.zeros(5)
        for bits in itertools.product((0, 1), repeat=4):
            want[sum(bits)] += np.prod([qi if b else 1 - qi for qi, b in zip(q, bits)])
        self.assertTrue(np.allclose(model.pb_pmf(q), want))

    def test_blend_limits(self):
        counts = np.array([0, 0, 3, 5, 5, 5]); prior = np.full(6, 1 / 6.0)
        hist = model.blended_pmf(counts, 5, prior, {'eps': 0.0, 'tau0': 1e-9})
        self.assertTrue(np.allclose(hist, [2 / 6, 0, 0, 1 / 6, 0, 3 / 6]))
        self.assertTrue(np.allclose(model.blended_pmf(counts, 5, prior, {'eps': 0.1, 'tau0': 1e12}), prior))
        self.assertAlmostEqual(model.blended_pmf(counts, 5, prior, {'eps': 0.1, 'tau0': 300.0}).sum(), 1)

    def test_count_kernel_rows_sum_to_one(self):
        self.assertTrue(np.allclose(model.count_kernel(20, 0.1).sum(1), 1))

    def test_total_mean_and_widening(self):
        pmf = np.array([0.5, 0.0, 0.1, 0.4]); h = {'gamma': 0.0, 'tau0': 0.0}
        t0 = model.total_distribution(pmf, 3, 50, 300, h); t1 = model.total_distribution(pmf, 3, 50, 300, dict(h, gamma=1.0))
        x = np.arange(151.0); m0, m1 = t0 @ x, t1 @ x
        self.assertAlmostEqual(m0, 50 * (pmf @ np.arange(4.0)), places=6); self.assertAlmostEqual(m1, m0, delta=0.05)
        v0, v1 = t0 @ x ** 2 - m0 ** 2, t1 @ x ** 2 - m1 ** 2
        self.assertAlmostEqual(v1 / v0, 1 + 50 / 300.0, delta=0.03)   # variance of a sum of k new draws given J old ones

    def test_fit_on_made_up_results(self):
        rng = np.random.default_rng(0); th = rng.normal(0, 1, 30); b = rng.normal(0, 2, 40)
        M = (rng.random((30, 40)) < 1 / (1 + np.exp(-(th[:, None] - b[None])))).astype(int)
        p = fit.fit(M)
        self.assertAlmostEqual(p['w'].sum(), 1, places=9); self.assertEqual(p['logP'].shape[0], 40)
        self.assertGreater(np.corrcoef(p['theta_old'], th)[0, 1], 0.8)


class Calibration(unittest.TestCase):
    def test_ceiling_holds_about_95_percent_on_data_drawn_from_the_prior(self):
        """Books and unseen jobs simulated from the fitted prior: the ceiling should hold near 95% of the time."""
        p = model._load(); rng = np.random.default_rng(7); held = []; loss_m = []; loss_u = []
        for _ in range(300):
            theta = rng.normal(1, 1.5, 20); a = simulate_audit(p, theta, rng)
            r = model.forecast(a, [{}] * 20, [{}] * 20)
            b = rng.choice(p['g'], 20, p=p['w'])                                        # 20 fresh jobs
            fails = (rng.random((20, 20)) < 1 / (1 + np.exp(theta[:, None] - b[None]))).sum(0)
            held.append(fails.sum() <= r['total_ceiling_95'])
            loss_m.append(-np.log(r['count_pmf'][np.arange(20), fails]).mean()); loss_u.append(np.log(21))
        self.assertTrue(0.90 <= np.mean(held) <= 0.99, np.mean(held))
        self.assertLess(np.mean(loss_m), np.mean(loss_u))


class Hashes(unittest.TestCase):
    def test_hash_list_matches_the_package(self):
        lst = os.path.join(PKG, 'MODEL_SHA256SUMS'); self.assertTrue(os.path.isfile(lst))
        with open(lst) as fh:
            listed = dict(reversed(l.split(None, 1)) for l in fh.read().splitlines() if l.strip())
        present = sorted(f for f in os.listdir(PKG) if f not in ('MODEL_SHA256SUMS', '__pycache__'))
        self.assertEqual(sorted(k.strip() for k in listed), present)
        for f in present:
            with open(os.path.join(PKG, f), 'rb') as fh:
                self.assertEqual(hashlib.sha256(fh.read()).hexdigest(), listed[f])

    def test_forecast_next_is_well_formed(self):
        with open(os.path.join(ROOT, 'forecast_next.json')) as fh:
            f = json.load(fh)
        pm = np.array(f['count_pmf']); self.assertEqual(pm.shape, (300, 21)); self.assertEqual(len(f['job_ids']), 300)
        self.assertTrue(np.allclose(pm.sum(1), 1, atol=1e-4)); self.assertGreater(pm.min(), 0.002)


if __name__ == '__main__':
    unittest.main()
