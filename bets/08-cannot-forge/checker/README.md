# jackfast — a fast checker for the jack signed log

`jackfast` re-implements the jack **validity predicate** (`SPEC.md` §7–§9, the
same predicate as `kernel/check.py`) in Go, and runs the expensive per-entry
work in parallel across the cores. On the real 13,211-entry log it validates at
roughly **39,000–45,000 entries/s** against the Python kernel's ~370/s — about a
**110×–120× speed-up** — and gives the **same verdict** as the Python kernel on
the real log, on altered copies, and on all 51 `spec/vectors/` logs.

This is the *fast hot-path checker* half of job 8. It is **not** the
proven-correct checker of the Lean half: no machine-checked proof ties this Go
code to the spec. It is measured, not proved.

## How it works

`kernel/check.py` folds the log into a state, verifying each entry under the law
established by the entries before it. Most of the cost is Ed25519 signature
verification, and that verification is **line-local**: the signing public key is
embedded in the entry's own SSHSIG container, and the signed message is the
entry's own canonical bytes. So `jackfast`:

1. **Parallel pass (`Analyze`).** For every line independently and across all
   cores: canonical-JSON parse + canonicality check, top-level shape, body
   schema, SSHSIG container parse, the SHA-256 line hash, and the **Ed25519
   verification**. Results are cached per entry.
2. **Sequential fold (`Check`).** The cheap, order-sensitive state machine
   (timestamp monotonicity, hash chain, `seq`, key lookup by pubkey blob,
   principal/power checks, key declarations and ownership, charter/push/
   forecast/resolution effects) runs in log order and returns at the **first**
   refusal — the exact order of `SPEC.md` §8.

Ed25519 uses Go's `crypto/ed25519.Verify`, whose predicate is the same strict
cofactorless one the spec fixes (`S < L`, canonical `A` and `R`,
`[S]B == R + [k]A`). The small-order / non-canonical "weak key" rejection that
the spec applies at key **declaration** time is kept as `weakKey` (ported from
`kernel2/ed25519.go`) and run in the sequential fold, where declarations are
rare. The canonical-JSON parser and the SSHSIG parser are reused verbatim from
the reviewed `kernel2` Go checker (`canonical.go`, `signature.go`).

## What it checks

The whole §8 predicate and all fourteen reason codes:
`malformed_json`, `not_canonical`, `schema`, `bad_seq`, `parent_mismatch`,
`genesis_misplaced`, `no_proposer`, `bad_key`, `unknown_key`,
`proposer_mismatch`, `no_power`, `bad_signature`, `ts_decreased`,
`self_judged` — including the subtle cases the spec vectors probe: small-order
and non-canonical keys, `S+L` signature malleability, SSHSIG namespace/reserved
tampering, pubkey-reuse-after-rotation, the last `key` power being lost vs kept,
`amend` activation height, forecast/resolution schema, self-judged resolutions,
and timestamp monotonicity.

## What it does NOT check

- **The judge (`SPEC.md` §10, `judge/judge.py`).** `trusted_path`,
  `charter_mismatch`, `prefix_broken`, `party_scope`, `code_cap`, etc. are
  enforced outside the kernel and are deliberately out of scope — exactly as
  `kernel/check.py` itself does not check them.
- **No proof.** This is the measured fast checker, not the Lean-verified one.
  Agreement is established by differential testing, not by a correctness proof.

## Measured agreement (this machine)

Harness: `harness/harness.py` (differential vs the Python
kernel, compares the parsed verdict minus `detail`, per §9a) and `vectors.py`
(vs the published `spec/vectors/verdicts.json`).

- Real full log (13,211 entries): **agree** (both accept).
- Every proper prefix 0..299 of a 300-entry base: **300/300 agree**.
- ~40 altered copies (flip a byte, corrupt/swap signatures, drop an entry,
  reorder two, change `proposer`/`seq`/`parent`/`ts`/body fields, non-canonical
  reformat, duplicate an entry, truncate, append garbage, empty log, tamper the
  genesis pubkey) plus 3 late alterations of the full log: **all agree**.
- All 51 `spec/vectors/logs/*.jsonl`: **jackfast == expected == Python, 0
  mismatches.**

Total: **394 comparisons, 0 disagreements.** No disagreement was found.

## Measured speed (this machine: 4-core Intel Xeon @ 2.30GHz)

End-to-end, one process per log (the §9 invocation), warm cache, best of several
runs:

| checker                     | time (13,211) | entries/s | speed-up |
|-----------------------------|---------------|-----------|----------|
| `python3 -m kernel.check`   | ~36.0 s       | ~370      | 1×       |
| `jackfast` (GOMAXPROCS=1)   | ~0.85 s       | ~15,500   | ~42×     |
| `jackfast` (GOMAXPROCS=2)   | ~0.46 s       | ~28,600   | ~78×     |
| `jackfast` (GOMAXPROCS=4)   | ~0.29–0.34 s  | ~39,000–45,000 | ~106–122× |

**The 20,000 entries/s target is met** (exceeded on 2+ cores; single-core is
~15,500/s). Cold vs warm made no material difference (the log is ~5 MB). The
times include process startup and reading the file.

## Limits (honest)

- **One machine, one day.** Numbers are from this container; re-time beside the
  old checkers on the named timing machine for the record.
- **Hot path, matched by test, not by proof.** `jackfast` matches
  `kernel/check.py` on everything tried, but equality of the two is established
  by differential testing over the real log, altered copies and the spec
  vectors — not proved. In particular the Ed25519 equivalence rests on Go's
  `crypto/ed25519.Verify` implementing the same strict predicate as the Python
  kernel; the `S+L`, small-order and non-canonical vectors exercise that
  boundary and agree, but a crafted adversarial input is exactly what the
  sealed-test set is for.
- Not the checker the court runs. Only Guy can bring a new checker into the
  court; this is a candidate, timed and differentially tested.

## How to run / build

```sh
./build.sh                 # or: go build -o jackfast .   (Go toolchain only, no modules)
./jackfast path/to/log.jsonl
echo $?                    # 0 ok, 1 refused, 2 usage/IO error
```

Output is one JSON object, as in `SPEC.md` §9:
`{"ok":true,"entries":N}` or `{"ok":false,"seq":n,"reason":"<code>","detail":"<free text>"}`.
`detail` is free text and is not compared between checkers.
