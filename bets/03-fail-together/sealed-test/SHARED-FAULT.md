# Is anything beyond hard jobs there?

Old systems x known jobs only (116 systems x 300 jobs). Nothing sealed was used.

## Method
1. Remove job difficulty and system ability: the hard-jobs rival (`rivals.py`: Rasch, P(solve) = sigmoid(ability - difficulty), difficulty distribution fitted by marginal maximum likelihood) gives each attempt a failure probability q, the job's difficulty integrated against its posterior.
2. For each pair of systems: (a) the correlation over jobs of their standardised residuals (failure - q)/sqrt(q(1-q)); (b) jobs both fail, divided by the number expected if they failed independently given difficulty (sum of q_a q_b).
3. Group the pairs by the underlying model extracted from the published metadata (`systems_old.json`, field `extracted.primary_model`: the first model the submission names). 92 of 116 old systems name a model; the 24 that do not, and 5 systems that solve under 5% of jobs, are left out. Models with two or more systems: claude-3-5-sonnet-20241022 (22), claude-sonnet-4 (12), claude-3-7-sonnet (8), gpt-4o-2024-05-13 (4), gpt-4o-2024-08-06 (3), qwen2-5 (3), qwen2-5-coder-32b (3), claude-3-opus (2), gpt-4-1106-preview (2), lingma-swe-gpt-72b (2), lingma-swe-gpt-7b (2), gemini-2-0-flash (2), o4-mini (2), o3 (2), claude-opus-4 (2), deepswe-preview (2).
4. Intervals: 95%, bootstrap resampling jobs and systems together (1,000 replicates). The p-value shuffles the model labels among the systems (2,000 shuffles).

## Result

| pairs | number of pairs | mean residual correlation (95% interval) | joint failures, observed / expected (95% interval) |
|---|---|---|---|
| same model | 348 | 0.055 (0.022 to 0.104) | 1.044 (1.010 to 1.081) |
| same maker, different model | 888 | -0.004 (-0.021 to 0.016) | 1.004 (0.978 to 1.027) |
| different maker | 2505 | -0.011 (-0.021 to -0.001) | 0.995 (0.978 to 1.011) |
| same model, both single-model systems | 165 | 0.060 (0.018 to 0.128) | 1.041 (1.001 to 1.082) |
| different model (all) | 3393 | -0.009 (-0.015 to -0.002) | 0.997 (0.980 to 1.011) |

Same model minus different model, residual correlation: **0.064 (95% interval 0.028 to 0.113)**; label-shuffle p = 0.0005.
Joint-failure ratio, same model over different model: **1.047 (1.014 to 1.083)**.

## Reading it
- A residual correlation of 0 and a ratio of 1 mean that difficulty and ability explain the joint failures. The different-maker row shows what the one-parameter model leaves even between unrelated systems (jobs are not hard on one scale only).
- The same-model excess is the part that a shared underlying model adds on top of that. It is a correlation of residuals, not a count of catastrophes.
- Limits: the model label is the first model named in the metadata; multi-model systems are counted under it; 24 systems name none. Systems that share a model often share a date, a scaffold lineage and an ability level too, so this is association, not the effect of the model. One exam, each system run once.
