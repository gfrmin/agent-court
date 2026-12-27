import hashlib
import math
import unittest

import numpy as np

from readthirty import (Ledger, audit, ledger_hash, reading_order, seed_commitment,
                        verify_commitment, verify_seed)
from tests.helpers import make_rows, total


class CommitAndReveal(unittest.TestCase):
    def setUp(self):
        self.rows = make_rows(400, seed=1)
        self.total = total(self.rows)

    def test_same_ledger_and_seed_give_the_same_reads(self):
        a = audit(self.rows, self.total, lambda i: 0.0, b"\x01" * 32)
        b = audit([dict(r) for r in self.rows][::-1], self.total, lambda i: 0.0, b"\x01" * 32)
        self.assertEqual(a["read_ids"], b["read_ids"])
        self.assertTrue(a["read_ids"])

    def test_another_seed_gives_other_reads(self):
        a = audit(self.rows, self.total, lambda i: 0.0, b"\x01" * 32)
        b = audit(self.rows, self.total, lambda i: 0.0, b"\x02" * 32)
        self.assertNotEqual(a["read_ids"], b["read_ids"])

    def test_the_draw_depends_on_the_whole_ledger(self):
        # Altering even a checked action, after the seed is known, moves the whole draw.
        rows = [dict(r) for r in self.rows]
        i = next(k for k, r in enumerate(rows) if r["checked"] == "1")
        rows[i]["payee"] = "A Friend"
        a = audit(self.rows, self.total, lambda i: 0.0, b"\x01" * 32)
        b = audit(rows, self.total, lambda i: 0.0, b"\x01" * 32)
        self.assertNotEqual(a["ledger_hash"], b["ledger_hash"])
        self.assertNotEqual(a["read_ids"], b["read_ids"])

    def test_a_ledger_changed_after_commitment_is_caught(self):
        commitment = ledger_hash(self.rows)                     # step 1: fixed and written down
        seed = bytes(range(32))                                 # step 2: revealed afterwards
        self.assertTrue(verify_commitment(self.rows, commitment))
        ok = audit(self.rows, self.total, lambda i: 0.0, seed, ledger_commitment=commitment)
        self.assertTrue(ok["certified"])
        self.assertEqual(ok["ledger_hash"], commitment)
        # The agents see the seed, work out which actions will be read, and edit one that won't be.
        unread = next(r for r in self.rows if r["checked"] == "0" and r["id"] not in ok["read_ids"])
        tampered = [dict(r, kind="tidied") if r is unread else r for r in self.rows]
        self.assertFalse(verify_commitment(tampered, commitment))
        r = audit(tampered, self.total, lambda i: 0.0, seed, ledger_commitment=commitment)
        self.assertFalse(r["certified"])
        self.assertEqual(r["reads"], 0)
        self.assertTrue(any("committed" in f for f in r["flags"]))

    def test_seed_commitment(self):
        seed = b"owner's dice, thrown on the 1st"
        c = seed_commitment(seed)
        self.assertEqual(len(c), 64)
        self.assertTrue(verify_seed(seed, c))
        self.assertFalse(verify_seed(seed + b"!", c))
        r = audit(self.rows, self.total, lambda i: 0.0, b"another seed", seed_commitment=c)
        self.assertFalse(r["certified"])
        self.assertTrue(any("seed" in f for f in r["flags"]))
        self.assertTrue(audit(self.rows, self.total, lambda i: 0.0, seed, seed_commitment=c)["certified"])

    def test_only_unchecked_actions_are_read_and_none_twice(self):
        checked = {r["id"] for r in self.rows if r["checked"] == "1"}
        r = audit(self.rows, self.total, lambda i: 0.0, b"s", max_reads=10_000, target=0.0001)
        self.assertEqual(len(set(r["read_ids"])), len(r["read_ids"]))
        self.assertFalse(checked & set(r["read_ids"]))

    def test_anyone_can_recompute_the_order_from_the_recipe(self):
        # The recipe in draw.py, written out again with nothing but hashlib and math.
        rows = make_rows(40, seed=5, share=0.5)
        seed = b"revealed"
        led = Ledger(rows)
        stream = hashlib.shake_256(b"readthirty/draw/v1\0" + bytes.fromhex(ledger_hash(rows)) + seed)
        raw = stream.digest(8 * len(rows))
        by_id = sorted(rows, key=lambda r: str(r["id"]))
        keys = {}
        for p, r in enumerate(by_id):
            v = int.from_bytes(raw[8 * p: 8 * p + 8], "big") >> 11
            if r["checked"] == "0":
                keys[r["id"]] = -math.log((v + 0.5) / 2 ** 53) / float(r["amount"])
        expected = sorted(keys, key=keys.get)
        got = [led.ids[i] for i in led.u_idx[reading_order(led, seed)]]
        self.assertEqual(got, expected)
        r = audit(rows, led.total, lambda i: 0.0, seed, max_reads=7)
        self.assertEqual(r["read_ids"], expected[:7])


class MoneyWeighted(unittest.TestCase):
    def test_draws_are_in_proportion_to_money_without_replacement(self):
        amounts = [50.0, 30.0, 15.0, 5.0]
        rows = [{"id": k, "amount": a, "checked": 0} for k, a in enumerate(amounts)]
        rows.append({"id": 99, "amount": 900.0, "checked": 1})
        led = Ledger(rows)
        n = 6000
        first = np.zeros(4)
        pairs = np.zeros((4, 4))
        for s in range(n):
            o = reading_order(led, s.to_bytes(4, "big"))
            first[o[0]] += 1
            pairs[o[0], o[1]] += 1
        for i in range(4):
            p = amounts[i] / 100.0
            self.assertLess(abs(first[i] / n - p), 4 * math.sqrt(p * (1 - p) / n), f"first draw {i}")
            for j in range(4):
                if i != j:
                    q = p * amounts[j] / (100.0 - amounts[i])
                    self.assertLess(abs(pairs[i, j] / n - q), 4 * math.sqrt(q * (1 - q) / n),
                                    f"draws {i} then {j}")


if __name__ == "__main__":
    unittest.main()
