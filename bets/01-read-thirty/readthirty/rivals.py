"""The two simple rivals: read 30 actions and pass the month if none is wrong.

They are here to be beaten or not, on the same months and the same seed.
Neither looks at `checked`, neither reads on after an error, and neither
checks the ledger against the bank.
"""
from __future__ import annotations

import numpy as np

from . import draw as _draw
from .ledger import as_ledger

RIVAL_READS = 30


def _rival(ledger_rows, reader, seed, domain: bytes, by_money: bool, rule: str,
           reads: int = RIVAL_READS, alpha: float = 0.05, _truth=None) -> dict:
    led = as_ledger(ledger_rows)
    out = {"certified": False, "ceiling": 1.0, "reads": 0, "read_ids": [],
           "flags": list(led.problems), "wrong_found": 0.0, "rule": rule}
    if led.problems or led.n == 0:
        return out
    u = _draw.uniforms(led, seed, domain)
    keys = -np.log(u) / led.amounts if by_money else u
    if led.n > reads:                      # the `reads` smallest keys, ties by row position
        low = np.flatnonzero(keys <= np.partition(keys, reads - 1)[reads - 1])
        take = low[np.argsort(keys[low], kind="stable")][:reads]
    else:
        take = np.argsort(keys, kind="stable")
    if _truth is not None:
        wrong = np.asarray(_truth, dtype=np.float64)[take]
    else:
        wrong = np.array([float(reader(led.ids[i])) for i in take])
    out["reads"] = int(take.size)
    out["read_ids"] = [led.ids[i] for i in take]
    out["wrong_found"] = float(np.clip(wrong, 0.0, None).sum())
    out["certified"] = bool((wrong <= 0).all())
    if out["certified"]:
        # The textbook bound after n clean reads: 1 - alpha**(1/n), about 3/n.
        out["ceiling"] = 1.0 if take.size == 0 else (
            0.0 if take.size == led.n else 1.0 - alpha ** (1.0 / take.size))
    return out


def rival_uniform(ledger_rows, reader, seed, **kw) -> dict:
    """30 actions drawn uniformly at random; passes if none is wrong.

    The textbook "rule of three".  Its ceiling (about 10% after 30 clean
    reads) is a share of the actions, not of the money.
    """
    return _rival(ledger_rows, reader, seed, _draw.RIVAL_UNIFORM_DOMAIN, False,
                  "30 actions drawn uniformly; passes if none is wrong", **kw)


def rival_money(ledger_rows, reader, seed, **kw) -> dict:
    """30 distinct actions drawn in proportion to money, checked or not; passes if none is wrong.

    Its ceiling (about 10% after 30 clean reads) is a share of the money.
    """
    return _rival(ledger_rows, reader, seed, _draw.RIVAL_MONEY_DOMAIN, True,
                  "30 actions drawn in proportion to money; passes if none is wrong", **kw)
