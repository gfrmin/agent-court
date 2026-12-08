# sengupta2026

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Self-Evolving Agents with Anytime-Valid Certificates
Authors (in the order printed): Biswa Sengupta (LLM Suite Team, JPMorgan Chase & Co.)
Venue / identifier / version / date, as printed: arXiv:2607.00871v1 [cs.AI] 1 Jul 2026; marked "Preprint. Under review."; the architecture is called SEA
Pages in the copy: 30
Differs from the citation in SOURCE or in my instructions: no difference found (SOURCE: arXiv:2607.00871; title and single author match the citation "Sengupta")

## Coverage
Lines of paper.txt read, in order: 1–2363 (all)
Skimmed and not read closely: reference list (lines 1519–1639 and 1722–1729); the pseudocode boxes of Appendix A (lines 1644–2285) were read, but the text layer garbles them, so I relied on the main-text description of each algorithm

## Summary
SEA is an architecture for a self-modifying LLM agent: a frozen base model, a small "steering adapter" (a softmax over strategy directives), a mutable versioned harness, and a loop controller. Each self-modification is admitted only through an anytime-valid gate (confidence sequences and e-processes, with a harmonic spending schedule over one error budget) that writes a certificate to a ledger. Five controllers wrap published guarantees and the paper calls their composition an unproven conjecture. Five verifier-in-the-loop mechanisms, including self-authored reproduction oracles, supply the training signal. On a 52-instance SWE-bench Verified subset with four base models, single runs, the full stack adds +1 to +6 resolved instances, and +4 and +5 against a no-op control on two models.

## Main results
(The paper states that it derives no new bounds; its contributions are an architecture, algorithms and an empirical study.)
- Epistemic status: all mathematics is from cited work; survival of each guarantee in the closed loop is stated as open.
QUOTE (p. 2): "Every mathematical statement in this paper is drawn …"
QUOTE (p. 19): "The endogenous-loop guarantees remain open conjectures:"
- Four-layer architecture (frozen base L0, steering adapter L1, harness L2, controller L3) with a certificate ledger.
QUOTE (p. 2): "decomposes a self-evolving LLM agent into a frozen …"
- Alg 4 (SGM-CS), the self-edit gate: a paired, sequential test of a candidate harness against the incumbent, at the CTHS level, with a performative correction; accept iff the lower bound is at least minus a tolerance; otherwise NSF ("no solution found") and the incumbent is kept.
QUOTE (p. 9): "Admit a self-edit only through a sequential, peek-safe …"
- Horizon-free confirm-triggered harmonic spending (CTHS): the k-th confirmation spends delta_0 / (Z k log^2(k+1)), Z about 3.39, so the spends sum to delta_0.
QUOTE (p. 15): "familywise validity with no horizon."
- Self-authored reproduction oracles (Alg 8): the model writes tests from the issue alone; an oracle is admitted only if it fails on the unpatched base; the held-out grader is used once, at the end.
QUOTE (p. 12): "An oracle is kept only if it fails …"
- Verified self-repair of the harness (Alg 10): the diff-demarking primitive cleared the gate on 0 of 34 candidates; a generation-level repair raised an apply rate 33% to 50% on one anchor and was declined where it showed no gain.
QUOTE (p. 14): "the diff-demarking primitive cleared the gate on 0 …"
QUOTE (p. 14): "These are single-instance observations, not a controlled evaluation."
- Empirical, Table 3 (resolved of 52; off then on): Gemma 18 then 22 (+4); Qwen 24 then 25 (+1); GPT-mini 25 then 29 (+4); GPT (gpt-5.5) 28 then 34 (+6); GLM 5.2 24 (its "off" is the no-op control) then 28 (+4).
QUOTE (p. 17): "base capability is a large, confound-free effect: single-pass …"
QUOTE (p. 17): "the best configuration is G PT+Algorithms–A at 34/52 …"
- Empirical, Table 4 (GPT, one run per cell, 52 instances): single-pass 28; no-op composite control 29; Alg 1 to Alg 10 give 30, 34, 31, 36, 28, 26, 32, 32, 29, 30; full suite 34.
QUOTE (p. 17): "It scores 29 against the single-pass baseline 28, …"
QUOTE (p. 18): "the full suite reaches 34, a +5 gain …"
QUOTE (p. 18): "is not an algorithm effect—its confidence-sequence gate accepted …"
QUOTE (p. 18): "A LG 6 (best-of-2) is net-negative (26) and, …"
- Variance caveat and consensus flips.
QUOTE (p. 19): "Single runs on expensive evaluations; per-cell deltas are …"
QUOTE (p. 19): "17/52 are solved by every config and 10 …"

## Axes

### A1 Record
PARTLY. Every controller round emits an immutable, structured certificate (decision, error spent, metrics) into a ledger, and an opt-in JSONL sink writes one flushed row per controller decision. Nothing says the ledger is signed, hash-chained, append-only by construction or witnessed, and the ledger does not produce the rules: the gates and budget are fixed in the code. The ledger is a trail beside the rules.
QUOTE (p. 5): "Certificates form the unified ledger by which a …"
QUOTE (p. 25): "Each round of every controller emits an immutable, …"
QUOTE (p. 25): "an opt-in, decision-neutral JSONL sink writes one flushed …"
(Searches: hash | append-only | tamper → 0 hits each; "signature" 9 hits all "failure signature"/"designed".)

### A2 Who writes the rules, and when
PARTLY. The designers fix the gate, its error budget and its hyperparameters in the reference implementation (Appendix D) before the agent runs; the self-edits it governs are proposed by the frozen model acting on its own harness. The paper does not treat the gate as a law, does not say whether the builders are bound by it, and has no procedure for changing the gate or the budget.
QUOTE (p. 2): "First, every self-modification passes through an anytime-valid gate:"
QUOTE (p. 9): "The proposer is the frozen LLM acting on …"
(Searches: charter | constitution | amend → 0 hits except "un-amended apply-rate" on p. 14; owner → 0.)

### A3 The acceptance or promotion test
YES. Each harness edit is accepted by a sequential, anytime-valid test (normal-mixture confidence sequence on a paired process-reward difference, with an exact 1-D Wasserstein correction and a wild-bootstrap trend widening); other controllers use Hoeffding e-processes rejecting at wealth 1/delta, and a time-uniform PAC-Bayes forgetting bound. The error guarantee is familywise over the edit stream at budget delta_0 (default 0.05), which the paper says is open under the endogenous loop. The budget is not reset: it is spent by the CTHS schedule, and an exhausted budget holds the harness frozen; per-version confidence sequences accumulate evidence across rounds.
QUOTE (p. 9): "per-version normal-mixture sequences [Howard et al., 2021] accumulate …"
QUOTE (p. 15): "An e-process is a wealth process that grows …"
QUOTE (p. 8): "once the budget δ0 is spent the preference …"
QUOTE (p. 9): "Whether familywise safety survives the endogenous proposal process …"

### A4 What is tested
PARTLY. The gates test the agent's own modifications (harness edits, steering-adapter updates, abstraction-library additions) and one gate tests drift of a learned reward model; harness repair primitives are adopted only on measured fix-rate. The paper does not test a judging institution as such, nor liveness of the process, and no human operator is present to count.
QUOTE (p. 12): "so tightening it must survive the confidence-sequence gate …"
QUOTE (p. 14): "Both gates ground adoption in execution, never in …"
QUOTE (p. 7): "Mix a fixed reference anchor into every reward-model …"
(Searches: liveness → 0 hits.)

### A5 The evaluator
PARTLY. The held-out SWE-bench grader is fixed and used only for terminal measurement; the in-loop verifier is a self-authored oracle suite, which can change per instance under a stated admission rule; a learned reward model is guarded against drift from a frozen anchor. A change to the evaluator, who authorises it, and what happens to past results are not treated.
QUOTE (p. 12): "the held-out tests are touched only at the …"
QUOTE (p. 13): "The held-out grader is invoked only once, on …"

### A6 The human
NO. The human appears only as someone whose intervention the design excludes; no human act is logged, counted, priced or required to ratify.
QUOTE (p. 14): "hand-patch is an unverified belief about the failure’s …"
SEARCH: owner | oversight | approv | ratif | liveness → 0 hits for each of owner, oversight, approv, liveness; "ratif" 0; "human" 7 hits (human judgment/preferences/feedback, "human-validated" SWE-bench, "human hand-patch" on p. 14, two references); "veto" 2 hits are an automatic regression veto and "veto ... firings" in event logs, not a human.

### A7 Pre-registration
NOT ADDRESSED. Hyperparameters and thresholds are listed as defaults in Appendix D, and the protocol of section 8 is described as designed to answer which mechanism lifts a base; nothing is sealed, hashed or signed before an outcome, and no criteria are fixed before a trial in the sense of the axis.
SEARCH: pre-regist | registered | sealed | in advance | hash | commit-reveal → 0 hits each (the only "in advance" matches are "in Advances in ..." in the reference list). The word "committed" refers to committed edits and macros.

### A8 Scored claims
NOT ADDRESSED. No party makes probabilistic forecasts that are scored; the reward models and Bradley–Terry preference scores are learning signals over steering directives, not claims.
SEARCH: forecast | scoring rule | brier | log loss | stake | wager → 0 hits each.

### A9 Independent or diverse checking
PARTLY. Oracles are pooled across an ensemble of verifier models, and a separate held-out grader measures the result; a symptom judge and an issue-fidelity judge are LLM judges. The paper says it reports agreement between the self-oracle verdict and the terminal grader, but I found no such rate in section 9 (it reports counts, run_tests calls, event-log firings and consensus flips). Independence of errors across models is neither assumed nor measured.
QUOTE (p. 12): "oracles are pooled across an ensemble of verifier …"
QUOTE (p. 13): "agreement between the self-oracle verdict and the independent …"
(Searches: agree → 2 hits (p. 13, both quoted or about the grader); ensemble → 3 hits (oracle pooling, micro-step hypotheses pooled across models).)

### A10 What was evaluated
YES. A seeded random draw of 52 SWE-bench Verified instances, four base models off and on (Gemma 31B, Qwen 27B, gpt-5.4-mini, gpt-5.5) plus GLM 5.2 with a no-op control, a thirteen-row single-algorithm ablation on gpt-5.5, one run per cell. Negative results are reported (Alg 6 removed, Alg 4 accepted zero edits and its 36 is not an effect, Qwen +1), and the absence of repeated runs is stated.
QUOTE (p. 16): "The working sample is a seeded random draw …"
QUOTE (p. 17): "Each base model is run with the algorithm …"
QUOTE (p. 19): "The variance-immune evidence is in the event logs …"

## Closest to jack, and where it differs
(My reading.) The nearest element is the Alg 4 gate: a sequential, anytime-valid test of a proposed self-modification against one familywise error budget that is spent, not reset (delta_0 = 0.05, so 1/delta = 20 matches jack's 1/alpha), with a ledger of ACCEPT / HOLD / NSF certificates. This anticipates jack's promotion by e-process wealth with no reset between attempts, and an exhausted budget freezes the harness. The differences as the text supports them: the paper tests the agent's own edits on task reward, not liveness or a value claim; its ledger is not signed, chained or the source of the rules; no pre-registered window, no scored forecasts, no human acts, no evaluator-by-replay rule, no second checker; guarantees are called open conjectures. The gate's source is Wu et al.'s SGM, cited as prior art.

## Anything odd
None addressed to an AI reader. Page 1 carries a legal disclaimer addressed to human readers. The text layer garbles Table 4's column alignment and some formulas (the note column on p. 18 is detached from its rows). The text states that section 8's protocol is designed to answer which mechanism lifts a base, but section 8 is the experimental setup; no break-off or missing pages.
