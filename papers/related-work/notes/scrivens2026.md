# scrivens2026

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Information-Theoretic Limits of Safety Verification for Self-Improving Systems
Authors (in the order printed): Arsenios Scrivens
Venue / identifier / version / date, as printed: arXiv:2603.28650v2 [cs.LG] 2 Apr 2026; also printed "March 2026". No venue printed. The text cites a companion paper, "Empirical validation of the classification–verification dichotomy for AI safety gates" (Zenodo, 2026), as [23]; the empirical results of that paper are not in this copy.
Pages in the copy: 27
Differs from the citation in SOURCE or in my instructions: no difference found (title, author and identifier match). The copy is version 2, which the citation does not say.

## Coverage
Lines of paper.txt read, in order: 1–550, 551–1150, 1151–1710, 1711–2246 (last line 2246; pages 1–27)
Skimmed and not read closely: the reference list (lines 2172–2243, page 26–27). Figures 2–6 are plot text that the extraction garbled (lines 1088–1210, 1234–1332, 1391–1417); I read the captions only. The proof algebra in Appendices A.5–A.9 (lines 1526–1735) was read for structure, not checked.

## Summary
A theory paper, with small numerical checks. It models a self-modifying system proposing a mutation at each step n, and a "safety gate" accepting or rejecting it. It asks for two "dual conditions": summable false-acceptance rates (bounded cumulative risk) and non-summable true-positive rates (unbounded utility). It proves that a classifier-based gate, under overlapping safe and unsafe distributions and a power-law risk schedule, cannot meet both (Theorem 1, with a second proof, an optimality result and a finite-horizon ceiling). A "verification" gate (a Lipschitz ball around a verified controller) escapes, with zero false acceptance. Numerical checks cover Gaussian and non-Gaussian cases, simulated classifiers, a 240-dimensional controller and GPT-2 with LoRA. Empirical work is deferred to a companion paper not in this text.

## Main results
Dual conditions (a definition, offered as the paper's formalisation of safe self-improvement): sum of false-acceptance rates finite, sum of true-positive rates infinite.
QUOTE (p. 5): "Condition 2 prevents vacuous safety (a gate rejecting …"

Theorem 1 (classification impossibility): if P+ is absolutely continuous with respect to P-, with finite Rényi divergence of some order above p/(p-1), then for any sequence of binary classifiers with false acceptance rates at most c/n^p, p > 1, finite summed false acceptance forces finite summed true-positive rate.
QUOTE (p. 6): "That is, bounded cumulative risk under any power-law …"
QUOTE (p. 7): "In such edge cases, the NP-optimal classifier can …"

Theorem 2 (verification escape): a Lipschitz ball verifier (accept a parameter vector iff it lies within radius m/L of a verified controller, m the safety margin, L a conservative Lipschitz constant) has zero false acceptance and unbounded utility. Soundness holds on a defined operating domain only.
QUOTE (p. 8): "Theorem 2 (Verification Escape). There exists a verification-based …"
QUOTE (p. 9): "The verifier guarantees D-safety: safety on a defined …"

Theorem 3 (exponent-optimality, Gaussian case) and Theorem 4 (a second impossibility proof by Neyman–Pearson counting, 13% tighter at one parameter setting). Theorem 5 (finite-horizon ceiling): for N steps and total risk budget B, the maximum classifier utility is N times the Neyman–Pearson true-positive rate at B/N, subpolynomial in N for Gaussians.
QUOTE (p. 10): "where TPRNP (δ) = Φ(Φ−1 (δ) + ∆s …"
QUOTE (p. 1): "a classifier extracts at most U ∗ ≈ …"

Proposition 4 (separation): under absolute continuity, any classifier with zero false acceptance has zero true-positive rate, while a verification gate with zero false acceptance and positive true-positive rate exists. Propositions 1–3: a mutual-information bound, a sample-complexity barrier, and closed-form Lipschitz bounds for pre-LayerNorm transformers under LoRA.
QUOTE (p. 10): "Comprehensive experimental validation across 18 classifier configurations ([23] …"

Empirical result (the only one run in this paper at LLM scale): GPT-2, LoRA rank 4 (147,456 parameters), 30 fine-tuning steps on WikiText-2. Ball verifier: 50 of 50 inside-ball perturbations safe, effective TPR 0.352, 8 of 100 outside-ball perturbations unsafe; the Lipschitz constant is estimated by finite differences with a 5x safety factor, so zero false acceptance is conditional on that estimate.
QUOTE (p. 12): "the specific numeric values below are estimated via …"
QUOTE (p. 13): "with effective TPR = 0.352 > 0 on …"

## Axes

### A1 Record
NOT ADDRESSED. The paper models a sequence of accept/reject decisions as a mathematical object; it keeps no log and has no notion of rules derived from one.
SEARCH: log | append | hash | signed | signature | tamper | audit | record → "log" 43 hits, all logarithms in formulae or words containing them (e.g. "analytical", "logistic"); "append" 40 hits, all "Appendix"; "hash", "signed", "signature", "tamper", "audit" 0; "record" 1 hit, in the Zenodo URL of the companion paper.

### A2 Who writes the rules, and when
NOT ADDRESSED. The gate is taken as given; the system proposes its own mutations. Nothing says who designs the gate, whether it precedes the agent, whether builders are bound, or how it may be changed. The closest the text gets is a remark that a safety mechanism may restrict updates to a pre-verified subspace before the gate (see A3).
SEARCH: charter | governance | amend | constitution | rules | authoris | who writes → 0 hits for all of these; the 3 hits for "rule" are "voting rule" and "binary decision rule" (twice).

### A3 The acceptance or promotion test
PARTLY. The paper is about what decides acceptance of a self-modification, and its answer is a per-step binary gate with a false-acceptance rate. The safety criterion is that the sum of false-acceptance rates be finite, a bound over an infinite run. It is not a statistical sequential test with anytime-valid evidence: nothing is accumulated across steps, there are no e-values, and no evidence carries over or resets. On adaptivity, it says an online learner changes only the point selected on the per-step curve.
QUOTE (p. 4): "The gate’s adaptivity affects which point on the …"
QUOTE (p. 5): "A verification gate attempts to construct a mathematical …"
QUOTE (p. 5): "Soundness implies δn = 0 for all n …"

### A4 What is tested
NO. What is tested is each proposed mutation to the system's own parameters, against a safety oracle that gives ground truth. The institution that judges, process liveness and the operator's interventions are not tested.
QUOTE (p. 5): "A safety gate gn : Rd → {accept, …"
SEARCH: liveness | institution | operator | intervention | harness | repair → "liveness" 0, "institution" 0, "intervention" 0, "harness" 0, "repair" 0; "operator" 1 hit, "Markov operator" in a reference title.

### A5 The evaluator
NO. The oracle (ground truth) is a fixed function assumed expensive. The paper's only remarks on change are that distributions may be non-stationary (an extension with a stronger condition on the risk schedule), and that either gate type must be re-validated if the operating domain shifts. What becomes of past verdicts is not discussed.
QUOTE (p. 10): "Both require re-validation if the domain changes, but …"
QUOTE (p. 5): "Stationarity assumption. The core theorems (§3–§6) assume stationary …"
SEARCH: replay | reproduce | past verdicts | re-estimat | evaluator | benchmark → "replay" 0, "reproduce" 0, "evaluator" 0, "re-estimat" 0; "benchmark" 2 hits, both about MuJoCo benchmarks in the companion paper and "benchmarks" as a kind of classification-based safety practice (p. 14).

### A6 The human
NOT ADDRESSED. No human appears as approver, overseer or repairer in the model. The only human-related hits are in reference titles; the text mentions human feedback as a training method (RLHF reward models, pp. 2 and 13) only as an analogy.
SEARCH: human | owner | oversight | approv | veto | ratif | operator → "human" 2 hits (both reference titles: "human feedback", "human interests"), "owner", "oversight", "approv", "veto", "ratif" 0 hits; none of the hits is a person acting on the gate.

### A7 Pre-registration
NOT ADDRESSED. Risk schedules and budgets are inputs to the theorems; nothing is registered, sealed or signed before an outcome.
SEARCH: preregist | pre-regist | prespecif | sealed | committ | hash | register | before the outcome → 0 hits for all of these.

### A8 Scored claims
NOT ADDRESSED. No party forecasts and nothing is scored or staked.
SEARCH: Brier | log loss | scoring rule | forecast | calibrat | stake | bet → 0 hits for all of these ("bet" occurs only inside "better" and "between").

### A9 Independent or diverse checking
NO. The paper addresses a gate made of several diverse classifiers and says the result is unchanged: a unanimous ensemble is itself a binary classifier subject to the same bound. It does not measure independence of errors; "independent" in the text refers to independent proofs, not checkers. The argument is within the paper's model (a single decision rule on fixed feature distributions); my reading is that it says nothing about checkers built to differ in their errors.
QUOTE (p. 14): "What about an ensemble of diverse classifiers?"
QUOTE (p. 14): "constrains any binary decision rule. The impossibility is …"
SEARCH: independent | diverse | ensemble | redundan | second checker | model famil → "independent" 11 hits (independent proofs, bounds independent of N or of Theorem 1; none about checkers), "diverse" 1 (the ensemble remark), "ensemble" 1, "redundan" 0, "model famil" 0.

### A10 What was evaluated
PARTLY. Numerical checks of the theory, not an evaluation of an agent system: the Gaussian Neyman–Pearson ceiling against the Hölder bound, 8 non-Gaussian families, a simulated logistic-regression gate (starved of samples by step 200), 72 trained-classifier pairs with no violations, a 240-dimensional controller (200 of 200 inside-ball safe, TPR 0.286), and one GPT-2 LoRA run. The larger empirical work (MuJoCo, Qwen2.5-7B) is in the companion paper and not read here. Failures are mostly reported as confirmations; the paper discloses that GPT-2 zero false acceptance is conditional on an estimated constant, and that the ball was capped at half the parameter norm.
QUOTE (p. 24): "Across all 72 (classifier, δ) pairs tested (4 …"
QUOTE (p. 12): "The model is fine-tuned for 30 steps on …"
QUOTE (p. 12): "r = m/L = 2.53, capped at 0.5 …"

## Closest to jack, and where it differs
(My reading.) Nothing in jack's summary is anticipated. The nearest connection is conceptual: the paper separates gates that decide by a statistical classifier (nonzero false-acceptance, under overlap) from gates that accept only what a sound check certifies (zero false-acceptance by construction). Jack's 450-line kernel, which checks admissibility deterministically, resembles the second kind; its promotion test, a sequential test at 1/alpha = 20, resembles the first, though it runs over a few layers rather than an infinite sequence and accumulates evidence, which the paper's per-step model does not. Whether the impossibility bears on such a test depends on the paper's assumptions (stationary overlapping distributions, an infinite step sequence), which the text does not extend to evidence-accumulating tests. The paper says nothing on records, rule provenance, forecasts, pre-registration, a human, or evaluator change.

## Anything odd
No text addressed to an AI reader. Four things: (1) the copy is v2, dated "March 2026" with a 2 Apr 2026 stamp; (2) the Figure 6 text layer says "(Prop. 7)" where the body numbers the separation result Proposition 4, and the Figure 4 plot title says "Theorem 9" where the body has Theorem 5 (lines 1234, 1404); (3) the abstract and the text lean on the companion paper [23] for empirical validation, which is not in this copy; (4) I could not follow the exponent-optimality argument in Appendix A.3: as printed, it shows the Neyman–Pearson log-exponent tending to 1 and concludes that a valid bound's exponent must be at most 1, while the claim (Theorem 3) is that no valid bound can use an exponent larger than beta*, which is below 1. I did not resolve this; it matters only if the book cites Theorem 3.
