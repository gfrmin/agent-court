# numbercheck

First version of the Job-6 tool: check every number in a report against the sources it
cites, and flag any whose quoted source words do not verify. See the brief in
`big-bets/briefs/06.md` and the measurement in `RESULTS.md`.

Standard library + `pdfplumber` (already installed). Ideas (number extractor,
verbatim-quote checker, sentence splitter, the model-gives-verdict / script-checks-the-quote
design) are ported from `tools/claim_sheet.py`; this version is standalone and works on
reports that carry no provenance tags.

## Use

```bash
# extract claims, match sources, write claims.jsonl + a model sheet + a verdicts template
python -m numbercheck REPORT.pdf --sources SOURCES_DIR --out verdicts.jsonl
#   REPORT may be a .pdf or a pre-extracted .txt; SOURCES_DIR has one subdir per source
#   (each with a text.txt or a single .pdf). The report's own subdir is treated as "self".

# a model fills verdicts.jsonl: one row per claim, verdict in
#   {right, wrong, needs-a-caveat, source-not-found}, with source_loc "<source-id>:<line>"
#   and source_words quoted verbatim from that source.

# script-side guard: every quote must occur within 40 lines of its cited location
python -m numbercheck check --verdicts verdicts.jsonl --sources SOURCES_DIR

# human-readable report: every number, the source words beside it, the verdict
python -m numbercheck report --claims verdicts.claims.jsonl --verdicts verdicts.jsonl \
    --sources SOURCES_DIR --out report.md
```

## Layout
- `extract.py` — PDF/text → numbers, classification, set-aside, footnote detection.
- `sources.py` — source registry, claim→source matching, candidate-line lookup.
- `check.py` — the quote-verification guard.
- `textutil.py` — normalisation and verbatim-quote location (from claim_sheet).
- `__main__.py` — the CLI.

Example outputs for the two ESOS reports are in `examples/`; large sheets and the source
data stay under `big-bets/jobs/06/`.
