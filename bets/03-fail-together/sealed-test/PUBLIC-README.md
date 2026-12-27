# Job 3, public folder: everything the builder may read

Source: the public `SWE-bench/experiments` repository at commit 40f164d (SWE-bench Verified, 500 jobs).
Every Verified submission with per-task results is used: **175 systems** (135 with `results/results.json`, 40 with only
`per_instance_details.json`). No system was dropped for a low score, and no two rows are identical.
Each system is dated by its folder's date prefix.

- **Old systems: 116** (20231010 to 20250803). **New systems: 59** (20250804 to 20260901), sealed.
  Two thirds of 175 is 116.7; the cut is at the nearest date boundary, so no date is split.
- **Known jobs: 300**, drawn at random (numpy `default_rng(2026122703).choice(500, 300, replace=False)` over the sorted ids).
  **Unseen jobs: 200**. No result on an unseen job is in this folder, from any system.

## Files
| file | what |
|---|---|
| `old_known.npz` | `M` (116 x 300, 1 = solved), `systems` (folder names, oldest first), `dates`, `job_ids` (same order as `known_ids.json`) |
| `systems_old.json` | one record per old system, same order as `old_known.npz`: `name`, `date`, `published` (what the submission's `metadata.yaml` says: `info`, `tags`; and `readme_redacted`), `extracted` (the holder's reading of the underlying model: `models`, `makers`, `primary_model`, `primary_maker`, `n_models`, `source`, `agent`, `attempts`) |
| `jobs.json` | all 500 jobs: `id`, `repo`, `statement`, `known` (true/false) |
| `known_ids.json` | the 300 known job ids, in the column order of every audit |
| `split.json` | a rehearsal split on this folder alone (below) |
| `SHARED-FAULT.md` | the side analysis: do systems on the same model fail the same jobs, beyond job difficulty? |

Withheld from the metadata, for old and new systems alike, because the published totals cover the unseen jobs:
`info.resolved`, `instance_calls`, `instance_cost`, `cost` (and `logo`, `commit`); in each README every fenced code block and
every line with a figure, a percentage, a fraction, a task id or the words resolved/score/accuracy/instances.
The `systems_meta` passed to `forecast` at scoring time has exactly the same shape and the same things withheld.

`extracted` is best effort: a table of name patterns applied to `tags.model`, then `tags.model_display`, `info.name`, the
folder name. 24 old systems name no model (`primary_model: null`); 16 name several (the first is taken as primary).
`claude-3-5-sonnet` without a date is dated by the submission date. The raw `tags` are kept beside it; check it yourself.

Job statements: huggingface.co is blocked here. `kimjune01/swebench-verified` holds only 136 of the 500 rows, so the
statements come from `hyang0129/onlycodes` (`problems/swe/swebench-verified/*.yaml`, all 500); the 136 that both hold are
identical after whitespace is normalised. Only id, repo and statement were read.

## How the model is scored
`python3 score.py <package_dir> <out.json>` (the holder runs it). The package holds `model.py` with
`forecast(audit, systems_meta, jobs_meta)` as in SPEC.md, whatever its `fit` step wrote, and `MODEL_SHA256SUMS`: one
`sha256  relative/path` line for every other file in the package (`sha256sum` format). The scorer refuses to run if that
list is missing, incomplete or stale; only then does it read the sealed seed.
`audit` is (n, 300) in the order of `known_ids.json`; `systems_meta` are records like those in `systems_old.json`;
`jobs_meta` are `{id, repo, statement}`. `forecast` is called about 2,020 times (2,000 books of 20 x 20, 20 block books
of about 30 x 20, one whole book of 59 x 200) on 4 cores: under 10 s is the rule, but aim for well under 0.5 s a call.
`count_pmf` rows are renormalised and floored at 1e-12 before the log.

## The bar: the three rivals on a rehearsal split of this folder
`split.json`: the newest quarter of the old systems (29, from 20250524) plays "new"; a random third of the known jobs
(100) plays "unseen"; the rivals are fitted on the other 87 systems x 200 jobs. 2,000 books of 20 x 20. Observed failure
share of the held-out attempts: 43.5%; on 19% of the held-out jobs at least 90% of the 29 systems fail.
Reproduce with `python3 score.py --public-split out.json [package_dir]` (no sealed data is read).

| rival | log loss of the count (95% interval) | ratio to independence | ceiling held (target 90-98%) | mean ceiling, share of n x k | 10 disjoint books: log loss, ceilings held | whole book 29 x 100: log loss, ceiling share, held |
|---|---|---|---|---|---|---|
| independence | 7.38 (6.23 to 8.56) | 1 | 78.6% (55 to 100) | 0.485 | 5.59, 9 of 10 | 10.20, 0.462, yes |
| hard jobs | **2.79 (2.70 to 2.88)** | **0.378 (0.32 to 0.46)** | 98.0% (93 to 100) | 0.567 | 2.52, 10 of 10 | 3.12, 0.500, yes |
| three scenarios | 4.81 (4.30 to 5.32) | 0.652 (0.56 to 0.75) | 100% | 0.754 | 3.97, 10 of 10 | 6.03, 0.764, yes |

So "20% below independence" is cleared by the plain hard-jobs model with room to spare (62% below here). The bar that
matters is **hard jobs**: a model has to beat about 2.79 on this split, with ceilings that hold 90 to 98% of the time and
are not wider than its 0.567. The rehearsal is kinder than the real test: the real new systems are a year newer than the
old ones, and stronger.

Intervals are a two-way bootstrap over jobs and systems in first-order form (forecasts are not recomputed for each
resample; see `boot` in `score.py`). With 29 systems and 100 jobs the coverage intervals are wide.

The rivals (`../rivals.py`): independence (own audit failure rate with a half-count, independent everywhere); hard jobs
(Rasch, P(solve) = sigmoid(ability - difficulty); difficulty distribution a three-part Gaussian mixture fitted by marginal
maximum likelihood with the difficulty integrated on a grid; a new agent's ability is the maximum-likelihood value on its
audit, each known job's difficulty integrated against its posterior from the old systems; an unseen job's difficulty is a
fresh draw); three scenarios (94% independence, 5% every failure rate doubled, 1% all fail; one scenario per job for the
count, one per book for the total).
