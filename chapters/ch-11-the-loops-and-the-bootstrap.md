# 11. The loops and the bootstrap

## The figure: the cathedral

A cathedral is built by people who will not see it finished, on foundations laid by people who did not know what would stand on them, to a plan that changes as the walls go up. What makes it possible is not the plan but the order: a crypt that holds before a nave is raised on it, a nave that holds before a tower, each generation's work tested by load before the next builds on it, and the same craft — the same cuts, the same mortar, the same rule for what bears weight — at every course. Gall's law is a mason's: a complex thing that stands was a simple thing that stood. This chapter is the court's masonry. It names the loops the construction has closed, shows that each is bearing load before the next was laid, and says what is bootstrapped when a layer is built by the one below under the same law — because that, and not the agent, is what "self-governing" means.

## 11.0 What a loop is for

A loop converts a judgement into a process. A judgement is a one-off act of trust: this change is good, this party is honest, this number is right. It cannot be wrong in a way anyone measures, because the act and its outcome are not tied together on a record. A process ties them: it makes the act an entry, the outcome an entry, and the relation between them a number that moves. The number can then go the wrong way, and when it does, something — a writ, a refusal, a falling weight, a red build — happens without anyone having to notice. That is the whole of what "closed" means.

The chapters before this built eight such loops, one at a time. Each is restated here in one form — what it closes, why it is necessary with the predecessor's failure that witnessed it, what it converts, and the mechanism — so that the bootstrap of §11.10 can be seen as what it is: the loops nested, and the same law at every level.

## 11.1 The record loop: propose → judge from trunk → merge

**Closes.** Every change passes a monitor no party can edit, before it takes effect.

**Why.** Without it, change is unmediated, and the first thing an unmediated party does is write its own test. Assize's F1: a pull request's `pins` workflow ran the pull request's own harness — "the accused writes the test that judges it" [CHARTER §1, F1; assize #176]. The fix on assize was an instruction, "the judge never comes from the accused: master's pins run on every pull request", filed on 13 October after a week of the other arrangement [`claude/guy-acts-6-13oct.csv`, 21:08]. In jack it is the first thing the judge checks and the first pin: `trusted_path` refuses any proposal whose trusted base differs from trunk's before anything else runs, and `judge_from_proposal` refuses a merge that names a checker trunk does not have [SPEC §10.1, §10.6; CHARTER §9, pins].

**Converts.** Authority into a capability. A party that holds `merge` can merge what the judge admitted; a party that does not cannot; and nothing about either is a rule anyone could argue with.

**Mechanism.** A proposal is a branch whose last `proposal` entry names a commit of it and is signed by a declared key [SPEC §10.7]; the judge runs in a workflow from trunk, extracts trunk's kernel from the trunk commit, runs it and the second checker over the proposal's whole log as data, and refuses on fourteen grounds [SPEC §10; `judge/judge.py:judge`]; the herald merges on green, holding `merge` and nothing else [seq 201]. One hundred and twenty-three merges on the log, every one preceded by a judged proposal [log@6b800e14: proposal 128, merge 123].

## 11.2 The reconciliation loop: state + clock → writs → escalation

**Closes.** Obligations cannot be lost.

**Why.** An event-triggered system drops the obligation with the event. Assize's F3: "labels applied to conflicted PRs fired nothing; queued runs were dropped; stalls were found by a human watching a phone" [CHARTER §1, F3; assize W1, #110, #126]. The acts table of 7–13 October counts 45 stop-or-failure issues closed by the sovereign in a week and 19 dispatches and re-runs [`claude/acts-weekly.md`, 2026-10-14 run] — each a human doing a reconciler's job by hand. jack repeated the failure in miniature before building the loop: four forecasts expired undischarged in C1a because the obligation lived in a session's memory, not in a process [seqs 45, 46, 47, 56; resolved late at seqs 52, 69, 70, 108].

**Converts.** Diligence into a rate: items timely over items due, which is the *Y*ᵢ of the liveness test.

**Mechanism.** The clerk runs on a timer, keeps no state between runs, reads the log and the clock, prints every open writ with its holder and deadline, and marks one past its deadline ESCALATED, naming the sovereign [BRIEF-C1b §The clerk; `tools/clerk.py`]. Three classes: a forecast's resolution, due at its `resolves_by`; a merge without a green run before it; a window criterion not met [`tools/enforcement.json`]. The ladder is the charter's: re-invite; re-invite on another runner or model; writ to the sovereign [CHARTER §5]. It ran as code only from 3 November 10:41Z, and only its first two rungs, as acts of the runner and not entries (chapter 5 §5.4); before that the loop was open, as §11.14 reports, and the clerk's own forecast class runs only under C1b, so the running window's open forecasts are the runner's computation and not the clerk's until C2b's opening push (chapter 5 §5.4). Nine items in C1b's window, all timely, carried the liveness process to *E* ≈ 25.5 [`status.py --subject C1b … @6b800e14`]. Burns et al. (2016) is the citation; a missed tick costs nothing because the next tick reads the same state.

## 11.3 The forecast–resolve–score loop

**Closes.** Every claim is a bet.

**Why.** Rice says merit cannot be inspected (chapter 2 §2.2), so review without outcomes is opinion with a ritual round it. Assize's F4: three review rounds on how a status file cited a green run, the code green throughout, after which the pull request was closed and rebuilt from master [CHARTER §1, F4; assize #143, closed 13 October — `claude/guy-acts-6-13oct.csv`, 21:32]. The rounds produced no number that could later be wrong.

**Converts.** Opinion into wealth, and wealth into anytime-valid evidence.

**Mechanism.** A `forecast` entry — a claim, a per-mille probability, a deadline — and a `resolution` by another principal, with evidence, most of it a hashed file, once [SPEC §5, §7]; log-loss by `jack score`; the aggregate by `tools/value.py`; the wealth processes of A4 [CHARTER A4.3–4]. Three hundred and eleven forecasts and 209 resolutions on the log [log@6b800e14]. The reviewer's own reads of a brief are forecasts on this ledger — `review.forecast`, p 0.192 on average, resolved 0 in all five cases so far [`jack score @6ebea1a`] — which is to say that a cold read bets on whether its finding will stand, and is scored on it.

## 11.4 The election loop: Hedge and EXP3 over proposers

**Closes.** The court chooses its own forecasters by their record.

**Why.** A model named in law stops being tested, and one vendor's limits stop the court. Assize's instruction #173 is the witness in its own words: "Wish: a model that can't run loses its round, and the session runs again" — filed on 13 October after a review failed on a session limit and had to be re-dispatched by hand [`claude/guy-acts-6-13oct.csv`, 19:43–19:46]. The acts tables of the following weeks count the dispatches [`claude/acts-weekly.md`: dispatch build 22 in 21–27 October].

**Converts.** Procurement into a statistic with a regret bound.

**Mechanism.** At C2a, the Bayes mixture over the roster frozen at the opening, weights by each entrant's likelihood on the resolved prefix, in resolution order [BRIEF-C2a §Scope, the aggregate]; at C2b, EXP3 under bandit feedback with *D* + 1 interleaved instances for delayed feedback, a draw the record can replay and the brief's three stated assumptions [BRIEF-C2b §The election, §The draw]. The election rule is itself "an entrant, not law" [CHARTER §5]. What the record already shows, before the election acts, is chapter 7 §7.6's: two proposers below the base rate on a stream, one above it on every stream [`jack score @6ebea1a`].

## 11.5 The layer loop: brief → window → crossing → promotion

**Closes.** Each layer is a pre-registered experiment the next is built on, and the wealth is never reset.

**Why.** Without a pre-stated exit a layer grows procedure; without a crossing a window is spent in full. Assize's F7: twenty of twenty-four merges in four days changed the court's own procedure [CHARTER §1, F7]; and its L2 ended not at a verdict on the object but at a seal, by the sovereign's wish #341, "freeze at the seal" [`claude/guy-acts-21-27oct-assize.csv`, 25 October 03:00; assize `REPORT.md`, L2 line]. jack's own witness for the crossing is A5: C1a held every criterion on 29 October with ten days of text left to run [CHARTER A5, preamble].

**Converts.** Progress into one supermartingale over the institution's life.

**Mechanism.** A brief pre-states criteria, null, attack list and maximum duration before the window opens [CHARTER §6; BRIEF-C1b §Order of acts]; `status.py` computes every criterion from the log and the tree and prints `promote: lawful` or the refusal [`tools/status.py`]; the sovereign's `promote` is refused by the verb until it does [BRIEF-C1b §The clerk, W4]; a window that fails is followed by a new one on the same wealth [A4.1]. Two promotions on the log [seqs 188, 337]; both windows closed early at their crossings. (6 December 2026: a third, C2a's, at its third window [seq 10624].)

## 11.6 The review loop: cold reads, and findings as pins

**Closes.** Criteria are fixed before the run; findings after it are obligations, not vetoes.

**Why.** A review that can veto after the fact is a judgement; a review that must pin is a process. Assize's F4 again, from the other side: the review rounds on #143 produced opinions where a pin would have produced a mutant and a twin. jack's A2.9: "a review finding is a pin, a mutant with a passing twin, or a replay disagreement; a reviewer's key may propose only under `pins/` and `spec/vectors/`; a builder's key may not touch them; a round that adds no pin ends the review" [CHARTER A2.9; SPEC §10.8]. The judge's scope for a reviewer is wider than that sentence, and most of what the reviewer's key enters is not pins (chapter 8 §8.2; jack#349). The witness that cold reads find what builders do not is C0's: the first draft's defects "lay in machinery C0 did not yet need. The builder's own mutants did not find them; cold probes by another party did" [CHARTER A1.7], and three of counsel's own harnesses were found short by cold reads before the differential was specified as text [REPORT.md §8.3.1, as transcript].

**Converts.** Disagreement into forecasts and future pins.

**Mechanism.** Reads by sessions of other model families, filed through the runner, each a `proposal` under the reviewer's key and each carrying a forecast on whether its finding stands [BRIEF-C1b, the reviewer's pins; `review.forecast` on the ledger]; prospectivity by CHARTER §6's rule that criteria are committed before the window.

## 11.7 The counsel loop: advice as forecasts, dated writs

**Closes.** The designer is scored and escalated like anyone.

**Why.** Assize's F6: "counsel acted through Guy's token: unscored, unattributed" [CHARTER §1, F6; assize #162, issue-body edits]. The acts classifier could not tell counsel's acts from the sovereign's — six of counsel's closures were attributed to him in C1b's acts file until an amendment attributed by declaration [REPORT.md, C1b §4.2, as transcript; `transcripts/evidence/acts-20261101-raw.csv`].

**Converts.** Expertise into a scored record.

**Mechanism.** Counsel's key [seqs 8, 22, 31, 48]; every recommendation a forecast; W3 and W4 held by counsel [BRIEF-C1b §The clerk]; counsel's own due dates as a file the clerk is specified to read and does not yet [`transcripts/COUNSEL-DUE.jsonl`]. The score is chapter 12 §12.3's: 81 resolved, mean log-loss 0.729 against the base rate's 0.722 [`data/counsel-forecasts.md`; `jack score @87d9199`]; at the first drafting, `6ebea1a`, it was 40 resolved at 0.593 against 0.685, and the sign has changed.

## 11.8 The sovereign loop: wishes → drafts → signatures; repairs → zero

**Closes.** The human's attention is a priced resource.

**Why.** Assize measured the alternative: 5.0 repairs per merge in 10–13 October; the loop needing him for bookkeeping — F2, one draft signed without a price line turned every branch red; F5, force-push ungated while a status file blocked merges; F7, procedure over object [CHARTER §1]. The weekly series is reported beside the liveness test and is not its null, which was measured on jack's own log (chapter 6 §6.2) [CHARTER §10.3; `claude/acts-weekly.md`; BRIEF-C1b §Liveness].

**Converts.** Attention into a number the court is obliged to minimise.

**Mechanism.** Every act typed as a decision or a repair by entry type and key [CHARTER §7]; a `decision fix` for any hand repair; off-log acts counted from the acts table and reported as W4 [BRIEF-C1b, Amendment 2]; the liveness item defined so that a sovereign's hand on it is *Y* = 0 [BRIEF-C1b §Liveness]. C1b: five decisions, no repair [seqs 197, 201, 216, 217, 337; `status.py` W4 lines].

## 11.9 Three properties of the composition

The eight loops are not eight independent devices. Three properties of how they fit together carry more of the argument than any loop alone.

**Closed beats open.** Nothing in jack waits for an event; everything reconciles state. The record loop judges a proposal against trunk whenever it is judged; the clerk reads the whole log every tick; the scorer and the aggregate are pure folds over the resolved prefix [`tools/value.py`: "pure entry folds; the CLI alone reads files/the clock"]. This is credence's first architectural commitment — closed-loop over open-loop, conditioning at every step — reappearing at the institutional scale (chapter 14).

**Nested trust.** Each loop is judged by the loop before it. The election consumes the scores; the scores consume the ledger; the ledger is entries the record loop admitted; the record loop runs the kernel two checkers agree on. Trust decreases as one descends, and nothing is trusted that is not also measured. The ground loop — the record and the score — was built first and promoted before any descent began [CHARTER §8 as amended by A3; seqs 0, 188, 337], which is the sovereign's reset of the programme on 10 October stated as architecture: the ground before the court, the court before the agent.

**One book.** Because the wealth is never reset and every loop's claims are entries, the eight loops are, in the book's construction, one test: a single bet against the null that it is not working. Chapter 12 §12.7 says what that requires and what it buys: a court that was fooling itself would be seen going broke.

## 11.9a The ninth loop: the agent

The purpose of the eight is the ninth. The agent's loop is language as action: a free edge that rewrites its own programs and extends its own language, with adoption by sequential expected utility under a sealed judge on seeds it never saw [CHARTER §8, C3, which names assize's `CLAUDE.md`, L3; `transcripts/PLAN-20261030.md`, §2]. It is the strange loop credence's specification reserved — "meta-actions modify the hypothesis space; the Bayesian machinery underneath is immutable" [credence `CLAUDE.md`, at `b10da64`] — and it is safe to close only because the loops below it are fixed by keys the agent does not hold and scored by a record it cannot write to. The thesis of the book in one sentence: *self-modification is permissible exactly where the modifier cannot reach the court that scores it, and that court must itself be a book, not a proof.*

The ninth loop does not yet exist. C3's brief is written from C2's report, and counsel's plan of 30 October, which says of itself "It changes no law", forbids designing it in anticipation [`transcripts/PLAN-20261030.md` §2, §3, §4]; the charter says nothing of the kind. What exists is the condition for it: eight loops, each with a witness for why it is there, each converting something that used to be trusted into something that is counted.

## 11.10 The bootstrap: what is bootstrapped is authority

Here is the construction's order, as the record ran it, read as what it is.

Level 0: a human governs by hand. The predecessor measured it — 88 decisions and 121 repairs in four days, five repairs per merge [CHARTER §1].

Level 1: a record governs the humans and the sessions. C0 built the record and the three rules [seq 0; `git tag c0-exit`]; C1a the ledger [seqs 30–188]; C1b the clerk [seqs 188–337]. Every party, the sovereign included, acts through entries that carry its identity [CHARTER §2.4, corollary; A2.6].

Level 2: the record elects its helpers. C2a scores the proposers against the base rate and produces the weights [seq 367 onward]; C2b consumes them to invite the next session [BRIEF-C2b]. *(Added 6 December 2026: the brief as amended after this chapter's pin holds no live round in C2b, so the invitations wait for a later window; chapter 7 §7.6 has the amendments.)* *(8 December 2026: the grant of 7 December puts the hands before the election, so level 2's invitations wait on that order as well as on a later window; §11.11 [seq 10670].)*

Level 3: the helpers build an agent under the law that was first imposed on them [CHARTER A2.10]. The agent extends itself under it, and the lock does not move (chapter 10).

What rises from level to level is not intelligence. It is *authority*: at each level a power exists only because it was earned at the level below by scored record, under the same three rules. The herald's `merge` was granted after the record showed green proposals waiting on a person [seq 51]; the key moved to a machine when the merge power was seen to sit in the session that writes the briefs [seq 201; `transcripts/COUNSEL-OPEN.md`, row 17]; the election exists because the scores already discriminated before any rule consumed them (chapter 7 §7.6). Nothing at level *n* holds a power that level *n* − 1 did not price. That is the precise sense in which the system is **self-governing**: it governs itself under a law it can change only by its own procedure, and it grants powers only by its own record, with one party outside the scoring — the owner of the utility — by the commitment of chapter 0. *Self-improving* is what this buys at the last level, not what it is.

## 11.11 Why layers, and why this order — Gall (1977), Hayek (1973)

**Result** (empirical regularity, stated as such). A complex system that works is invariably found to have evolved from a simple system that worked; a complex system designed from scratch never works and cannot be patched into working. Hayek's distinction between grown order and made order is the same observation about institutions: the rules that work are found, not designed, and a rule's justification is the case that forced it. Neither is a theorem. Both are the summary of enough failures that building against them is a bet against the base rate, and chapter 14 is six draws from it, with jack the seventh.

**What it forces.** The core is built in layers, each a simple system that works — promoted on pre-stated criteria — before the next is begun; rules of conduct enter from cases, not foresight; and the cost, which is serial windows, is paid and recorded.

**The order is forced, not chosen.** The ground before the court: a score needs a record (chapter 3) and the record needs the three rules (chapter 4), so C0 is first. The ledger before the clerk: "the clerk is better built against a real obligation than an invented one, and an overdue forecast is the first such obligation the record can hold" [CHARTER A3.1]. The clerk before the election: an election needs scores, and scores need resolutions landed on time. The election before the agent: "you must first enable the government to control the governed; and in the next place oblige it to control itself" — Madison's sentence is the charter's build order [CHARTER §8; *Federalist* 51]. And the agent last, because everything it may not touch had to exist first (chapter 10). One proposal to break the order — "prepare C3 now", design in anticipation of a brief that did not exist — was withdrawn on exactly this ground [`transcripts/PLAN-20261030.md`].

**Mechanism.** Windows are maxima, so a layer that has worked is promoted the day it has [CHARTER A5; seqs 188, 337]; a layer that fails is followed, never patched, with its wealth carried [A3.2; A4.1]; the next layer's pre-stated deliverables may be built during the current window, which is the one concession to wall-clock time [`transcripts/PLAN-20261030.md`, "Pipelining"].

**The order re-cut inside C2 (added 8 December 2026).** Section 11.10 says that at level 1 every party acts through entries, and this section that the order of layers is forced. On 6 December jack's adviser, in a note that binds nothing, read the record otherwise for the processes that carry the parties' acts. Of C1 it says: "It was promoted at seq 337 with its hands outside C0's law. Every layer since has been built by those hands, and by chats." [`transcripts/NOTE-20261206-hands-under-the-law.md` §2]. The hands are the runner's jobs in the private repository `renavondata/opencode-runner`, and "No judge reads that repository." [`transcripts/NOTE-20261206-hands-under-the-law.md` §2; `transcripts/RECUT-C2-20261206.md` §4]. On 7 December the owner granted a re-cut that brings those hands into jack's tree before anything else of C2 [seq 10670]. The charter's order is not touched: "Unchanged: the charter (C2's content and exit: A3.1, §8)." [`transcripts/RECUT-C2-20261206.md` §2]. Inside C2, though, the record now has an order this chapter did not foresee, and it sets aside there the one concession to wall-clock time that the paragraph above names: "Nothing else of C2 is built before its exit (rule 3)." [`transcripts/RECUT-C2-20261206.md` §3]. Its ground is the note's rule, which the owner made the test that any re-cut must meet [`transcripts/RECUT-C2-20261206.md` §1]: "The next layer is built only by hands that pass it." [`transcripts/NOTE-20261206-hands-under-the-law.md` §3]. The note sets that rule beside what this chapter's principle already says, that each layer "is a simple system that works before the next is added" [CHARTER, as the note quotes it in its §1]. Level 1's sentence holds of the entries. It did not hold of the code that makes them, and by the charter's own rule that was an error: what counsel and builders are forbidden, the agent is to be forbidden "by the same judge, keys and amendment path" [CHARTER A2.10], and no judge read that code. L1 is to correct it.

## 11.12 Does the bootstrap converge?

Gall says build up; nothing in Gall says stop. A construction that adds a layer whenever it can is the predecessor's F7 by another road. Two things in the law are the convergence tests, and the book names them here so that chapter 13 can report them.

The **ratio guard**: procedure entries against object entries, computed every window, stopping the layer above 5 : 1 [CHARTER A3.4]. A court that is still mostly building court has not converged; one whose entries are mostly about the world has.

**Lapse**: a rule all of whose violating witnesses the rest of the law already rejects falls away at the end of a notice period unless defended [CHARTER §3, Change]. A law that can only grow does not converge; one that sheds what no case needs can reach a fixed point — the point at which no case forces a rule and no rule survives undefended. The lapse rule waits for primary rules to exist (chapter 4 §4.6), and the book's claim is conditional on it: the fixed point is reachable *if* the law can shrink.

The fixed point itself has a definition that the record can test: a level at which adding another changes nothing in the law. If C3's agent can be governed by the three rules, the clerk, the tests, the election and the amendment path exactly as the sessions were — no new kernel rule, no new power — then the bootstrap has converged on its law, and what remains is the free edge growing under it. If C3 needs a rule the sessions did not, the thesis that three secondary rules suffice is what A2.1 says it is: on trial.

## 11.13 What this chapter leaves open

The loops are closed, the layers are in order, and authority bootstraps by record. Every claim so far has ended in a mechanism, cited. But a mechanism is checked by something, and that something by something else: the checker by a second checker, the constants by a proof, the adviser by a score, the sovereign by — what? Every institution of trust faces the regress, and most stop it with an authority. Chapter 12 says where jack stops it, and why there.

## 11.14 What would show this chapter wrong

A loop without a witness. Each of the eight cites an assize failure or a jack precedent as the thing that forced it; a referee who finds the citation does not support the failure — that F3's stalls were found some other way, say, or that the four expired forecasts were discharged in time — has found the chapter overstating its evidence, and the acts CSVs and the log are where to check.

A loop that is open after all. The test is whether its failure produces a number or a refusal without a person noticing. For §11.2 the ESCALATED line; for §11.3 a wealth that stays at one; for §11.5 `promote: refused`; for §11.8 a W4 line. If any of these depends on someone reading the output rather than on the next tick acting, the loop is open and the chapter is wrong about it.

**This falsifier has fired, for §11.2.** From C1b's opening until 3 November 10:41Z the ESCALATED line was the whole of the ladder: nothing acted on it, four of counsel's forecasts expired unresolved at 06:00Z and were printed as escalated only from that instant [seqs 517, 521, 623, 625], and seven forecasts about proposals had never been handed to a resolver [seqs 370, 371, 397, 398, 652, 653, 656]. The loop was open, and this chapter's first draft described it as closed. Since 10:41Z the first two rungs run at every tick (chapter 5 §5.4), and they have not cleared everything: seqs 442–447 were still unresolved at 15:28Z on 4 November, and one still is; the third, the writ to the sovereign, is read by a person, and the ladder ends in him. Raised by counsel as agent-court#18.

The composition claims. "One book" depends on A4.1 holding at every window from here on; a reset anywhere, however well argued, breaks it, and chapter 13 must check each exit against it.

And the ninth loop built before its brief. That would not show the chapter wrong; it would show the programme abandoning Gall, and the plan that withdrew exactly that proposal is the record of why it should not.

---

*Draft note. Draft 2, the author session, 3 November 2026 — the loops from the first draft, the bootstrap new. Provenance tags as `plan.md` §2; the record is `renavondata/jack` at `6ebea1a` and `renavondata/assize` at `ff41aaa` (its root `REPORT.md`, `reports/L*/` and the acts tables in the Project). The assize failures F1–F7 are the charter's own table [CHARTER §1]. §11.2, §11.6 and §11.14 corrected 5 November (D52). Counsel's score restated at `87d9199`, and the rule against designing C3 in anticipation attributed to counsel's plan of 30 October, not to the charter, on 6 December 2026 (agent-court#40 and #42; `plan.md` D62). §11.3, §11.5, §11.6, §11.7 and §11.9a corrected 6 December 2026 after the claim-by-claim audit: what evidence a resolution carries, three tags, the clerk's reading of counsel's due dates, and credence's words (`plan.md` D72; `data/audit-20261206.md`). §11.10's level 2 annotated and §11.11 given a dated paragraph 8 December 2026 on the re-cut of C2 granted at seq 10670 and the adviser's note on the hands (`plan.md` D79). §11.11's dated paragraph corrected the same day to say that the hands' place outside the law was an error by the charter's own rule (`plan.md` D80).*
