# Sealed set layout (coordinator's spec for the holder)
sealed/months/<nnnn>/ledger.csv   id,date,payee,kind,amount,checked
sealed/months/<nnnn>/meta.json    {"month","source","bank_total"}
sealed/key/<nnnn>.truth.csv       id,wrong            (only rows with wrong > 0)
sealed/key/key.csv                n,source_slug,group,bad,wrong_share,checked_share,strategy
  group = core     : inside the method's stated assumptions (wrong money only in unchecked actions, ledger complete, bank_total == ledger total)
  group = outside  : breaks an assumption on purpose (action missing from the ledger, amount understated, a checked action that is wrong, ...); say which in `strategy`
  bad = 1 if sum(wrong) > 1% of sum(amount) (for outside months: of the true money, i.e. bank_total)
sealed/key/SHA256SUMS             hash of every file in key/, written before anything is scored
sealed/NOTES.md                   what was planted and why, written by the holder
