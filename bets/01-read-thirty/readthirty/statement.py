"""The monthly statement in plain English, and its signature."""
from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path

SIGN_NAMESPACE = "readthirty"


def _pct(x: float) -> str:
    """A share as a percentage, rounded up so that the statement never understates it."""
    p = math.ceil(x * 100.0 * 1000.0 - 1e-7) / 1000.0
    return f"{p:.3f}".rstrip("0").rstrip(".") + "%"


def _money(x: float) -> str:
    return f"{x:,.2f}"


def statement(result: dict, meta: dict | None = None, seed: bytes | None = None,
              rows: dict | None = None) -> str:
    """The statement a business owner reads.  `rows` maps id -> ledger row, to name next reads."""
    meta = meta or {}
    r = result
    sure = _pct(1.0 - r["alpha"])
    target = _pct(r["target"])
    L = [f"Monthly statement: {meta.get('month', '(month not given)')}"]
    if meta.get("source"):
        L.append(f"Source: {meta['source']}")
    L.append("")
    blocked = r["ledger_hash"] is None
    if blocked:
        L += ["NOT CERTIFIED", "Nothing was read, because the ledger cannot be relied on:"]
        L += [f"  - {f}" for f in r["flags"]]
        if r.get("total") == r.get("total") and "bank_total" in meta:
            L.append(f"  Ledger total {_money(r['total'])}; bank total {_money(float(meta['bank_total']))}.")
        return "\n".join(L) + "\n"
    if r["certified"]:
        L += ["CERTIFIED",
              f"We are {sure} sure that no more than {target} of this month's money went wrong.",
              f"The ceiling we can state at that confidence is {_pct(r['ceiling'])}."]
    elif r["known_bad"]:
        L += ["NOT CERTIFIED",
              f"The wrong money already found is more than {target} of this month's money.",
              f"We are {sure} sure that no more than {_pct(r['ceiling'])} went wrong."]
    else:
        L += ["NOT CERTIFIED YET",
              f"After {r['reads']} reads we are {sure} sure that no more than "
              f"{_pct(r['ceiling'])} of this month's money went wrong.  The aim is {target}."]
        if r["extra_reads_needed"] is not None:
            L.append(f"Reaching {target} would take {r['extra_reads_needed']} more reads, "
                     "if every one of them is clean.")
    L += ["",
          f"  Actions in the ledger     {r['actions']:,}",
          f"  Money in the ledger       {_money(r['total'])} (matches the bank's total)",
          f"  Checked exactly by code   {r['actions'] - r['unchecked_actions']:,} actions, "
          f"{100.0 * r['checked_share']:.1f}% of the money; trusted as right",
          f"  Read by a person          {r['reads']} actions, drawn at random in proportion "
          "to their amounts" + (f" ({r['certain_reads']} of them the largest, read for certain)"
                                if r["certain_reads"] else ""),
          f"  Wrong money found         {_money(r['wrong_found'])}"]
    if r["flags"]:
        L += ["", "Warnings"] + [f"  - {f}" for f in r["flags"]]
    if r["next_ids"]:
        L += ["", f"Next to read ({len(r['next_ids'])}), in this order:"]
        for i in r["next_ids"]:
            row = (rows or {}).get(str(i))
            L.append(f"  {i}" + (f"  {row.get('date', '')}  {row.get('payee', '')}  "
                                 f"{row.get('kind', '')}  {row.get('amount', '')}" if row else ""))
    L += ["", "What this rests on: the code's checks are sound; the reader sees what is wrong in",
          "an action they read; the ledger is complete; nobody knew the seed when the ledger",
          "was fixed.  \"Sure\" means the method certifies at most "
          f"{_pct(r['alpha'])} of months that are over the line.",
          "",
          "To recompute",
          f"  ledger hash  {r['ledger_hash']}"]
    if seed is not None:
        L.append(f"  seed         {bytes(seed).hex()}")
    L.append(f"  actions read {' '.join(str(i) for i in r['read_ids']) or '(none)'}")
    found = [f"{i} {_money(w)}" for i, w in zip(r["read_ids"], r.get("read_wrong", [])) if w]
    if found:
        L.append(f"  wrong found  {'; '.join(found)}")
    return "\n".join(L) + "\n"


def sign(path, key_path, namespace: str = SIGN_NAMESPACE) -> Path:
    """Sign the file with an SSH key (ssh-keygen -Y sign); returns the .sig path."""
    if shutil.which("ssh-keygen") is None:
        raise RuntimeError("ssh-keygen is not installed, so the statement cannot be signed")
    path = Path(path)
    sig = Path(str(path) + ".sig")
    sig.unlink(missing_ok=True)
    subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(key_path), "-n", namespace, str(path)],
                   check=True, capture_output=True)
    return sig


def check_signature(path, sig_path=None, namespace: str = SIGN_NAMESPACE) -> bool:
    """True if the signature is a valid one over the file (it does not say whose key it is)."""
    path = Path(path)
    sig = Path(sig_path) if sig_path else Path(str(path) + ".sig")
    with open(path, "rb") as f:
        done = subprocess.run(["ssh-keygen", "-Y", "check-novalidate", "-n", namespace,
                               "-s", str(sig)], stdin=f, capture_output=True)
    return done.returncode == 0
