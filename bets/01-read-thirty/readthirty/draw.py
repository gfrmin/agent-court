"""The draw: unpredictable beforehand, reproducible afterwards.

Order of events (commit and reveal):

  1. The month closes.  The ledger is fixed and its hash (ledger_hash) is
     written down somewhere the agents cannot alter: this is the commitment.
  2. Only then is the seed revealed: bytes nobody could have known at step 1.
     If the owner picks the seed, the owner may publish seed_commitment(seed)
     before step 1 and reveal the seed after it, so that nobody can say the
     seed was chosen to suit the ledger either.
  3. Every random number comes from SHAKE-256(domain, ledger hash, seed).
     Anyone holding the ledger and the seed can recompute the reading order.

Changing one character of the ledger changes its hash and so the whole draw;
verify_commitment catches a ledger that was altered after step 1.
"""
from __future__ import annotations

import hashlib
import hmac

import numpy as np

from .ledger import Ledger, as_ledger

_SEED_DOMAIN = b"readthirty/seed-commitment/v1\0"
DRAW_DOMAIN = b"readthirty/draw/v1\0"
RIVAL_UNIFORM_DOMAIN = b"readthirty/rival-uniform/v1\0"
RIVAL_MONEY_DOMAIN = b"readthirty/rival-money/v1\0"


def seed_bytes(seed) -> bytes:
    if isinstance(seed, (bytes, bytearray, memoryview)):
        return bytes(seed)
    if isinstance(seed, str):
        return seed.encode("utf-8")
    if isinstance(seed, int) and seed >= 0:
        return seed.to_bytes(max(1, (seed.bit_length() + 7) // 8), "big")
    raise TypeError("seed must be bytes")


def seed_commitment(seed) -> str:
    """Hash to publish before the ledger is fixed, if the owner picks the seed."""
    return hashlib.sha256(_SEED_DOMAIN + seed_bytes(seed)).hexdigest()


def verify_seed(seed, commitment: str) -> bool:
    return hmac.compare_digest(seed_commitment(seed), str(commitment).strip().lower())


def verify_commitment(ledger_rows, commitment: str) -> bool:
    """Is this the ledger whose hash was written down before the seed was known?"""
    return hmac.compare_digest(as_ledger(ledger_rows).hash, str(commitment).strip().lower())


def uniforms(ledger: Ledger, seed, domain: bytes = DRAW_DOMAIN) -> np.ndarray:
    """One uniform number in (0, 1) per ledger row, fixed by (ledger hash, seed).

    Row with canonical rank p (rows sorted by str(id)) takes bytes 8p..8p+7 of
    the SHAKE-256 stream, read as a big-endian integer; its top 53 bits v give
    u = (v + 0.5) / 2**53.
    """
    stream = hashlib.shake_256(domain + bytes.fromhex(ledger.hash) + seed_bytes(seed))
    raw = np.frombuffer(stream.digest(8 * ledger.n), dtype=">u8")
    u = ((raw >> np.uint64(11)).astype(np.float64) + 0.5) * (1.0 / 9007199254740992.0)
    return u[ledger.canon_rank]


def reading_order(ledger: Ledger, seed) -> np.ndarray:
    """Unchecked actions in the order the draw takes them.

    Each unchecked action gets the key -ln(u) / amount and they are taken in
    increasing key.  That is the order in which independent exponential clocks
    ring when each clock's rate is its action's amount, so the next action
    taken is always chosen, among those not yet read, with probability
    proportional to its amount (money-weighted, without replacement).
    Returned as positions into ledger.u_idx.
    """
    u = uniforms(ledger, seed)[ledger.u_idx]
    keys = -np.log(u) / ledger.ua
    return np.argsort(keys, kind="stable")
