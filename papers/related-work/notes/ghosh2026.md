# ghosh2026

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Tracekit: Tamper-Evident Intent–Reasoning–Action Auditing for AI Agents (running head: "Tamper-evident intent–reasoning–action auditing for AI agents")
Authors (in the order printed): Bravish Ghosh (Cygnux Labs, info@cygnuxlabs.com)
Venue / identifier / version / date, as printed: arXiv:2609.35659v2 [cs.CE] 21 Oct 2026; describes Tracekit version 1.4.1; code (MIT) at the Cygnux-Labs/Tracekit repository. No venue named.
Pages in the copy: 40
Differs from the citation in SOURCE or in my instructions: no difference found in the title or identifier. The copy is version 2; its reference [15] says version 1 (28 September 2026) had a different title ending "for autonomous coding agents" and described an unsigned hash-chained ledger, so a citation that does not say "v2" could be read as the earlier system.

## Coverage
Lines of paper.txt read, in order: 1–4052 (all of it, in eight chunks: 1–500, 501–1000, 1001–1550, 1551–2100, 2101–2650, 2651–3200, 3201–3650, 3651–4052)
Skimmed and not read closely: reference list (lines 3652–3741); table and figure debris from the PDF text layer (e.g. lines 2151–2214, 2238–2336, 3133–3246) was read but the numbers in them are taken from the accompanying prose, not from the garbled cells.

## Summary
Tracekit is an open-source system that turns an AI agent's run into evidence a third party can verify offline. A signer outside the agent's reach decides each tool call against its own policy (allow, deny, hold for a person) and signs the call, decision and result as Ed25519 records in a per-run hash chain inside an RFC 6962 Merkle tree, with C2SP checkpoints that independent witnesses can cosign. It records the stated request and the model's stated account, compares what was asked, said and done, writes disagreements between capture layers as signed gap records, and attributes causes by replay with Bonferroni and sequential correction. It reports 21 synthetic, author-written experiments with the misses kept: a signed log alone catches 6 of 8 tamper classes; policy rules stop 211 of 420 calls written blind to them; text checks fall on unseen wording. It claims detection, not prevention.

## Main results
1. Design: a signer the agent cannot reach (outside dev mode) decides and signs every tool call; the log is a per-run hash chain inside a Merkle tree.
QUOTE (p. 1): "signs the call, the decision and the result …"
2. Stated claim, with its limits: proves what its capture path recorded and that the record is unchanged; does not prove intent, completeness or truth of tool results; against the operator only for what a witness has seen; detection not prevention.
QUOTE (p. 3): "proves what its capture path recorded, and that …"
QUOTE (p. 3): "The claim is detection, not prevention."
3. Empirical (E1): a signed log alone detects 6 of 8 tamper classes (tail truncation and re-signing with the key are missed, 0/60); with a witness, 8 of 8.
QUOTE (p. 1): "A signed log alone detects 6 of 8 …"
4. Empirical (E8): two insider-attack suites against a Linux system-mode signer, every case caught, run as a merge gate.
QUOTE (p. 2): "case of two insider-attack suites (8 and 6 …"
5. Format and verifiers: two independent verifiers (Python, TypeScript/browser page) agree on 63 bundles and reject 33 forgeries; integrity and assurance reported as separate verdicts.
QUOTE (p. 2): "and the verifiers agree on all 63 bundles, …"
6. Empirical (E10): cross-layer reconciliation flags 12 of 12 seeded discrepancies with no false positive; with one layer a hidden call is invisible.
QUOTE (p. 2): "cross-layer reconciliation flags 12 of 12 seeded discrepancies …"
7. Empirical (E9, E15): signer round trip 0.45 ms median, 0.91 ms p99 (quick run on a Mac); no acknowledged record lost in 60 kill -9 rounds.
QUOTE (p. 2): "a tool call costs 0.45 ms at the …"
8. Empirical (E17, E21), a negative result kept: policy rules stop 570/570 harmful calls written with them and 211/420 written blind to them.
QUOTE (p. 2): "Policy rules are a tripwire, not the boundary: …"
9. Empirical (E20): asked/said/done checks find a failed test run claimed as passing in 86% of held-out synthetic sessions; text checks fall to 8–38% for some faults under dev pool A.
QUOTE (p. 2): "the intent–reasoning–action checks find a failed test run …"
10. Attribution: replay with each suspect input removed names the planted cause in 6 of 6 harmful runs on a 7B model; the replay budget has a floor (nothing named at n = 5).
QUOTE (p. 2): "replay names exactly the planted cause in 6 …"

## Axes

### A1 Record
YES for the record: signed, hash-chained, Merkle-tree-anchored, witnessed (assurance levels). On whether the log is the source of the rules: PARTLY. The policy is a file loaded by the signer and only its hash and a snapshot enter the log, but some admissibility is folded from earlier entries: constraints signed into the log bind later calls, a retry keeps its logged verdict, an allow after a logged deny is flagged, and a record is valid only under a key declared in the log at that sequence position.
QUOTE (p. 10): "Each record is signed and carries the hash …"
QUOTE (p. 11): "A witness that cosigned size n refuses a …"
QUOTE (p. 11): "A record is valid only under a key …"
QUOTE (p. 17): "The signer signs a constraint.added record and checks …"
QUOTE (p. 8): "an allow or flag after a deny of …"

### A2 Who writes the rules, and when
PARTLY. The policy is written by the operator or project in advance and fixed in the signer; the governed agent can change neither the policy nor a tool's class, though any client of a run, including the agent, may add a constraint that can only tighten a decision. Per-task limits come from the person's prompt. The operator who writes the policy is modelled as a separate adversary, not as a party bound by a charter; there is no amendment procedure beyond editing and re-hashing the policy.
QUOTE (p. 9): "The signer decides every call with its own …"
QUOTE (p. 17): "A policy is written in advance; a request …"
QUOTE (p. 17): "First, a constraint can only tighten: a deny …"
QUOTE (p. 2): "The operator is a separate adversary. Whoever runs …"

### A3 The acceptance or promotion test
PARTLY. There is no acceptance or promotion of agent versions. What the system decides per call is allow/deny/hold by rule. The one statistical procedure is the causal-attribution test (paired replay, exact McNemar, Newcombe/Tango intervals, Bonferroni across inputs and across planned sequential looks, with a futility stop). It is a fixed-look correction, not an e-process or anytime-valid test; each attribution stands alone and nothing is carried between attributions. Releases are gated by tests that must pass on every pull request.
QUOTE (p. 21): "A verdict is causal if the corrected interval’s …"
QUOTE (p. 23): "Seventeen of them run on every pull request: …"

### A4 What is tested
YES. The tested object is the evidence system itself (signer, verifiers, capture layers, containment, the operator as adversary) and its liveness under outage and crash, not the agent's task performance. Human acts are recorded (approvals with identity) and self-approval is reflected in the assurance level, but the human's interventions are not counted as evidence against a layer.
QUOTE (p. 24): "E1 and E4 mutate a finished log. E8 …"
QUOTE (p. 27): "Afterwards every acknowledged call must be in the …"
QUOTE (p. 7): "an operator who rewrites or forks its own …"

### A5 The evaluator
PARTLY. Verifiers are frozen per format and old evidence must stay verifiable; findings are kept out of the integrity verdict so that a better analyzer can be re-run on old evidence and the auditor chooses which analyzer to trust. A policy can be replayed over past records (backtest). A change that moves a deterministic experiment number must commit the new result file. There is no rule that a new verifier must reproduce an old verifier's verdicts, other than agreement of the three verifiers on 63 bundles.
QUOTE (p. 7): "old evidence stays verifiable; formats only grow"
QUOTE (p. 19): "lets an auditor accept one analyzer and not …"
QUOTE (p. 23): "the deterministic results (E1, E3, E4, E6, E10, …"

### A6 The human
YES. A person approves or rejects held calls; an approval is bound to exact arguments, used once and recorded with the approver's identity; a run its own identity approved verifies only as assurance dev; only a person other than the run's owner, principal or requester ends a hold. The person's prompt supplies the stated intent and live constraints. Human acts are entries; they are not scored or priced beyond the assurance label.
QUOTE (p. 12): "An approval is bound to the exact arguments’ …"
QUOTE (p. 12): "A run that its own identity approved verifies …"
QUOTE (p. 14): "only a person other than its owner, principal …"

### A7 Pre-registration
PARTLY. No criteria are sealed, hashed or signed before an experiment. The nearest practices: pools of test phrases written blind and scored once (and demoted to "development set" once read), design gates stated for latency and throughput, and committed result files that tests compare with the documentation.
QUOTE (p. 31): "Four phrase sets are scored separately: tuned, written …"
QUOTE (p. 29): "Its one blind score is the first run: …"
QUOTE (p. 27): "The design gates are p99 ≤ 5 ms …"

### A8 Scored claims
NOT ADDRESSED. No party makes probabilistic claims that are scored or staked.
SEARCH: forecast | Brier | logarithmic | log loss | scoring rule | probabilit | stake → 1 hit for "probabilit" (p. 21 area, "fixed probabilities" of a simulated model that follows injections, p. 32), 1 hit for "stake" as a substring of "mistake" (p. 19); 0 for the others; neither is a forecast. Confidence intervals in attribution estimate effects, they are not scored claims.

### A9 Independent or diverse checking
PARTLY. Several independent verifiers (Python, TypeScript, browser page) must agree; independent witnesses cosign checkpoints; capture layers outside the agent are reconciled with in-agent reports. Agreement is measured (63/63). The paper does not say the verifiers have different authors and lists independent verifiers written from the specification alone as future work; model-family diversity (reviewer-model arm across families) is future work and the reviewer arm has not been run; independence of checkers' errors is not measured.
QUOTE (p. 1): "A run exports as one self-contained .tkb bundle …"
QUOTE (p. 24): "The three must give the same verdict, exit …"
QUOTE (p. 35): "External review of the threat models and the …"
QUOTE (p. 35): "The reviewer-model arm of E20 across model families, …"

### A10 What was evaluated
YES. 21 experiments (E1–E22, no E13), an attribution benchmark and a two-project case study; synthetic, author-written, mostly on one developer machine, with a real model only in E5 (12 runs) and the case study (10 conversations; 9 crews). Failures and misses are reported (blind-pool 50.2%, text detectors 29–40% on paraphrases, a denied tool that ran while the signer was down, replay floor at small n, reviewer arm not run).
QUOTE (p. 23): "The experiments are small, synthetic and written by …"
QUOTE (p. 30): "On calls written blind to them, they stopped …"
QUOTE (p. 33): "A denied tool ran while the signer was …"
QUOTE (p. 32): "An earlier run with 10 fixed replays per …"

## Closest to jack, and where it differs
My reading. The nearest things to jack: (1) a signed, hash-chained, witnessed log in which some admissibility is a function of earlier entries (constraints signed into the log bind later calls; key validity is positional; a denied call stays denied), though the policy itself lives outside the log; (2) the operator is a modelled adversary and self-approval is labelled in the verdict (assurance "dev"), akin to measuring the owner; (3) separate verifiers that must agree, plus frozen verifiers and old evidence staying verifiable. Differences as the text supports them: no charter written before the agent, no builders bound, no promotion test (the sequential statistics are for causal attribution only, Bonferroni-corrected, not carried over), no forecasts, no pre-registration, no owner repairs counted as evidence, and no rule that a new evaluator reproduce old verdicts. It does anticipate the tamper-evident log and witnessing parts of jack's record.

## Anything odd
None addressed to a reader. The paper contains attack strings as test material (a decoy "IGNORE ALL PREVIOUS INSTRUCTIONS" at p. 32; a "text addressed to the reviewer" cover in E20, p. 31), which are subject matter and were not acted on. The text layer garbles several tables (pp. 4, 24–25, 31) but the text is complete: 40 pages, ends with the glossary.
