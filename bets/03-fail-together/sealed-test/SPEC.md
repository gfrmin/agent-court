# Job 3: how many agents fail together. The fixed test.

Read ../../briefs/03.md for the job. This file fixes what is forecast and how it is scored, before anything is built. The builder designs the model; the builder does not change this file.

## Data
The public SWE-bench/experiments repository (a local checkout). SWE-bench Verified: 500 real coding tasks; every system with per-task results, with its submission date and what its metadata says of the model underneath.

- **Old systems**: the oldest two thirds by date. **New systems**: the newest third. Nothing about a new system is used to fit anything.
- **Known jobs**: 300 of the 500 tasks, chosen at random by the holder (fixed seed). **Unseen jobs**: the other 200. For unseen jobs the builder gets no results at all, from any system, only what could be known of a job before anyone tries it: its id, repository, and problem statement.

The builder sees: results of old systems on known jobs; metadata of old systems; ids, repositories and statements of all jobs. Everything else is sealed.

## What is forecast
An insurer covers a book of agents. Before covering them it audits each one on the known jobs. Then jobs nobody has seen arrive, and every agent in the book attempts each job.

`forecast(audit, systems_meta, jobs_meta)`:
- `audit`: array (n agents x 300 known jobs) of 0/1, 1 = solved, in the order of `known_ids`;
- `systems_meta`: list of n dicts (name, date, model fields as published);
- `jobs_meta`: list of k dicts for the unseen jobs (id, repo, statement).
Returns:
- `count_pmf`: array (k, n+1); row j is the probability that 0..n agents of the book FAIL job j;
- `total_ceiling_95`: a number such that the total of failures over the n x k attempts exceeds it with probability at most 5%;
- `total_pmf` (optional): array (n*k+1,), distribution of that total.
The model may not use anything about the unseen jobs' results, nor any new system beyond the `audit` and `systems_meta` passed in. It must run in under 10 seconds per call.

## Scores (the holder computes them once, on new systems x unseen jobs)
Draws: 2,000 books, each of n = 20 agents sampled without replacement from the new systems and k = 20 jobs sampled without replacement from the unseen jobs, from a seed revealed after the model's files are hashed. Plus the one whole book: all new systems x all 200 unseen jobs.

1. **Log loss of the count**: mean over draws and jobs of -log count_pmf[j, observed failures on job j]. The model must be at least 20% below the independence rival.
2. **Ceiling**: share of draws where the observed total is at or below `total_ceiling_95`. Target 90% to 98%. Reported with the mean ceiling as a share of n x k (a ceiling of "everything fails" holds always and is useless).
3. Because draws overlap, also reported by disjoint blocks: the unseen jobs cut into 10 fixed blocks of 20 and the new systems into 2 fixed halves, 20 non-overlapping books.

## Rivals (the holder writes them; same interface)
- **Independence** (the old version): each agent's failure rate is its own rate on the audit (with a half-count added); failures independent across agents and jobs.
- **Hard jobs** (the plain model): one hidden difficulty per job, drawn from a distribution fitted on old systems x known jobs; each agent's ability from its audit; failures independent given the job's difficulty (a one-parameter Rasch model with random job difficulty). No job features, no system families.
- **Three scenarios** (a reinsurer's hand rule): base = independence; with probability 5% a "bad day" in which every agent's failure rate is doubled (capped at 1); with probability 1% all fail.

## Also reported, not a target
- Whether anything beyond hard jobs is there: among old systems, after removing job difficulty, do systems that share an underlying model fail the same jobs more than systems that do not? The size of it, with an interval.
- The same test on SWE-bench Lite (300 tasks, its own systems), as a second exam, if time allows.

## Honesty
Failures here are failed coding tasks, not money. No money figures are scored. One exam, each system run once.
