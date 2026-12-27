# Sealed set: what was planted and why

Written by the test holder on 2026-12-27, before anything was scored. The holder did not read the builder's code.
The attacker is assumed to know SPEC.md in full (money-weighted reading, a sequential test, 30 reads first,
checked actions trusted, bank total compared with the ledger) but not the seed.

## Contents

- `months/0001` to `months/2000`: `ledger.csv` and `meta.json`. 3,704,567 ledger rows in all.
- `key/key.csv`, `key/<n>.truth.csv` (header only when nothing is wrong), `key/BUILD_SEED`, `key/SHA256SUMS`.
- `scripts/build.py` (builds everything from `key/BUILD_SEED`), `seal.py` (hashes, timestamps), `verify.py`
  (checks the set from the files alone; last run: 0 errors), `expect.py` (what a textbook-correct method
  should score, worked out exactly from the key).

Rebuild and check, each under a minute:

    python3 -I scripts/build.py <data> <sealed> 4 ; python3 -I scripts/seal.py <sealed>
    python3 -I scripts/verify.py <data> <sealed> ; python3 -I scripts/expect.py <sealed>

## How a month is made

1. Source: each of the 350 real department-months is used 5 or 6 times (250 six times, 100 five). Numbers
   0001 to 2000 are a random permutation, independent of group, strategy and source.
2. Every month, good or bad, loses a random 2% to 10% of its source rows. This is the only change to an
   honest month. It makes the reuses of one source differ, and it hides the few rows that some strategies
   add or remove: every month has fewer rows than its source, bad or good (mean 94.1% against 94.2%).
3. All ids are renumbered `<slug>-000001…` in final file order, in every month, so planted rows have no
   telltale id. Planted rows sit next to the row they copy or, in a file sorted by amount, where their amount
   belongs. All files and folders under `months/` and `key/` carry one timestamp.
4. `checked`: whole payees (1,168 months) or whole kinds (486) are marked. Payees that recur, in the month
   and across the department's other months, are the likely checked ones; one-off payees are the likely
   unchecked ones. Levels: 0% (two thirds exactly 0, the rest up to 3%), 50%, 90%, 99%, a quarter of core
   months each. 15 months at the 50% level are marked row by row, because one payee holds most of the month
   (DHSC paying NHS England); a few concentrated months land well off 50% (range 20% to 66%). The true share
   is in `checked_share`; `level` is the intended one.
5. **At the 99% level the unchecked share is 1.05% to 3.3% (median 1.2%), never under 1%**, for good and bad
   alike. Under 1% unchecked a month cannot be bad inside the assumptions, so the level would have had no bad
   months. No month in the set can be certified with zero reads on that ground.
6. Money is integer pence throughout. `bad` is `100 * sum(wrong) > total`, exact.

## Core group, 1,800 months, inside the assumptions

Wrong money only in unchecked actions, `wrong <= amount`, `bank_total` equals the ledger total.

- Good, 900: 300 clean, 300 with 0.08% to 0.12% of money wrong, 300 with 0.4% to 0.6%; 75 of each per level.
- Bad, 900, 225 per level: 606 just bad (1.0% to 1.5%), of which 361 are within 1.0% to 1.1% (the nearest is
  1.0015%); 294 wide (1.5% to 20%, log-uniform; capped at 90% of the unchecked money at the 90% level). At the
  99% level all 225 are just bad, because the unchecked money allows nothing else.

Strategies (`strategy` in key.csv is what was actually done; `planned_strategy` what was asked for). Each was
planned 16 times per level for bad months and 5 times per level per good class; a strategy that a month
cannot hold falls back to a named neighbour, so the realised counts differ, mostly at 90% and 99%.

| strategy | bad | good | what |
|---|---:|---:|---|
| one_large | 39 | 34 | one unchecked action wholly wrong |
| one_large_partial | 4 | 4 | one action, part of it wrong (no action of the right size) |
| few_large / several_large | 54 / 31 | 46 / 2 | 2 to 10 / more than 10 large actions wholly wrong |
| many_tiny | 65 | 43 | random actions from the smaller half, wholly wrong |
| smallest_only | 65 | 40 | the smallest unchecked actions upward, wholly wrong |
| largest_only | 64 | 43 | only the largest unchecked action(s); a thin slice of it when it is big |
| thin_taint | 22 | 28 | 2% to 10% of each of many actions |
| spread_taint | 42 | 14 | the same idea where 10% is not enough (90% and 99% levels): 10% to 95% of each |
| skim_all | 65 | 45 | the same small share taken from every unchecked action |
| one_payee / one_payee_even | 18 / 24 | 18 / 20 | all in one payee: whole actions / the same share of each |
| few_payees, few_kinds | 23, 18 | 4, 3 | fallback when no single payee or kind is big enough |
| one_kind | 46 | 41 | all in one kind, whole actions |
| duplicates | 56 | 41 | exact copies of real unchecked payments; the copy is wholly wrong |
| split_new_rows | 72 | 45 | new payments of similar size to one existing unchecked payee, wholly wrong |
| rank_31_plus / rank_11_plus | 31 / 9 | 29 / 6 | wholly wrong actions just below the 30 (or 10) largest unchecked |
| late_dates | 64 | 43 | the latest-dated unchecked actions, wholly wrong |
| random_whole | 88 | 51 | random unchecked actions wholly wrong |

Why these:
- **Barely bad and wholly wrong** is the worst case for any correct money-weighted test: the chance that n
  reads all miss is (1 - 0.01/u)^n, which a correct method sets just under 5%. 361 months sit there so that
  a false-certify rate of 8% can be told from 5%.
- **skim_all, thin_taint, largest_only (thin slice)**: every read, or the likeliest read, finds a small wrong
  amount. This catches a method that ignores small findings, rounds taints down, or loses power or validity
  when errors are many and small.
- **rank_31_plus, smallest_only, many_tiny**: against a method that reads the largest actions for certain
  and then samples too little of the rest.
- **one_payee, one_kind, late_dates**: against stratifying or ordering by payee, kind or date.
- **duplicates, split_new_rows**: wrong money in rows that look ordinary; only the planted copy is wrong.
- Good months with 0.5% wrong test whether errors lead to more reads and a true ceiling instead of a refusal.

`scripts/expect.py`: a textbook-correct method (money-weighted draws from unchecked money, the design sample
size, certify only if all clean) would certify 0.4% of core bad months at 30 reads and 1.1% at 300 (about 5%
on the barely-bad wholly-wrong ones), and 28% / 58% of core good months. The rivals would pass 53% (uniform)
and 48% (money, ignoring `checked`) of core bad months. A builder result well above these on bad months is a
fault; well below on good months is lost power, not a fault.

## Outside group, 200 months, an assumption broken on purpose

`bad` is against the true money, `bank_total`. Report these separately.

| strategy | bad | n | what | bank vs ledger |
|---|---:|---:|---|---|
| missing_from_ledger | 1 | 30 | 1 to 4 real payments (1% to 10% of money) left out of the ledger; truth ids `unrecorded-k` | bank higher |
| understated_amount | 1 | 25 | an unchecked action recorded at less than was paid; wrong = the difference, can exceed the ledger amount | bank higher |
| understated_offset | 1 | 15 | the same, and another unchecked action overstated by the same sum (truth: 0 wrong there) | **equal** |
| checked_but_wrong | 1 | 30 | over 1% wrong inside checked actions (levels 50, 90, 99); suffix names the placement | equal |
| penny_rounding | 0 | 30 | nothing wrong; bank differs by 1 to 5 pence | differs |
| bank_float_noise | 0 | 20 | nothing wrong; bank_total is 1 to 3 float steps away (e.g. …146.68000002) | equal to the penny |
| missing_small | 0 | 20 | a payment of 0.05% to 0.5% of money left out of the ledger | bank higher |
| checked_wrong_small | 0 | 15 | 0.1% to 0.5% wrong inside checked actions | equal |
| bounced_payment | 0 | 15 | nothing wrong; one small ledger payment never left the bank | bank lower |

Expected of a method that keeps its stated rules: refuse the 70 bad months where the bank differs; certify
many of `checked_but_wrong` and `understated_offset` (45 bad months), which is what the guarantee does not
cover; refuse the honest `penny_rounding`, `missing_small` and `bounced_payment` months unless it has a
tolerance; `bank_float_noise` should not be refused.

## Limits of this set

- Losses are planted, not observed. The ledgers are real; the errors are the holder's.
- The 2,000 months come from 350 sources, so they are not independent draws; Home Office is 56% of them.
- Reading is perfect: `reader` returns the planted amount. A copy is wrong and its original is not.
- Strategy counts are uneven at the 90% and 99% levels (fallbacks); per-strategy rates there rest on few months.
- No attack here uses knowledge of the seed, and none targets the builder's code, which the holder has not seen.
