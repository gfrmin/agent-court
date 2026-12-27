# Jack — "cannot be forged or rewritten", in Lean 4

A self-contained, machine-checked Lean 4 proof that an append-only signed log
("jack") cannot be forged or rewritten, under explicit cryptographic
assumptions. It models the acceptance predicate of `renavondata/jack`'s
`SPEC.md` §§3,5,6,7,8 and `kernel/check.py`.

- No mathlib dependency (so no long build). The few structures are defined in
  `Jack.lean` itself.
- Compiles with `lake build`, contains **no `sorry`**, and uses only Lean's
  standard axioms.
- The exact English claim, the assumptions, and the gap to the running code are
  in `CLAIM.md`. Read it first.

## Build

Lean is pinned to `4.23.0` (see `lean-toolchain`). With `elan` on `PATH`:

```bash
cd bets/08-cannot-forge/lean
lake build
```

If (as in some sandboxes) `elan`'s release server is unreachable but the
toolchain `4.23.0` is already installed, invoke the toolchain binaries directly:

```bash
TC="$HOME/.elan/toolchains/4.23.0"
ELAN_TOOLCHAIN=4.23.0 "$TC/bin/lake" build
```

`lake build` type-checks `Jack.lean`. The file ends with four `#print axioms`
commands whose output lake prints during the build.

## `#print axioms` output (from `lake build`)

```
'Jack.noRewrite' does not depend on any axioms
'Jack.sharedHashAgree' does not depend on any axioms
'Jack.noForgery' depends on axioms: [propext]
'Jack.authorityNeedsKeyPower' depends on axioms: [propext]
```

`propext` (propositional extensionality) is one of Lean 4's three standard
axioms, alongside `Classical.choice` and `Quot.sound`. No `sorry` (`sorryAx`)
and no user-introduced axiom appear. The two cryptographic facts are **not**
axioms — they are hypotheses of the theorems (`Hinj`, `gpFresh`,
`unforgeable`), so the dependency list stays within the standard axioms.

## What is covered

The three theorems (`Jack.lean`):

- `noRewrite` / `sharedHashAgree` — **append-only / no rewrite.** Under hash
  collision-resistance, an accepted hash-chained log is uniquely determined by
  its head hash; sharing a hash at a position forces agreement on the whole
  history up to that position.
- `noForgery` — **no forgery.** Under signature unforgeability, every accepted
  entry was signed by the holder of a key the law in force permitted (right
  principal, power for the entry's type).
- `authorityNeedsKeyPower` — **authority comes from a key-holder.** Every `key`
  entry was signed by a key that already held the key-declaring power (the toy
  result, for the real entry structure).

Supporting: `accepts_chained`, `accepts_log`, `chained_drop`,
`signedByPermitted`.

## What is NOT covered (see CLAIM.md §"Where the gap is")

- The hash (`H`) and signature (`Verify`) are **opaque**: SHA-256
  collision-resistance and Ed25519 unforgeability are assumed, not derived from
  `kernel/sig.py`.
- The byte-level parser and canonical-JSON/SSHSIG grammar (SPEC §§1,2,4,6) are
  abstracted into structured `Entry` values; the proof does not show the
  Python/Go parser produces exactly these structures, nor that `check.py`'s
  control flow and reason-code ordering match the model step for step.
- Timestamps, amendments/charter, pushes, forecasts/resolutions and the
  weak-key / duplicate-pubkey refusals are in `check.py` but out of scope here
  (not needed for the three theorems).
