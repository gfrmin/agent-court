# Cold read 23 of the claim paper: report and disposition

- **Reader:** `openai/gpt-6-astra`, renavondata/opencode-runner #2196, on 25 December 2026. It checked the change from draft 35 to draft 36 (the answer to cold read 22) at `82d8be8`. The prompt is `prompts/runner-read-23.md`.
- **Verdict:** **major revision**, on one finding. Findings 1 to 7 of cold read 22 it found resolved, and it reproduced every figure, the sensitivity run included. Finding 8's widened count tested the wrong instant for 18 later forecasts.
- **Disposition:** taken, in draft 36 before it was merged. `resolution_check.py` now tests the instant the claim's words name: 30 later contradictions (24 and six), the reader's own count. The 12 by seq 7809 and the sensitivity run are unchanged. §6 also says that one misspelt forecast is left out and that the check is of quotations, not of pages (eight of the 12 saved pages no longer match their cited hash). Selfcheck round 28.

## The report

## Referee report: draft 35 → 36

Seven earlier findings are adequately addressed. Finding 8’s expanded audit introduces a substantive mismatch between what it counts and what the forecasts claim. Line numbers refer to draft 36; repository sources are at `f57906b` unless specified.

1. **Chronology remains verified** (L271, L305, L312). Four promotions overall, two using sequential tests, is supported by tag `c0-exit`, decisions 188, 337 and 10624, and `REPORT.md`. Entries 10555–10624 give exactly **22:07:00**. Executing the historical evaluator from `87d9199` with the saved promotion evidence reproduces every criterion passing and **6/24** forecasts overdue. Finding 1 remains satisfied.

2. **Evidence population corrected** (L271, L305, L314). The reproduced attack gate is **3 November, 00:36:09Z**; there are **3,870 events**, cutoffs spanning 3 November–5 December, **12** inside the third window, and **855** continued-liveness items. The claimed empty code diff and “no better evidence” quotation also check. Sources: `87d9199:judge/status.py:518–545`, `judge/value.py`, and `BRIEF-C2a-3-draft.md:283`. Finding 2 resolved.

3. **Executable acceptance properly qualified** (L312). Both named CSVs contain only their header. Their endpoint precedes promotion by **10:58:19**. The brief requires fresh collection and an exit-report rerun; neither later table nor completed exit report appears in the inspected record. Sources: `acts-c2a3-20261205T215900Z{,-raw}.csv`, brief lines 223–240, `REPORT.md`, and `off_log_repairs`. Finding 3 resolved; the paragraph appropriately avoids claiming collection completeness.

4. **Successor wording repaired** (L35, L316). Distinguishing unopened C2b from work admitted by grant removes the earlier inconsistency. The grant, amendment, relaxation and installation dates reproduce at seqs **10670, 11361, 11447, 11454**; both ruling quotations match `RULING-20261206-pieces.md:46–47`. Finding 4 resolved.

5. **Runtime qualification supported** (L288). The new quotations accurately disclose absent execution-hash comparison and shared access to party keys. Sources: `RECUT-C2-20261206.md:48–51` and `L1A-20261208-herald.md:64–71`. Moving code into the judged tree is no longer presented as establishing runtime custody. Finding 5 resolved.

6. **Later pushes adequately disclosed** (L316). Exactly four operator pushes follow installation. The caps are **9,100→9,700→10,450**. The knowingly admitted gitlink case, four additional cases, and subsequent repair match `BRIEF-GITLINK-20261218-draft.md:7–19` and the judge changes at `9c19cf262` and `c820daabe`. Entries **11764–11836** are **13:02:32** apart. Finding 6 resolved.

7. **Temporal and theoretical framing repaired** (L227, L310, L385). The observation-qualified replay account matches three rows of the 706-row table at `e580b64`; later `pins/replay.py:48–50` checks five. Restricting the level claim to Propositions 3–4 removes its application to the implemented value statistic. Finding 7 resolved.

8. **Expanded outcome audit remains defective** (L56, L318, L420). The script reproduces **2,860/2,494/12** and **1,929/1,635/21**, but compares quotations with `args.window_utc[0]`, not the claim text. Eighteen later forecasts disagree with those arguments. Using their stated timestamp thresholds yields **30**, not 21, later contradictions: **24 entered ones, six zeros**. Additional resolutions are **8133–8134, 9361–9363, 9366, 9389–9391**. Forecast 8105 says **1 November**, while its arguments say **26 November**; its hash-matching saved page supports the additional contradiction. Forecast 9327 additionally requires fetching after 16:00, although resolution 9361 precedes that time.

   Also qualify the population: forecast **7675**, mistyped `world.renavone`, is excluded. Distinguish quotation checks from authenticated-page checks: seq 1950’s saved page fails its cited hash. The twelve-flip sensitivity calculation nevertheless reproduces **2.076×10⁴**, **1.618×10⁴**, and per-dataset maxima of 1. Finding 8 requires correction, not withdrawal of November’s numerical conclusion.

RECOMMENDATION: major revision
