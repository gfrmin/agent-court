# Author's recomputation, 6 December 2026

Clone of `renavondata/jack` at `87d9199509ae9cc7e723bb5b3e16cd8e453ffa40`, commit message "decision: promote C2a", `log.jsonl` to seq 10624 (the promote of C2a, `ts` 2026-12-06T08:57:19Z). The checkout was a detached worktree of a fresh clone of the repository. Python 3.14.7. Run on 6 December 2026. Nothing was signed, entered or pushed, and the runs read nothing from GitHub's API; one read-only query of that API, made separately, is recorded in the last section. This file records the runs and what came back; the chapters do the reading.

## The run of record

The promotion evaluator at the promote of seq 10624, on the three evidence files the promote entry names (exit 0, 652 seconds, as the run's own record says: `exit 0; seconds 652`), from the checkout root:

```
python3 -B judge/status.py --subject C2a --as-of 2026-12-06T08:57:19Z \
  --run transcripts/evidence/promote-10624-run-585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2 \
  --runs transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77 \
  --acts transcripts/evidence/promote-10624-acts-44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6
```

The output follows, 57 lines, complete except for two abbreviations: the digits of the two long wealths are cut to their first 12 and last 6 with "…" (value: an integer of 84 digits, on lines 29 and 51; continued liveness: a fraction whose numerator has 867 digits and whose denominator has 856, on lines 30 and 53). Nothing else is cut. The sha256 of the unabridged output is `d19f5d76e59b44bd05252250910d1d6e71964ce66d7e53de61b01bd6d50020bf`.

```
C1b history:
window C1b: 2026-10-31T10:42:10Z .. 2026-11-01T11:31:58Z (as of 2026-11-01T11:31:58Z; prefix to seq 337)
criterion 1: pins and twins in verified tests run SHORT
criterion 2: checker agreement in verified tests run SHORT
criterion 3: counted 6882/6900; kernel 450/500; scope equals SPEC: True met
criterion 4: attack green on main before first item: unverified SHORT
criterion 5: live E 1 >= 20; items 0; at promote E 1 SHORT
criterion 7: C1b enforcement map rows code met
late-reported repairs: 0 met
off-log repairs: 0 met
criterion 6: veto on C1b: none met
A3.4 ratio: procedure 67 : object 82; at promote 67 : 82 (maximum 5:1) met
map A5: windows are maxima; exit at the crossing | code: tools/jack v_decision
map W1: obligations from state and clock, with deadlines | code: tools/clerk.py forecast_writs
map W3: the herald merges only on green CI | code: tools/clerk.py merge_writs
map W4: window criteria and the procedure:object ratio | code: tools/status.py assess; tools/clerk.py window_writs
map admission: trusted base unchanged except by push | code: judge in CI
map elections: elections of proposers | hand: no witness yet; C2
map irreversible: keys, pushes, settings gated by the sovereign | code: keys, rulesets
map runner: no party acts except through entries; second checker for text | hand: sessions
map validity: keys, chain, types, no self-judgement | code: kernel; two checkers
J7: 0 of 48 window forecasts unresolved past resolves_by
promote C1b: refused: criterion 1: pins and twins in verified tests run; criterion 2: checker agreement in verified tests run; criterion 4: attack green on main before first item: unverified; criterion 5: live E 1 >= 20; items 0; at promote E 1
window C2a: 2026-12-05T10:50:19Z .. 2026-12-06T08:57:19Z (as of 2026-12-06T08:57:19Z; prefix to seq 10624)
criterion 1: C2a pins and twins in verified tests run met
criterion 2: checker agreement in verified tests run met
criterion 3: counted 8698/9100; kernel 450/500; scope equals SPEC and unchanged: True met
criterion 4: attack green on main before first scored cutoff: 2026-11-03T00:36:09Z met
criterion 5: value E 346615978002…340096.000000 >= 20 met
criterion 6: continued liveness E 407357432003…209323/104511917922…000000 >= 20; unchanged True; attack 2026-11-03T00:36:09Z; late repairs 0 met
criterion 7: off-log repairs: 0 met
criterion 7: veto on C2a: none met
A3.4 ratio: procedure 15 : object 54; at promote 15 : 54 (maximum 5:1) met
J7: 6 of 24 window forecasts unresolved past resolves_by
overdue forecast 445 (builder) due 2026-11-02T05:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 638 (counsel) due 2026-11-18T00:00:00Z; evidence tools/elect.py --table on the exit prefix
overdue forecast 639 (counsel) due 2026-11-18T00:00:00Z; evidence the push entries on the log between the opening push and the exit prefix
overdue forecast 815 (counsel) due 2026-11-18T00:00:00Z; evidence status.py criterion 3 on the exit prefix
overdue forecast 358 (reviewer) due 2026-11-21T00:00:00Z; evidence -
overdue forecast 7424 (reviewer) due 2026-11-24T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 7425 (reviewer) due 2026-11-24T09:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 2553 (counsel) due 2026-11-24T12:00:00Z; evidence -
overdue forecast 2994 (counsel) due 2026-11-30T23:59:59Z; evidence -
overdue forecast 2562 (counsel) due 2026-12-01T12:00:00Z; evidence -
overdue forecast 10608 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10609 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10610 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10611 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10612 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10613 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
value: E 346615978002…340096.000000 over 3870 events; window events 12
elections: guy 0.000933 / counsel 0.000933 / reviewer 0.996268 / builder 0.000933 / base 0.000933; below base: none
liveness continued: E 407357432003…209323/104511917922…000000 over 855 items (including projected expiries)
sovereign REPAIR: promote C1a seq 188: criterion 1: pins and twins in verified tests run; criterion 2: checker agreement in verified tests run; criterion 5: score vectors in verified tests run
sovereign REPAIR: promote C1b seq 337: criterion 1: pins and twins in verified tests run; criterion 2: checker agreement in verified tests run; criterion 4: attack green on main before first item: unverified; criterion 5: live E 1 >= 20; items 0; at promote E 1
window: C2a-3 (third window of C2a, opened seq 10555)
promote C2a: lawful

```

The figures the book prints, each with the line of the output it comes from:

| figure | value | line |
|---|---|---|
| window | 2026-12-05T10:50:19Z .. 2026-12-06T08:57:19Z, prefix to seq 10624 | 24 |
| counted | 8698/9100 | 27 |
| kernel | 450/500 | 27 |
| gate (attack green on main before first scored cutoff) | 2026-11-03T00:36:09Z | 28 |
| value, criterion 5 | E of 84 digits, 3.47 × 10^83; over 3870 events; window events 12 | 29, 51 |
| continued liveness, criterion 6 | 389771272119.03 (exactly `Fraction`), about 3.90 × 10^11; over 855 items; attack 2026-11-03T00:36:09Z; late repairs 0 | 30, 53 |
| off-log repairs | 0 | 31 |
| veto on C2a | none | 32 |
| A3.4 ratio | procedure 15 : object 54 | 33 |
| J7 | 6 of 24 window forecasts unresolved past resolves_by | 34 |
| overdue forecasts | sixteen lines, listed below | 35–50 |
| elections | line 52 | 52 |
| verdict | `promote C2a: lawful` | 57 |

The value and liveness figures were computed from the output file with:

```
python3 -B -c "
import re
from fractions import Fraction
t = open('/path/to/promote.out').read()
v = int(re.search(r'criterion 5: value E (\d+)\.', t).group(1))
m = re.search(r'liveness continued: E (\d+)/(\d+)', t)
F = Fraction(int(m.group(1)), int(m.group(2)))
print('value digits', len(str(v)), 'mantissa', f'{v / 10**(len(str(v)) - 1):.2f}')
print('numerator digits', len(m.group(1)), 'denominator digits', len(m.group(2)))
print('liveness', f'{F.numerator * 100 // F.denominator / 100:.2f}', 'integer part digits', len(str(F.numerator // F.denominator)))
"
```

```
value digits 84 mantissa 3.47
numerator digits 867 denominator digits 856
liveness 389771272119.03 integer part digits 12
```

The sixteen `overdue forecast` lines, by seq, principal and due instant (lines 35–50):

| seq | principal | due |
|---|---|---|
| 445 | builder | 2026-11-02T05:00:00Z |
| 638 | counsel | 2026-11-18T00:00:00Z |
| 639 | counsel | 2026-11-18T00:00:00Z |
| 815 | counsel | 2026-11-18T00:00:00Z |
| 358 | reviewer | 2026-11-21T00:00:00Z |
| 7424 | reviewer | 2026-11-24T08:00:00Z |
| 7425 | reviewer | 2026-11-24T09:00:00Z |
| 2553 | counsel | 2026-11-24T12:00:00Z |
| 2994 | counsel | 2026-11-30T23:59:59Z |
| 2562 | counsel | 2026-12-01T12:00:00Z |
| 10608 | reviewer | 2026-12-06T08:00:00Z |
| 10609 | reviewer | 2026-12-06T08:00:00Z |
| 10610 | reviewer | 2026-12-06T08:00:00Z |
| 10611 | reviewer | 2026-12-06T08:00:00Z |
| 10612 | reviewer | 2026-12-06T08:00:00Z |
| 10613 | reviewer | 2026-12-06T08:00:00Z |

The elections line (52), as printed:

```
elections: guy 0.000933 / counsel 0.000933 / reviewer 0.996268 / builder 0.000933 / base 0.000933; below base: none
```

## The evidence files the promote names

The `decision` at seq 10624, as it stands in the checkout's `log.jsonl` (its `sig` omitted here):

```
python3 -B -c "import json; [print(json.dumps({k: v for k, v in e.items() if k != 'sig'}, indent=1)) for e in map(json.loads, open('log.jsonl')) if e['seq'] == 10624]"
```

```
{
 "body": {
  "acts": {
   "commit": "615eee5eb961a0ff0f03046d7d86acecbde56f3f",
   "path": "transcripts/evidence/acts-c2a3-20261205T215900Z.csv",
   "sha256": "44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6"
  },
  "evidence": {
   "acts": {
    "path": "transcripts/evidence/promote-10624-acts-44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6",
    "sha256": "44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6"
   },
   "run": {
    "path": "transcripts/evidence/promote-10624-run-585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2",
    "sha256": "585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2"
   },
   "runs": {
    "path": "transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77",
    "sha256": "70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77"
   }
  },
  "kind": "promote",
  "subject": "C2a"
 },
 "parent": "d36eb8e83740de6abdef38df542c3844e084ce50a12eea8472572f7697ff7b61",
 "proposer": "guy",
 "seq": 10624,
 "ts": "2026-12-06T08:57:19Z",
 "type": "decision"
}
```

The files, in the checkout:

```
wc -c transcripts/evidence/promote-10624-run-585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2 \
  transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77 \
  transcripts/evidence/promote-10624-acts-44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6 \
  transcripts/evidence/acts-c2a3-20261205T215900Z.csv \
  transcripts/evidence/acts-c2a3-20261205T215900Z-raw.csv
```

```
   13520 transcripts/evidence/promote-10624-run-585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2
13419822 transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77
      35 transcripts/evidence/promote-10624-acts-44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6
      35 transcripts/evidence/acts-c2a3-20261205T215900Z.csv
      35 transcripts/evidence/acts-c2a3-20261205T215900Z-raw.csv
13433447 total
```

```
sha256sum transcripts/evidence/promote-10624-run-585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2 \
  transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77 \
  transcripts/evidence/promote-10624-acts-44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6 \
  transcripts/evidence/acts-c2a3-20261205T215900Z.csv \
  transcripts/evidence/acts-c2a3-20261205T215900Z-raw.csv
```

```
585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2  transcripts/evidence/promote-10624-run-585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2
70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77  transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77
44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6  transcripts/evidence/promote-10624-acts-44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6
44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6  transcripts/evidence/acts-c2a3-20261205T215900Z.csv
44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6  transcripts/evidence/acts-c2a3-20261205T215900Z-raw.csv
```

The acts table is 35 bytes, a header only, and so is its raw twin:

```
cat transcripts/evidence/promote-10624-acts-44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6
cat transcripts/evidence/acts-c2a3-20261205T215900Z-raw.csv
```

```
repo,time_hkt,class,kind,ref,note
repo,time_hkt,class,kind,ref,note
```

The runs file is a JSON list of exactly 1,000 runs:

```
python3 -B -c "import json; r = json.load(open('transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77')); c = sorted(x['created_at'] for x in r); print(type(r).__name__, len(r), c[0], c[-1])"
```

```
list 1000 2026-11-03T00:28:32Z 2026-12-06T08:17:28Z
```

The run file (`--run`) is a single run object:

```
python3 -B -c "import json; d = json.load(open('transcripts/evidence/promote-10624-run-585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2')); print(type(d).__name__, d['id'], d['name'], d['head_sha'], d['conclusion'], d['created_at'])"
```

```
dict 47627108974 tests 615eee5eb961a0ff0f03046d7d86acecbde56f3f success 2026-12-06T08:17:28Z
```

## The `--json` form fails

The same invocation with `--json` appended (exit 1, 645 seconds; `exit 1; seconds 645`) wrote nothing to stdout and, on stderr:

```
status unverified: Exceeds the limit (4300 digits) for integer string conversion; use sys.set_int_max_str_digits() to increase the limit
```

The message names Python's default limit of 4,300 digits on converting an integer to a string (`sys.set_int_max_str_digits`). The text form prints the continued-liveness wealth as a fraction of 867 and 856 digits; which integer the `--json` form tried to convert is not named in the message, and the run did not say. The `--json` run took 645 seconds before failing.

## A diagnostic on the gate instant (not a figure of record)

The author built one runs file from every run committed on jack: the three files `transcripts/evidence/runs-tests-20261117T1010-historical.json`, `transcripts/evidence/runs-tests-20261117T1010.json` and the promote's own runs file, de-duplicated by run `id`. The script that rebuilds it (a pure `merge`, then reading and writing):

```python
import json
import sys


def merge(lists):
    """Runs of every list, one per id (a later list wins), oldest first."""
    by_id = {r["id"]: r for runs in lists for r in runs}
    return sorted(by_id.values(), key=lambda r: r["created_at"])


def main(out, *paths):
    runs = merge([json.load(open(p)) for p in paths])
    with open(out, "w") as f:
        json.dump(runs, f)
    print(len(runs), runs[0]["created_at"], runs[-1]["created_at"])


if __name__ == "__main__":
    main(*sys.argv[1:])
```

```
python3 -B merge_runs.py merged.json transcripts/evidence/runs-tests-20261117T1010-historical.json transcripts/evidence/runs-tests-20261117T1010.json transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77
```

The three lists have:

```
979 transcripts/evidence/runs-tests-20261117T1010-historical.json
1400 transcripts/evidence/runs-tests-20261117T1010.json
1000 transcripts/evidence/promote-10624-runs-70d2343b6c5c4dd732b49267df6cadd227a2daa666e0ac78ce001fdd61d68d77
```

The script above, saved as `merge_runs.py` outside the checkout and run on them from the checkout root, printed:

```
2864 2026-10-13T17:52:30Z 2026-12-06T08:17:28Z
```

and its result is identical to the file the diagnostic used (`json.load` of the two compared with `==`: True).

The diagnostic is the same invocation as the run of record with `--runs` naming the merged file (exit 0, 363 seconds):

```
python3 -B judge/status.py --subject C2a --as-of 2026-12-06T08:57:19Z \
  --run transcripts/evidence/promote-10624-run-585421c7adf449b93e4247031fee6451215073cb56acbbccda52ba143e0422f2 \
  --runs merged.json \
  --acts transcripts/evidence/promote-10624-acts-44a70e2e47d01ffdaa727553b7770e5236a21debf834ab6217c6638a4690a4d6
```

Its output, 55 lines, abbreviated the same way (value on lines 29 and 51: an integer of 85 digits; liveness on lines 30 and 53: numerator 927 digits, denominator 915):

```
C1b history:
window C1b: 2026-10-31T10:42:10Z .. 2026-11-01T11:31:58Z (as of 2026-11-01T11:31:58Z; prefix to seq 337)
criterion 1: pins and twins in verified tests run met
criterion 2: checker agreement in verified tests run met
criterion 3: counted 6882/6900; kernel 450/500; scope equals SPEC: True met
criterion 4: attack green on main before first item: 2026-10-31T13:32:21Z met
criterion 5: live E 214358881/8398080 >= 20; items 9; at promote E 214358881/8398080 met
criterion 7: C1b enforcement map rows code met
late-reported repairs: 0 met
off-log repairs: 0 met
criterion 6: veto on C1b: none met
A3.4 ratio: procedure 67 : object 82; at promote 67 : 82 (maximum 5:1) met
map A5: windows are maxima; exit at the crossing | code: tools/jack v_decision
map W1: obligations from state and clock, with deadlines | code: tools/clerk.py forecast_writs
map W3: the herald merges only on green CI | code: tools/clerk.py merge_writs
map W4: window criteria and the procedure:object ratio | code: tools/status.py assess; tools/clerk.py window_writs
map admission: trusted base unchanged except by push | code: judge in CI
map elections: elections of proposers | hand: no witness yet; C2
map irreversible: keys, pushes, settings gated by the sovereign | code: keys, rulesets
map runner: no party acts except through entries; second checker for text | hand: sessions
map validity: keys, chain, types, no self-judgement | code: kernel; two checkers
J7: 0 of 48 window forecasts unresolved past resolves_by
promote C1b: lawful
window C2a: 2026-12-05T10:50:19Z .. 2026-12-06T08:57:19Z (as of 2026-12-06T08:57:19Z; prefix to seq 10624)
criterion 1: C2a pins and twins in verified tests run met
criterion 2: checker agreement in verified tests run met
criterion 3: counted 8698/9100; kernel 450/500; scope equals SPEC and unchanged: True met
criterion 4: attack green on main before first scored cutoff: 2026-11-01T15:59:44Z met
criterion 5: value E 632570368861…572992.000000 >= 20 met
criterion 6: continued liveness E 177037844940…858111/142483780430…000000 >= 20; unchanged True; attack 2026-10-31T13:32:21Z; late repairs 0 met
criterion 7: off-log repairs: 0 met
criterion 7: veto on C2a: none met
A3.4 ratio: procedure 15 : object 54; at promote 15 : 54 (maximum 5:1) met
J7: 6 of 24 window forecasts unresolved past resolves_by
overdue forecast 445 (builder) due 2026-11-02T05:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 638 (counsel) due 2026-11-18T00:00:00Z; evidence tools/elect.py --table on the exit prefix
overdue forecast 639 (counsel) due 2026-11-18T00:00:00Z; evidence the push entries on the log between the opening push and the exit prefix
overdue forecast 815 (counsel) due 2026-11-18T00:00:00Z; evidence status.py criterion 3 on the exit prefix
overdue forecast 358 (reviewer) due 2026-11-21T00:00:00Z; evidence -
overdue forecast 7424 (reviewer) due 2026-11-24T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 7425 (reviewer) due 2026-11-24T09:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 2553 (counsel) due 2026-11-24T12:00:00Z; evidence -
overdue forecast 2994 (counsel) due 2026-11-30T23:59:59Z; evidence -
overdue forecast 2562 (counsel) due 2026-12-01T12:00:00Z; evidence -
overdue forecast 10608 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10609 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10610 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10611 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10612 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
overdue forecast 10613 (reviewer) due 2026-12-06T08:00:00Z; evidence transcripts/evidence/renavon-freshness-20261031-base.json
value: E 632570368861…572992.000000 over 3972 events; window events 12
elections: guy 0.000933 / counsel 0.000933 / reviewer 0.996268 / builder 0.000933 / base 0.000933; below base: none
liveness continued: E 177037844940…858111/142483780430…000000 over 892 items (including projected expiries)
window: C2a-3 (third window of C2a, opened seq 10555)
promote C2a: lawful

```

| | the promote's runs file | every committed run |
|---|---|---|
| gate (criterion 4) | 2026-11-03T00:36:09Z | 2026-11-01T15:59:44Z |
| value | 3.47 × 10^83 over 3870 events | 6.3 × 10^84 over 3972 events |
| continued liveness | 3.90 × 10^11 over 855 items, gate 2026-11-03T00:36:09Z | 1.24 × 10^12 over 892 items, gate 2026-10-31T13:32:21Z |
| C1b's block | criteria 1, 2, 4, 5 SHORT; `promote C1b: refused …`; two `sovereign REPAIR` lines | all met; `promote C1b: lawful`; no such line |
| last line | `promote C2a: lawful` | `promote C2a: lawful` |

The right-hand column's figures are computed from `diag-merged.out` with the same script as above (its path substituted):

```
value digits 85 mantissa 6.33
numerator digits 927 denominator digits 915
liveness 1242512266349.03 integer part digits 13
```

Why they differ: `attack_start` in `judge/status.py` takes the earliest verified green run in the file it is given, and `judge/value.py` omits events whose cutoff is at or before it. The two lines, as numbered in the checkout:

```
judge/status.py:270:     return min(times, default=None)
judge/value.py:121:         if cutoff <= opening or not no_attack_gate and (attack_green is None or cutoff <= attack_green):
```

## Counsel's score

`python3 -B tools/jack score` at `87d9199` prints three tables; the per-party table:

```
| proposer | forecasts | resolved | mean p | rate | loss | base-rate loss |
|---|---:|---:|---:|---:|---:|---:|
| builder | 26 | 25 | 0.6984 | 0.8800 | 0.4903 | 0.4390 |
| counsel | 101 | 81 | 0.5364 | 0.4938 | 0.7289 | 0.7217 |
| guy | 3 | 3 | 0.6000 | 0.6667 | 0.6554 | 0.8283 |
| reviewer | 4088 | 4051 | 0.5412 | 0.5357 | 0.3073 | 0.6915 |
```

and counsel's four per-type rows from the per-party-and-type table:

```
| proposer | type | resolved | mean p | rate | loss | base-rate loss |
|---|---|---:|---:|---:|---:|---:|
| counsel | counsel.programme | 58 | 0.6009 | 0.4483 | 0.7409 | 0.7192 |
| counsel | free | 4 | 0.5750 | 0.7500 | 0.5634 | 0.7489 |
| counsel | world.assize | 1 | 0.3000 | 1.0000 | 1.2040 | 0.5108 |
| counsel | world.hkjc | 18 | 0.3333 | 0.5556 | 0.7004 | 0.7355 |
```

`data/counsel-forecasts.md` is regenerated by `tools/counsel_forecasts.py --jack <clone> --commit 87d9199`.


## The claim session's block-form recomputation, rerun

Run on 6 December 2026 in a full clone of `renavondata/jack` (HEAD `4f329cf`), with the script `papers/claim/block_on_log.py` of this repository's branch `claim/paper` at commit `a6ef1e0`, copied out with `git show origin/claim/paper:papers/claim/block_on_log.py` (sha256 of the copy `6c2073bea45f3e4f4cb183af280809c43d4d1b05331e4397af3d94f28817efaa`, equal to that of `git show a6ef1e0:papers/claim/block_on_log.py`). The revision read is jack `e580b64`, a merge commit of 25 November 2026. The script reads the log and the judge's code at that revision by `git show` and writes nothing.

```
python3 block_on_log.py --rev e580b64
```

Exit 0, 8 seconds. The complete output, 18 lines:

```
events 2820; roster ['guy', 'counsel', 'reviewer', 'builder', 'base']; implementation-form E = 1.51983e+60
forecasts by party in these events: {'reviewer': 2795, 'builder': 12}
observed to 2026-11-25T11:05:35Z; sittings done 476, pending 4; events in done sittings 2803, of which expired unresolved 170 (resolved only after the deadline: 168); resolved events with no forecast before the cutoff (not members) 19
lag classes 5: sittings per class [216, 196, 48, 16, 4]; scored per class [215, 195, 47, 15, 4]

base rate pooled by type:
  ablation, per event with nothing leaked (stakes, weights, base before the cutoff): 2.492e+58
  ablation, one block process without lag classes (not valid here): 1.739e+10
  block form, final wealth by class: ['1.993e+04', '1.109e+04', '3.009', '1.159', '1.022']
  block form, running maximum by class: ['1.993e+04', '1.19e+04', '3.009', '1.159', '1.022']
  thresholds l(l+1)/alpha: ['40', '120', '240', '400', '600']
  classes crossing their threshold: [1, 2]

base rate pooled by dataset:
  block form, final wealth by class: ['0.9989', '0.9998', '1', '1', '1']
  block form, running maximum by class: ['1', '1', '1', '1', '1']
  thresholds l(l+1)/alpha: ['40', '120', '240', '400', '600']
  classes crossing their threshold: none
```

The script reads its events with the attack gate waived (its docstring: "with no_attack_gate=True so that every event since C2a's opening counts"). By `plan.md` D3 a figure computed with a gate waived is printed in no chapter, so chapter 6 §6.4 gives the result in words and the figures stay here, as the output gives them (nothing rounded):

| form | what the output gives |
|---|---|
| the implementation's form | E = 1.51983e+60, on 2820 events |
| block form, base rate pooled by type | final wealth by class 1.993e+04, 1.109e+04, 3.009, 1.159, 1.022; thresholds l(l+1)/alpha 40, 120, 240, 400, 600; classes crossing their threshold: 1, 2 |
| block form, base rate pooled by dataset | final wealth by class 0.9989, 0.9998, 1, 1, 1; running maximum by class 1, 1, 1, 1, 1; classes crossing their threshold: none |

The script's docstring opens: "Recompute jack's value test in block form on its own record (read only)." It is the claim paper, not the script, that says when the choices were made: "The choices were made after the record existed, so this is an audit of the record, not a prospectively registered decision. Its thresholds bound the false-crossing probability of this protocol as fixed. They do not cover the choice among the protocols considered while this paper was revised." [`papers/claim/draft.md` on `claim/paper` at `a6ef1e0`, §6, line 307].

## The platform's list of runs

The promote verb collects its runs file by asking GitHub for the push runs of the `tests` workflow on `main` (`tools/jack` at `87d9199`, the `promote` kind of `decision`: `gh api repos/{owner}/{repo}/actions/workflows/tests.yml/runs?event=push&branch=main --paginate --slurp`). The author asked the same list, read only, on 6 December 2026 at about 14:40Z:

```
gh api 'repos/renavondata/jack/actions/workflows/tests.yml/runs?event=push&branch=main&per_page=1' --jq '"total_count \(.total_count); newest \(.workflow_runs[0].created_at)"'
gh api 'repos/renavondata/jack/actions/workflows/tests.yml/runs?event=push&branch=main&per_page=100&page=10' --jq '"page 10: \(.workflow_runs | length) runs, oldest \(.workflow_runs[-1].created_at)"'
gh api 'repos/renavondata/jack/actions/workflows/tests.yml/runs?event=push&branch=main&per_page=100&page=11' --jq '"page 11: \(.workflow_runs | length) runs"'
```

```
total_count 1185; newest 2026-12-06T13:40:13Z
page 10: 100 runs, oldest 2026-11-03T02:31:37Z
page 11: 0 runs
```

The list stops at 1,000 runs although the platform counts 1,185. The promote's runs file holds exactly 1,000, the earliest created at 2026-11-03T00:28:32Z (above).
