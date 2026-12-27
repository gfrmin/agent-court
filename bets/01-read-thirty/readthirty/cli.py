"""Command line: commit, seed, draw, verdict."""
from __future__ import annotations

import argparse
import csv
import secrets
import sys
from pathlib import Path

from . import draw as _draw
from .core import replay
from .ledger import Ledger, read_ledger_csv, read_meta
from .statement import _money, _pct, sign, statement


def read_reads_csv(path) -> dict:
    """reads.csv: id,wrong.  A row with an empty `wrong` has not been read yet."""
    out = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            wrong = (row.get("wrong") or "").strip()
            if wrong != "":
                out[str(row["id"])] = float(wrong)
    return out


def _seed(text: str) -> bytes:
    try:
        seed = bytes.fromhex(text.strip())
    except ValueError:
        raise SystemExit("--seed must be hexadecimal, e.g. the output of: python -m readthirty seed")
    if len(seed) < 16:
        print("warning: a seed shorter than 16 bytes could be guessed", file=sys.stderr)
    return seed


def _audit(a, reads: dict) -> tuple[dict, Ledger, dict, bytes]:
    led = Ledger(read_ledger_csv(a.ledger))
    meta = read_meta(a.meta)
    seed = _seed(a.seed)
    result = replay(led, meta.get("bank_total"), reads, seed, a.target, a.alpha,
                    ledger_commitment=a.commitment, seed_commitment=a.seed_commitment)
    return result, led, meta, seed


def cmd_commit(a) -> int:
    led = Ledger(read_ledger_csv(a.ledger))
    print(f"ledger hash  {led.hash}")
    print(f"actions      {led.n:,}")
    print(f"total        {_money(led.total)}")
    for p in led.problems:
        print(f"problem      {p}")
    print("Write the hash down where the agents cannot change it, before the seed is revealed.")
    return 0


def cmd_seed(a) -> int:
    seed = secrets.token_bytes(32)
    print(f"seed             {seed.hex()}")
    print(f"seed commitment  {_draw.seed_commitment(seed)}")
    print("Keep the seed secret until the ledger is fixed; the commitment may be published at once.")
    return 0


def cmd_draw(a) -> int:
    reads = read_reads_csv(a.reads) if a.reads else {}
    r, led, meta, seed = _audit(a, reads)
    rows = {str(x["id"]): x for x in led.rows}
    if r["ledger_hash"] is None:
        print(statement(r, meta, seed), end="")
        return 1
    print(f"Month {meta.get('month', '?')}: {led.n:,} actions, {_money(led.total)}; "
          f"matches the bank's total.")
    print(f"Code checked {100 * r['checked_share']:.1f}% of the money; "
          f"{r['unchecked_actions']:,} actions are unchecked.")
    print(f"ledger hash {r['ledger_hash']}")
    if r["certified"]:
        print(f"Nothing more to read: the month is certified with {r['reads']} reads.")
    elif not r["next_ids"]:
        print("Nothing more to read: see the verdict.")
    else:
        print(f"Already read: {r['reads']}.  Read these {len(r['next_ids'])} actions, in this "
              "order, and note the wrong money in each (0 if none):")
        print(f"{'#':>4}  {'id':<14} {'date':<11} {'amount':>14}  {'kind':<14} payee")
        for n, i in enumerate(r["next_ids"], r["reads"] + 1):
            x = rows[str(i)]
            print(f"{n:>4}  {str(i):<14} {str(x.get('date', '')):<11} "
                  f"{str(x.get('amount', '')):>14}  {str(x.get('kind', '')):<14} {x.get('payee', '')}")
        print(f"If all are clean, {r['extra_reads_needed']} reads from here reach "
              f"{_pct(a.target)}; this list is the next {len(r['next_ids'])} of them.")
    if a.template:
        with open(a.template, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["id", "wrong"])
            for i in r["read_ids"]:
                w.writerow([i, reads[str(i)]])
            for i in r["next_ids"]:
                w.writerow([i, ""])
        print(f"Wrote {a.template}: fill in the `wrong` column.")
    return 0


def cmd_verdict(a) -> int:
    r, led, meta, seed = _audit(a, read_reads_csv(a.reads))
    text = statement(r, meta, seed, {str(x["id"]): x for x in led.rows})
    print(text, end="")
    out = a.out or (f"statement-{meta.get('month', 'month')}.txt" if a.sign else None)
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print(f"\nWrote {out}", file=sys.stderr)
    if a.sign:
        sig = sign(out, a.sign)
        print(f"Signed: {sig}\nTo check: ssh-keygen -Y check-novalidate -n readthirty "
              f"-s {sig} < {out}", file=sys.stderr)
    return 0 if r["certified"] else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m readthirty",
        description="Read a few of the month's actions; state a ceiling on the money gone wrong.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("commit", help="print the ledger's hash, to be fixed before the seed is known")
    p.add_argument("ledger")
    p.set_defaults(fn=cmd_commit)

    p = sub.add_parser("seed", help="make a fresh seed and its commitment")
    p.set_defaults(fn=cmd_seed)

    def common(p):
        p.add_argument("ledger", help="ledger.csv: id,date,payee,kind,amount,checked")
        p.add_argument("meta", help="meta.json: month, source, bank_total")
        p.add_argument("--seed", required=True, help="the seed, in hexadecimal")
        p.add_argument("--target", type=float, default=0.01, help="share to certify (default 0.01)")
        p.add_argument("--alpha", type=float, default=0.05, help="error rate (default 0.05)")
        p.add_argument("--commitment", help="ledger hash written down before the seed was known")
        p.add_argument("--seed-commitment", help="seed commitment published before the ledger was fixed")

    p = sub.add_parser("draw", help="print what to read next")
    common(p)
    p.add_argument("--reads", help="reads.csv with the readings made so far")
    p.add_argument("--template", help="write a reads.csv to fill in")
    p.set_defaults(fn=cmd_draw)

    p = sub.add_parser("verdict", help="print the monthly statement from the readings")
    common(p)
    p.add_argument("reads", help="reads.csv: id,wrong")
    p.add_argument("--out", help="also write the statement to this file")
    p.add_argument("--sign", metavar="KEY", help="sign the statement with this SSH private key")
    p.set_defaults(fn=cmd_verdict)

    a = ap.parse_args(argv)
    return a.fn(a)
