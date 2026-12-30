# When is a court needed? A free simulation, 29 December 2026

The question: an agent keeps proposing edits to itself. When does it need an independent court to decide which ones stay?

**The answer from this simulation:**
- **Someone other than the agent must count every try.** Without that, every rule tried here gets worse, and most fail.
- **Score each task once, not each attempt.** Repeated attempts at one task are linked, and rules that count them one by one fail badly when tasks are few. This matters as much for an ordinary test as for betting.
- **If the stopping point is fixed, betting is not needed.** An ordinary test per task, with a bar that rises at each try, held at about 5% and accepted more real gains.
- **If the agent chooses when to stop, betting earns its place.** One bet per task stayed at 2.3% or less; the ordinary test per task reached 31%. The price is power: with 30 tasks betting accepts few real gains, and with 7 it cannot accept anything.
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

**A flaw in the court as `05-self-improving/gates.py` codes it.** Its evidence book is never reset, so one good edit can carry later bad ones through: 27% of runs in that same setting, while keeping only 9% of the gains. `gates.py` is this project's reading of jack's law. Jack itself was read afterwards (`jack_carry.py`, `output4.txt`, and the note of 30 December in `QUESTIONS.md`): it carries evidence between windows and past a promotion, but no single edit waits on that evidence, so this 27% does not describe jack. The sketch here also leaves out that gate's second test (liveness).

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

Parts 1 and 2 draw every attempt independently, which is too kind to every rule. Here each edit helps some tasks and hurts others, and gains nothing on average. 100 edits, about 300 paired attempts each, every try counted, bar rising, 1,000 runs a row. "Swing" is the average change per task, up or down. The table shows runs where a bad edit got in.

| Tasks x attempts | Swing | Ordinary, per attempt | Ordinary, per task | Ordinary, per task, agent stops when it likes | Betting, per attempt | Betting, per task |
|---|---|---|---|---|---|---|
| 300 x 1 | 23 points | 4.9% | 4.9% | 31% | 2.3% | 2.3% |
| 100 x 3 | 23 points | 12% | 3.8% | 22% | 7% | 0.9% |
| 30 x 10 | 9 points | 10% | 4.4% | 9% | 4% | 0% |
| 30 x 10 | 23 points | 57% | 5.2% | 10% | 60% | 0% |
| 7 x 43 | 9 points | 39% | 2.1% | - | 23% | 0% |
| 7 x 43 | 23 points | 100% | 2.5% | - | 100% | 0% |

Both betting columns let the agent stop at any point. The free-stopping ordinary column lets it stop from the 20th task on, so it does not apply to 7 tasks.

The chance of accepting a real gain of about 17 points on the first edit:

| Tasks x attempts | Ordinary, per task, fixed stop | Betting, per task |
|---|---|---|
| 300 x 1 | 99.7% | 96% |
| 100 x 3 | 99% | 89% |
| 30 x 10 | 90% | 22% |
| 7 x 43 | 23% | 0% |

**So the 0.9% in part 2 does not carry over to attempts linked by task.** Scoring per task repairs both kinds of test. Between them, the choice turns on who decides when to stop.

**The zeros at 7 tasks are arithmetic, not evidence of safety.** Seven bets can multiply the stake by at most 16, and the lowest bar is 40, so betting per task can never accept there. The ordinary test per task can accept only in its first three tries, before the bar passes what seven tasks can reach. So with 7 tasks, neither rule can keep improving an agent for long.

**On real attempts:** job 5 left 210 attempts by its unchanged starting agent on seven tasks, so any improvement found among them is false. Resampled by task over 100 looks, the ordinary test per attempt was fooled in 5.1% of runs and betting per attempt in 0.7%. Both per-task rules gave 0%, which is arithmetic for both: neither could have accepted anything. This is weak evidence: only two of the seven tasks ever fail, there is no edit in it, and it says nothing about accepting real gains.

## The predictions

They are in `PREDICTIONS.md`, as written before each run. They were kept in a local file and committed together with the results, so the repository does not prove the order.

| | Prediction | Result |
|---|---|---|
| 1 | "Best score" and the 5% test fail in over 90% of runs | Right |
| 2 | Fresh betting book with a rising bar stays under 5% | Right in part 1. Part 3 shows it must score per task |
| 3 | The never-reset book leaks after a real gain | Right only for large gains with 300 attempts (27%) or 100 (9%); 2.4% or less for 10-point gains |
| 4 | A test divided by a known number of edits is as good | Right, and an ordinary test with a rising bar does not even need the number |
| 5 | Without a count, both tests fail in most runs | **Wrong for betting:** 42% at worst, 2% to 4% when it cannot choose when to stop |
| 6 | With a count but free stopping, the ordinary test fails and betting holds | Right for independent attempts |
| 7 | With few tasks, betting attempt by attempt breaks 5% | Right |
| 8 | One bet per task holds, at a large cost in gains | Right with 30 tasks or fewer. With 100 or more the cost is small on the first edit, and grows with later tries |
| 9 | Betting holds on the real attempts | Right, on weak evidence |
| 10 | The ordinary test per task breaks 5% once the agent can stop when it likes; betting per task does not | Right (9% to 31%, against 2.3% or less) |

The first version of this file left out the ordinary test per task and credited betting with what scoring per task does. A review before merging caught it, along with a missing cap on the stake in `sim3.py`. Prediction 10 was written after that review, so it is not blind.

## What a paid test would need

Many different tasks that the agent passes about 20% to 60% of the time, not many attempts at a few. Job 5 found 29 usable tasks and few of them were hard, too few to accept any but large gains.

## Run it again

Needs Python 3.11 and numpy. Each takes a few seconds with four processes; the seeds are fixed.

```
python3 sim.py    # output1.txt
python3 sim2.py   # output2.txt
python3 sim3.py   # output3.txt
python3 jack_carry.py PATH-TO-JACK-CLONE   # output4.txt, about a minute
python3 jack_deadlines.py PATH-TO-JACK-CLONE   # output5.txt, about 80 seconds; needs gh
python3 jack_late_pages.py PATH-TO-JACK-CLONE   # output6.txt, about 70 seconds
```
