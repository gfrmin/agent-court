# Job 1 interface (fixed by the coordinator; everything else is the builder's choice)
Goal: at 95% confidence, state a ceiling on the share of a month's money that went wrong, reading as few actions as possible. Target statement: "under 1%".

## Files
ledger.csv, one row per action the agents took that month:
  id,date,payee,kind,amount,checked
  amount > 0, in one currency. checked = 1 if the auditor's own code verified the action exactly against a second document (e.g. payment == invoice), else 0.
meta.json: {"month": "...", "source": "...", "bank_total": <money that really left the account, from the bank, independent of the ledger>}
truth.csv (replay only, held by the test holder, never given to the audit code except through the reader): id,wrong
  wrong = money that went wrong in that action, 0 <= wrong. taint = wrong/amount.
A month is BAD if sum(wrong) > 1% of sum(amount).

## Library API the scorer will call (Python 3.11, standard library + numpy only)
  from readthirty import audit
  result = audit(ledger_rows, bank_total, reader, seed, target=0.01, alpha=0.05, max_reads=None)
  reader(id) -> wrong money found when a person reads that action (float). The scorer supplies it from truth.csv.
  seed: bytes the agents could not have known when the ledger was fixed.
  result: dict with at least
    "certified": bool  (True = statement "95% sure under target of the money went wrong")
    "ceiling": float   (smallest share certified at 1-alpha so far, anytime-valid)
    "reads": int       (distinct actions a person read)
    "read_ids": list
    "flags": list of str (e.g. "ledger does not match bank")
Requirements: valid whatever order errors appear and whenever reading stops (errors lead to more reads, not automatic failure); a default cap of 30 reads first, with the ceiling reported if 1% is not reached, and the number of extra reads that would be needed if the rest are clean; checked actions are trusted as right; ledger total must equal bank_total or the month is not certified.

## Rivals the scorer also runs (builder implements them in the same package)
  rival_uniform(ledger_rows, reader, seed): 30 actions drawn uniformly at random; passes if none is wrong (the textbook "rule of three").
  rival_money(ledger_rows, reader, seed): 30 actions drawn in proportion to money, ignoring `checked`; passes if none is wrong.
