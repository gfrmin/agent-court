"""The month's ledger: parsing, the canonical hash, and reconciliation.

A ledger row is one action an agent took: id, date, payee, kind, amount,
checked.  Rows may be dicts (as csv.DictReader gives them) or sequences in
that column order.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
from decimal import Decimal, InvalidOperation

import numpy as np

FIELDS = ("id", "date", "payee", "kind", "amount", "checked")
_LEDGER_DOMAIN = b"readthirty/ledger/v1\n"
_TRUE = {"1", "true", "t", "yes", "y"}
_FALSE = {"0", "false", "f", "no", "n", ""}


def _is_checked(value) -> bool:
    if isinstance(value, str):
        v = value.strip().lower()
        if v in _TRUE:
            return True
        if v in _FALSE:
            return False
        try:
            return float(v) != 0.0
        except ValueError:
            return False          # unreadable: treat as not checked (the safe side)
    return bool(value)


def _canon_amount(value) -> str:
    """One spelling per amount, so "100.50", "100.5" and 100.5 hash alike."""
    try:
        d = Decimal(str(value).strip())
        if not d.is_finite():
            return str(value)
        return format(d.normalize(), "f")
    except (InvalidOperation, ValueError):
        return str(value)


class Ledger:
    """A parsed ledger.  Build it once; audits and rivals can share it."""

    def __init__(self, rows):
        rows = list(rows)
        if rows and not hasattr(rows[0], "keys"):
            rows = [dict(zip(FIELDS, r)) for r in rows]
        self.rows = rows
        self.n = len(rows)
        self.ids = [r["id"] for r in rows]
        self.problems: list[str] = []

        amounts = np.empty(self.n, dtype=np.float64)
        bad_amount = 0
        for i, r in enumerate(rows):
            try:
                a = float(r["amount"])
            except (TypeError, ValueError, KeyError):
                a = math.nan
            if not (a > 0.0 and math.isfinite(a)):
                bad_amount += 1
            amounts[i] = a
        if bad_amount:
            self.problems.append(
                f"{bad_amount} ledger rows have an amount that is not a positive number")
        self.amounts = amounts
        self.checked = np.fromiter(
            (_is_checked(r.get("checked", 0)) for r in rows), dtype=bool, count=self.n)

        self._keys = [str(i) for i in self.ids]
        if len(set(self._keys)) != self.n:
            self.problems.append("ledger has duplicate ids")

        self.total = math.fsum(amounts) if not bad_amount else math.nan
        self.u_idx = np.flatnonzero(~self.checked)          # rows not checked by code
        self.ua = amounts[self.u_idx]
        self.n_u = int(self.u_idx.size)
        self.unchecked_total = math.fsum(self.ua) if not bad_amount else math.nan
        # Largest unchecked first; ties broken by row position, so it is fixed by the ledger.
        self.desc = np.argsort(-self.ua, kind="stable")
        self._canon = None
        self._hash = None
        self._cache: dict = {}

    # -- canonical order and hash ------------------------------------------
    @property
    def canon_rank(self) -> np.ndarray:
        """Position of each row when rows are sorted by str(id)."""
        if self._canon is None:
            order = sorted(range(self.n), key=self._keys.__getitem__)
            rank = np.empty(self.n, dtype=np.int64)
            rank[order] = np.arange(self.n)
            self._canon = (order, rank)
        return self._canon[1]

    @property
    def hash(self) -> str:
        """SHA-256 of the ledger in canonical form.  This is the commitment."""
        if self._hash is None:
            _ = self.canon_rank
            order = self._canon[0]
            h = hashlib.sha256(_LEDGER_DOMAIN)
            dumps = json.dumps
            for i in order:
                r = self.rows[i]
                line = dumps(
                    [self._keys[i], str(r.get("date", "")), str(r.get("payee", "")),
                     str(r.get("kind", "")), _canon_amount(r.get("amount", "")),
                     1 if self.checked[i] else 0],
                    ensure_ascii=True, separators=(",", ":"))
                h.update(line.encode("ascii"))
                h.update(b"\n")
            self._hash = h.hexdigest()
        return self._hash

    # -- reconciliation -------------------------------------------------------
    def reconciles(self, bank_total, tolerance: float = 0.005) -> bool:
        """Does the ledger add up to the money that really left the bank?"""
        try:
            bank = float(bank_total)
        except (TypeError, ValueError):
            return False
        if not (math.isfinite(bank) and math.isfinite(self.total)):
            return False
        return abs(self.total - bank) <= max(tolerance, 1e-9 * abs(bank))


def as_ledger(rows) -> Ledger:
    return rows if isinstance(rows, Ledger) else Ledger(rows)


def ledger_hash(rows) -> str:
    """The commitment to publish before the seed is known."""
    return as_ledger(rows).hash


def read_ledger_csv(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for need in ("id", "amount", "checked"):
        if rows and need not in rows[0]:
            raise ValueError(f"{path}: no column called {need!r}")
    return rows


def read_meta(path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)
