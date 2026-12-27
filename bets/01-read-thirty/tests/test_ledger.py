import unittest

from readthirty import Ledger, audit, ledger_hash
from tests.helpers import make_rows, total


class LedgerHash(unittest.TestCase):
    def test_same_ledger_same_hash_however_it_is_spelt(self):
        rows = make_rows(50)
        as_tuples = [(r["id"], r["date"], r["payee"], r["kind"], float(r["amount"]),
                      int(r["checked"])) for r in rows]
        self.assertEqual(ledger_hash(rows), ledger_hash(as_tuples))
        self.assertEqual(ledger_hash(rows), ledger_hash(rows[::-1]))
        spelt = [dict(r, amount=r["amount"] + "0") for r in rows]
        self.assertEqual(ledger_hash(rows), ledger_hash(spelt))

    def test_any_change_changes_the_hash(self):
        rows = make_rows(50)
        base = ledger_hash(rows)
        for field, value in (("amount", "0.01"), ("checked", "1" if rows[3]["checked"] == "0" else "0"),
                             ("payee", "Somebody Else"), ("id", "ZZZZ"), ("date", "2026-12-01")):
            changed = [dict(r) for r in rows]
            changed[3][field] = value
            self.assertNotEqual(base, ledger_hash(changed), field)
        self.assertNotEqual(base, ledger_hash(rows[:-1]))

    def test_unchecked_is_the_default(self):
        led = Ledger([{"id": 1, "amount": 5}, {"id": 2, "amount": 5, "checked": "banana"}])
        self.assertEqual(led.n_u, 2)


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.rows = make_rows(200)
        self.total = total(self.rows)

    def test_matching_total_reconciles(self):
        led = Ledger(self.rows)
        self.assertTrue(led.reconciles(self.total))
        self.assertTrue(led.reconciles(self.total + 0.004))      # rounding of a cent
        self.assertFalse(led.reconciles(self.total + 0.02))
        self.assertFalse(led.reconciles(None))

    def test_mismatch_is_not_certified_and_nothing_is_read(self):
        calls = []
        for bank in (self.total + 1.0, self.total - 1.0, self.total * 1.02, None):
            r = audit(self.rows, bank, lambda i: calls.append(i) or 0.0, b"seed")
            self.assertFalse(r["certified"])
            self.assertIn("ledger does not match bank", r["flags"])
            self.assertEqual(r["reads"], 0)
            self.assertEqual(r["ceiling"], 1.0)
        self.assertEqual(calls, [])

    def test_broken_ledgers_are_not_certified(self):
        dup = self.rows + [dict(self.rows[0])]
        r = audit(dup, total(dup), lambda i: 0.0, b"seed")
        self.assertFalse(r["certified"])
        self.assertTrue(any("duplicate" in f for f in r["flags"]))
        for bad in ("-5.00", "0", "abc", "nan"):
            rows = [dict(x) for x in self.rows]
            rows[0]["amount"] = bad
            r = audit(rows, self.total, lambda i: 0.0, b"seed")
            self.assertFalse(r["certified"], bad)
            self.assertTrue(r["flags"], bad)

    def test_empty_ledger(self):
        r = audit([], 0.0, lambda i: 0.0, b"seed")
        self.assertTrue(r["certified"])
        self.assertEqual(r["reads"], 0)


if __name__ == "__main__":
    unittest.main()
