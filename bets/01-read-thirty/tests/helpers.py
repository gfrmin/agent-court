"""Made-up months for the tests."""
import numpy as np

from readthirty import Ledger


def make_rows(n=600, seed=0, share=0.9, sigma=1.2):
    """n actions with log-normal amounts; code has checked about `share` of the money."""
    rng = np.random.default_rng(seed)
    a = np.maximum(np.round(rng.lognormal(4.0, sigma, n), 2), 0.01)
    checked = np.zeros(n, dtype=bool)
    if share > 0:
        perm = rng.permutation(n)
        cum = np.cumsum(a[perm])
        checked[perm[: int(np.searchsorted(cum, share * cum[-1])) + 1]] = True
    return [{"id": f"A{i:04d}", "date": f"2026-11-{1 + i % 28:02d}", "payee": f"Payee {i % 17}",
             "kind": "invoice" if checked[i] else "email", "amount": f"{a[i]:.2f}",
             "checked": "1" if checked[i] else "0"} for i in range(n)]


def total(rows):
    return Ledger(rows).total


def truth_reader(wrong_by_id, log=None):
    def reader(action_id):
        if log is not None:
            log.append(action_id)
        return wrong_by_id.get(action_id, 0.0)
    return reader
