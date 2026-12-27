"""Private-copy court toolkit (job 7).

Generates THROWAWAY Ed25519 keys with PyNaCl and builds SSHSIG-signed log
entries exactly as kernel/sig.py verifies them. Never touches the live jack
keys, host or log. All keys made here are random and discarded.
"""
import base64
import hashlib
import json
import os
import struct

from nacl.signing import SigningKey

NAMESPACE = b"core-entry"


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _pack(b):
    return struct.pack(">I", len(b)) + b


def line_hash(line):
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


class Party:
    """A throwaway key: SigningKey + its pubkey text 'ssh-ed25519 <b64>'."""

    def __init__(self, principal, seed=None):
        self.principal = principal
        self.sk = SigningKey(seed) if seed is not None else SigningKey.generate()
        self.pub32 = bytes(self.sk.verify_key)
        self.blob = _pack(b"ssh-ed25519") + _pack(self.pub32)
        self.pubkey = "ssh-ed25519 " + base64.b64encode(self.blob).decode()

    def sign_message(self, message_bytes):
        """SSHSIG base64 over message (the canonical entry minus sig)."""
        inner_hash = hashlib.sha512(message_bytes).digest()
        signed = (b"SSHSIG" + _pack(NAMESPACE) + _pack(b"") + _pack(b"sha512")
                  + _pack(inner_hash))
        sig64 = self.sk.sign(signed).signature  # raw 64-byte Ed25519
        inner = _pack(b"ssh-ed25519") + _pack(sig64)
        blob = (b"SSHSIG" + struct.pack(">I", 1) + _pack(self.blob)
                + _pack(NAMESPACE) + _pack(b"") + _pack(b"sha512") + _pack(inner))
        return base64.b64encode(blob).decode()

    @classmethod
    def from_seed(cls, principal, seed_b64):
        return cls(principal, seed=base64.b64decode(seed_b64))

    def decl(self, key_id, powers):
        return {"key_id": key_id, "principal": self.principal,
                "powers": list(powers), "pubkey": self.pubkey}


def sign_entry(party, seq, parent, ts, type_, body):
    """Build one signed, canonical log line (string), signed by `party`."""
    entry = {"seq": seq, "parent": parent, "ts": ts, "type": type_,
             "proposer": party.principal, "body": body}
    msg = canonical(entry).encode("utf-8")
    entry["sig"] = party.sign_message(msg)
    return canonical(entry)


ALL_POWERS = ["genesis", "key", "proposal", "merge", "amend", "push",
              "decision", "spec_conflict", "forecast", "resolution"]
