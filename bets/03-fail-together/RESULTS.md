# Results, 27 December 2026

The question: when many AI agents attempt the same jobs, how many fail together, and can that be forecast for agents and jobs never seen?

## The sealed test (scored once)

Data: every system with per-task results on SWE-bench Verified in the public SWE-bench/experiments repository: 175 systems, 500 real coding tasks. The 116 oldest systems and 300 of the jobs were open to the builder. The 59 newest systems, and all results on the other 200 jobs, were held by a separate session and opened once, after the model's files were hashed. The test is fixed in `sealed-test/SPEC.md`; full output in `sealed-test/score.json`.

Each of 2,000 books: 20 of the new systems, audited on the 300 known jobs, then attempting 20 unseen jobs. Forecast: how many of the 20 fail each job, and a 95% ceiling on the book's 400 attempts.

| | Forecast error (log loss, lower is better) | Against independence | 95% ceiling held (target 90 to 98%) | Ceiling, share of attempts |
|---|---|---|---|---|
| **This model** | 2.73 | 66% lower | 88% | 47% |
| Each agent independent (the usual way) | 8.05 | | 49% | 37% |
| "Some jobs are hard for everyone" (plain model) | 2.73 | 66% lower | 87% | 46% |
| Three hand-written scenarios | 5.02 | 38% lower | 99.9% | 62% |

On 20 books that share no job, the model's ceiling held on 18 and independence's on 6. On the whole book (59 systems x 200 jobs, 4,466 failures) the model's ceiling of 4,487 held; independence's 4,051 did not. On 17% of unseen jobs at least nine in ten of the new systems failed.

## What it means

- Treating agents as independent is badly wrong: its "95%" ceiling held half the time.
- The target of beating independence by 20% is met (66%). The ceiling target is narrowly missed on the 2,000 overlapping books (88% against 90 to 98%; the interval, 74% to 100%, includes the target) and met on the 20 separate ones (90%).
- **The model is no better than the plain one** (ratio 0.999, interval 0.995 to 1.004). In this exam, failing together is almost entirely jobs that are hard for everyone. Nothing knowable about a job beforehand (repository, the text of the issue) predicted its difficulty. Systems built on the same underlying model do fail the same jobs more than others, but only a little: residual correlation 0.06 (0.03 to 0.11), joint failures 5% above expectation (`sealed-test/SHARED-FAULT.md`).
- So, on this evidence, the thing to price is "a job arrives that nobody's agent can do", not "one vendor's model has a fault". That is a finding against the idea as first pitched, and the brief said to stop and say so.

## Limits

Failed coding tasks, not money. One exam; each system ran once; no shared model or tool was changed to see what breaks, which is the only way to test a shared fault directly and costs model time. The unseen jobs are one random 200.

## A forecast that can be checked later

`FORECAST-NEXT.md` and `forecast_next.json`: for the next 20 systems published on SWE-bench Verified after 27 December 2026, how many of the 20 will fail each known job. Its SHA-256 is in the commit that adds it.
