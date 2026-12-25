# Cold read 22 of the claim paper: report and disposition

- **Reader:** `openai/gpt-6-astra`, renavondata/opencode-runner #2194, on 25 December 2026, asked for by Guy ("second cold read by astra?"). It checked the change from draft 34 to draft 35 at `821e4e9` against jack to seq 12624, and was told not to read the selfcheck or the earlier reports. The prompt is `prompts/runner-read-22.md`.
- **Verdict:** **major revision**. Every seq, date, count and quotation of the change was found right. Eight findings, of precision, omission and stale framing; all eight taken, in draft 36.
- **Checked by the author session before taking each:** every source the reader names was read at `f57906b` or `87d9199` (selfcheck round 28). Finding 8 was widened: the reader named two resolutions of 24 December; a check of every freshness resolution found 12 by seq 7809 and 21 after it (`resolution_check.py`), and the recomputation of §6 was run again with the 12 corrected.

| # | Finding | Disposition |
|---|---|---|
| 1 | The chronology of the promotions is right | no change |
| 2 | "from C2a's first window" is imprecise: the value wealth runs from the attack gate of 3 November, the liveness wealth continues C1b's process from the same instant | taken: §5.1, Table 2 and §6 say "from 3 November", with the cutoffs' span and the 855 items. The split of the 3,870 events by stream (3,861 and 9) was not re-derived and is not stated |
| 3 | "Lawful" needs its limit: the acts tables are headers only and end eleven hours before the promotion; the brief's re-run is not on the record | taken: §6, first point |
| 4 | "the next part has not begun" is false of the re-ordered remainder | taken: §1 says C2b's window has not opened and the work since entered by grant |
| 5 | The move of the merging workflow's code does not establish what runs | taken: §5.2 quotes the re-cut and the piece's text |
| 6 | Four later pushes, and a faster judge pushed with a known case open, are left out | taken: §6, third point |
| 7 | "Everything above" is stale; the replay pin now checks five rows; the level-α claim should be tied to the valid processes | taken: §6's opening sentence, "At the observation" in §4.4, and §8 |
| 8 | Resolutions 12600 and 12601 enter 1 against their own evidence | taken and widened: §6, fourth point, and the threat model |

## The report

## Referee report: draft 34 → 35

The chronology largely checks out, but the update needs substantive corrections and fuller disclosure. Line numbers below refer to the supplied draft 35; repository sources are at `f57906b` unless otherwise specified.

1. **Promotion chronology verified.** The changes at L15, L30, L209, L221, L271, L305, L312 and L399 correctly distinguish two sequential-test promotions from four promotions overall: signed tag `c0-exit`, then log decisions 188, 337 and 10624. C2a opened at seq 10555 on 5 December and promoted on 6 December, exactly **22:07:00** later. At `87d9199`, executing the historical evaluator with the promotion’s saved evidence reproduces every criterion passing, “promote C2a: lawful,” and **6/24** forecasts overdue. The log through seq 12624 contains no subsequent promotion or additional key entry; its endpoint is 24 December.

2. **Specify the evidence population, not just its size** (L271, L305, L314). The reproduced value calculation contains **3,861 freshness events and nine HKJC events**. Its attack cutoff is **3 November, 00:36:09Z**; only 12 event cutoffs follow the third window’s opening. The liveness calculation uses C1b’s item process with attack-gate filtering: **855 items**, wealth approximately \(3.90\times10^{11}\). Thus “from C2a’s first window” is imprecise shorthand. Sources: `87d9199:judge/status.py:518–545`, `judge/value.py:74–143`, and seq 10624’s evidence. The claimed empty code diff and the brief’s “no better evidence” quotation check out.

3. **“Lawful” needs its evidential limitation here** (L312–314). Both saved acts tables are header-only, and their named collection endpoint is **5 December, 21:59**, almost eleven hours before promotion. The evaluator counts supplied rows; it does not establish collection completeness. The brief requires a freshness rerun and subsequent collection through promotion, but the saved tables do not demonstrate those checks. Sources: `transcripts/evidence/acts-c2a3-20261205T215900Z{,-raw}.csv`; `transcripts/BRIEF-C2a-3-draft.md:223–240`; `judge/status.py:273–281`. Distinguish executable acceptance from independently established absence of repairs.

4. **The successor wording is inconsistent** (L35 versus L306, L316 and L407). “The next part has not begun” is false if “part” means the re-ordered remainder of C2: L1a began and was installed. Say specifically that **C2b’s election window did not open**. The December 7 grant, December 14 amendment, December 15 relaxation/install, and both ruling quotations reproduce: seqs 10670, 11361, 11447, 11454; `RULING-20261206-pieces.md`, H3–H4. These establish substantial work without another promotion window, not a second completed transition to a tested successor.

5. **The builders qualification is warranted but incomplete** (L288). The note’s authorship, quotations and unchanged `hand: sessions` map row check out. However, moving the herald’s code does not establish runtime custody: its shell prints hashes without comparing execution against an independently checked installation; party-key separation remains unfinished. Sources: `L1A-20261208-herald.md:64–71`, `RECUT-C2-20261206.md:48–55`, and `tools/runner/workflows/herald.yml`. State these limits beside the claim that the law now binds its builders’ machinery.

6. **Material later developments are omitted** (L316, L407). Four subsequent pushes raised the cap twice and changed the judge/CI: seqs **11466, 11576, 11764, 11836**. Most importantly, the operator knowingly admitted the faster promotion-history checker with a documented gitlink case unresolved, then installed its correction. Source: `BRIEF-GITLINK-20261218-draft.md:7–19`; commits `9c19cf262`, `c820daabe`. This bears directly on what “judged” growth guarantees.

7. **Repair stale framing.** L310 incorrectly says everything above, except Table 2’s final rows, describes seq 7809. L227’s three-row replay account now needs qualification: `pins/replay.py:48–51` checks five rows across two tables. L383 must explicitly restrict its level-\(\alpha\) claim to the theoretical valid processes, rather than attach it to C2a’s passing implementation.

8. **Disclose fresh outcome errors** (L310–314; L56). Resolutions **12600–12601** record outcome 1 although their hash-matching snapshots’ `dateModified` precedes forecasts 12546–12547’s cutoff. Sources: `transcripts/evidence/renavon-freshness/20261224T0010/{crhk_companies,sfc_licences}.html`. These do not alter November’s frozen figures, but materially qualify the later record’s evidence.

RECOMMENDATION: major revision
