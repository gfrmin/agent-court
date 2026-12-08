# tomasev2026

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Intelligent AI Delegation
Authors (in the order printed): Nenad Tomašev, Matija Franklin and Simon Osindero (all 1 Google DeepMind)
Venue / identifier / version / date, as printed: arXiv:2602.11865v1 [cs.AI] 12 Feb 2026; page header "2026-02-12"; "© 2026 Google. All rights reserved"; corresponding author nenadt@google.com. Keywords: AI, agents, LLM, delegation, multi-agent, safety.
Pages in the copy: 42
Differs from the citation in SOURCE or in my instructions: no difference found (cited as Tomašev, Franklin & Osindero (2026), arXiv:2602.11865; SOURCE gives arXiv:2602.11865). The title was not given to me; it is "Intelligent AI Delegation" as printed.

## Coverage
Lines of paper.txt read, in order: 1–2250, then 2251–3137 skimmed (see next line); the body text ends at line 2050 (page 28) and the reference list begins at line 2052. The last line (3137) was seen.
Skimmed and not read closely: the reference list only (lines 2052–3137, pages 28–42). I read the first part of it (to line 2250) and the last 40 lines, and grepped the rest for appendix headings, acknowledgements and addressed-to-reader text (none found). There is no appendix.

## Summary
A conceptual framework paper from Google DeepMind. It defines "intelligent delegation" as task allocation that also transfers authority, responsibility and accountability, and proposes a framework with five requirements (dynamic assessment, adaptive execution, structural transparency, scalable market coordination, systemic resilience) realised through nine protocol areas: task decomposition, assignment, multi-objective optimisation, adaptive coordination, monitoring, trust and reputation, permission handling, verifiable task completion, and security. It adds an ethics section and maps the requirements onto MCP, A2A, AP2 and UCP, with sketched protocol extensions. It reports no experiments, data or formal results.

## Main results
(The work presents design elements and a taxonomy; there are no theorems or empirical results.)
1. Definition of intelligent delegation as a sequence of decisions that carries authority, responsibility and accountability.
QUOTE (p. 2): "We define intelligent delegation as a sequence of …"
2. A five-requirement framework, mapped to technical protocols in its Table 1.
QUOTE (p. 8): "we propose a comprehensive framework for intelligent delegation …"
3. Contract-first decomposition: a sub-task is delegated only if its output can be verified precisely, else it is decomposed further.
QUOTE (p. 9): "To promote safety, the framework incorporates “contract-first decomposition” …"
4. Task assignment through decentralised market bids and bidirectional smart contracts that pair requirements with verification mechanisms and automated penalties.
QUOTE (p. 10): "The contract must pair performance requirements with specific …"
QUOTE (p. 10): "Crucially, these contracts must be bidirectional: they should …"
5. Adaptive coordination: external and internal triggers start a response cycle; the response is governed by reversibility.
QUOTE (p. 13): "Reversible sub-task failures may trigger automatic re-delegation, whereas …"
6. A monitoring taxonomy on five axes (target, observability, transparency, privacy, topology), with transitive accountability through signed attestations along delegation chains.
QUOTE (p. 16): "A more practical model is therefore transitive accountability …"
7. Trust and reputation as the delegator's private threshold and the public verifiable history; three implementations (immutable ledger, web of trust, behavioural metrics); reputation governs graduated authority.
QUOTE (p. 16): "The most direct approach is encoding it in …"
QUOTE (p. 17): "low-trust agents facing strict constraints, such as transaction …"
8. Permission handling: just-in-time, risk-adaptive permissions; privilege attenuation down delegation chains; automated revocation; policy-as-code.
QUOTE (p. 18): "privilege attenuation. When an agent sub-delegates a task, …"
9. Verifiable task completion: four verification routes and an optimistic dispute model with escrow bonds and adjudication panels.
QUOTE (p. 19): "Verification mechanisms within the framework can be broadly …"
QUOTE (p. 20): "The workflow follows an optimistic model: the task …"
10. A threat taxonomy (malicious delegatee, malicious delegator, ecosystem-level threats incl. collusion and cognitive monoculture) and a defence-in-depth outline.
QUOTE (p. 20): "Verification Subversion: Delegatee utilizes prompt injection or another …"
11. Ethical delegation: meaningful human control, accountability in long chains ("liability firebreaks"), de-skilling.
QUOTE (p. 23): "the system must maintain immutable provenance, ensuring that …"
12. Protocol analysis: MCP, A2A, AP2 and UCP each lack parts of the framework; sketched extensions (verification_policy, monitoring stream, RFQ and bid objects, Delegation Capability Tokens).
QUOTE (p. 26): "A2A has beeen primarily designed for coordination, rather …"

## Axes

### A1 Record
PARTLY. The framework keeps a log of delegated work, but as a market reputation ledger and a signed-credential trail, not as the source of the rules in force; no append-only or hash-chain structure is specified for the framework's own log, and "immutable" is by blockchain.
QUOTE (p. 16): "The most direct approach is encoding it in …"
QUOTE (p. 23): "the system must maintain immutable provenance, ensuring that …"
QUOTE (p. 21): "Each agent and human participant should possess a …"
SEARCH (for the part not found, rules derived from the log): append | hash-chain | rules in force | derived from the log → append 0 hits; "hash" 2 hits (the circuit_hash field of a proof-protocol example, and the surname Hashimoto in a reference), neither a hash-chain of entries. "Ledger" (3 hits) is the reputation ledger of Table 3.

### A2 Who writes the rules, and when
PARTLY. Rules are per-task contracts and permissions written by the delegator (or by a governance layer or institution), negotiated with the delegatee before execution; the work does not say that the builders of the agents are bound first, and rule changes by those governed are limited to renegotiation clauses.
QUOTE (p. 10): "Provisions must include compensation terms for task cancellation …"
QUOTE (p. 18): "allowing organisations to audit, version, and mathematically verify …"
QUOTE (p. 23): "Governance layers must therefore enforce safety floors: mandatory …"
SEARCH: charter | constitution | amend → 0 hits each; "\blaw" 5 hits (a profession example, and reference titles); the earlier substring count of 8 included words such as "allow"; none is about amending rules.

### A3 The acceptance or promotion test
NO. Acceptance of a delegated task is by verification against a pre-agreed specification (direct inspection, third-party audit, proofs, or consensus game), with an optimistic challenge window; there is no statistical or sequential test and no error guarantee over a run or family. Reputation is updated from outcomes and may be retroactively corrected, which is evidence carried forward but not a test.
QUOTE (p. 20): "The workflow follows an optimistic model: the task …"
QUOTE (p. 19): "Once a delegator marks the sub-task as verified, …"
SEARCH: e-value | martingale | anytime | hypothesis test | confidence interval | confidence sequence | p-value | alpha | statistical → 0 hits for all; "sequential" 2 hits (parallel versus sequential execution; "consequential"); "significan" 11 hits (all "significant" in the ordinary sense).

### A4 What is tested
PARTLY. What is checked is each delegatee's task output and process, and also the monitoring done by intermediate delegators (the delegator checks that a sub-delegator verified its own sub-delegatee); human overseers' attention is discussed as a risk (alarm fatigue, rubber-stamping), but the human's repairs are not counted as evidence against the system, and liveness of the process is not measured.
QUOTE (p. 19): "Responsibility in delegation chains is transitive and follows …"
QUOTE (p. 22): "Intelligent Delegation frameworks may therefore need to incorporate …"
SEARCH (for the part not found, operator repairs and liveness): liveness | repair | override → 0, 0, 1 hits; the one "overrides" is about an agent accepting valid human overrides (p. 24), with no count or price. "intervention" 6 hits are about human intervention in tasks, not scored.

### A5 The evaluator
PARTLY. Verifiers are chosen per contract (the delegator, a third-party auditor, a panel, proofs); the work names the evaluator as an attack surface but does not say how an evaluator may be changed or what happens to past verdicts when it is.
QUOTE (p. 19): "verification can be outsourced to a trusted third …"
QUOTE (p. 20): "Verification Subversion: Delegatee utilizes prompt injection or another …"
SEARCH (for the part not found, evaluator change and past results): re-evaluat | replay | evaluator → 1, 0, 1 hits; the single "re-evaluat" hit is about re-optimising allocation, the single "evaluator" hit is a reference title.

### A6 The human
YES. Humans appear as delegators, delegatees and overseers; approval, escalation and consent are required for high-stakes steps, humans may withdraw consent, and the work warns against rubber-stamping and a "moral crumple zone". Human acts are signed and attributable in the provenance and credential trail, but are not counted against a layer or priced, apart from "exit penalties" in agreement terms.
QUOTE (p. 22): "Users should retain oversight and the right to …"
QUOTE (p. 22): "in which human experts lack meaningful control over …"
QUOTE (p. 13): "Reversible sub-task failures may trigger automatic re-delegation, whereas …"

### A7 Pre-registration
PARTLY. The success criteria and verification evidence must be fixed before delegation (contract-first decomposition; a pre-execution handshake), and contracts are signed; nothing is said about sealing or hashing criteria before an outcome, or about a pre-registered trial.
QUOTE (p. 9): "To promote safety, the framework incorporates “contract-first decomposition” …"
QUOTE (p. 27): "A pre-execution handshake would enable the delegator to …"
SEARCH (for sealing): pre-register | preregist | sealed | committed hash → 0, 0, 1, 0 hits; the "sealed" hit is "a sealed unit" for black-box monitoring. "hash" appears only as the circuit_hash field of a proof-protocol example (and in a reference surname).

### A8 Scored claims
PARTLY. Parties stake funds (escrow, reputation bonds, stake-on-bid) on task completion, and reputation is computed from outcomes; there are no probabilistic forecasts and no proper scoring rule.
QUOTE (p. 20): "To operationalise trust via cryptoeconomic security, the delegatee …"
QUOTE (p. 9): "obtain concrete estimates for the success rate, cost, …"
SEARCH (for scoring): scoring rule | Brier | log loss | logarithmic | forecast | prediction market → 0 hits each; "calibrat" 14 hits, all about trust calibration or model overconfidence, not scoring.

### A9 Independent or diverse checking
PARTLY. The work names cognitive monoculture and correlated failure as a systemic risk and proposes a multi-agent verification game where several agents vote; it neither measures nor assumes independence of checker errors, and reports no findings.
QUOTE (p. 8): "Insufficient diversity in delegation targets increases the correlation …"
QUOTE (p. 19): "Several agents may play a verification game (Teutsch …"
SEARCH (for measured independence): independen | ensemble | different model famil | error correlation → 0, 0, 0, 0 hits; "correlat" 2 hits (the quote above, and "often correlated" about task complexity).

### A10 What was evaluated
NOT ADDRESSED. A conceptual framework; nothing was run, no results or negative results are reported.
SEARCH: experiment | we ran | we evaluate | we tested | user study | pilot | implementation results → 0 hits each; "empirical" 1 hit is a reference title; "results" 5 hits are ordinary prose; "simulat" 1 hit is the delegatee simulating a verification step; "dataset" 4 hits are about delegated tasks or privacy.

## Closest to jack, and where it differs
(My reading.) Nearest are three pieces: a tamper-resistant ledger of task outcomes and signed credentials that feeds reputation and gates authority (graduated authority, automated revocation, retroactive reputation correction after late error discovery); contract-first decomposition, which fixes the verification criteria before work starts; and policy-as-code that can be audited and versioned. jack differs in what the log is for: here it records history for reputation, with the rules written per contract elsewhere, while in jack the log is the source of the law. There is no statistical promotion test with carried-over wealth, no scored forecasts, no measurement of the human's repairs, and no replay requirement for the evaluator. Nothing in the text anticipates jack's central mechanisms.

## Anything odd
None. No text addressed to an AI reader. Text layer is two-column and in places interleaves columns (for example the opening of page 1 and footnote placement); Figure 1 and Figure 2 appear as captions only.
