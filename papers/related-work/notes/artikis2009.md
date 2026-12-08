# artikis2009

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Specifying Norm-Governed Computational Societies
Authors (in the order printed): Alexander Artikis, Marek Sergot and Jeremy Pitt (Imperial College London, SW7 2BZ, UK)
Venue / identifier / version / date, as printed: no venue, report number or date is printed in the text layer; the running head on later pages reads "Alexander Artikis et al." and the page 35 acknowledgement says "This paper is an updated and extended version of [Artikis et al. 2002; Artikis et al. 2003b]". SOURCE gives it as Imperial College Department of Computing technical report DTR06-5 (2006).
Pages in the copy: 39
Differs from the citation in SOURCE or in my instructions: Yes. The citation is the journal article (ACM Transactions on Computational Logic 10(1):1-42, 2009). This copy is NOT the journal article: it is the open earlier version, Imperial College technical report DTR06-5 (2006), per SOURCE. Nothing in the text layer states this; the TOCL pagination, volume and 2009 date do not appear in it.

## Coverage
Lines of paper.txt read, in order: 1-600, 601-1200, 1201-1750, 1751-2285 (the last line, the end of the reference list on page 39)
Skimmed and not read closely: reference list only (pages 35-39, lines about 2080-2285). Section 3 and Section 4.2 (C+ definitions, CCALC internals) and the EC axioms (Section 7-8) were read for what they define but not checked line by line.

## Summary
A framework for the executable specification of "open agent societies" seen as normative systems from an external perspective. Social constraints have four levels: physical capability, institutionalised power (with "valid" actions), permission/prohibition/obligation, and sanctions. They are written in the action languages C+ (run on the Causal Calculator, CCALC) and the Event Calculus (run on the Society Visualiser). One worked case study, a contract-net protocol with a cartographer and explorers, gives five CCALC queries (prediction, planning, postdiction), a 4-agent CCALC run and an 11-step EC run. The discussion compares the two languages and says CCALC is too slow for run-time use. Specifications are fixed at design time and do not change during a run.

## Main results
Framework: social constraints split into capability, institutional power, permission/obligation and sanction levels; social state = powers, permissions, obligations, sanctions per member.
- QUOTE (p. 5): "Accordingly, we present a four-level specification of the …"
Valid actions: an action is valid iff the agent had the institutional power to perform it at that time; invalid acts have no institutional effect.
- QUOTE (p. 6): "We say that an action is valid at …"
Execution: a social state is computed from an initial social state plus a narrative of timestamped events (prediction queries).
- QUOTE (p. 14): "a narrative, that is, a description of temporally-sorted …"
CNP case study in C+: two propositions about D_CNP proved by hand (no state with power but no permission; no obligation to report without an award), each confirmed by a CCALC planning query that found no solution within 22 transitions.
- QUOTE (p. 22): "Proposition 1. The transition system defined by D …"
- QUOTE (p. 23): "CCALC finds no solution within twenty-two transitions. In …"
Efficiency finding (negative): CCALC is judged not practical for run-time services; the EC implementation in Prolog was fast enough and scaled better. No timings are printed in this copy; they are referred to other works.
- QUOTE (p. 33): "the time required for the computation of queries …"
- QUOTE (p. 33): "SV scaled better than CCALC, for example, when …"

## Axes

### A1 Record
PARTLY. The social state (powers, permissions, obligations, sanctions) is computed from an initial state and a narrative of timestamped external events, so the normative state is a function of the event history. But the narrative is an input to a reasoner, not an append-only signed log, and the rules themselves are fixed elsewhere and are not derived from or changed by the narrative.
- QUOTE (p. 14): "The outcome of a prediction query (if any) …"
- QUOTE (p. 4): "Furthermore, we assume that the specification of social …"
- SEARCH: hash | signature (the word, not "design") | append-only | tamper | immutable | ledger | blockchain | audit → 0 hits for hash, append-only, tamper, immutable, ledger, blockchain, audit; "signed" hits are only "designed/designated"; the "narrative" is a query input, with no integrity property.

### A2 Who writes the rules, and when
PARTLY on (a), NOT ADDRESSED on (b), NO on (c).
(a) The specification is written at design time, before the run, and agents obtain roles before entering. The text does not say who writes it beyond "society designers" and does not call it law enacted before the agents exist.
- QUOTE (p. 4): "These are specified at the design stage of …"
- QUOTE (p. 8): "Agents usually participate in a role-assignment protocol before …"
(b) The norms bind the member agents in their roles (e.g. the cartographer and explorers are sanctioned for non-compliance). The society designers and agent designers appear only as users of the specification (they prove properties, view social states through the GUI); nothing says they or an institution's officials are bound by it. The institution is treated as a grouping within a society and the paper assumes a single one.
- QUOTE (p. 32): "At design-time, society designers may wish to prove …"
- QUOTE (p. 5): "For simplicity, in this paper we assume that …"
- SEARCH: bound | binds | designers are subject | builders | operators | administrator → 0 hits for bound/binds/builders/operators/administrator in the relevant sense; "designers" 6 hits, all designers as users or provers of the specification, none bound by it.
(c) The governed cannot change the rules in this version. The paper says the relaxation of this assumption is left to a separate paper.
- QUOTE (p. 5): "The relaxation of the single-institution and single-society assumptions, …"
- SEARCH: amend | rule change | modify the rules | retroactiv | only forward → 0 hits in this sense; the only rule-change statement is the assumption of no change at run time (p. 4).

### A3 The acceptance or promotion test
NOT ADDRESSED. No acceptance of a version, change or stage is decided; the specification is fixed and properties of it are checked by CCALC query at design time.
- SEARCH: statistic | hypothesis | martingale | e-value | sequential | significance | p-value | confidence → 0 hits (1 hit for "significance" in "facts of special significance", p. 5); no test decides acceptance of anything.

### A4 What is tested
NOT ADDRESSED. What is checked is the specification's own properties (consistency of permission and obligation, obligation always leads to sanction); no agent edits, harness, liveness of a process or human operator is measured.
- SEARCH: liveness | operator | repair | intervention | owner → 0 hits (owner only in "ownership and representation relations", p. 4); the design-time properties named on p. 32 are: "the consistency of a protocol specification (no agent …", i.e. properties of the rules.

### A5 The evaluator
NOT ADDRESSED. No evaluator, benchmark or judge in the sense asked; CCALC and the Society Visualiser are the executing tools and the paper does not discuss changing them or re-checking past results.
- SEARCH: evaluator | benchmark | judge | replay | past results → 0 hits in this sense ("evaluate" occurs only for the authors' own assessment of the two action languages).

### A6 The human
NOT ADDRESSED. No human acts in the institution; humans appear only as designers who inspect social states.
- SEARCH: human | owner | approve | veto | ratify | oversee → 1 hit for "human" ("human societies", p. 3, an analogy); no human acts are logged, counted or priced.

### A7 Pre-registration
NOT ADDRESSED. No trial criteria are stated before an outcome.
- SEARCH: pre-register | preregist | before the trial | criteria | hash | seal → 0 hits for pre-register/seal/hash; "in advance" appears 2 times and refers to prediction of behaviour and pre-compilation, not criteria.

### A8 Scored claims
NOT ADDRESSED. No probabilistic forecasts and no scoring rule or stake.
- SEARCH: forecast | probability | Brier | scoring | proper scoring rule | stake → 1 hit for "probability" ("high probability of non-conformance", p. 1); the "bet" and "stake" substrings occur only inside other words ("better", "between"). Sanctions here are recorded flags, not stakes: "sanctions are just recorded ... There is no …" (p. 21)

### A9 Independent or diverse checking
PARTLY. The same specification is written twice, in C+ (run by CCALC) and in the Event Calculus (run by the Society Visualiser), and the paper compares them on expressiveness and speed. It does not claim or measure independence of their errors, and says the equivalence of the two is unproved.
- QUOTE (p. 8): "We provide two alternative accounts of the presented …"
- QUOTE (p. 34): "Intuitively, there is a close similarity between these …"
- SEARCH: independent errors | diverse | diversity | cross-check | agreement → 0 hits in this sense ("independent" appears only in "domain-independent" EC axioms).

### A10 What was evaluated
One contract-net example, not a benchmark. Six numbered queries (five CCALC, one SV) over a 4-agent protocol with one task and at most two rounds; the longest path is 22 transitions; one EC run of 11 time points with 4 agents. Two propositions are proved by hand. The negative finding (CCALC too slow for run time) is reported without timings in this copy; scaling to many agents was not tested.
- QUOTE (p. 32): "we have not determined in any systematic fashion …"
- QUOTE (p. 22): "The tested version of the CNP has four …"

## Closest to jack, and where it differs
(My reading.) Nearest is the idea that whether an act has institutional effect is a function of a state computed from earlier events: a "valid" action is one performed with the power the state gives, and invalid acts are ignored. That resembles admissibility depending on the law folded from earlier entries. The difference: here the rules are a fixed design-time specification and only the state evolves; there is no log with integrity properties, no amendment, no test, and the designers and owners are not bound. Where jack says the rules were in force before any agent, this paper agrees only in that the specification is written at design time. It does not say the builders are bound. It does not anticipate jack's amendment, bets or promotion test.

## Anything odd
No text addressed to an AI reader. The copy is the 2006 technical report, not the 2009 journal article (see "Differs"). The acknowledgement says it is an updated version of two earlier conference papers. The copy refers to a "separate paper" for run-time change of the specification and for roles; those are not here.
