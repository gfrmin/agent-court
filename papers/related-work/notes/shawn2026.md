# shawn2026

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: PACE: Anytime-Valid Acceptance Tests for Self-Evolving Agents
Authors (in the order printed): ZayxShawn (Independent Researcher). One name only, printed as a single word.
Venue / identifier / version / date, as printed: arXiv:2606.08106v1 [cs.AI] 6 Jun 2026. No venue printed.
Pages in the copy: 12
Differs from the citation in SOURCE or in my instructions: SOURCE gives only arXiv:2606.08106 and agrees. The instructions cite the author as "Shawn"; the copy prints "ZayxShawn" (which reads as a handle). The instructions' title "PACE: Anytime-valid acceptance tests for self-evolving agents" differs from the printed title only in capitalisation. The copy is v1.

## Coverage
Lines of paper.txt read, in order: 1–450, 451–870 (the last line is 870). Every line was read in a chunk with the Read tool.
Skimmed and not read closely: the reference list (lines 669–750, pp. 10–11). Figure and table cells were read as printed in the text layer; Table 1, Table 2, Table 4 and Table 5 columns are interleaved by the extraction and were reconstructed against the captions and the prose.

## Summary
PACE is a gate on the step where a self-evolving agent decides whether to keep a self-proposed modification. The paper argues that the usual rule ("commit if the dev score went up") is adaptive multiple testing on a small reused dev set. PACE instead tests each candidate against the incumbent on identical instances, using only discordant pairs, with a testing-by-betting e-process (wealth starts at 1, multiplied by 1 plus lambda times the signed outcome), and commits when wealth reaches 1/alpha, giving a per-candidate false-commit bound under optional stopping. Tested on prompt-level self-evolution of Qwen2.5 0.5B–3B agents on GSM8K, SVAMP and ARC-Challenge, in a controlled regime (one planted real improvement) and a stochastic regime (no real gain). Greedy acceptance commits many false changes; PACE commits the real one and almost nothing else.

## Main results

- Diagnosis: greedy acceptance on a reused small dev set is uncontrolled adaptive multiple testing, and accumulates false commits at a rate set by dev-set noise.
QUOTE (p. 1): "the ubiquitous “keep it if the score went …"
QUOTE (p. 4): "Greedy therefore accumulates false commits at a rate …"

- Method: a per-candidate paired anytime-valid gate. Discordant pairs only (McNemar-style); E starts at 1; update E times (1 plus lambda times (2w minus 1)); commit when E reaches 1/alpha; reject if the evaluation budget runs out first. Defaults alpha = 0.05, lambda = 0.5. Algorithm 1 sets E to 1 afresh for each proposed candidate.
QUOTE (p. 4): "We therefore commit as soon as E ≥ …"
QUOTE (p. 4): "if the evaluation budget is exhausted without crossing …"
QUOTE (p. 4): "We use α = 0.05, λ = 0.5, …"

- Guarantee (the one stated theorem-like result): under the null that the candidate is not better, wealth is a nonnegative supermartingale, so by Ville's inequality the probability of ever committing that non-improving candidate is at most alpha, for any alpha in (0,1), any lambda in [0,1) and any data-dependent stopping. Explicitly per candidate, not a run-level bound; the adaptive reuse of the dev set across rounds is treated as empirical.
QUOTE (p. 5): "This is not a run-level familywise bound: across …"
QUOTE (p. 5): "we treat the loop-level adaptivity as an empirical …"

- Controlled regime (Table 1; one harmful instruction planted, removable for a known gain; dev n=40, audit n=120; 5 seeds; Qwen2.5 1.5B and 3B on GSM8K): greedy commits 3.0–3.4 changes per run, 30–42% false, 10–33% harmful; PACE commits exactly the one real change, 0% false, 0% harmful (0/5 audit-labelled false commits per the abstract). Held-out gain at 1.5B +0.57 for all three rules; at 3B PACE +0.74+-0.04 against greedy +0.54+-0.30. PACE uses about 18% fewer dev evaluations (1712 against 2080 paired problems at 1.5B).
QUOTE (p. 6): "greedy commits 3–3.4 changes per run, 30–42% false …"
QUOTE (p. 6): "At 3B the difference is one of variance: …"
QUOTE (p. 6): "by stopping each comparison once the evidence is …"

- Milder planted handicap (true gain about +0.18, 1.5B): PACE captures +0.14 at 0% false; greedy takes +0.18 with 17% false and 17% harmful commits. The text calls this the expected precision/recall trade (power loss).
QUOTE (p. 6): "with a weaker signal the anytime-valid test gives …"

- Stochastic regime (Table 2; temperature 0.7; 3 seeds; no real gain available): greedy commits 13.3–20.7 self-modifications per run, 72–100% false by a temperature-0 audit; every statistical gate commits fewer than 1 per run. Greedy lowers true held-out accuracy of the 0.5B agent by 4.9+-3.0 points, of the 1.5B agent by 3.1 (+-7.0); PACE holds at baseline. In Table 2 PACE's false share is 33% at 0.5B and at 1.5B, over about 0.3 commits per run.
QUOTE (p. 7): "it commits a stream of 13.3–20.7 self-modifications per …"
QUOTE (p. 7): "the accumulated noise-chasing edits drive true held-out accuracy …"
QUOTE (p. 7): "for the gates is over their < 1 …"

- Sensitivity (Table 4; 1.5B, controlled, 3 seeds): over alpha 0.01–0.10 and dev size n 20–80 PACE commits the real improvement with 0% false at every setting and delta about +0.58; greedy stays 33–53% false. The text says a fixed-schedule online-FDR variant lost the gain entirely at alpha=0.01.
QUOTE (p. 7): "Sweeping α over a 10× range (0.01 to …"

- Other tasks (Table 5; SVAMP and ARC-Challenge): same pattern; stochastic greedy commits 12–16 edits per run, 67–93% false.
QUOTE (p. 8): "In the stochastic regime greedy commits 12–16 self-modifications …"

- Stated limits: power is the price; wrong tool when genuine gains are tiny; cannot certify improvements the dev set cannot see; only prompt-level evolution, one model family, one proposer, own loop; generality argued from the interface.
QUOTE (p. 9): "The gate is therefore the wrong tool when …"
QUOTE (p. 9): "it cannot certify improvements the dev set cannot …"

## Axes

### A1 Record
NOT ADDRESSED. The paper keeps no log of the agent's or the gate's acts as a design element; the "audit pool" is a fresh set of problems for measuring a commit's true effect, not a record.
SEARCH: ledger | signed | hash | provenance | record | append → 0, 0, 0, 0, 0, 2; the two "append" hits are the word "Appendix". "log" → 4 hits, all inside other words (logic, topologies, pathologies, pathology). "audit" → 19 hits, all about the held-out measurement pool and audit-labelled rates (the gate never sees it).

### A2 Who writes the rules, and when
NOT ADDRESSED. The accept rule is the paper's own contribution; its level alpha and bet lambda are set by a user or designer. Nothing says who writes rules for the agent, whether they precede it, whether builders are bound, or how the governed could change them.
SEARCH: charter | constitution | policy | amend | govern | regist → 0, 0, 0, 0, 1, 2; "govern" is a hit in related work (the generation–verification gap "governs" self-improvement); "regist" hits are the word "unregistered" used as a figure of speech for the greedy agent's untracked trials (pp. 2, 3), not a registry.

### A3 The acceptance or promotion test
YES. A sequential, anytime-valid test: testing-by-betting e-process over McNemar discordant pairs, committing when wealth reaches 1/alpha, with a Ville's-inequality bound on the false-commit probability of each candidate under optional stopping. The guarantee is per decision, explicitly not run-level. Evidence does not carry between attempts: each candidate starts at E = 1 (Algorithm 1); there is no pooled or running wealth across candidates, and the paper says it found an online-FDR variant over-conservative.
QUOTE (p. 4): "Under the null E[2wi − 1] = 0, …"
QUOTE (p. 5): "the probability of ever committing a non-improving candidate …"
QUOTE (p. 5): "because PACE gates each decision independently at α …"

### A4 What is tested
NO. Only the self-proposed edit (candidate against incumbent, on the agent's task accuracy). It does not test the judging harness, the liveness of the process, or any operator act.
QUOTE (p. 1): "each candidate is compared to the incumbent on …"
SEARCH: liveness | intervention | repair | operator | harness | owner → 0, 0, 0, 0, 0, 0; "human" → 1 hit, the phrase "occasional human inspection" in a list of safeguards of other systems (p. 1).

### A5 The evaluator
NO. The evaluator is a fixed, small, reused dev set of n=40 problems; a separate fresh audit pool is used for measurement only. The paper does not consider the dev set or judge changing, or what to do with past results if it did; it names refreshing the holdout each round as a remedy it sets aside.
QUOTE (p. 6): "a small reused dev (n=40) and a fresh …"
QUOTE (p. 4): "Refreshing the holdout every round restores validity but …"
SEARCH: evaluator | judge | replay | harness → 0, 0, 0, 0; "benchmark" → 2 hits (related-work description of other systems; "a second arithmetic benchmark"); "refresh" → 1 hit (the sentence quoted above).

### A6 The human
NOT ADDRESSED. Humans play no role in PACE; alpha is a "user-set" level. The one mention is as an existing safeguard in other systems.
SEARCH: human | operator | owner | oversight | veto | approv | ratif | intervention → 1, 0, 0, 0, 0, 0, 0, 0; the one "human" hit is "occasional human inspection" (p. 1), described as a lightweight safeguard that is not the operative unattended rule.

### A7 Pre-registration
PARTLY. For each decision the stopping threshold 1/alpha is fixed before the evidence is gathered, as part of the test's definition, and alpha and lambda are stated defaults. Nothing is sealed, hashed or signed, and the experiments themselves are not pre-registered. The paper uses the word "unregistered" only as a metaphor for greedy's unaccounted tests.
QUOTE (p. 4): "We use α = 0.05, λ = 0.5, …"
QUOTE (p. 2): "A self-evolving agent with a greedy acceptor thus …"

### A8 Scored claims
NOT ADDRESSED. No party forecasts anything or is scored or staked. "Betting" is the device by which the e-process is built (a fictional wager on discordant pairs), not claims made by parties.
SEARCH: forecast | brier | scoring rule | log loss | logarithmic | stake → 0, 0, 0, 0, 0, 0; "probabilit" → 9 hits (probability of a false commit, of pair outcomes); "calibrat" → 1 hit ("a calibrated threshold", p. 2); "bet" → 16 hits, all the testing-by-betting device or the word "between"/"better".

### A9 Independent or diverse checking
PARTLY. Greedy, a fixed-n paired test, an online-FDR variant and PACE are compared as accept rules, and an audit pool at temperature 0 gives a second measurement of each commit that the gate never sees. The gate itself is a single test, the evidence uses one model family and one proposer, and no independence of errors is measured or assumed.
QUOTE (p. 6): "For every decision we audit the change on …"
QUOTE (p. 9): "Evidence uses one model family and one proposer, …"

### A10 What was evaluated
Frozen Qwen2.5-Instruct 0.5B, 1.5B and 3B steered by an editable system prompt; a separate LLM proposer suggests one prompt edit per round; tasks GSM8K (main), SVAMP and ARC-Challenge. Dev n=40 (reused), audit n=120. Controlled regime (1.5B, 3B) averaged over 5 seeds in the main table; stochastic regime (temperature 0.7; 0.5B, 1.5B, 3B) 3 seeds; sensitivity and other tasks 3 seeds; errors are SD across seeds. False commit is defined by an audit-estimated accuracy change of at most zero, harmful if below zero; these are retrospective, not the prospective alpha bound. Reported against its favour: PACE gives up recall at a weaker signal; the 3B accuracy margin is within seed noise; the weakest model has no real gain available; PACE shows 33% false commits in two stochastic cells on a near-empty denominator; no run of a third-party system (DSPy, ADAS).
QUOTE (p. 6): "We use disjoint splits: a small reused dev …"
QUOTE (p. 6): "neither is a full agent-system deployment, which we …"
QUOTE (p. 6): "(the +0.20 gap is within seed noise at …"

## Closest to jack, and where it differs
(My reading.) This work anticipates the core of jack's promotion test in plain terms: a test-martingale wealth process, built by testing-by-betting, that must reach 1/alpha (here alpha = 0.05, so 20) before a change is accepted, with the false-acceptance bound from Ville's inequality that holds under optional stopping. If jack's table treats "e-process/test martingale reaching 1/alpha as an acceptance rule" as new, this paper (v1, 6 Jun 2026) already does it for self-modification commits. The difference the text supports: PACE restarts wealth at 1 for every candidate and says the guarantee is per decision, not per run; its bet is on paired accuracy of a candidate against an incumbent, not on forecast quality or work completed without repair. It has no log, no law before the agent, no human, no pre-registered window, no scored claims, no evaluator versioning.

## Anything odd
Author byline printed as "ZayxShawn" against the citation "Shawn". Internal tension, for the author to read for themselves: the abstract says PACE commits "essentially nothing else (0/5 audit-labelled false commits)" for the controlled regime, but Table 2 (stochastic) shows PACE false share 33% at 0.5B and at 1.5B (small denominator, stated in the caption), and p. 5 says "PACE alone holds 0% false at a near-constant …", whereas Table 4 as printed has only Greedy and PACE columns (the fixed-n and FDR results for the sweep are given only in prose, in section 5.3, for the FDR case). Seed counts differ: p. 6 says "All numbers are averages over 5 seeds", Table 2, Table 4 and Table 5 say 3. No text addressed to an AI reader or reviewer was found. The text does not break off; 12 pages present, the last carrying Tables 4 and 5.
