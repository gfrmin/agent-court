# Stopping an exam early

An exam for coding agents such as SWE-bench Verified has 500 tasks, and a full run costs money (a median of $172 in the runs with cost data in the public repository). Often the question behind a run is narrow: is the new version better than the old one, worse, or within 4 points of it? This package runs the exam one task at a time, in an order it chooses, and stops as soon as that question is answered at a stated error rate.

On 45 held-out systems it answered the question for pairs less than 5 points apart with **53% of the tasks saved and 0.6% wrong verdicts**, using the old version's results already on file. The method is not new, and the measurement has limits; both are set out below.

## What is here

- `stopping.py`: the method, as a library and a command. Python 3.9 or later and numpy.
- `reproduce.py`: rebuilds the measurement from the public `SWE-bench/experiments` repository. About 40 seconds on four cores.
- `tests/`: unit tests on made-up results. They find bugs and are not a measurement. `python3 -m unittest discover -s tests`, 3 seconds.

No data is kept in this folder. `reproduce.py` fetches the result files (5 MB) at a pinned commit, or reads a checkout you already have.

## How it works

1. **Random order, with guesses.** Before each draw the library writes down a guess of (new minus old) for every task left and a probability of drawing each. Tasks whose outcome is least certain are drawn more often. After the result it forms a number whose average over the draw is exactly the full-exam gap, whatever the guesses were. Good guesses make it less noisy. Bad guesses cost tasks but cannot make the verdict wrong more often.
2. **Bets.** For a claim such as "the gap is at most zero" it places bets that lose on average if the claim is true. When the stake has grown 20-fold the claim is rejected. A true claim is rejected at most 5% of the time, however long the exam runs and whenever it stops.
3. **Three verdicts.** "Better" needs "gap at most zero" rejected. "Worse" needs "gap at least zero" rejected. "Within 4 points" needs both "4 or more points better" and "4 or more points worse" rejected.
4. **Where the guesses come from.** A small model of which tasks systems pass, fitted on earlier systems and updated after every result. When the old version's results are on file they enter the model too, and only the new version's outcome is uncertain. Without any earlier systems the order is plain random and the guesses are zero.

**The stated error rate.** Each one-sided test has error rate alpha (5% by default). A wrong verdict needs a true claim rejected, and at most two true claims can lead to one, so wrong verdicts are at most 2 × alpha = 10% in the worst case, and at most 5% when the true gap is not zero and lies inside the margin. The measured rate was far below both. The chance in these statements is the random order of tasks, nothing else.

## Use

```python
from stopping import Comparison, Predictor

predictor = Predictor.fit(past)          # systems x tasks array of 0/1: earlier systems, not the two compared
exam = Comparison(500, old=old_results, predictor=predictor, margin_points=4, seed=2026)
while not exam.done:
    task = exam.next_task()
    exam.record(task, passed=run_new_version_on(task))
print(exam.verdict)                      # for example Verdict(label='within', tasks_used=212, code=0)
```

Fix the seed before the exam starts. Leave out `predictor` for a plain random order, `old` if the old version is being run alongside (then pass `old_passed=` to `record`), and `margin_points` to ask only "which is better?".

```bash
# asks for one task at a time on standard output; answer pass or fail on standard input
python3 stopping.py --old old.json --past earlier/*.json --margin 4

# or replay a finished run, to see where it would have stopped
python3 stopping.py --old old.json --past earlier/*.json --new new.json
```

A results file is a JSON object `{"task": true, ...}`, or SWE-bench's `{"resolved": [...]}` together with `--tasks FILE` (one task name per line). The last line of output is JSON with the verdict, the tasks used and the error bound.

## The measurement

```bash
python3 reproduce.py                  # clones SWE-bench/experiments at commit 40f164d5 (3 September 2026)
python3 reproduce.py --repo CHECKOUT  # or reads a local checkout
```

The data are the results of every system submitted to SWE-bench Verified: 135 at that commit, 129 after dropping those that resolved 10% of tasks or fewer and exact repeats. Ordered by the date in their names, the 84 oldest (April 2024 to May 2025) fit the model and the 45 newest (June 2025 to September 2026) are compared with each other, every pair in both directions, 1,980 runs. The settings (six factors, half the draw probability spread evenly, the extra stake) were chosen on the older 84 alone, before the 45 were touched. "Truth" is the verdict from all 500 tasks. "Better" counts as right whenever the new version's full score is higher, "within" whenever the full scores are less than 4 points apart.

Output of `reproduce.py`, run on 27 December 2026 (36 seconds):

**Table 1. Better, worse or within 4 points? Pairs less than 5 points apart, 652 runs.**

| How the exam is run | Tasks saved, mean | median | Wrong verdicts |
|---|---|---|---|
| Old version's results on file, with the model | **52.7%** | 51.6% | **0.6%** |
| Model only, old version's results not used | 41.8% | 39.1% | 0.9% |
| Plain random order, no model | 36.1% | 31.0% | 0.6% |
| A fixed random 100 tasks, verdict read off them | 80.0% | 80.0% | 12.4% |

The last row is the plain rival. It was not in the original notes: the verdict is "within" if the gap on the 100 tasks is under 4 points and otherwise its sign, scored the same way, 200 draws for each pair.

**Table 2. The same question by size of the true gap, all 1,980 runs: tasks saved (wrong verdicts).**

| True gap, points | Runs | Old on file | Model only | Plain |
|---|---|---|---|---|
| under 1 | 156 | 48.5% (0.6%) | 39.5% (2.6%) | 31.1% (1.3%) |
| 1 to 2 | 110 | 47.5% (0.0%) | 36.0% (0.0%) | 28.2% (0.0%) |
| 2 to 3 | 124 | 46.0% (0.0%) | 37.1% (0.0%) | 29.6% (0.0%) |
| 3 to 5 | 262 | 60.4% (1.1%) | 47.8% (0.8%) | 45.6% (0.8%) |
| 5 to 10 | 332 | 76.1% (0.0%) | 68.4% (0.0%) | 66.9% (0.6%) |
| 10 to 20 | 382 | 91.2% (0.0%) | 87.3% (0.0%) | 85.8% (0.0%) |
| 20 or more | 614 | 96.3% (0.0%) | 93.9% (0.0%) | 94.4% (0.0%) |
| all | 1,980 | 77.6% (0.2%) | 71.2% (0.3%) | 69.0% (0.3%) |

**Table 3. A fixed random 100 tasks: how often the better system on them is the better on all 500.**

| True gap, points | under 1 | 1 to 2 | 2 to 3 | 3 to 5 | 5 to 10 | 10 or more |
|---|---|---|---|---|---|---|
| Agreement | 50% | 62% | 72% | 84% | 96% | 100% |

**Table 4. "Which is better?" with no margin: share of the 500 tasks needed, mean (wrong verdicts).** This is the first held-out measurement: 990 pairs, three orders each, 2,931 runs with a non-zero gap, without the extra model-sized stake.

| True gap, points | Runs | Plain | Model, both versions new | Old on file |
|---|---|---|---|---|
| under 1 | 195 | 95% (0.5%) | 96% (1.0%) | 96% (0.5%) |
| 1 to 2 | 165 | 87% (0.0%) | 85% (0.6%) | 79% (0.0%) |
| 2 to 3 | 186 | 75% (1.1%) | 71% (0.5%) | 58% (0.0%) |
| 3 to 5 | 393 | 56% (0.0%) | 52% (0.0%) | 41% (0.0%) |
| 5 to 10 | 498 | 33% (0.0%) | 30% (0.0%) | 23% (0.0%) |
| 10 to 20 | 573 | 14% (0.0%) | 13% (0.0%) | 10% (0.0%) |
| 20 or more | 921 | 6% (0.0%) | 7% (0.0%) | 5% (0.0%) |
| all | 2,931 | 34% (0.1%), median 17% | 32% (0.1%), median 16% | 27% (0.0%), median 13% |

### What the tables say

- Stopping early is most of the gain. The model and the old version's results on file add to it: 36% saved with neither, 53% with both (table 1).
- Without a margin, versions less than a point apart need nearly the whole exam (table 4). The saving on close versions exists only because "within 4 points" is accepted as an answer.
- A fixed 100 tasks saves more, 80%, and is wrong far more often on close pairs: 12.4% against 0.6% (table 1). On pairs 5 or more points apart it is right 96% of the time or more (table 3). The advantage of stopping by bets is that the gap need not be known beforehand.

### Differences from the notes

The notes are `notes/evals.md` of the trial this package came from. Every figure they give for these tables is reproduced, with one exception.

- **Fixed 100 tasks at gaps of 3 to 5 points: 84%, not the 91% in the notes.** Rerunning the original script also gives 84%. The 91% is its figure for 150 tasks, read from the wrong column. The 96% (5 to 10 points) and 72% (2 to 3) stand.
- The notes give the error rate as 5%. That is the rate of each one-sided test. For the three-way verdict the bound is 10% in the worst case, as explained above. No measured figure changes.
- The original code needed numba. This version needs only numpy. On 200 sampled runs it stopped at the same task with the same verdict as the original, and every table figure equals the original scripts' output when rerun.
- The fixed-100 row of table 1 is new.
- Not rebuilt here: the "no more than 5 points worse" question, score estimates to within 2 or 3 points, SWE-bench Lite, and the weighting by task cost (which moved the shares by 1 to 2 points).

## Limits

- **The 4-point question was added after seeing the first held-out results** (table 4). The 53% is therefore not a clean held-out figure: the question was chosen with the held-out systems in view, though the method's settings were not.
- **Pairs share systems.** The 1,980 runs come from 45 systems, so they are not independent, and each pair appears in both directions. No interval is given around 53% or 0.6% for that reason.
- **Each system ran once.** The guarantee covers the luck of which tasks were drawn. It does not cover whether a second run of the same system would give the same verdict. That needs repeated runs, which the public data do not have.
- **Tests run in parallel.** Stopping early saves money only if tasks are started in waves and the remaining waves are cancelled. This library hands out one task at a time. Tasks already started when the verdict arrives are paid for. Waves were not built or measured here.
- **One exam, one period.** All figures are from SWE-bench Verified. The trial found smaller savings on SWE-bench Lite (300 tasks). A private exam has few earlier systems, so the model starts weak and the saving will be nearer the plain row.
- **Tasks stand in for money.** The saving is counted in tasks. In the trial, weighting tasks by approximate cost moved the shares by 1 to 2 points.
- **29 of the 500 tasks were resolved by no system.** They count as failures for everyone. Their names are not in the result files and are not needed.
- **Dates are those in the submission names**, which is when results were submitted, not when the systems were built.

## The method is not new

These were found by search and seen only in summary; none of the papers was read.

- Wu, Nair and Candès, "FAQ" (arXiv [2601.20251](https://arxiv.org/abs/2601.20251)): a predictor built from other models, active choice of questions and a guarantee, for estimating scores. The closest neighbour.
- CELEUS (arXiv [2606.20820](https://arxiv.org/pdf/2606.20820)): stopping evaluations with e-processes.
- Hsu and Shekhar (arXiv [2607.17409](https://arxiv.org/abs/2607.17409)): betting with predictions from past models.
- AgentAssay (arXiv [2603.02601](https://arxiv.org/abs/2603.02601)): sequential regression tests for agents, already a package.
- Task filtering (arXiv [2603.23749](https://arxiv.org/pdf/2603.23749)) and EarlyEval (arXiv [2609.02783](https://arxiv.org/pdf/2609.02783)), which cut cost by other means.

What this package adds is narrow: the paired old-against-new release question, with the old version's results on file and "close enough" as an answer, measured on public data that anyone can rerun.
