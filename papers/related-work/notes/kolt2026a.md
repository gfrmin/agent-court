# kolt2026a

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Governing AI Agents
Authors (in the order printed): Noam Kolt
Venue / identifier / version / date, as printed: 101 NOTRE DAME L. REV. (forthcoming); running header date "11-Feb-25"; no arXiv identifier printed on the copy (SOURCE gives arXiv:2501.07913)
Pages in the copy: 48
Differs from the citation in SOURCE or in my instructions: the citation given to us is "Notre Dame Law Review 101:335". The copy prints the volume (101) but marks the article "forthcoming" and prints no starting page, so "335" cannot be confirmed from this text. The copy is a February 2025 draft (header "11-Feb-25"), so it may differ from the published version. No difference found in title or author.

## Coverage
Lines of paper.txt read, in order: 1–500, 501–1100, 1101–1700, 1701–2300, 2301–2716 (last line 2716)
Skimmed and not read closely: footnote citations (a large share of the text is bibliographic footnotes; I read their text but did not weigh each reference).

## Summary
A law-review article applying the economic theory of principal-agent problems and the common law of agency to AI agents. It identifies four "evergreen" agency problems in AI agents (information asymmetry, authority, loyalty, delegation), argues that the conventional remedies (incentive design, monitoring, enforcement) fit AI agents poorly, and proposes three governance principles: inclusivity, visibility, liability. Visibility proposals include agent identifiers, real-time monitoring and logging, and external auditor access. No experiments, no system, no data; it is a doctrinal and policy argument. It says it does not examine the direct application of agency law to AI agents or legal personhood.

## Main results
(Conceptual; no empirical results. One line per contribution the work itself names.)

1. Contribution one: agency law and theory identify problems in AI agents.
QUOTE (p. 1): "it uses agency law and theory to identify …"

2. Contribution two: conventional remedies may not work for AI agents.
QUOTE (p. 1): "incentive design, monitoring, and enforcement might not be …"

3. Contribution three: new infrastructure and three governance principles.
QUOTE (p. 1): "new technical and legal infrastructure is needed to …"

4. On monitoring: human oversight alone is inadequate, monitoring identifies problems and does not penalize or prevent them, and AI monitors share the risks of the AI they monitor.
QUOTE (p. 34): "human oversight and monitoring are not, on their …"
QUOTE (p. 35): "Of course, these monitoring agents are susceptible to …"
QUOTE (p. 35): "Monitoring, after all, identifies problems"

5. On visibility: AI agents can be built to keep records; the work reports one proposal (agent identifiers, real-time surveillance, logging) without evaluating it.
QUOTE (p. 41): "unlike traditional human agents, AI agents can be …"
QUOTE (p. 43): "one governance proposal advocates developing agent identifiers (to …"

6. On liability: allocate it by ex ante ability to prevent harm and ex post resources to remedy; extend liability to those who design, deploy and supervise agents.
QUOTE (p. 46): "consider each actor’s (i) ex ante ability to …"
QUOTE (p. 46): "a comparable rule could be established to impose …"

## Axes

### A1 Record
PARTLY. The work recommends that agent activity be logged as a visibility measure (a trail for monitoring, auditors and liability). It says nothing of append-only, signed or hash-chained logs, and the log is not the source of any rules.
QUOTE (p. 41): "unlike traditional human agents, AI agents can be …"
QUOTE (p. 43): "one governance proposal advocates developing agent identifiers (to …"

### A2 Who writes the rules, and when
PARTLY. The rules are the common law of agency plus regulation, written by courts and policymakers, and the work says policymakers and developers have a window to build infrastructure before agents spread. It proposes that developers and deployers be liable. It does not discuss rules being in force before an agent exists as a design principle, nor the governed changing the rules.
QUOTE (p. 48): "Given the technology is still in its infancy, …"
QUOTE (p. 46): "a comparable rule could be established to impose …"

### A3 The acceptance or promotion test
NOT ADDRESSED. No test for accepting a change, version or stage.
SEARCH: sequential | e-value | martingale | statistical | confidence | promot → 0 (as a word; the 4 substring hits are "consequential") | 0 | 0 | 0 | 0 | 5; the "promot" hits (promote/promoting the user's interests, an agent's own financial interests, pluralistic values; "Hart & Holmström" is a substring match) are ordinary uses, not promotion of a version.

### A4 What is tested
NOT ADDRESSED. No testing regime for agent edits, the harness, liveness or the operator. The discussion of monitoring concerns watching agents in use, and it notes that AI monitors are themselves subject to the agents' risks (p. 35, quoted under Main results), but it proposes no test of the monitor.
SEARCH: liveness | repair | test | audit | benchmark → 0 | 0 | 14 | 8 | 8; the "test" hits are substrings ("latest", "contest", "testing" in cited titles) or others' safety testing; the "audit" hits are on external auditors' access to models (p. 43) and cited titles, and the "benchmark" hits are listings of others' agent benchmarks (p. 12) or the fiduciary "benchmark" for interpretation.

### A5 The evaluator
NOT ADDRESSED. No discussion of a fixed or changing evaluator or what happens to past results.
SEARCH: evaluator | judge | replay | reproduce | benchmark → 0 | 2 | 0 | 0 | 8; the "judge" hits are "judge which of those destinations" and "judges" (lawyers, judges), not evaluators, and the benchmarks are others' (see A4).

### A6 The human
PARTLY. The work treats the human as principal and overseer. It argues human oversight alone is neither practical nor sufficient for agents at scale, and it points to scalable oversight by AI. It does not log, count or price the human's own acts.
QUOTE (p. 34): "human oversight and monitoring are not, on their …"
QUOTE (p. 35): "relying too heavily on human oversight is both …"

### A7 Pre-registration
NOT ADDRESSED. No trial and no pre-stated criteria.
SEARCH: pre-regist | preregist | prespecif | in advance | ex ante | sealed → 0 | 0 | 0 | 1 | 1 | 0; "in advance" occurs once, in a footnote quote about articulating contingencies in instructions (p. 23); "ex ante" is the liability criterion (p. 46), not a trial design.

### A8 Scored claims
NOT ADDRESSED. No forecasts, scoring rules or stakes.
SEARCH: forecast | probabilit | scoring | Brier | calibrat | stake → 1 | 0 | 0 | 0 | 0 | 0; the one "forecast" hit is a cited title ("Malicious Use of Artificial Intelligence: Forecasting, Prevention, and …", p. 38).

### A9 Independent or diverse checking
PARTLY. The work discusses AI agents monitoring AI agents ("scalable oversight") and says the monitors share the risks of the monitored agents. It does not measure or assume independence of errors, and does not discuss model diversity as a remedy.
QUOTE (p. 35): "A promising—though potentially perilous—direction involves engaging additional AI …"
QUOTE (p. 35): "Of course, these monitoring agents are susceptible to …"

### A10 What was evaluated
NOT ADDRESSED. Nothing was run; the article reports no experiments, models, runs or results of its own.
SEARCH: experiment | empirical | we tested | results | trial | evaluat → 2 | 0 | 0 | 0 | 0 | 14; the "experiment" hits are about others' work (chemistry experiments, p. 13; experiments researchers could run on agents, p. 42), and the "evaluat" hits are other works' evaluations or the author's remarks on evaluation difficulty.

## Closest to jack, and where it differs
(My reading.) The nearest items are the logging and agent-identifier proposals (jack's record is an append-only signed log, whereas here logs are a visibility aid kept beside the rules and not their source) and the point that AI monitors share the risks of what they watch (the book's caution on checker independence). The "evergreen agency problems" frame (a principal with limited control over an agent) is also near jack's operator-as-measured-party in spirit, but the work does not count or price the principal's interventions. Nothing here anticipates the record as source of law, promotion by sequential test, pre-registration, scored claims, or an evaluator that changes only by replay.

## Anything odd
None. No text addressed to an AI reader. Mismatch only as noted: the copy is a February 2025 draft marked "forthcoming" with no page 335, and prints no arXiv identifier.
