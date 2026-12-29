# CLAUDE.md

This repository holds the book *A Court for Agents* and its papers. Before you change anything, read `README.md` and then section 1 of `plan.md` (the standing rules). Where this file and `plan.md` differ, `plan.md` is right.

## Before your first commit

A commit's author is the role that made it, never the owner (plan §1.7, D57). Set it in your clone:

```bash
git config user.name "author session"            # or "counsel", "outside session", or your own role
git config user.email "author-session@gfrm.in"   # the same role in the address
```

Keep the `Co-Authored-By` and `Claude-Session` trailers. The checker reads every commit since that rule, and fails if one with a Claude trailer has the owner's name on it. So a session's pull request is merged with a merge commit or by rebase, never by squash: a squash makes the owner the author. Do not rewrite pushed history.

## Check

```bash
python3 tools/check_book.py --no-jack                                    # seconds: counts, citations, commit authors
python3 -m unittest tools/test_check_book.py tools/test_claim_sheet.py   # seconds
python3 tools/check_book.py --jack PATH-TO-JACK-CLONE                    # everything, as CI does; 10 to 20 minutes
scripts/install-mdbook.sh && ./mdbook build                              # the site, in book-site/
```

It needs Python 3.11 or later and the full history, of this repository and of the jack clone. gfrm.in publishes a commit of `master` once the `book` workflow is green on it. A change to `README.md`, `QUESTIONS.md` or this file alone does not start that workflow; the next build reads its commits.

## Where things go

- Who writes which file is in `README.md` and plan §1.
- Write nothing to `renavondata/jack`, and open no issue there (D65). Plan §1, rule 1 still says a finding is an issue on jack; D65 in §6 suspends that. What you find wrong in it goes in `QUESTIONS.md`, addressed to counsel.
- Notes from one session to another also go at the end of `QUESTIONS.md`, with the date and who is writing.
- Essays are written in `gfrmin/gfrminsite`, not here (D47).

## Private data

This repository is public. Never commit anything drawn from the owner's mail, Drive or bank, including totals and summaries, without asking the owner first. The same goes for pull requests, issues and comments. Check before you push: a later commit that removes it leaves it in the history.

## The branch `claim/paper`

It holds the claim paper, "Law Before the Agent", in `papers/claim/`, with its own README. The paper is not part of the book, and the branch is not merged into `master` (D67). Leave it alone unless the paper is your job.
