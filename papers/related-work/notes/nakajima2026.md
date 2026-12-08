# nakajima2026

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Regimes: An Auditable, Held-Out-Gated Improvement Loop Demonstrated on LongMemEval with ActiveGraph
Authors (in the order printed): Yohei Nakajima (Untapped Capital, activegraph.ai)
Venue / identifier / version / date, as printed: arXiv:2606.10241v1 [cs.AI] 8 Jun 2026; "A Preprint"; dated June 8, 2026
Pages in the copy: 30
Differs from the citation in SOURCE or in my instructions: no difference found (identifier arXiv:2606.10241 and title match; only capitalisation differs)

## Coverage
Lines of paper.txt read, in order: 1–1646 (all of it, in three chunks: 1–550, 551–1100, 1101–1646)
Skimmed and not read closely: reference list only (lines 1607–1642)

## Summary
Regimes is an autonomous improvement loop built on ActiveGraph, an event-sourced agent runtime whose state is a projection of an append-only event log. The loop diagnoses failed LongMemEval-S questions into "failure regimes" (by an offline oracle over gold evidence locations), routes each regime to an editable "seam", has a language model draft a patch there, and promotes it only if it passes static, sandbox, in-sample and held-out (CONFIRM) gates. Over five seeded 50/100 splits with one reader (claude-sonnet-4-6), promoted reader-prompt repairs raised held-out accuracy by +0.05 to +0.10 in four splits and +0.01 in one (over-promotion). The paper states limits plainly: same 500-question pool, post-hoc McNemar tests, no routing ablation, no cross-task improvement, no human validation of labels. Operators replacing prompts are proposed, not built.

## Main results
1. Design: an event-sourced runtime makes the loop's own history (diagnosis, repair, gate outcome, promote or discard) events in the log; shown by construction, not against a non-event-sourced baseline.
QUOTE (p. 2): "the loop’s own history (each diagnosis, each proposed …"
QUOTE (p. 23): "We do not compare against a non-event-sourced baseline"
2. Design: a binding held-out gate; a candidate is promoted when its marginal CONFIRM delta is at least a threshold (default 0.0 in all reported runs).
QUOTE (p. 8): "The confirm_delta >= confirm_threshold rule is the promotion …"
QUOTE (p. 8): "The held-out gate is binding. A transform that …"
3. Empirical: five fresh splits (OPTIMIZE 50, CONFIRM 100), final-state held-out deltas +0.08, +0.06, +0.05, +0.10, +0.01; seed 5 McNemar p = 0.006, seed 7 p = 0.039, others not significant.
QUOTE (p. 11): "moved held-out accuracy from 0.78 to 0.88 (+0.10), …"
QUOTE (p. 12): "the discordant counts are 43 wrong-to-right versus 13 …"
4. Empirical, negative: over-promotion at seed 101 (high baseline, five reader-prompt promotes, final +0.01) from a permissive threshold and no plateau rule; a plateau-aware stopping rule is proposed, not tested.
QUOTE (p. 16): "the loop can keep promoting small, noisy gains …"
5. Empirical: 12 of 13 score-transform candidates were discarded; the one promoted (seed 101) was later eroded by drift.
QUOTE (p. 18): "Twelve of thirteen score-transforms were discarded, several regressing …"
6. Generality: the loop was re-homed onto a second target (text-to-SQL) with byte-identical event logs; improvement on it was not claimed.
QUOTE (p. 9): "Interface generality, shown: the loop operates over multiple …"
QUOTE (p. 9): "Empirical-improvement generality, not claimed: that the loop improves …"
7. Statistical caveats the work itself states: tests not pre-registered; same pool; the same CONFIRM questions consulted at each promotion in a chain.
QUOTE (p. 14): "In the multi-promote splits (seed 5 with four …"
8. Cross-author check: haiku authoring for the sonnet reader reproduced the gain on three splits, promoted nothing on two.
QUOTE (p. 22): "We re-ran all five splits with claude-haiku-4-5 authoring …"
9. Open question the paper names: routing (regime-to-seam) is not isolated by any ablation.
QUOTE (p. 19): "the honest position is that the routing-as-mechanism claim …"

## Axes

### A1 Record
PARTLY. The runtime keeps an append-only event log from which agent state is projected, and the loop's own diagnoses, gates and promote/discard decisions are events; replay uses a content-addressed response cache. Nothing in this text says entries are signed, hash-chained or witnessed. The rules in force (gates, taxonomy, thresholds) are code and configuration, not derived from the log. Two early runs did not log evaluation outputs.
QUOTE (p. 1): "When the agent’s state is a deterministic projection …"
QUOTE (p. 5): "with a determinism contract and a content-addressed cache …"
QUOTE (p. 22): "so the auditability guarantee did not yet cover …"
SEARCH (signing / chaining, for the part that is NOT addressed): signed | signature | cryptograph | tamper | witness | chain → 4 hits; "signature check" is a function-signature check (p. 7), "the signature of the gate" is a figure of speech, "chain" is a chain of promotions; none is a cryptographic signature or hash chain. "hash" has 3 hits, all the hash-embedder fallback.

### A2 Who writes the rules, and when
PARTLY. The gates and the failure taxonomy are written by the paper's author in code before the loop runs, and the loop is not allowed to rewrite its measurement; the gate was installed before the action space was widened. There is no charter, no rule-writing procedure, and the builders are not described as bound by anything; the governed component (the LLM author) can edit only prompts and transforms within typed seams.
QUOTE (p. 8): "This guardrail was installed before the action space …"
QUOTE (p. 26): "Taxonomy is a measurement instrument, and the loop …"
QUOTE (p. 26): "Regimes improves behavior against a fixed diagnostic layer"

### A3 The acceptance or promotion test
PARTLY. Acceptance is a held-out non-regression test against a threshold (default 0.0), checked per candidate against the current deployed state; McNemar and a bootstrap CI are reported afterwards as post-hoc description. It is not sequential or anytime-valid; no error guarantee is claimed; evidence is not accumulated across attempts (each marginal is a fresh pair of evaluations). The paper says the repeated use of one held-out set can inflate Type I error.
QUOTE (p. 8): "The confirm_delta >= confirm_threshold rule is the promotion …"
QUOTE (p. 14): "McNemar’s exact test was not pre-registered; it is …"
QUOTE (p. 14): "the same held-out set is being used across …"

### A4 What is tested
PARTLY. What is tested for promotion is the agent's candidate patches (accuracy on held-out questions). The loop's own control flow was tested with a chaotic mock author and a byte-identical-log refactor check. The judge/harness is not tested; the human operator's interventions are not counted; liveness is not a criterion.
QUOTE (p. 1): "promotes that repair only when it passes static …"
QUOTE (p. 9): "We test it with a chaotic mock author …"

### A5 The evaluator
NO. The evaluator is fixed: the benchmark's judge is a pinned dated snapshot run unmodified, and the regime classifier is a fixed offline oracle that the loop does not rewrite. The text gives no procedure for changing the evaluator and says nothing about reproducing past verdicts; it does record that a classifier bug was fixed by commit and says replication should use K = 20.
QUOTE (p. 29): "Question correctness is scored by LongMemEval’s pinned upstream …"
QUOTE (p. 26): "letting the optimizer modify its own measurement would …"
SEARCH: evaluator change | re-estimate | reproduce past | past verdicts | amend | governance → 0 hits for amend/governance/policy; "reproduce" appears only about replicating this paper's histograms and results; no rule for what happens to earlier results when the judge or classifier changes.

### A6 The human
NOT ADDRESSED. The loop runs autonomously; no human approval, veto, ratification or repair is described, and no human act is logged, counted or priced. The only human role in the text is a proposed audit of the classifier's labels (not yet done).
SEARCH: human | owner | approv | veto | ratif | oversight | supervis → 9 hits for "human" (all the proposed human validation of regime labels, Table 2, and "human judgment"); 0 for owner, approv, veto, oversight; "ratif" matches only "stratified".

### A7 Pre-registration
NO. The paper says its significance tests were not pre-registered and are exploratory. Gate thresholds and splits are fixed in code and seeded before runs, but no success criteria are sealed, hashed or signed for a trial.
QUOTE (p. 14): "Because the tests were not pre-registered with a …"
SEARCH: pre-regist | preregist | sealed | committed in advance | registered report → 2 hits ("pre-registered", both p. 14, both saying it was not done); 0 for the others.

### A8 Scored claims
NOT ADDRESSED. No party makes probabilistic forecasts or claims that are scored or staked.
SEARCH: forecast | Brier | logarithmic | log loss | scoring rule | probabilit | stake → 0 hits for all except "stake", 1 hit, the substring of "mistakes" (p. 27); not staking, and none is a forecast or a scoring rule. "calibrat" 3 hits are about calibrating detectors and thresholds, not forecasts.

### A9 Independent or diverse checking
PARTLY. Correctness is scored by a separate pinned LLM judge (gpt-4o snapshot) apart from the oracle diagnosis, and a second author model (haiku) was run against the sonnet reader on all five splits. The author and reader share a model, which the paper flags. Error independence between checkers is not measured; there is no second checker of the log or gate.
QUOTE (p. 21): "so the diagnosis layer and the correctness signal …"
QUOTE (p. 22): "The author and reader are the same model, …"
QUOTE (p. 23): "this is preliminary evidence that the gains are …"

### A10 What was evaluated
YES. LongMemEval-S (500 questions) split by seed into OPTIMIZE 50 and CONFIRM 100, five fresh splits plus two earlier fixed-split runs; reader claude-sonnet-4-6 at temperature 0.0; author the same model at 0.2; a single baseline evaluation per split. Failures and negative results are reported (seed 101, 12 of 13 score-transforms discarded, early runs with only aggregates).
QUOTE (p. 10): "Each run uses a stratified split of the …"
QUOTE (p. 11): "A single baseline evaluation was run per split."
QUOTE (p. 14): "Seed 101 is the exception in promote count, …"

## Closest to jack, and where it differs
My reading. The nearest thing is the combination of an append-only event log that records every promote-or-discard decision with a binding held-out gate that promotes a change only if it does not regress against the deployed state, plus a fixed diagnostic layer the loop may not rewrite. That is a loose cousin of jack's record, promotion window, and trusted evaluator. The differences, as the text supports them: the log is the source of agent state, not of the rules; no signatures or hash chain; the promotion test is a threshold on one held-out set with post-hoc McNemar, not a sequential test with carried wealth; the paper itself notes dependent reuse of the same held-out set; no pre-registration, no scored forecasts, no human acts measured, and no law written before the agent. It does not anticipate jack's wealth-based promotion or evaluator-by-replay.

## Anything odd
None. The text is complete (30 pages, ends with the reference list); no text addressed to an AI reader.
