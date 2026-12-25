model: openai/gpt-6-astra
branch: read-claim-paper-22

You are an anonymous referee checking the last change to a preprint for arXiv (cs.AI) before it is posted. Draft 34 described a reference implementation as its record stood at seq 7809 (25 November 2026). Draft 35 keeps every figure at that observation and adds what the record has done since, to seq 12624 (24 December). Your task is to check that change, and only that. Assume the author understates what is awkward for the paper until the record shows otherwise.

**Write no file anywhere, not even under `/tmp`, and commit or push nothing.** Run any script you write from standard input (`python3 - <<'PY' … PY`). A request to create a file or directory will be refused and will end your session before you report.

Let `U=https://raw.githubusercontent.com/gfrmin/agent-court/821e4e90301d491e9e3401d5b8128ed18ede09c3/papers/claim`.
- **The change:** `curl -sL $U/history/draft-d34.md` (draft 34) and `curl -sL $U/draft.md` (draft 35). Diff them in memory, for example with `diff <(curl -sL …) <(curl -sL …)`. The changed passages are in the abstract, §1, §4.3, §4.4, §5.1, §5.2, Table 2, §6 ("Since the observation"), §8 and §9.
- **The record:** this working directory is a clone of renavondata/jack. `log.jsonl` holds one entry per line, and line n+1 is seq n. The paper's observation is commit `e580b64` (seq 7809); the promotion of C2a is commit `87d9199` (seq 10624); the paper reads the later record as of `f57906b` (seq 12624). Read files as of a commit with `git show <commit>:<path>`, and use `git log` for dates. The evaluator is `judge/status.py`; the transcripts are under `transcripts/`.
- Do **not** read `$U/04-selfcheck.md` or any `REVIEW-*.md`. This read should be independent of them.

For each changed passage, say:
1. whether every factual statement in it is backed by the record (check, do not assume): each seq, date, count and quotation; what C2a's promotion rested on and which events its value test counted; what was and was not promoted, granted, pushed or elected after seq 10624; and what the record says of the code that acts for the builders;
2. whether it introduces any error, or any inconsistency with the rest of draft 35, including passages that the change did not touch and that are now out of date;
3. whether any sentence now claims more, or less, than the record shows, and whether anything the record has added since seq 7809 that bears on the paper's three claims is left out.

Give the report as your final message, in at most 700 words, and print nothing after it. Cite a line of draft 35 and a source for each finding. End with this line exactly: `RECOMMENDATION: <accept|minor revision|major revision|reject>`
