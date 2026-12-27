# Read thirty, know the rest

Agents take thousands of actions in a month: payments, refunds, emails with money attached. Nobody can read them all. This package lets the owner read a few and get a statement about the whole month, such as:

> We are 95% sure that no more than 1% of this month's money went wrong.

If a read turns up an error the month does not fail. The statement gets weaker, and the package says how many more reads would restore it.

The tables in this file come from made-up months, which find faults in the method. The sealed test on real payment ledgers, and one real month of the owner's company, are in `RESULTS.md`.

## What it does

1. **Reconciles.** The ledger's total must equal the money that left the bank. If it does not, nothing is read and the month is not certified.
2. **Trusts what code has checked.** An action marked `checked` was verified exactly against a second document, for example payment equals invoice. It is taken as right and never read.
3. **Draws the unchecked actions at random, in proportion to their amounts**, in an order fixed by a seed that nobody knew when the ledger was fixed. A person reads them in that order and notes the wrong money in each.
4. **Bets.** After every read it updates a running test. The test may be looked at after any read, and reading may stop at any time, without spoiling the 5% error rate.
5. **States a ceiling**: the smallest share of the month's money for which it can say "95% sure no more than this went wrong". Under 1% is a certificate. Otherwise it gives the ceiling reached and the number of further reads needed if they are all clean.

The first sitting is 30 reads. With 90% of the money checked by code, a clean month was certified within it every time in the simulations below: 25 reads on average, 29 at most.

## A month, step by step

```bash
# 1. The month closes. Fix the ledger and write its hash down where the agents cannot change it.
python -m readthirty commit ledger.csv

# 2. Only now reveal a seed. Either make one,
python -m readthirty seed
#    or take a public number that did not exist at step 1.

# 3. What to read, in order. --template writes a reads.csv to fill in.
python -m readthirty draw ledger.csv meta.json --seed HEX --template reads.csv

# 4. The statement. With --sign, it is signed with an SSH key (ssh-keygen -Y sign).
python -m readthirty verdict ledger.csv meta.json --seed HEX reads.csv --sign ~/.ssh/id_ed25519

# 5. If it says "not certified yet": read the next batch and run verdict again.
python -m readthirty draw ledger.csv meta.json --seed HEX --reads reads.csv --template reads.csv
```

Files:

- `ledger.csv`: `id,date,payee,kind,amount,checked`. One row per action, `amount` above zero, `checked` 1 or 0.
- `meta.json`: `{"month": "...", "source": "...", "bank_total": 12345.67}`. The bank total comes from the bank, not from the ledger.
- `reads.csv`: `id,wrong`. The wrong money the reader found in that action; 0 if none. An empty cell means "not read yet".

`draw` and `verdict` accept `--commitment HASH` (the hash from step 1) and `--seed-commitment HASH`; a mismatch means no certificate. `verdict` exits with 0 when the month is certified and 1 when it is not.

### Why commit first and reveal after

The agents must not be able to guess which actions will be read, and anyone must be able to check afterwards that the right ones were. So:

- the ledger is fixed first, and its SHA-256 hash recorded somewhere the agents cannot alter;
- the seed is revealed after that;
- every random number is taken from SHAKE-256 of the text `readthirty/draw/v1`, a zero byte, the 32 bytes of the ledger hash, and the seed.

Change one character of the ledger and the whole reading order changes, so a ledger edited after the seed is known is caught by its hash. If the owner makes the seed, `python -m readthirty seed` also prints a commitment to it. Publishing that before the month closes shows that the seed was not picked to suit the ledger either.

The ledger hash is SHA-256 over the rows sorted by `id`, each written as a JSON list of its six fields with the amount in one fixed spelling (`ledger.py`). Anyone holding the ledger and the seed can recompute the order with twenty lines of code; `tests/test_draw.py` does so using only `hashlib` and `math`. The recipe: sort the rows by `id`; row number *p* takes bytes 8*p* to 8*p*+7 of the stream as a big-endian integer; its top 53 bits *v* give *u* = (*v* + ½) / 2⁵³; the action's key is −ln(*u*) / amount; unchecked actions are read in increasing key.

## From Python

```python
from readthirty import audit, rival_uniform, rival_money

result = audit(ledger_rows, bank_total, reader, seed, target=0.01, alpha=0.05, max_reads=None)
```

- `ledger_rows`: dicts as `csv.DictReader` gives them, or sequences in column order.
- `reader(id)`: the wrong money a person found on reading that action.
- `seed`: bytes.
- `max_reads=None` means the first sitting of 30. A larger cap continues the same order, so asking for more reads never changes the reads already made.

The result is a dict:

| Key | Meaning |
|---|---|
| `certified` | `True`: "95% sure no more than `target` of the money went wrong" |
| `ceiling` | smallest share that can be stated at that confidence so far |
| `reads`, `read_ids`, `read_wrong` | distinct actions read, in order, and the wrong money found in each |
| `flags` | reasons for doubt, e.g. `"ledger does not match bank"` |
| `extra_reads_needed` | further reads to a certificate if all are clean (`None` if no certificate is possible) |
| `next_ids` | what to read next, at most 30 |
| `wrong_found`, `known_bad`, `checked_share`, `wealth`, `ledger_hash`, … | the working |

`replay(ledger_rows, bank_total, {id: wrong}, seed)` does the same from readings already written down, and stops at the first action that has no reading. Readings the draw did not call for are never used to lower the ceiling.

## What the guarantee rests on

The 5% is a theorem, given these assumptions. If one fails, the statement can be wrong and the mathematics will not notice.

1. **The checks are sound.** An action marked `checked` really is right. The package never reads one. A wrong check is invisible to it.
2. **The reader spots what is wrong** in an action they read, and reports the amount. A reader who waves errors through makes every month look clean.
3. **The ledger is complete.** Every action is in it. The bank total catches money that left without a ledger row; it does not catch an omission that another error happens to cancel.
4. **The seed was unknowable** when the ledger was fixed, and the ledger was not changed afterwards. Agents who know the seed in advance can put their errors where the draw will not look.
5. **No action loses more than its amount.** The wrong money in an action lies between 0 and the amount on its row. Without a limit no method can bound a total from a sample. If a reader reports more than the amount, the package says so and gives no ceiling.
6. **What is wrong is settled before the draw.** The reader judges the action as it stood, not as repaired once it was known to be on the list.

"95% sure" is a statement about the method: of months in which more than 1% went wrong, it certifies at most one in twenty, whatever the agents did and wherever the errors sit. It is not the probability that this particular month is good.

Not covered: harm with no amount attached (a bad email), and anything that should have been stopped beforehand. The statement looks backwards.

## The maths in brief

*M* is the month's money. Unchecked action *i* has amount *aᵢ* and wrong money *wᵢ*, with 0 ≤ *wᵢ* ≤ *aᵢ*; its taint is *tᵢ* = *wᵢ* / *aᵢ*. *W* is the total wrong money. For a share *x*, the hypothesis H(*x*) is "*W* > *xM*".

**The draw.** Each unchecked action gets a clock that rings after an exponential time with rate *aᵢ*; actions are read in the order their clocks ring. Exponential clocks have no memory, so whatever has happened so far, the next action read is action *i* with probability *aᵢ* / *R*, where *R* is the unchecked money not yet read. This is money-weighted drawing without replacement.

**The bet.** Let *F* be the wrong money found so far. The taint of the next action read has expected value (*W* − *F*) / *R*. Under H(*x*) that is more than

 θ = (*xM* − *F*) / *R*.

A bettor who stakes a fraction *c* (between 0 and 1) of the largest stake allowed multiplies his wealth, on reading taint *t*, by

 1 + *c* (θ − *t*) / (1 − θ).

This is at least 1 − *c*, so never negative, and under H(*x*) its expected value is at most 1. A clean read multiplies the wealth by 1 + *c*θ / (1 − θ). A wholly wrong action multiplies it by 1 − *c*.

**The wealth** is the weighted average of four such bettors, with *c* = 1, 0.9, 0.7, 0.4 and shares 85%, 8%, 4%, 3% of a starting wealth of 1. The bettor with *c* = 1 gains fastest on clean reads and is wiped out by the first wholly wrong action. The others survive it, which is why one error does not end the test. The weights were chosen by trying a few on made-up months. Any fixed choice gives a valid test; the choice changes only the number of reads.

**Why 5%.** Let *w* = *W* / *M* be the true share. Put *x* = *w*: then θ is exactly the expected taint of the next read, every bettor's factor has expected value exactly 1, and the wealth at *x* = *w* is a non-negative martingale starting at 1. Ville's inequality says the chance that such a process *ever* reaches 20 is at most 1/20. For any *x* below *w* the wealth is no larger, read by read, because the factor rises with θ and θ rises with *x*. So with probability at least 95%, no share below the truth is ever rejected: not after 30 reads, not after 300, not at whatever moment the reader chooses to stop. A bad month has *w* above 1%, and certifying it means rejecting *x* = 1%.

H(*x*) is also rejected, with certainty, once *xM* − *F* ≥ *R*: the unread money could not hold the rest. That is how a month with 99% of its money checked is certified with no reads, and how reading everything gives the exact answer.

**The ceiling** is the smallest *x* rejected so far, never less than *F* / *M*. Because the bound is on "ever", an early low ceiling stays valid later.

**Order and stopping.** The stake fractions are fixed in advance and θ depends only on what has already been read, so every bet is placed before its outcome is seen. Nothing else is needed. The errors may sit anywhere and come up in any order.

`tests/test_audit.py` checks this exactly on a population of five actions, by listing all 120 reading orders with their probabilities: the expected wealth is 1 at the true share and falls below 1 for smaller shares, and no population with more than 1% wrong is certified with probability above 5%.

## Measured

`python -m readthirty.simulate` produced these tables (43 seconds on four cores). Each month has 10,000 actions and goes through the same `audit` code a real month would, with the truth standing in for the reader. Amounts come from four spreads: log-normal; Pareto with a very heavy tail; all much the same size; many small with a few very large. The checked actions are chosen at random until they hold the stated share of the money.

### Bad months: how often is one certified?

A bad month here has 1.0001% of its money wrong, just over the line, which is the hardest case. The loss is placed in seven ways: whole actions among the largest; whole actions just below the 30 largest; all of it in one action; whole actions among the smaller half; whole actions at random; half of each of some actions; and a thin slice of every unchecked action. There are 300 months for each combination of spread, placement and checked share: 25,200 in all.

| Money checked by code | Bad months | Certified within 30 reads | Certified ever, reading on to the end |
|---|---|---|---|
| 0% | 8,400 | 0.00% | 3.86% |
| 50% | 8,400 | 0.00% | 3.64% |
| 90% | 8,400 | 2.67% | 3.55% |
| 99% | none possible | | |
| all | 25,200 | **0.89%** | **3.68%** |

The limit is 5%. The sampling error on 25,200 months is about 0.14 percentage points, and about 0.24 on each row. With 99% of the money checked, the unchecked 1% cannot hold a loss above 1%, so no bad month exists unless a check is unsound.

| Where the loss sits | Bad months | Certified within 30 reads | Certified ever |
|---|---|---|---|
| whole actions among the largest | 3,600 | 1.03% | 4.06% |
| whole actions just below the 30 largest | 3,600 | 1.28% | 4.64% |
| all in one action | 3,600 | 1.33% | 4.03% |
| whole actions among the smaller half | 3,600 | 1.39% | 4.86% |
| whole actions at random | 3,600 | 1.11% | 4.39% |
| half of each of some actions | 3,600 | 0.08% | 3.81% |
| a thin slice of every unchecked action | 3,600 | 0.00% | 0.00% |

The sampling error on each of these rows is about 0.36 percentage points. By spread of amounts the "ever" rates are 3.46% (log-normal), 3.98% (Pareto), 3.54% (even) and 3.75% (a few very large).

### Good months: how often certified, and after how many reads?

33,450 months. Reads are counted up to the certificate, however many that takes; every good month is certified in the end.

| Money checked by code | Money wrong | Certified within 30 reads | Mean reads to certify | Median | 9 in 10 within |
|---|---|---|---|---|---|
| 0% | 0% | 0.0% | 255.5 | 268 | 301 |
| 0% | 0.1% | 0.0% | 327.1 | 281 | 533 |
| 0% | 0.5% | 0.0% | 1,070.1 | 632 | 2,528 |
| 50% | 0% | 0.0% | 127.8 | 134 | 150 |
| 50% | 0.1% | 0.0% | 164.5 | 139 | 297 |
| 50% | 0.5% | 0.0% | 522.9 | 304 | 1,268 |
| 90% | 0% | 100.0% | 25.1 | 27 | 29 |
| 90% | 0.1% | 76.1% | 32.6 | 28 | 58 |
| 90% | 0.5% | 17.2% | 106.6 | 66 | 238 |
| 99% | 0%, 0.1%, 0.5% | 100.0% | 0 | 0 | 0 |

What the table says:

- **Thirty reads are enough only when code has checked about 90% of the money.** With nothing checked, 30 clean reads give a ceiling near 9.3%, and 1% takes about 255. Getting the checked share up is worth more than any refinement of the sampling.
- **A month that is a little wrong costs more reads; it is not failed.** At 90% checked and 0.1% wrong, three months in four are still certified within 30 reads. The rest found an error and needed more: 58 reads cover nine in ten.
- **A month half-way to the line is expensive.** At 0.5% wrong the method has to tell 0.5% from 1%, and that takes a median of 66 reads even at 90% checked.

### The ceiling

Months with anything from 0% to 3% wrong, 1,200 for each stopping rule:

| Reading stops at | Stated ceiling at or above the truth |
|---|---|
| 30 reads, or sooner at a verdict | 99.42% |
| 300 reads, or sooner | 97.75% |
| 3,000 reads, or sooner | 96.75% |

The promise is 95%.

## The two simple rivals

`rival_uniform` reads 30 actions drawn uniformly and passes the month if none is wrong (the textbook "rule of three"). `rival_money` reads 30 drawn in proportion to money, checked or not, and passes on the same condition. On the same simulated months:

| | Bad months passed | Good months passed: 0% wrong | 0.1% wrong | 0.5% wrong |
|---|---|---|---|---|
| 30 uniform | 62.3% | 100% | about 82% | about 71% |
| 30 by money | 57.9% | 100% | about 81% | about 70% |
| this package, within 30 reads, 90% checked | 2.7% | 100% | 76.1% | 17.2% |
| this package, reading on, any checked share | 3.7% | 100% | 100% | 100% |

The rivals' pass rates for good months are for 0% to 90% checked. Thirty clean reads out of 10,000 support "no more than about 10%", not "no more than 1%"; a rival that announces 1% on that evidence passes most bad months. The uniform rival is worst where the loss sits in a few large actions (it passed 94% of those). The money-weighted rival, at 90% checked, spends nine reads in ten on actions code had already checked. Neither can recover from an error: both fail three in ten of the months that are only 0.5% wrong, and have no way to read on.

Most of the gain comes from two plain things the rivals lack: not reading what code has checked, and counting what a clean read is worth instead of assuming it.

## Tried and dropped: reading the largest actions for certain

Auditors usually read every item above a size limit and sample the rest. It was built here (`audit(..., certainty=True)` reads the largest unchecked actions first whenever the plan projects fewer reads that way) and measured on clean months, 100 for each row:

| Money checked by code | Spread of amounts | Mean reads, every read drawn | Mean reads, largest for certain first | of which certain |
|---|---|---|---|---|
| 0% | log-normal | 275.7 | 276.6 | 4.0 |
| 0% | Pareto | 240.4 | 241.5 | 8.3 |
| 0% | even | 301.0 | 301.0 | 0.0 |
| 0% | a few very large | 195.4 | 206.6 | 53.6 |
| 50% | log-normal | 138.4 | 138.5 | 0.8 |
| 50% | Pareto | 121.2 | 121.4 | 3.0 |
| 50% | even | 150.0 | 150.0 | 0.0 |
| 50% | a few very large | 99.6 | 102.6 | 14.3 |
| 90% | log-normal | 26.4 | 26.6 | 0.9 |
| 90% | Pareto | 24.5 | 24.6 | 1.2 |
| 90% | even | 29.0 | 29.0 | 0.0 |
| 90% | a few very large | 20.1 | 20.7 | 5.4 |

It never lowered the reads, and it raised them where a few actions are very large. The reason is that the draw is without replacement and weighted by money, so the largest actions come up early anyway; when one comes up by draw it also wins a bet, and when it is read for certain it does not. So it is off by default. The rule tried was a simple one, and a cleverer rule might break even.

## Limits

- All numbers above are from made-up months. The share of money that code can really check, and whether a person reading an action really sees what is wrong with it, are the open questions; neither can be settled by simulation.
- Amounts must be positive and in one currency. Refunds and reversals need their own rows with positive amounts.
- The ledger must match the bank to within half a penny (`tolerance=0.005`).
- "Under 1%" is certified as "no more than 1%": a month with exactly 1% wrong is not a bad month in the interface, and the stated ceiling at a certificate is in practice a little below 1%.
- Money comparisons allow one part in a thousand million for floating-point rounding.
- One wholly wrong action, even a small one, is costly. Found among the first five reads, it multiplied the reads to a certificate by about 2.4 (25 became 61 at 90% checked; 120 months measured for each checked share). A partly wrong action costs less.

## Files

```
readthirty/ledger.py     parsing, the canonical hash, reconciliation
readthirty/draw.py       commit and reveal; the reading order
readthirty/core.py       audit, replay, the betting test, the ceiling
readthirty/rivals.py     rival_uniform, rival_money
readthirty/statement.py  the plain-English statement; signing
readthirty/cli.py        python -m readthirty commit | seed | draw | verdict
readthirty/simulate.py   the tables above
tests/                   unittest
```

Python 3.11 or later, the standard library and numpy.

```bash
python -m unittest                # everything, about 25 seconds on four cores
python -m unittest tests.test_ledger tests.test_draw tests.test_audit tests.test_rivals tests.test_cli   # 3 seconds
python -m readthirty.simulate     # the tables, about 45 seconds
```

`tests/test_simulation.py` reruns the measurement at 20,160 bad months and fails if any group of them is certified more often than 5% plus three standard errors. The signing test is skipped where `ssh-keygen` is not installed.
