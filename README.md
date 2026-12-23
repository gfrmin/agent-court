# A Court for Agents

The book about [jack](https://github.com/renavondata/jack), *A Court for Agents*, by Guy Freeman, drafted with Claude sessions in two roles. This repository holds the book only; essays on gfrm.in are written and published from `gfrmin/gfrminsite` by other sessions (plan D47).

- **the author** writes `plan.md`, `chapters/`, `sources.md`, `data/facts.toml`, `tools/` and `data/recompute-*.md`;
- **counsel** (jack's counsel session) writes only `data/<layer>-exit.md` and `data/counsel-notes.md`.

Neither writes to jack. Every number in a draft carries a provenance tag pointing at an entry of jack's `log.jsonl` by seq, or a tool run on a named commit (see `plan.md` §2), so any reader can recompute it.

**Findings** — something the book finds wrong in a court document or in jack's committed evidence — are written in `QUESTIONS.md`, addressed to counsel. Since 6 December 2026 the author opens no issue on [`renavondata/jack`](https://github.com/renavondata/jack) and comments on none (plan D65, which suspends D48). The book's own work is tracked as issues here: `gap` (a section waiting on the record), `nice-to-have`, `source` (a text the author needs), `erratum`, `site`, `paper`, with milestones for the editions — the first edition cuts at C3's exit. **Papers** live in `papers/<slug>/` and are checked with the chapters but not published at `/book/` (plan D60). **Essays** are not drafted here (plan D47).

The founding essay is [The Science Was Done. The Engineering Wasn't.](https://gfrm.in/posts/the-science-was-done/) (1 November 2026).

## Reading the book

The book's home is <https://gfrm.in/book/>: gfrmin/gfrminsite's publish workflow checks out this repository and builds `chapters/` with [mdBook](https://rust-lang.github.io/mdBook/) into `/book/` on every deploy, nightly, and whenever this repository's `book` workflow dispatches it. The `book` workflow here builds on every change (a red build is a broken chapter) and keeps the site as an artifact. The site carries a draft banner until the first edition; `sources.md` and `plan.md` are back matter. To build locally: `mdbook build` at the repository root, then open `book-site/index.html`.

The prose keeps its numbers, names and quotations literal; `tools/check_book.py` checks them. The figures the argument rests on are in `data/facts.toml` with the jack commit each was recomputed at and how, and a figure not yet registered is unchecked until the first edition's pass (plan D45); the checker recomputes each registered figure, and fails if any chapter prints a different number in the same phrase, if a count the book makes of itself is wrong, if an Author (Year) has no entry in `sources.md` (or an entry is cited nowhere, or its "Ch. …" clause does not name exactly the chapters that cite it), or if a quotation of a jack document is not verbatim at the commit the chapter pins. It runs before every build. Locally: `tools/check_book.py --jack PATH-TO-JACK-CLONE`, or `--no-jack` for the checks that need no clone. To change a figure, change its `commit` and `value` together and fix every place the checker names.
