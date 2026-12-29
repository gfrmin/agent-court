# Results, 27 December 2026

Two things about jack's court — the signed, append-only log and the checker that decides whether it obeys the rules.

1. **A machine-checked proof, in Lean, that an accepted log cannot be forged or rewritten** — given sound cryptography.
2. **A checker about 110 times faster** than the one that runs today, giving the same verdict on every real and altered log tested.

## 1. The proof (`lean/`)

A self-contained Lean 4 development (no mathlib). `lake build` passes with **no `sorry` and no `admit`**, and `#print axioms` on the main theorems shows only Lean's standard axioms (`propext` on two, none on the other two). The model follows SPEC §§3, 5, 6, 7, 8 and `kernel/check.py`: a log is a list of entries, each carrying a payload, the hash of the previous entry, and a signature; acceptance is the fold's predicate.

Proved:

- **No rewrite / append-only** (`noRewrite`, `sharedHashAgree`): under hash collision-resistance, an accepted hash-chained log is uniquely determined by its head hash. So you cannot alter or drop a past entry and still produce an accepted log with the same head — two accepted logs that share an entry's hash at a position agree on the entire history up to it.
- **No forgery** (`noForgery`): under signature unforgeability, every accepted entry was signed by the holder of a key that the law in force permitted (matching blob, principal is the proposer, type within granted powers).
- **Authority needs the key power** (`authorityNeedsKeyPower`): every key-granting entry was signed by a key that already held the key-declaring power — powers only ever widen when a holder of the power signs the grant.

The crypto is stated as **explicit hypotheses, not Lean axioms**: collision-resistance (distinct entries cannot collide) and signature unforgeability (a verifying signature implies the secret-holder signed). The hash and signature primitives are abstract, so the result holds for any SHA-256/Ed25519-like primitive.

**The honest gap** (in `CLAIM.md`): the proof abstracts the hash and signature as opaque. It does **not** prove SHA-256 or Ed25519 sound, and it does **not** prove that the Python/Go byte-level parser (canonical JSON, the SSHSIG grammar, the order of checks) matches the model. So: *given sound crypto and a faithful parser, the log cannot be rewritten or forged.* Bridging the proof to the exact running bytes is left open and named.

(To rebuild here, Lean was installed from GitHub releases because `release.lean-lang.org` is blocked: `ELAN_TOOLCHAIN=4.23.0 ~/.elan/toolchains/4.23.0/bin/lake build`.)

## 2. The fast checker (`checker/`)

`jackfast`, in Go (standard library only). It reuses the validated canonical-JSON and SSHSIG parsers, verifies Ed25519 with the same strict predicate the spec fixes, across all four cores, then runs the §8 state fold sequentially.

- **Speed, this machine (4 cores), end to end:** about **39,000–45,000 entries a second**, against the Python kernel's ~370 — roughly **110×**, and past the 20,000/s target even on a single core (~15,500/s). The limit is signature verification, which parallelises near-linearly (1→2→4 cores: 15.5k → 28.6k → 39k entries/s). A million entries would take about 25 seconds rather than about 45 minutes.
- **Agreement:** **0 disagreements** with `kernel/check.py` across 394 comparisons — the real 13,211-entry log, every prefix of a 300-entry base, and ~43 altered copies (byte flips, corrupt and swapped signatures, dropped, reordered and duplicated entries, field and body changes, non-canonical reformats, truncation, garbage, empty, genesis tampering). It also matches the published expected verdict on all 51 `spec/vectors` logs, including the subtle ones (small-order key, S+L malleability, SSHSIG namespace/reserved, key reuse after rotation, last-key-power lost/kept, leap day, deep nesting, long integers).
- **Out of scope, by design:** the judge (SPEC §10), exactly as `kernel/check.py` also leaves it to the judge. No other §8 predicate rule is skipped.

**The honest limit:** equivalence to the Python checker is established by differential testing — the real log, altered copies, and the spec vectors — not proved. This is the fast hot-path checker, *not* the Lean-verified checker of part 1. Tying the two together — a fast checker that is also the proven one — is the natural next step.

## What would close the gaps

A proof that the running parser matches the Lean model (or a verified parser); the crypto primitives' own soundness taken as the only remaining assumption; and the sealed set of forged and odd-but-honest logs, opened once by the holder, run against both checkers.
