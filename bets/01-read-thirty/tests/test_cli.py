import contextlib
import csv
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from readthirty import check_signature, ledger_hash, seed_commitment
from readthirty.cli import main
from tests.helpers import make_rows, total

SEED = "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff"


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main([str(a) for a in argv])
    return code, out.getvalue(), err.getvalue()


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.rows = make_rows(3000, seed=12, share=0.9)
        self.ledger = self.dir / "ledger.csv"
        with open(self.ledger, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(self.rows[0]))
            w.writeheader()
            w.writerows(self.rows)
        self.meta = self.dir / "meta.json"
        self.meta.write_text(json.dumps({"month": "2026-11", "source": "made up for the tests",
                                         "bank_total": round(total(self.rows), 2)}))
        self.reads = self.dir / "reads.csv"

    def fill(self, wrong=None):
        """Play the person: fill in every empty `wrong` cell."""
        wrong = wrong or {}
        with open(self.reads, newline="") as f:
            rows = list(csv.DictReader(f))
        with open(self.reads, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "wrong"])
            for r in rows:
                w.writerow([r["id"], r["wrong"] if r["wrong"] != "" else wrong.get(r["id"], 0)])
        return [r["id"] for r in rows]

    def test_commit_and_seed(self):
        code, out, _ = run("commit", self.ledger)
        self.assertEqual(code, 0)
        self.assertIn(ledger_hash(self.rows), out)
        code, out, _ = run("seed")
        seed_hex = out.split()[1]
        self.assertEqual(len(bytes.fromhex(seed_hex)), 32)
        self.assertIn(seed_commitment(bytes.fromhex(seed_hex)), out)

    def test_draw_then_verdict_on_a_clean_month(self):
        code, out, _ = run("draw", self.ledger, self.meta, "--seed", SEED, "--template", self.reads)
        self.assertEqual(code, 0)
        ids = self.fill()
        self.assertTrue(0 < len(ids) <= 30)
        for i in ids:
            self.assertIn(i, out)
        code, out, _ = run("verdict", self.ledger, self.meta, "--seed", SEED, self.reads)
        self.assertEqual(code, 0)
        self.assertIn("CERTIFIED", out)
        self.assertNotIn("NOT CERTIFIED", out)
        self.assertIn("95% sure that no more than 1% of this month's money went wrong", out)
        self.assertIn(ledger_hash(self.rows), out)
        self.assertIn(SEED, out)
        self.assertIn(f"Read by a person          {len(ids)} actions", out)

    def test_an_error_asks_for_more_reads_until_the_month_is_certified(self):
        run("draw", self.ledger, self.meta, "--seed", SEED, "--template", self.reads)
        with open(self.reads, newline="") as f:
            first = [r["id"] for r in csv.DictReader(f)]
        amount = {r["id"]: float(r["amount"]) for r in self.rows}
        victim = min(first[:8], key=amount.get)
        self.fill({victim: amount[victim]})
        code, out, _ = run("verdict", self.ledger, self.meta, "--seed", SEED, self.reads)
        self.assertEqual(code, 1)
        self.assertIn("NOT CERTIFIED YET", out)
        self.assertIn("more reads, if every one of them is clean", out)
        self.assertIn("Next to read", out)
        for sitting in range(40):
            code, out, _ = run("draw", self.ledger, self.meta, "--seed", SEED,
                               "--reads", self.reads, "--template", self.reads)
            if "Nothing more to read" in out:
                break
            self.fill()
        code, out, _ = run("verdict", self.ledger, self.meta, "--seed", SEED, self.reads)
        self.assertEqual(code, 0)
        self.assertIn("CERTIFIED", out)
        self.assertGreater(sitting, 0)

    def test_ledger_that_does_not_match_the_bank(self):
        self.meta.write_text(json.dumps({"month": "2026-11", "bank_total": total(self.rows) + 250.0}))
        self.reads.write_text("id,wrong\n")
        for cmd in (("draw", self.ledger, self.meta, "--seed", SEED),
                    ("verdict", self.ledger, self.meta, "--seed", SEED, self.reads)):
            code, out, _ = run(*cmd)
            self.assertEqual(code, 1)
            self.assertIn("NOT CERTIFIED", out)
            self.assertIn("ledger does not match bank", out)

    def test_commitments_are_checked(self):
        self.reads.write_text("id,wrong\n")
        code, out, _ = run("verdict", self.ledger, self.meta, "--seed", SEED, self.reads,
                           "--commitment", "0" * 64)
        self.assertEqual(code, 1)
        self.assertIn("not the one committed to", out)
        code, out, _ = run("draw", self.ledger, self.meta, "--seed", SEED,
                           "--commitment", ledger_hash(self.rows),
                           "--seed-commitment", seed_commitment(bytes.fromhex(SEED)))
        self.assertEqual(code, 0)

    def test_runs_as_a_module(self):
        done = subprocess.run([sys.executable, "-m", "readthirty", "draw", str(self.ledger),
                               str(self.meta), "--seed", SEED], capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parent.parent)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("Read these", done.stdout)

    @unittest.skipUnless(shutil.which("ssh-keygen"), "ssh-keygen is not installed")
    def test_signed_statement(self):
        key = self.dir / "key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
        run("draw", self.ledger, self.meta, "--seed", SEED, "--template", self.reads)
        self.fill()
        statement = self.dir / "statement.txt"
        code, out, err = run("verdict", self.ledger, self.meta, "--seed", SEED, self.reads,
                             "--sign", key, "--out", statement)
        self.assertEqual(code, 0)
        self.assertEqual(statement.read_text(), out)
        sig = Path(str(statement) + ".sig")
        self.assertIn("BEGIN SSH SIGNATURE", sig.read_text())
        self.assertTrue(check_signature(statement))
        statement.write_text(out.replace("no more than 1%", "no more than 0.1%"))
        self.assertFalse(check_signature(statement))


if __name__ == "__main__":
    unittest.main()
