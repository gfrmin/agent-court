# When is a court needed? A free simulation, 29 December 2026

The question: an agent keeps proposing edits to itself. When does it need an independent court to decide which ones stay?

**The answer from this simulation:**
- **Someone other than the agent must count every try.** Without that, every rule tried here gets worse, and most fail.
- **One bet per task, with a bar that rises at each try, was the only rule here that held at 5% in every test it was put to.** It needs many different tasks, or it accepts nothing.
- **Betting is not needed for everything.** With independent attempts and a fixed stopping point, a stricter ordinary test was as safe and kept more of the real gains.
- **None of this needs jack in particular.** A trusted counter that the agent cannot touch would do.

No model was called and nothing was spent. The agents and edits are invented; one check uses real attempts from job 5.

## 1. Many tries, independent attempts (`sim.py`)

100 edits, all useless or harmful, 300 paired attempts each, 1,000 runs a row.

| Rule | Runs where a bad edit got in |
|---|---|
| Keep whatever scores better | 100% |
| Ordinary 5% test per edit | 92% |
| Betting, fresh book per edit, fixed bar of 20 | 69% |
| Ordinary test, bar rises with each try | 1.8% |
| Betting, fresh book per edit, bar rises with each try | 1.0% |
| The court as job 5 coded it | 0% |

When a tenth of the edits bring a 20-point gain, the ordinary test with a rising bar keeps 95% of those gains and betting keeps 77%. Even "keep whatever scores better" ends at about the same quality as the safe rules there (0.95), so safety is not always worth its price.

**A flaw in the court as `05-self-improving/gates.py` codes it.** Its evidence book is never reset, so one good edit can carry later bad ones through: 27% of runs in that same setting, while keeping only 9% of the gains. `gates.py` is this project's reading of jack's law. Whether jack itself behaves this way was not checked. The sketch here also leaves out that gate's second test (liveness).

## 2. Who counts, and who decides when to stop (`sim2.py`)

Same hostile agent, 2,000 runs a row. "Not counted" means each try is judged as if it were the first.

| Test | Tries counted | Agent stops when it likes | Bad edit got in |
|---|---|---|---|
| Ordinary | yes | no | 2.5% |
| Ordinary | yes | yes | 22% |
| Ordinary | no | no | 71% |
| Ordinary | no | yes | 100% |
| Betting | yes | no | 0.1% |
| Betting | yes | yes | 0.9% |
| Betting | no | no | 2.1% |
| Betting | no | yes | 42% |

## 3. The correction: attempts at one task are linked (`sim3.py`)

Parts 1 and 2 draw every attempt independently, which is too kind to every rule. Here each edit helps some tasks and hurts others, and gains nothing on average. 100 edits, about 300 paired attempts each, every try counted, 1,000 runs a row. The betting columns may stop at any point; the ordinary test may not.

| Tasks x attempts | Swing per task | Ordinary | Betting, attempt by attempt | Betting, one bet per task |
|---|---|---|---|---|
| 300 x 1 | 30 points | 4.9% | 2.3% | 2.3% |
| 100 x 3 | 30 points | 12% | 7% | 0.9% |
| 30 x 10 | 10 points | 10% | 4% | 0% |
| 30 x 10 | 30 points | 57% | 60% | 0% |
| 7 x 43 | 10 points | 39% | 23% | 0% |
| 7 x 43 | 30 points | 100% | 100% | 0% |

**So the 0.9% in part 2 does not carry over to attempts linked by task.** One bet per task repairs it at a price. The chance of accepting a real 20-point gain on the first edit is 96% with 300 tasks, 89% with 100, 24% with 30 and 0% with 7.

**On real attempts:** job 5 left 210 attempts by its unchanged starting agent, so any improvement found among them is false. Resampled by task over 100 looks, the ordinary test was fooled in 5.1% of runs, betting attempt by attempt in 0.7%, and one bet per task in 0%. This is weak evidence. Only two of the seven tasks ever fail, there is no edit in it, and it says nothing about accepting real gains.

## The predictions

They are in `PREDICTIONS.md`, as written before each run. They were kept in a local file and committed together with the results, so the repository does not prove the order.

| | Prediction | Result |
|---|---|---|
| 1 | "Best score" and the 5% test fail in over 90% of runs | Right |
| 2 | Fresh betting book with a rising bar stays under 5% | Right in part 1. Part 3 shows it needs one bet per task |
| 3 | The never-reset book leaks after a real gain | Right only for large gains with 300 attempts (27%) or 100 (9%); 2.4% or less for 10-point gains |
| 4 | A test divided by a known number of edits is as good | Right, and an ordinary test with a rising bar does not even need the number |
| 5 | Without a count, both tests fail in most runs | **Wrong for betting:** 42% at worst, 2% to 4% when it cannot choose when to stop |
| 6 | With a count but free stopping, the ordinary test fails and betting holds | Right for independent attempts |
| 7 | With few tasks, betting attempt by attempt breaks 5% | Right |
| 8 | One bet per task holds, at a large cost in gains | Right; the cost is small only with 100 tasks or more |
| 9 | Betting holds on the real attempts | Right, on weak evidence |

## What a paid test would need

Many different tasks that the agent passes about 20% to 60% of the time, not many attempts at a few. Job 5 found 29 usable tasks and few of them were hard, so a paid test on those would repeat the design that fails in part 3.

## Run it again

Needs Python 3.11 and numpy. Each takes a few seconds with four processes; the seeds are fixed.

```
python3 sim.py    # output1.txt
python3 sim2.py   # output2.txt
python3 sim3.py   # output3.txt
```
