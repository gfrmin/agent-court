# artikis2012

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: A Formal Specification of Dynamic Protocols for Open Agent Systems
Authors (in the order printed): Alexander Artikis (Institute of Informatics & Telecommunications, NCSR "Demokritos", Athens)
Venue / identifier / version / date, as printed: "Noname manuscript No. (will be inserted by the editor)"; "arXiv:1005.4815v1 [cs.MA] 26 May 2010"
Pages in the copy: 34
Differs from the citation in SOURCE or in my instructions: Yes. The citation is "Dynamic specification of open agent systems", Journal of Logic and Computation 22(6):1301-1334 (2012). This copy is NOT the journal article: it is the arXiv preprint 1005.4815v1 of 26 May 2010, a manuscript with no journal marking, under another title ("A Formal Specification of Dynamic Protocols for Open Agent Systems"). Its text cites the 2009 TOCL paper as forthcoming ("10(1), 2009").

## Coverage
Lines of paper.txt read, in order: 1-560, 561-1120, 1121-1630 (last line, end of reference list on page 34)
Skimmed and not read closely: reference list only (pages 30-34, lines about 1437-1630). The C+ definitions (Sections 2.1-2.3) are the same material as in the 2009 report and were read for definitions only.

## Summary
Extends the author's static C+ specifications of norm-governed open agent systems with run-time modification of the specification by the member agents. An object protocol (a chaired floor-control protocol) is run at level 0. Agents may start meta protocols (voting) to change a protocol's "specification point", a choice of values for designated Degrees of Freedom; a meta-meta level can change the voting rules; the top level cannot be changed. A "transition protocol" fixes who may propose, second and object. Proposals are limited by a metric-space distance from the current point and by expected system utility. The specification is run in C+ on the Causal Calculator. One resource-sharing example gives three proved properties and one run of 58 time points.

## Main results
Design: a k-level infrastructure of object, meta and transition protocols; the specification is core rules plus Degrees of Freedom; a "specification point" fixes one value of each DoF.
- QUOTE (p. 13): "A protocol specification consists of the ‘core’ rules …"
- QUOTE (p. 16): "Our infrastructure allows for the modification of the …"
Transition protocol: a subject with the institutional power proposes; if seconded and not objected to the change is accepted directly; if objected to, argumentation and a vote follow.
- QUOTE (p. 16): "If the proposal is seconded, and there is …"
Constraints on change: a proposal is permitted only if the proposed point is within a threshold distance of the actual point, and (rules 18-20) its expected system utility passes a threshold or beats the current point's.
- QUOTE (p. 19): "We constrain the process of specification point change …"
Effect of a carried vote: declaring the motion carried changes the actual specification point of the level below (rule 16, Property 6.3 by CCALC query).
- QUOTE (p. 25): "Property 6.3 Exercising the power to declare the …"
Run: one run with 1 chair and 6 subjects; two successful changes (level 1 voting rule from 75% to simple majority, then level 0 best-candidate rule to random); a proposal that was forbidden led to a sanction.
- QUOTE (p. 27): "Consequently, sub5 is sanctioned for performing a forbidden …"

## Axes

### A1 Record
PARTLY. The rules in force are a fluent (actual_sp) changed only by a declared vote outcome, and current powers, permissions and obligations are computed at run time from a narrative of events. So the rules in force at a time are a function of the event history. But the set of possible rules is fixed at design time (only the choice among predefined specification points changes), and there is no append-only, signed or hashed log.
- QUOTE (p. 18): "Exercising the power to declare the motion carried …"
- QUOTE (p. 25): "allows us to calculate, at run-time, the agents’ …"
- QUOTE (p. 2): "specifications that are developed at design-time but may …"
- SEARCH (for integrity): hash | tamper | append-only | immutable | ledger | blockchain | audit | signed → 0 hits; "signed" and "signature" match only "designed" and the C+ "action signature".

### A2 Who writes the rules, and when
(a) PARTLY. The specification, including the DoF values and the transition and voting protocols, is developed at design time, before the run. The text does not say who the designers are, and does not say agents join after it is in force, but the specification exists at design time and agents change it only while running.
- QUOTE (p. 2): "specifications that are developed at design-time but may …"
- QUOTE (p. 17): "Assuming that a protocol’s specification points are known …"
(b) NOT ADDRESSED as asked. The designers of the system are mentioned once, as those who may add constraints on modification; nothing says they are bound by the rules. Roles inside the institution are bound: the chair is sanctioned for a forbidden assignment. "Institutional agents" representing the institution may, in some systems, raise a threshold or directly modify the specification; nothing says they are bound by the specification.
- QUOTE (p. 21): "The designers of a system may further constrain …"
- QUOTE (p. 20): "In some systems, designated agents, such as ‘institutional …"
- QUOTE (p. 28): "This does not exclude the possibility, however, that, …"
- SEARCH: bound by | builders | operator | owner | administrator | platform → 0 hits in the relevant sense ("owner" occurs once, as an example of an institutional fact, p. 8).
(c) YES. The governed change the rules, by a defined procedure: propose (needs power and permission), second, object, argue, vote, declare. Voting rights go to subjects not sanctioned. Whether the change binds only forward is not stated as a principle; the specification point is a persisting fluent, so a change takes effect from the next state. Whether effects of a deactivated rule produced earlier are removed is left to the application and is not specified.
- QUOTE (p. 18): "Furthermore, the agents occupying the role of voter, …"
- QUOTE (p. 18): "Exercising the power to declare the motion carried …"
- QUOTE (p. 28): "Governatori at al. have formalised norm change operations …"
- SEARCH: retroactive | backdate | only forward | prospective | from now on | ratif → 0 hits; the question of past effects is deferred ("A discussion about specification change operations is presented …", p. 19, but the last section only cites other work).

### A3 The acceptance or promotion test
PARTLY. Acceptance of a rule change is by vote with a standing rule (for example 75% or simple majority), after the proposal passes distance and expected-utility conditions. It is not a statistical test, has no error guarantee, and no evidence carries over between attempts.
- QUOTE (p. 15): "a chair counting the votes and declaring the …"
- SEARCH: martingale | e-value | e-process | sequential test | hypothesis | p-value | statistical | error rate → 0 hits.

### A4 What is tested
PARTLY. What is tested is a proposed change to the institution's own rules: its distance from the actual point, its expected system utility, and design-time properties (for example that it is not inconsistent). Proposers who break the rule are sanctioned and lose the vote. No human operator and no liveness of work is measured.
- QUOTE (p. 17): "we may determine at design-time, with the use …"
- SEARCH: liveness | operator | repair | intervention | human | owner → 0 hits in this sense.

### A5 The evaluator
PARTLY. The judge of proposals (distance metric, expected-utility function, thresholds) is part of the specification; the thresholds can be changed at run time by institutional agents or by a procedure like that for specification points. The text does not say what happens to earlier verdicts if they are changed, and does not require replay.
- QUOTE (p. 20): "In other systems, changing the value of threshold …"
- QUOTE (p. 23): "Apart from the desired point, the threshold concerning …"
- SEARCH: replay | reproduce | past verdicts | re-evaluate | earlier decisions → 0 hits.

### A6 The human
NOT ADDRESSED. All actors are software agents; "humans" are not modelled, and nothing is logged, counted or priced for a human.
- SEARCH: human | owner | approve | veto | ratify | oversee | administrator → 1 hit for "owner" (p. 8, example of an institutional fact); none for the others.

### A7 Pre-registration
NOT ADDRESSED. Conditions for permitted proposals are written into the specification and the safe specification points are fixed before a run, but this is a rule for proposals, not criteria for a trial stated before its outcome, and nothing is hashed or sealed.
- SEARCH: pre-register | preregist | pre-specif | sealed | hash | in advance | a priori → 0 hits.

### A8 Scored claims
NOT ADDRESSED. Expected system utility is a fluent given by simple rules, not a probabilistic claim by an agent, and nothing is scored.
- SEARCH: forecast | probability | Brier | scoring | proper scoring rule | stake → 1 hit for "probability" in a bibliographic context is absent; "probabilit" occurs once, in the first sentence of the introduction ("high probability of non-conformance", p. 1); "bet" and "stake" only inside other words.

### A9 Independent or diverse checking
NOT ADDRESSED. One formalism (C+ with CCALC) is used. The Event Calculus version is mentioned in passing and not compared for errors.
- SEARCH: independent | diverse | diversity | cross-check | second implementation → 0 hits; the one relevant sentence is "We have also used versions of the Event …" (p. 30).

### A10 What was evaluated
One resource-sharing example with 7 agents. Three properties proved by CCALC query (6.1 to 6.3) and one run of 58 time points; parameters (thresholds, metric weights) were chosen arbitrarily. No scale tests. Negative remark: CCALC can be inefficient for large transition systems; no numbers.
- QUOTE (p. 24): "Arbitrary values were chosen for the threshold distance …"
- QUOTE (p. 30): "Ccalc, however, can become inefficient when considering action …"

## Closest to jack, and where it differs
(My reading.) Nearest is a self-amending rule system with a defined procedure and a power-checked proposal: rules change only through a declared vote outcome, change is limited to a small, pre-set area, the top level is unamendable, and changes to the rules for changing rules are possible (levels 1 and 2). It also computes current norms from an event narrative. This does anticipate "the law changes by a procedure defined inside …". It differs on: no signed log, no promotion test (a vote, not evidence), evaluator not replayed, and the paper does not say the builders or institutional agents are bound by the rules. Retroactivity is left open.

## Anything odd
No text addressed to an AI reader. Mismatch: the copy is the 2010 arXiv preprint under a different title, not the 2012 journal article. The text points to "the last section" for a discussion of specification change operations (p. 19), and that section mostly reviews other work. In the Property 6.3 text, the sentence about "level PL" and "level n-1" mixes the two indices; I report it as printed.
