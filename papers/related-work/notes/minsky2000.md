# minsky2000

*Trimmed for publication (`plan.md` D77): each quotation of more than eight words is cut to its first eight words and its page. The full note, and the text it was checked against, are kept by the author session and are not published.*

## Bibliographic, as printed on the copy read
Title: Law-Governed Interaction: a Coordination and Control Mechanism for Heterogeneous Distributed Systems
Authors (in the order printed): Naftaly H. Minsky and Victoria Ungureanu, Rutgers University
Venue / identifier / version / date, as printed: no journal name, volume, year or page range is printed on the copy (the running heads read "Law-Governed Interaction" and "N. Minsky and V. Ungureanu"); the page-1 footer gives NSF grant numbers, the authors' addresses and an ACM permissions notice. The SOURCE file says the citation is ACM TOSEM 9(3), 2000 and that the copy is the authors' PDF, "not confirmed to be the published layout". The text cites other papers of 2000 as "to be published", consistent with a 2000 date.
Pages in the copy: 31
Differs from the citation in SOURCE or in my instructions: no difference found; the copy itself does not print the venue or year, so those rest on SOURCE.

## Coverage
Lines of paper.txt read, in order: 1–420, 421–840, 841–1260, 1261–1648 (the last line, 1648, is part of the reference list)
Skimmed and not read closely: reference list (lines 1540–1648) only. The overhead arithmetic in section 5 (lines 1004–1260) and the figure residue (lines 394–434, 1192–1220, 1283–1323, 1410–1434) were read but the equations are garbled in the text layer.

## Summary
Proposes law-governed interaction (LGI) for open groups of heterogeneous, independently built agents. A group's explicit "law" (a Prolog-like program, one law per group) is enforced by trusted controllers, one per member, each holding that member's mutable "control state" and computing a ruling for every sent or arrived message. Messages carry a hash of the law so controllers accept only messages under the same law. The paper adds enforced obligations (timers with sanctions) and exceptions, walks one example (budgeted consumption), argues LGI can express anything a central coordinator can, and analyses overhead; the measurement reported is controller throughput of 290–390 events/s on one machine.

## Main results
- Design element: four principles for open groups (enforcement, decentralisation, separation of policy from mechanism, incremental deployment) and a mechanism built on them.
  - QUOTE (p. 3): "Principle 3 (separation of policy from mechanism). Coordination …"
- Design element: the law is a function from regulated events and the local control state to a ruling; it is global in who it binds and local in what it evaluates.
  - QUOTE (p. 5): "Abstractly speaking, the law L of a group …"
- Design element: a controller accepts a message only if the hash of the sender's law equals the hash of its own.
  - QUOTE (p. 9): "Controller Cy would accept this as a valid …"
- Design element: enforced obligations, which make a sanction fire at a deadline unless repealed, so that liveness-type policies can be written.
  - QUOTE (p. 15): "Informally speaking, an obligation incurred by a given …"
- Result (argued, not proved formally): any policy implementable by a centralised coordinator is implementable under LGI; the converse fails because a central coordinator cannot regulate message flow into itself.
  - QUOTE (p. 19): "So, any policy that can be implemented under …"
- Result (analytic, with assumed typical values): relative overhead of LGI is about 0.02 across a WAN with local controllers and 0.2 to 0.4 within a LAN, against about 1 and 1.4 for a central coordinator.
  - QUOTE (p. 20): "For communication across WAN (wide area network), the …"
- Result (measured): controller throughput on a SUNW Ultra-2 with 3000 events and 1 to 10 clients.
  - QUOTE (p. 27): "The experiment shows significant variations in the throughput …"

## Axes

### A1 Record
NO. There is no log of what agents did and no record from which the law is derived. The state is a mutable "control state" per agent, held by its controller, changed by the law's rulings, not append-only, not signed, not hash-chained. The law is a separate program held by the secretary and loaded into controllers. History is mentioned only as something a central coordinator would keep. Messages are signed between controllers when malicious violations matter, and the e-commerce applications mention auditability, but neither is a log.
  - QUOTE (p. 6): "Control-state CS x is not directly accessible to …"
  - QUOTE (p. 8): "messages sent across the network must be digitally …"
SEARCH: log | ledger | audit | append | history | record | hash-chain | blockchain → 19 loose hits for the pattern "log|ledger|audit|append|history|record" (mostly "Prolog" and "deontic logic"); real hits are "history of participants activities" and "every bit of information about the history ... …" (p. 19, about a central coordinator) and "ensuring auditability by proper authorities" (p. 20, a listed application). None is a log of the system.

### A2 Who writes the rules, and when
PARTLY. (a) The law is written by a designer for a group and held by the group's secretary; a member receives it when it joins, so the law exists before the member joins (the agents are "open", independently built). The law is defined before the group starts: the secretary is started with the law and the initial members' states. (b) The people who build or run the institution are partly bound: the "regulator" is itself an agent in the group, and its acts pass through the same law (rule R1 permits its giveBudget messages). But the secretary and the controller-server are trusted parties outside the law's regulation, the law designer is trusted to write terminating laws, and nothing says the designers are bound by the law they write. (c) The paper gives no procedure by which the governed change the law, and says the secretary "maintains the law"; the word "amendment" is used for the author's own revisions of the example law (BC to BC', BC''), not for a runtime change by members. Membership is voluntary. Nothing is said of changes binding forward only.
  - QUOTE (p. 12): "A new L-group G is established by starting …"
  - QUOTE (p. 5): "This secretary maintains the law LG , and …"
  - QUOTE (p. 7): "we do not propose to coerce any agent …"
  - QUOTE (p. 10): "we do need to rely on the designer …"
  - QUOTE (p. 11): "Thus, it is the regulator that controls the …"
  - QUOTE (p. 28): "It has been replaced in LGI with a …"
SEARCH (procedure for changing a running law): change the law | amend | modify the law | revise the law | replace the law | update the law → "amend" 4 hits (lines 720, 723, 760, 875: the authors amending their example policy BC into BC' and BC''); no hit describes members or anyone changing a group's law while it runs.

### A3 The acceptance or promotion test
NOT ADDRESSED. Nothing in the paper decides by evidence whether a rule change or version is accepted; there are no votes, trials or tests of the institution. (The "tests" reported are of throughput.)
SEARCH: statistic | significance | trial | martingale | e-value | quorum | vote | voting | acceptance | promotion → 2 hits, both "voting" in "confidential electronic voting" (an application cited on pp. 19 and 20); 0 hits for trial, martingale, e-value, quorum, significance; neither hit is an acceptance test.

### A4 What is tested
NOT ADDRESSED as a question of the institution or the operator. The only thing tested is the controller's throughput and the overhead of mediation. Obligations check agents' behaviour (an unused budget is returned), but as enforcement rules inside the law, not as a measure of the operators or of the law.
  - QUOTE (p. 26): "We have carried out a series of experiments …"
SEARCH: liveness | operator | repair | intervention | human | measure → "liveness" 3 hits (pp. 14, 19, 29: obligations as a means of writing laws that ensure liveness of a token ring or of budgets); no hit measures operators or counts repairs.

### A5 The evaluator
NOT ADDRESSED. There is no evaluator or judge of the system whose version could change. The controller's correctness is assumed; the paper requires only that controllers be correctly implemented and run the same law.
  - QUOTE (p. 8): "For this enforcement scheme to be effective one …"
SEARCH: evaluator | judge | benchmark | verdict | version | replay | reproduce → 0 hits for evaluator, verdict, replay, reproduce; "benchmark" 1 hit (p. 23, using the CCM overhead values as benchmarks for LGI's overhead); no evaluator or past-result policy.

### A6 The human
PARTLY. A human may be a member: an agent "might be a human that interacts with the …", and the Moses toolkit has a web-browser interface for human agents. The human's acts are regulated like any other member's. The human regulator or secretary is not described as measured, priced or ratified.
  - QUOTE (p. 5): "Such an agent might be an encapsulated software …"
SEARCH (human operator measured, overridden, priced): owner | operator | repair | override | veto | ratify | approve → 0 hits each for operator, owner, repair, override, veto, ratify, approve.

### A7 Pre-registration
NOT ADDRESSED. The law is explicit and fixed before the group starts, which is a kind of writing-down in advance, but there are no success criteria, trial, or sealing of anything before an outcome.
SEARCH: pre-regist | in advance | prior to | before | commit | sealed → 0 hits for pre-regist, sealed or prior to; "before" 5 hits, all ordinary uses (e.g. "Just before presenting law L with an event …"); no pre-registration.

### A8 Scored claims
NOT ADDRESSED. No forecasts, no scoring rule, no staking; "budget" is a conserved quantity the law moves around, not a stake on a claim.
SEARCH: forecast | probabil | scoring | score | stake | bet | wager | prediction → 0 hits for forecast, scor, wager; 1 hit for "probabil" (the hash-collision remark, p. 9) and 1 for "stake" ("security is at stake", p. 20); neither is a scored claim.

### A9 Independent or diverse checking
NOT ADDRESSED. One controller implementation (Moses) checks all messages; there is no second checker. The paper does note the controllers must be certified when malice is a concern.
  - QUOTE (p. 8): "When malicious violations are a concern, the validity …"
SEARCH: independent | divers | redundan | replica | second implementation | cross-check | N-version → 7 hits for "independent|divers|..." all about the agents being "independently designed" or "heterogeneous" (the governed), none about checkers.

### A10 What was evaluated
PARTLY. Analytic overhead estimates from assumed typical values, and one measurement: controller throughput on a single machine with 1 to 10 clients, ne = 3000 events; the other experiments are not reported. No tasks, benchmarks, models or failure reports for the law's adequacy. The authors say their controller is "experimental and much less efficient than it can …".
  - QUOTE (p. 26): "Most of these experiments are difficult to summarize …"
  - QUOTE (p. 27): "Figure 8 shows the results of the experiment …"

## Closest to jack, and where it differs
(My reading.) Nearest: a rule set written down and enforced on every message, with every member (including the privileged "regulator") acting under the same law, and a hash of the law carried on each message so that peers accept only messages under the same law. The nearest thing to law-before-agent is that the secretary starts the group with the law and members receive it on joining. Obligations with a deadline resemble liveness requirements. It differs: there is no record, the law is a program held outside any log and not derived from one, no procedure is given for changing a running law, the secretary, controllers and law designer are trusted and not bound, and nothing is tested, scored or pre-registered. It does not say that the builders are bound first.

## Anything odd
No text addressed to an AI reader. The copy prints no venue, year or page range. Some passages are garbled in the text layer (equations 1–8, figures 1, 3, 6, 7, 8). Figure data for Fig. 8 are not in the text beyond the two quoted extremes. Section 7 says implicit groups and interoperability between laws are not described.
