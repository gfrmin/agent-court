# Job 3: how many agents fail together

Built 27 December 2026 from the open part of the data alone (116 old systems x 300 known jobs of SWE-bench Verified).
The fixed test is `sealed-test/SPEC.md`; the scorer and the three rivals are the holder's `score.py` and `rivals.py` (in `sealed-test/`).
Nothing sealed was read. Failures here are failed coding tasks, not money.

**The sealed result, scored once after this file was written, is in `RESULTS.md`.**

## The short answer

**The model does not beat the plain "hard jobs" rival by a clear margin.** On the part of the public data kept
back until the design was frozen it scored 0.5% lower on count log loss (ratio 0.995, 95% interval 0.987 to 1.002),
with a ceiling that held 98.1% of the time, a hair above the 90 to 98% band, and was no lower than the rival's.
Both are far below independence (62% lower), so the "20% below independence" target is met, but the rival meets it
too. What we tried in order to do better, and why it did not work, is below.

## What the model does

`catmodel/model.py`, `forecast(audit, systems_meta, jobs_meta)`. Two parts, blended.

1. **The book's own audit.** The audit shows, for this very book, how many of its agents failed each known job.
   Known and unseen jobs come from the same pool, so those counts are a sample of the thing to be forecast, with
   every kind of dependence between the agents already in it: hard jobs, more than one kind of difficulty, agents
   that share a model. The first part is a histogram of those counts, each count spread 10% onto each neighbour.
2. **A hard-jobs prior.** The same kind of model as the rival (one hidden difficulty per job; `fit.py` follows
   `rivals.py` step for step), fitted on old systems. It steadies the histogram.

The forecast for a job is (histogram counts + 300 x prior) / (jobs audited + 300). With 300 audited jobs the two
parts weigh the same. Every unseen job gets the same distribution; `jobs_meta` is used only for its length and
`systems_meta` not at all (see "What did not help").

The ceiling is the 95% point of the sum of k such counts, widened because the per-job distribution is itself
estimated from a finite audit, and an error in its mean is shared by every job in the book. For 20 jobs the
widening is small; for the whole book of 200 jobs it raises the spread by about 15%.

`fit.py PUBLIC_DIR` refits `params.npz` from `old_known.npz`. A call takes about 0.002 s for a 20 x 20 book and 0.013 s for 59 x 200 (0.06 s at worst in the
scorer run). numpy only.

## Measured: the part kept back (the frozen design, scored once)

The holder's rehearsal split (`public/split.json`): the newest 29 old systems x 100 known jobs, which the design
never touched. The model and the rivals were fitted on the other 87 systems x 200 jobs
(`fit.py PUBLIC --rehearsal DIR`), then scored once with `score.py --public-split` (2,000 books of 20 x 20).
Full output: `results/holdout_public_split.json`.

| | count log loss (95% interval) | ratio to independence | ratio to hard jobs | ceiling held (target 90 to 98%) | mean ceiling, share of n x k | 10 disjoint books: log loss, held | whole book 29 x 100: log loss, ceiling share, held |
|---|---|---|---|---|---|---|---|
| **model** | 2.777 (2.68 to 2.87) | 0.376 (0.31 to 0.45) | **0.995 (0.987 to 1.002)** | 98.1% (94 to 100) | 0.569 | 2.508, 10 of 10 | 3.089, 0.504, yes |
| independence | 7.378 (6.23 to 8.56) | 1 | 2.643 | 78.6% (55 to 100) | 0.485 | 5.589, 9 of 10 | 10.195, 0.462, yes |
| hard jobs | 2.792 (2.70 to 2.88) | 0.378 (0.32 to 0.45) | 1 | 98.0% (93 to 100) | 0.567 | 2.519, 10 of 10 | 3.119, 0.500, yes |
| three scenarios | 4.812 (4.30 to 5.32) | 0.652 (0.56 to 0.75) | 1.724 | 100% | 0.754 | 3.974, 10 of 10 | 6.031, 0.764, yes |

**Our forecast of the sealed result**, from this table: count log loss within about 1% of hard jobs (ratio 0.99 to
1.00) and about 60% below independence; ceiling held about as often as the hard-jobs ceiling, near or just above
98% on the 20 x 20 books; mean ceiling within half a point of the rival's on the 20 x 20 books and a little
higher on the whole book, where the widening counts. The sealed systems are a year newer than anything fitted,
and the audit there has 300 jobs rather than 200, so the histogram half will weigh more; whether that helps is
not known.

## Measured: the inner split used to choose the design

Inside the 87 systems x 200 jobs: the newest 29 of the 87 played "new", a random third of the 200 jobs (67)
played "unseen", five different job splits, 80 books of 20 x 20 each. Scripts in `experiments/` (they import the
first version, kept as `v0_model.py` and `v0_fit.py`, and the holder's `rivals.py` from its scratch path).

| | count log loss | ratio to independence | ratio to hard jobs | ceiling held | mean ceiling, share of n x k |
|---|---|---|---|---|---|
| **model as frozen** | 2.846 | 0.377 | 0.997 | 97.8% | 0.530 |
| independence | 7.556 | 1 | 2.647 | 74.5% | 0.433 |
| hard jobs | 2.855 | 0.378 | 1 | 97.5% | 0.528 |
| three scenarios | 5.325 | 0.705 | 1.865 | 100% | 0.739 |
| histogram alone | 2.874 | 0.380 | 1.007 | 98.2% | 0.536 |

Only three numbers were chosen here: the weight of the prior (300), the spread onto neighbouring counts (10%),
and whether to widen the ceiling (yes). The gain of 0.3% on this split was already within its noise.

## What did not help

- **What is known of a job beforehand.** A difficulty index was built from the repository, 14 features of the
  statement (length, lines, code blocks, tracebacks and so on) and the difficulty of the ten known jobs with the
  most similar statements (tf-idf), by ridge regression on how the old systems did. Its leave-one-out R2 on job
  difficulty was between -0.09 and +0.01 (repository alone: -0.01). Weighting the audit histogram towards
  known jobs with a similar index made the count log loss worse or left it where it was (2.89 to 2.96, against
  2.89 unweighted; the best settings were those at which the weighting was all but switched off). The rank of the issue number within its repository had correlation -0.01 with difficulty. The one
  feature with any signal was the log of the statement's length (correlation 0.19, about 3.5% of the variance);
  that is worth at most about half a per cent of the log loss and was not built in.
- **The audit histogram on its own.** Worse than hard jobs with 133 audited jobs (2.874 against 2.855): its noise
  costs more than the rival's misfit.
- **A lower ceiling.** Without the widening the ceiling fell from 0.530 to 0.527 and held 97.5% on the inner split.
  Reading the 93% point instead of the 95% point gave 0.521 and 96.8%. Neither was adopted: a 95% ceiling should
  be the 95% point of an honest distribution, and one split is not enough to justify shading it.
- **Not built**: explicit groups of agents that share a model, and more than one kind of ability. The audit
  histogram already contains whatever either would add for the book in hand, and it added 0.3 to 0.5%. The
  holder's side analysis (`SHARED-FAULT.md`) puts the shared-model effect at a residual correlation of 0.06.

## Why there is so little room

A forecaster that knows nothing about a job can do no better than the true distribution of the count for that
book. The raw histogram is an unbiased estimate of that distribution and its noise costs about n / (2 x jobs
audited) = 0.075 nats on the inner split, where it scored 2.874. So the best possible job-blind score there is
about 2.80, and hard jobs, at 2.855, is within about 2% of it. Anything more has to come from telling jobs apart
before they are tried, and on this exam the repository and the statement do not do that.

## Limits

- One exam, each system run once. One public data set: the kept-back part shares its jobs' population and its
  era with what the design was chosen on. The real test is systems a year newer.
- The model's edge over hard jobs is inside its interval. It should be read as "the same".
- The ceiling held 98.1% on the kept-back part, just outside the band on the conservative side, as the rival's
  did (98.0%). It was not retuned after that score.
- The same forecast is given for every unseen job. The model cannot say which jobs will be the bad ones.
- The count that nearly everyone fails is forecast from how often that happened in the audit, not from any
  understanding of a shared fault. A fault that arrives after the audit (a provider outage, a changed tool) is
  outside it.
- No money figures. Failures only.

## Files

- `catmodel/`: `model.py`, `fit.py`, `params.npz` (fitted on all of public/), `MODEL_SHA256SUMS`. The scorer reads
  the hash list from inside the package directory, so it is there; `MODEL_SHA256SUMS` beside this file lists the
  same three files with their `catmodel/` paths (`sha256sum -c MODEL_SHA256SUMS`). The package is frozen.
- `tests/`: `python3 -m unittest discover tests` (under a second).
- `results/holdout_public_split.json`: the scorer's output for the table above.
- `experiments/`: the scripts behind the inner-split table and "What did not help".
- `FORECAST-NEXT.md`, `forecast_next.json`, `forecast_next.py`: a dated forecast for systems not yet published.
