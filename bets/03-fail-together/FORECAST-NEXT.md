# A forecast to be checked later

Made 27 December 2026. File: `forecast_next.json`
(sha256 `5d5aaee4f99b3310bd3d4bce9aa5ede5485729969965494950b632763a90f575`). Written by `forecast_next.py` from `catmodel/params.npz`, which is fitted on all of
`public/`: 116 systems dated up to 3 August 2025, on the 300 known jobs.

## What is forecast

Take the public `SWE-bench/experiments` repository, folder `evaluation/verified`. **The book** is the first 20
systems, in order of the date prefix of their folder name, whose date prefix is later than `20261227` and which
publish per-task results; ties on a date are broken by folder name, A to Z.

For each of the 300 known jobs (`job_ids`, the same list as `public/known_ids.json`), `count_pmf` gives the
probability that 0, 1, ..., 20 of the book **fail** it. A system fails a job if the job's id is not in its list
of resolved tasks.

## How to score it

1. For each of the 300 jobs, count how many of the 20 systems failed it: c.
2. Log loss = the mean over the 300 jobs of -ln(count_pmf[job][c]).
3. Compare with 3.0445, the score of saying every count from 0 to 20 is equally likely. Lower is better. If the
   forecast is right, its own score should be near 1.64.
4. Also compare the observed mean failures per job with the forecast's 4.2 of 20.

If fewer than 20 such systems exist when it is scored, it is not scored. The jobs are not forecast as independent
of one another (the same assumption about ability runs through all 300), so only the per-job score above is
meant, not a distribution of the total.

## The assumption, which carries most of the weight

These systems do not exist yet, so there is no audit of them, and the half of the model that reads a book's own
audit cannot be used. What is left is the hard-jobs half: each known job keeps the difficulty the old systems
showed, and failures are independent given that difficulty. **The ability of the 20 systems is assumed**, not
measured:

- On the fitted scale the median old system stood at 1.48 in the three months to 3 August 2025 (best 2.73), and
  the median had risen by about 2.6 a year over the eighteen months before.
- The book is about a year and a half later. Three cases for its centre, mixed:

| case | weight | centre of ability | mean share of the 300 jobs solved, per system |
|---|---|---|---|
| the trend slows to a quarter | 30% | 2.46 | 73% |
| the trend halves | 40% | 3.43 | 80% |
| the trend continues | 30% | 5.38 | 89% |

- Within the book, abilities are spread about the centre with a standard deviation of 1.3 (the old systems'
  scatter about their trend was 1.35). Submissions include weak systems as well as strong ones.
- 5% of every job's forecast is spread evenly over 0 to 20, against the model being plainly wrong.

Taken together: about 4.2 of the 20 fail a job on average; on about 42% of jobs none fail; on about 8% of jobs
at least 18 of the 20 fail.

## What would make it wrong

- The ability guess. It uses no result later than 3 August 2025 and no knowledge of which systems were published
  since. If the 20 systems are much stronger or weaker than the three cases, the forecast will score badly, and
  that will be a fault of the assumption rather than of the count model.
- One scale of ability stretched a year and a half past the data. Jobs that every old system failed are given a
  difficulty the data barely pins down.
- Twenty systems submitted close together may share a model or a scaffold more than the old systems did. This
  forecast has no audit from which to see that.
