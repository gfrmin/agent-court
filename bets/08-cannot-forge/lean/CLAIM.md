# CLAIM — what the Lean proof establishes

This is the exact English statement of the machine-checked result in `Jack.lean`,
the assumptions it rests on, and — as the brief requires — an honest account of
the gap between the Lean model and the code that actually runs.

## The model (one paragraph)

A **log** is a list of **entries**. Each entry carries a payload (`seq`, `type`,
`proposer`, a key declaration where relevant), a `parent` hash, and a
signature whose embedded public-key blob is `sigBlob`. An abstract hash
`H : Entry → Hash` is the SHA-256 line hash of SPEC §3; an abstract
`msg : Entry → Message` is the canonical signed bytes of SPEC §6. A checker
folds the log into a state (the head hash and the declared keys) and, for each
entry in order, enforces the validity predicate of SPEC §8: `seq` is the
position, `parent` is the current head (the hash chain, SPEC §3), genesis sits
at position 0, and the signature verifies under some declared key whose
principal is the proposer and whose `powers` include the entry's type (SPEC §7,
§8 step 8). An **accepted** log is one the fold never refuses (`Jack.Accepts`).
This mirrors `kernel/check.py` (`check_entry`, `signer`, `declare`).

## The assumptions (the two crypto facts, stated as hypotheses)

They are **hypotheses of the theorems**, not Lean `axiom`s. The proof introduces
no new Lean axiom; `#print axioms` shows only Lean's three standard axioms.

1. **Hash collision-resistance** — `Hinj : ∀ a b, H a = H b → a = b`.
   You cannot exhibit two distinct entries with the same hash. (Plus `gpFresh`:
   the genesis parent, 64 zeros, is the hash of no entry.)
2. **Signature unforgeability** — `unforgeable : ∀ m blob s, Verify m blob s →
   SignedBy blob m`. A signature that verifies over message `m` under public key
   `blob` could only have been produced by the holder of `blob`'s secret.

`H`, `msg`, `Verify`, `SignedBy` and the carrier types are left abstract
(universally quantified `variable`s), so the theorems hold for *any* hash and
*any* signature scheme meeting these hypotheses. In reality assumption 1 is the
collision-resistance of SHA-256 and assumption 2 the EUF-CMA security of
Ed25519 (SPEC §6). These are standard cryptographic hardness assumptions, not
theorems; the brief's requirement is exactly that they be stated.

## What is proved

Let `L` be an accepted log and `st.log` its entries.

- **No rewrite / append-only** (`noRewrite`, `sharedHashAgree`). Under
  collision-resistance, an accepted (hash-chained) log is uniquely determined by
  its head hash. Consequently, if two accepted logs share an entry's hash at
  some position, their entire histories up to and including that position are
  identical. You cannot alter or drop a past entry and still produce an accepted
  log with the same later hash without breaking collision-resistance.

- **No forgery** (`noForgery`). Under unforgeability, every entry of an accepted
  log was signed by the holder of a key that the law in force permitted for that
  entry — a declared key whose principal equals the entry's proposer and whose
  powers include the entry's type. No entry appears that no authorised
  key-holder signed.

- **Authority comes from a key-holder** (`authorityNeedsKeyPower`) — the toy
  result, done for the real entry structure. Every `key` entry in an accepted
  log was signed by a key that, in the law in force *before* it, already held
  the power to declare keys. A power only ever appears when a key-holder who
  already had it signs the grant.

All of `Jack.lean` compiles under `lake build` with **no `sorry`** and, per
`#print axioms`, uses only `propext`, `Classical.choice`, `Quot.sound`.

## Where the gap is (required honesty)

The proof is about an abstract model. It does **not** prove that the Python
(`kernel/`) or Go (`kernel2/`) checker matches that model. Specifically:

1. **The hash and signature are opaque.** The model assumes SHA-256 is
   collision-resistant and Ed25519 is unforgeable; it neither implements nor
   verifies the arithmetic in `kernel/sig.py` (the strict cofactorless Ed25519
   of SPEC §6, weak-key rejection, canonical point decoding) or SHA-256/512.

2. **The parser is not modelled.** SPEC §§1,2,4,5 — the byte-level canonical-JSON
   rules, UTF-8 decoding, depth-32 limit, integer bounds, the exact SSHSIG
   container grammar of §6, and timestamp validity — are abstracted into
   structured `Entry` values and a `signedBy` predicate. The Lean proof does not
   show that `kernel/log.py`'s `parse_line`/`check_body`/`parse_sshsig` turn log
   *bytes* into exactly these structures, nor that the Python control flow and
   reason-code ordering of SPEC §8 match the model step for step.

3. **State details are simplified.** The model carries the hash chain and the
   key map (declarations, principal, powers) and the key-power-preservation
   check. It omits features irrelevant to the three theorems — timestamps
   (`ts_decreased`), amendments/charter, pushes/trusted base, forecasts and
   resolutions, the duplicate-pubkey/weak-key refusals. These are faithfully in
   `check.py` but are not needed for, and are not covered by, the proofs here.

In short: **given** that SHA-256 and Ed25519 are sound **and** that the running
checker faithfully implements SPEC's parser and state machine, the two
properties "cannot be rewritten" and "cannot be forged" hold. The proof closes
the logical core; bridging to the bytes of the running code (2) and the
cryptographic primitives (1) remains outside it.
