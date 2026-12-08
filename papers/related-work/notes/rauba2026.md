# rauba2026

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Multi-Agent Systems Should be Treated as Principal-Agent Problems (running head: "Multi-agent systems should be treated as principal-agent problems")
Authors (in the order printed): Paulius Rauba (*, 1), Simonas Cepenas (*, 2), Mihaela van der Schaar (1). "* Equal contribution"; 1 University of Cambridge, 2 ISM University of Management and Economics.
Venue / identifier / version / date, as printed: arXiv:2601.23211v1 [cs.MA] 30 Jan 2026. The text calls itself a position paper ("Position. We should treat multi-agent systems ... as principal-agent problems"); it has an Impact Statement; no venue is named in the text layer.
Pages in the copy: 12 (page 12 carries only its page number; the text ends on page 11)
Differs from the citation in SOURCE or in my instructions: no difference found (cited as Rauba, Cepenas & van der Schaar (2026), arXiv:2601.23211; SOURCE gives arXiv:2601.23211). The title was not given to me; it is as printed above.

## Coverage
Lines of paper.txt read, in order: 1–1121 (the whole file; line 1121 is the last).
Skimmed and not read closely: the reference list (lines ~829–1115, pages 9–11), which I read through but did not check against the text. The text layer is two-column and interleaves columns on page 1 (abstract and introduction) and elsewhere, so some sentences are broken by a neighbouring column; I read them in the order the paper evidently intends.

## Summary
A short position paper. It argues that delegated multi-agent systems built from language-model agents should be modelled as principal-agent problems, because they have information asymmetry (private context, unobservable policies, selectively revealed reasoning traces, costly monitoring) and possibly misaligned goals. It uses scheming as a case study, mapping "covert subversion" to moral hazard and "deferred subversion" to adverse selection, illustrates moral hazard with a toy goldmine wage example, and calls for a mechanism-design research agenda (choice rules made of a decision rule and a transfer rule; audit, reputation, scoring and prediction-market mechanisms). It reports no experiments of its own and proposes no concrete mechanism.

## Main results
(A position paper: the contributions are arguments and a research agenda, no theorems and no new empirical data.)
1. The position: treat delegated multi-agent systems as principal-agent problems.
QUOTE (p. 2): "We argue that if these two properties are …"
2. Three sources of information asymmetry in such systems.
QUOTE (p. 5): "Second, the principal cannot observe black-box agent policies."
QUOTE (p. 5): "Third, the reasoning traces of agents are selectively …"
3. Premises and conclusion: P1 task-specific information, P2 costly full observability, so C1 unobserved task-specific information exists.
QUOTE (p. 6): "Costly full observability. Making the principal fully informed …"
4. Scheming defined within the framework, and split into moral hazard and adverse selection.
QUOTE (p. 7): "Scheming is any deliberate withholding, distortion, or strategic …"
QUOTE (p. 7): "Scheming as moral hazard is a situation when …"
5. A claim that, given a goal conflict, private information and awareness of oversight, scheming is a rational response to imperfect monitoring.
QUOTE (p. 7): "then scheming is a rational response to imperfect …"
6. A worked toy example (goldmine, Figure 1, Sec. 2.3): effort unobserved; a fixed wage leads to shirking; a performance-based contract with a wage of 100 for a good outcome and 0 for a bad one induces high effort. Numbers as printed: the principal's expected utility under the fixed wage is 1000 and under the performance contract about 1433 (the text layer garbles the formula "EU ... (P) = 1000 < EU ... …").
QUOTE (p. 4): "The arrangement with a performance bonus increases expected …"
7. A research agenda for multi-agent mechanism design.
QUOTE (p. 8): "Multi-agent systems ought to have a separate mechanism …"
8. Replies to three objections (rationality assumption; information asymmetry as non-fundamental; no equally functioning mechanisms).
QUOTE (p. 8): "Second, even if information asymmetry were not ontologically …"

## Axes

### A1 Record
NOT ADDRESSED. No log, ledger or record of agent actions is proposed or discussed as part of a mechanism; observability is treated as the principal seeing tool calls, intermediate outputs and reasoning traces.
SEARCH: log | ledger | append | hash | tamper | signed | signature | provenance | record → "log" 0 hits (word-bounded), ledger 0, append 0, hash 0, tamper 0, record 0, provenance 0; "signed|signature|signal" 8 lines, which are the economics sense of "signaling" and "costly signal" (Spence) or the substrings of "designed" and "assigned"; none is a cryptographic signature; "audit" 1 hit, in the agenda question "audit technologies which are triggered by output or …".

### A2 Who writes the rules, and when
PARTLY. The rules of the game are written by a mechanism designer, who is either the human constructing the system or a higher-order agent, and a government-like higher authority is mentioned; the paper does not say the rules exist before the agents do, that the builders are themselves bound by them, or how those governed might change them.
QUOTE (p. 3): "In multi-agent systems, the mechanism designer is either …"
QUOTE (p. 2): "Standard microeconomic theory holds that equilibrium outcomes in …"
SEARCH (for the part not found, amendment and who may change rules): amend | charter | constitution | rule change → "amend" 0, charter 0, constitution 0; "rule-change" appears once on p. 3 as one of the things a designer may do, with no procedure.

### A3 The acceptance or promotion test
NOT ADDRESSED. The paper is about incentives and monitoring, not about a test that accepts a version or stage.
SEARCH: e-value | martingale | sequential | anytime | hypothesis test | confidence | significance | statistical | alpha | threshold → 0 hits for e-value, martingale, sequential, anytime, hypothesis test, significan, statistical, alpha; "decision rule" appears in the mechanism notation (p. 4) as the rule that constrains feasible outcomes, not a statistical test.

### A4 What is tested
NOT ADDRESSED. Nothing is tested; the governed objects are sub-agents' hidden actions and types. The nearest material is the discussion of monitoring cost and the agenda item on audits triggered by anomalies. The operator's repairs, liveness and the evaluating harness are not discussed.
SEARCH: liveness | repair | override | harness | intervention → 0, 0, 0, 0 hits, and "intervention" 2 hits (both "design interventions (mechanisms)", p. 2 and p. 5), not human interventions.

### A5 The evaluator
NOT ADDRESSED. No evaluator, benchmark or judge is described as a component; "evaluation" appears as the setting an agent may detect (scheming) and in "screening and evaluation mechanisms".
SEARCH: evaluator | judge | benchmark | dataset | replay | verifier | re-evaluat → 0 hits each; "evaluat" 5 hits, about evaluation as a setting for scheming and sandbagging or in reference titles.

### A6 The human
PARTLY. A human may be the principal (and the mechanism designer), and the paper argues a human cannot economically monitor everything an agent does; it does not log, count or price the human's acts.
QUOTE (p. 6): "the effective time spent on the monitoring of …"
QUOTE (p. 3): "the mechanism designer is either the human constructing …"
SEARCH (for the part not found, approve, veto, ratify, repair): approv | veto | ratif | repair → 0 hits each.

### A7 Pre-registration
NOT ADDRESSED.
SEARCH: pre-register | preregist | sealed | hash | commit | in advance | before the → 0 for pre-regist, sealed, hash, in advance; "commit" 1 hit, "NOT fully commit to perform delegated tasks" (p. 3), about moral hazard, not committing criteria.

### A8 Scored claims
PARTLY. Only as a named direction: reputation and signalling, credit-like scoring, internal prediction markets and tournament incentives are listed among mechanisms to adapt; none is developed, and no proper scoring rule is mentioned.
QUOTE (p. 8): "internal prediction markets (Wolfers & Zitzewitz, 2004), tournament-style …"
SEARCH (for scoring rules): scoring rule | Brier | log loss | logarithmic | forecast | calibrat → 0 hits each; "prediction market" 2 hits (the agenda item and its reference).

### A9 Independent or diverse checking
NOT ADDRESSED. Aggregation of sub-agents by voting is mentioned in the system definition, but not as checking, and independence of errors is not discussed.
SEARCH: independen | diversity | ensemble | redundan | correlat | different model | majority | vot → "independen" 3 hits (all "independent sub-goals" or "independently of terminal goals", p. 5), "redundan" 1 hit ("make redundant the primary delegation principle", p. 6), "voting" 1 hit (p. 5, aggregation procedure), others 0.

### A10 What was evaluated
NOT ADDRESSED. No experiment was run by the authors. They cite others' evidence on scheming (Meinke et al., Lynch et al., Schoen et al.) and give one toy numerical example.
SEARCH: experiment | we evaluate | we ran | benchmark | dataset | simulation | results → "experiment" 1 hit ("experimental-design limited", p. 6), "empirical" 3 hits (all about cited work), "simulated" 1 hit (about cited work, p. 5), benchmark 0, dataset 0.

## Closest to jack, and where it differs
(My reading.) The nearest thing is the paper's agenda question about audits triggered by anomalies, and its list of reputation, credit-like scoring and prediction-market mechanisms as candidates to adapt; jack's scored forecasts and a layer-by-layer promotion are in the same economic family, but only as a named direction here, with no log, test or scoring rule specified. The paper's framing of the human who builds the system as the mechanism designer who writes the rules is also near jack's owner and charter, but the paper does not say the designer is bound by the rules, and the rules are not folded from a record. It anticipates none of jack's mechanisms. Its substantive point for the book is that monitoring cost, not honesty, is what makes the principal's information incomplete.

## Anything odd
None. No text addressed to an AI reader. The text layer interleaves the two columns on page 1 (abstract and introduction) and the section heading "4.1" is displaced below its text on page 7; the Figure 1 payoff tree is garbled. The Impact Statement and reference list are present; there is no appendix.
