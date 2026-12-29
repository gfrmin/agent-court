# numbercheck — first version and measurement

Checks every number in a report against the sources it cites. Built from the ideas in
`tools/claim_sheet.py` (number extractor, verbatim-quote checker, sentence splitter), made
standalone and pointed at ordinary reports that carry no provenance tags.

Scope of this run: the two ESOS reports named in the brief, against the four source PDFs
that are reachable from this machine (gov.uk asset host only). Reports and sources are the
pre-extracted `text.txt` under `jobs/06/data/`. Dates are given as file line numbers
(`page 0`) because the inputs were text, not the PDFs; the PDF path keeps real page numbers.

## What the tool does
1. `extract.py` pulls every number, classifies it, and sets aside the ones that are not
   claims (dates, years, section/table/figure labels, footnote markers). Footnote markers
   are found from the report's own footnote-definition lines.
2. `sources.py` decides whether each claim cites a source — a footnote whose definition
   names a known report, a report named in the sentence, "the survey", a table/figure, or
   sibling figures in the same sentence — and matches it to one downloaded source doc (or
   to the report itself for an internal/arithmetic check).
3. The model (me, here) gives each verdict and copies the source's own words; `check.py`
   confirms those words occur within 40 lines of the cited location and flags any that do
   not — the claim_sheet guard, carried over.
4. CLI: `python -m numbercheck REPORT --sources DIR --out verdicts.jsonl` (writes
   `*.claims.jsonl`, a model sheet `*.sheet.md`, and a verdicts template); `check`
   verifies quotes; `report` renders the human-readable report.

## Counts

| | PIR 2025 | Phase 3 interim |
|---|---|---|
| numbers found | 209 | 4,395 |
| numeric claims | 53 | 3,005 |
| — count / percent / money / duration / physical | 33 / 14 / 2 / 1 / 3 | 1,451 / 1,230 / 138 / 47 / 139 |
| set aside | 156 | 1,390 |
| — label / year / date / footnote-marker | 90 / 25 / 24 / 17 | 713 / 236 / 76 / 365 |
| claims that got a source | 40 | 2,915 |
| — cross-document (BEIS 2020 / PIR 2025 / business survey) | 0 | 528 |
| — internal / same-report (arithmetic) | 40 | 2,387 |

The Phase 3 report is table-dense: ~3,000 numeric claims, most of them its own survey
results (internal), 528 pointing at another document. The PIR is prose: 53 claims, all
checkable inside the report or against inline compliance figures; it cites no *downloaded*
external document directly (its figures are the Feb-2025 EA compliance data, restated
inline), so cross-document = 0.

## Verdicts and quote-verification
Hand-verdicted the substantive set: the 10 PIR "Key evidence" claims (paras 19–23) and the
4 Phase-3 claims behind the brief's discrepancies.

- PIR 2025 (10): right 8, wrong 1, needs-a-caveat 1.
- Phase 3 (4): right 1, needs-a-caveat 1, source-not-found 2.
- **Quote-verification: 14 / 14 verify (100%).** A deliberately wrong quote was correctly
  flagged (`check` exits non-zero), so the guard works, not just passes.

Full verdicting of all ~3,000 Phase-3 claims was not done — that is precisely the
model-cost question below, and is the honest limit on calling this more than a demo.

## The four discrepancies the brief says not to trust
1. **76% (PIR para 19) — HOLDS UP (wrong).** "5,403 (76%) of corporate groups that provided
   a notification … submitted an action plan." 5,403 / 8,581 notifiers = 63%, not 76%; 76%
   is 5,403 / 7,145 (groups *required* to comply). Mislabelled denominator. The tool matched
   it as an internal check and the source words (`esos-pir-2025:281`, the 7,145 line) verify.
2. **38% "implemented or planned" (Phase 3) — DOES NOT HOLD UP (muddled), as the scout found.**
   The "implemented or planning" wording belongs to a *different, correct* claim: "90% of
   Phase 1 participants had implemented or planned" (footnote 89 → BEIS 2020 phase-2 report
   p20). The source says verbatim "nine in ten (90%) organisations reported implementing or
   planning" — verdict **right**. The separate 38% figure ("implemented at least one measure
   attributed to ESOS", footnote 91 → Phase 1 *final* evaluation p25) cites a report not
   among the reachable sources — verdict **source-not-found**. The tool surfaces both
   footnotes correctly, so a model reading the sheet separates them.
3. **128 vs 210 hours (Phase 3) — NOT VERIFIABLE here.** The 210-hour Phase-1 baseline cites
   the 2017 Phase-1 interim evaluation (footnote 73), which is not downloadable from this
   machine → source-not-found; the brief's "mean of 28 days vs median of 15 days" caveat
   cannot be confirmed without it. The tool does catch a real *internal* caveat on the 128:
   the report itself notes 128h "differs slightly from the sum of the individual means for
   each compliance stage (133 hours)" (`esos-phase3:3891`) → needs-a-caveat.
4. **15% savings needed (PIR para 22) — HOLDS UP (caveat).** To reach the 2014 IA's 0.7%
   reduction from the 47 TWh identified (5.2% of 900 TWh consumed) needs ~13.5–14%
   implemented, not 15%; the report rounds up. Verdict needs-a-caveat; the 0.7% and 47/900
   TWh source words verify.

So two of the four (1, 4) hold up on careful reading; #2 is muddled (one half right, the
other unverifiable); #3 is unverifiable with reachable sources.

## Further real errors
Within the reachable-source scope, no additional cross-document contradiction surfaced in
the sampled external claims beyond the known 76% error. The mechanism that would find more
is the tool's exhaustive enumeration + per-number verdict; finding them at scale is bounded
by model-cost, not by the pipeline. The other PIR Key-evidence figures (87% = 8,581/9,871,
87% = 4,716/5,403, 5% = 47/900 TWh) all recompute correctly.

## Tool vs the plain-prompt rival (same files)
Rough token cost (chars/4):

- **Rival** (one pass, "check every number against these sources"): must take the whole
  report plus cited sources into context each run. PIR ≈ 7k (report) + sources; Phase 3 ≈
  98k (report) + 60k (BEIS) + 20k (survey) ≈ **180k input tokens/run**. It will not
  enumerate 3,000 numbers; it skims and reports a handful of salient ones — reliably the
  76% if prompted to do arithmetic, easily missing the 15% (which needs a 3-figure chain)
  and the footnote-89-vs-91 split.
- **Tool** model-cost: extraction, source-matching and quote-verification are free Python.
  The model only reads the sheet and writes verdicts. PIR sheet ≈ **2k tokens**; Phase 3
  cross-document sheet ≈ **240k tokens** (528 entries) plus a bounded compact list of
  internal claims.

Findings: for a prose report the tool is both cheaper and exhaustive. For a table-dense
report, naively sheeting every claim costs *more* than the raw documents — so the product
must triage, which the tool now does (cross-document tier gets source excerpts; internal
claims get a one-line arithmetic check). The tool's durable edge over the rival is not token
savings but (a) every number enumerated and classified, and (b) every quoted source string
script-verified (14/14 here, with a planted bad quote caught) — the rival offers no such
guarantee.

## Honest limits / what blocks the full 20-report test
- One prose report + one table-dense report; no outside holder, no sealed post-cutoff
  correction list, no second blind human reader. 4-in-27 style numbers are not an error rate.
- Only gov.uk asset PDFs are reachable here. Many cited sources (the Phase-1 evaluations,
  ONS/NAO data, journals) cannot be fetched, so genuine claims land on source-not-found. An
  outside holder on the open web would fetch them; that is the gating dependency.
- Source resolution for tag-less reports is heuristic: footnote/paragraph numbers still leak
  into the claim set (Phase 3 "label/footnote" set-aside is imperfect; e.g. running-header
  page numbers were briefly mis-read as footnotes), and sibling-figure matching to "self" is
  a weak cue.
- Model-cost to verdict all ~3,000 claims of a table-dense report was sampled, not run at
  scale — exactly the budget question the brief wants priced before a real trial.
