# Results, 27 December 2026

## The sealed test

- **Ledgers.** 350 real department-months of UK government payments (681,830 rows, £525.7bn, 15 departments, 2010 to 2026), downloaded from assets.publishing.service.gov.uk. `sealed-test/ledgers/` holds the list of sources and the scripts that rebuild them.
- **Holder.** A separate session, which never saw this package's code, built 2,000 test months from those ledgers and hid losses in half of them, trying to get bad months certified. Its notes and scripts are in `sealed-test/holder/`; the hash of its key is in `KEY-SHA256SUMS`. The builder never saw its folder.
- **Scoring.** `sealed-test/score.py`, run once, with a perfect reader. A month is bad if more than 1% of its money went wrong. Summary in `sealed-test/score-summary.json`.

Inside the method's assumptions (1,800 months):

| | Bad months certified (of 900) | Good months certified (of 900) |
|---|---|---|
| Read 30, first 30 reads | 6 (0.7%; 95% range 0.3% to 1.4%) | 442 |
| Read 30, up to 300 reads | 16 (1.8%; 1.1% to 2.9%) | 859 |
| Rival: 30 actions at random, none wrong | 477 (53%) | 716 |
| Rival: 30 actions by money, none wrong | 344 (38%) | 739 |

The limit was 5%. Good months certified within 30 reads, by the share of money that code had checked (225 months each): 0%: 2; about 50%: 19; about 90%: 196, after 15 reads on average; about 99%: 225, after 3.

Outside the assumptions (200 months, reported apart):

- A payment missing from the ledger, or an amount understated: 0 of 55 bad months certified. The bank total caught them. One of 15 months where the understatement was offset elsewhere was certified.
- A code check that was itself wrong: 22 of 30 bad months certified within 30 reads, 30 of 30 with more. This is the part the guarantee does not cover: checked actions are never read.
- Honest months with a quirk: a rounding penny did no harm; a bounced payment or a small missing action (35 months) were refused until the ledger matched the bank.

Limits: one run; the reader is assumed to spot what is wrong in an action they read; government ledgers are not a small firm's; the checked share was simulated by marking whole payees.

## One real month

One real month of the owner's own company was rebuilt from its paperwork, read only. The ledger and its figures are private and are not in this repository; the owner has them. What it showed in general terms: the share of money that code can check exactly depends on having a second document for each payment, and mail alone does not supply enough of them. A bank transaction feed would.

## Not done

The 90 live days, an outside person holding the sealed months, and an independent check of one whole month. They need the owner: see the brief.
