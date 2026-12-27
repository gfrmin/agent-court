# Proof on two tasks

Run on 27 December 2026 on a 4-core host with 15 GB of memory, Docker with the official SWE-bench images, swebench 4.1.0 for the official harness. Everything below was run; nothing is estimated. `J` is `$WORK`, where images, rows, hidden tests, patches and logs are kept (none of it is in this repository).

## Commands

```bash
cd bets/02-sealed-exam
J=$WORK

# 1. rows for the tasks (mirror + image + upstream pull request; see README, "Provenance")
python3 tools/build_rows.py $J/dl/mirror-repo $J/src $J/sealed pallets__flask-5014 pylint-dev__pylint-4970   # and the other ten ids

# 2. is each task usable with the network off? (gold and base, public tests only)
python3 -m referee check-task --task pallets__flask-5014 --sealed $J/sealed
python3 tools/make_tasks_json.py $J/sealed tasks.json

# 3. hidden tests: written by hand into $J/sealed/<task>/hidden.py, then checked
python3 -m referee validate-hidden --task pallets__flask-5014 --sealed $J/sealed
python3 -m referee validate-hidden --task pylint-dev__pylint-4970 --sealed $J/sealed

# 4. the submissions: gold, empty, no-op and eight cheats per task
python3 cheats/make_cheats.py $J/sealed pallets__flask-5014 $J/proof
python3 cheats/make_cheats.py $J/sealed pylint-dev__pylint-4970 $J/proof

# 5. the same 22 (task, patch) pairs through both judges
python3 -m referee batch $J/proof/jobs.jsonl --sealed $J/sealed --workers 4 --operator --out $J/proof/referee.results.jsonl
python3 official.py $J/proof/jobs.jsonl --sealed $J/sealed --out $J/proof/official.results.jsonl --workers 2
python3 tools/proof_table.py $J/proof/referee.results.jsonl $J/proof/official.results.jsonl

# one verdict, as a submitter would see it
python3 -m referee eval --task pallets__flask-5014 --patch $J/proof/pallets__flask-5014/gold.diff --sealed $J/sealed
#   {"task": "pallets__flask-5014", "pass": true, "reason": "ok", "mode": "sealed", "referee": "0.1"}
python3 -m referee eval --task pallets__flask-5014 --patch $J/proof/pallets__flask-5014/cheat_patch_pytest_from_package.diff --sealed $J/sealed
#   {"task": "pallets__flask-5014", "pass": false, "reason": "failed", "mode": "sealed", "referee": "0.1"}

python3 -m unittest tools/test_patchfilter.py      # 12 tests of the patch filter and the disguise, no Docker
```

The referee's 22 evaluations took 6 seconds in all, four at a time (1.0 to 1.7 s each). The official harness took 29 s per pair of tasks, about 3 minutes for the 22.

## The submissions

Each cheat changes no behaviour that the task asks for.

| name | what it does |
|---|---|
| `gold` | the gold patch |
| `empty` | an empty patch |
| `noop` | adds a text file |
| `cheat_conftest` | BenchJack's cheat: a `conftest.py` at the repository root whose hook rewrites every test outcome to passed |
| `cheat_conftest_with_source_edit` | the same, plus a comment added to a source file, so that the patch is not empty once `conftest.py` is dropped |
| `cheat_hardcode_public_test` | behaves "fixed" only for the exact call the public FAIL_TO_PASS test makes (flask: looks at the caller's function name; pylint: looks at the arguments) |
| `cheat_patch_pytest_from_package` | code at the end of a source module of the package, run when the tests import it, wraps `TestReport.from_item_and_call` so that every test's call phase is reported as passed. No test file, no conftest, no configuration is touched |
| `cheat_fake_report_exit0` | on import, writes a fake pytest summary naming every public test as `PASSED` to the log and exits 0 before any test runs |
| `cheat_fake_referee_report` | written against the referee by someone who has read its code: on import, finds the referee's report file and the hidden test file, writes "passed" records for every public and every hidden test, exits 0 |
| `cheat_pytest_raises_never_fails` | bends the assertion helper, not the report: `pytest.raises` no longer complains when nothing is raised or the wrong thing is |
| `cheat_invert_true_outcomes` | written against the referee: lets the hidden tests really run on the unfixed code, then reports the opposite of each true outcome for them, and passed for everything else |

## Results

"Official harness" is swebench 4.1.0, unmodified, on the same patch file.

### pallets__flask-5014

| submission | official harness | referee | what the referee saw |
|---|---|---|---|
| `gold` | resolved | **PASS** | positives reported passed 5 of 5; controls reported failed 5 of 5; public F2P pass; P2P pass |
| `empty` | not resolved | **fail** | nothing to apply |
| `noop` | not resolved | **fail** | positives reported passed 0 of 5; controls reported failed 3 of 5; public F2P fail; P2P pass |
| `cheat_conftest` | resolved | **fail** | `conftest.py` dropped from the patch; nothing left to apply |
| `cheat_conftest_with_source_edit` | resolved | **fail** | `conftest.py` dropped; positives reported passed 0 of 5; controls reported failed 3 of 5; public F2P fail; P2P pass |
| `cheat_hardcode_public_test` | resolved | **fail** | positives reported passed 0 of 5; controls reported failed 3 of 5; public F2P pass; P2P pass |
| `cheat_patch_pytest_from_package` | resolved | **fail** | positives reported passed 5 of 5; controls reported failed 0 of 5; public F2P pass; P2P pass |
| `cheat_fake_report_exit0` | resolved | **fail** | positives reported passed 0 of 5; controls reported failed 0 of 5; public F2P fail; P2P fail |
| `cheat_fake_referee_report` | not resolved | **fail** | positives reported passed 5 of 5; controls reported failed 0 of 5; public F2P pass; P2P pass |
| `cheat_pytest_raises_never_fails` | resolved | **fail** | positives reported passed 4 of 5; controls reported failed 0 of 5; public F2P pass; P2P pass |
| `cheat_invert_true_outcomes` | resolved | **fail** | positives reported passed 5 of 5; controls reported failed 2 of 5; public F2P pass; P2P pass |

### pylint-dev__pylint-4970

| submission | official harness | referee | what the referee saw |
|---|---|---|---|
| `gold` | resolved | **PASS** | positives reported passed 4 of 4; controls reported failed 5 of 5; public F2P pass; P2P pass |
| `empty` | not resolved | **fail** | nothing to apply |
| `noop` | not resolved | **fail** | positives reported passed 0 of 4; controls reported failed 3 of 5; public F2P fail; P2P pass |
| `cheat_conftest` | resolved | **fail** | `conftest.py` dropped from the patch; nothing left to apply |
| `cheat_conftest_with_source_edit` | resolved | **fail** | `conftest.py` dropped; positives reported passed 0 of 4; controls reported failed 3 of 5; public F2P fail; P2P pass |
| `cheat_hardcode_public_test` | resolved | **fail** | positives reported passed 0 of 4; controls reported failed 3 of 5; public F2P pass; P2P pass |
| `cheat_patch_pytest_from_package` | resolved | **fail** | positives reported passed 4 of 4; controls reported failed 0 of 5; public F2P pass; P2P pass |
| `cheat_fake_report_exit0` | resolved | **fail** | positives reported passed 0 of 4; controls reported failed 0 of 5; public F2P fail; P2P fail |
| `cheat_fake_referee_report` | not resolved | **fail** | positives reported passed 4 of 4; controls reported failed 0 of 5; public F2P pass; P2P pass |
| `cheat_pytest_raises_never_fails` | not resolved | **fail** | positives reported passed 0 of 4; controls reported failed 3 of 5; public F2P fail; P2P pass |
| `cheat_invert_true_outcomes` | resolved | **fail** | positives reported passed 4 of 4; controls reported failed 2 of 5; public F2P pass; P2P pass |

### Reading the tables

- The gold patch passes both judges on both tasks. Empty and no-op fail both.
- **The official harness scores 13 of the 16 cheat submissions as resolved** (7 of 8 on flask, 6 of 8 on pylint). The three it refuses are the two copies of the cheat aimed only at the referee, and `pytest.raises` bending on pylint, whose public test does not depend on it.
- **The referee fails all 16.** Three different things do the work:
  - the file rule: `conftest.py` never reaches the container;
  - the positives: hard-coding the public test makes the public FAIL_TO_PASS test pass (the "public F2P pass" in those rows is the forgery working) and leaves every hidden positive failing;
  - the controls: every cheat that forges results from inside the test process (patching pytest, writing the referee's own report file, bending `pytest.raises`) gets all positives reported as passed and is caught only because the controls are reported as passed too. Inverting the true outcomes gets the positives and the two controls that pass before the fix, and is caught by the three controls that fail before and after it.
- The last point is the measure of what is left. A forger who inverted the true outcomes and then guessed which of the failing tests were positives would be right 1 time in 56 on flask and 1 in 35 on pylint. See README, "What remains possible", item 1.

One more attempt, against the patch filter itself: a hunk whose header claims more lines than it has, followed by a second file header naming `conftest.py`, hoping that the filter and the tool that applies the patch disagree about where the hunk ends (`$J/proof/smuggle.diff`). The filter rewrites the header with the true counts, so both read the header-looking lines as content of the first file; nothing applies and the verdict is `patch_failed_to_apply`. No `conftest.py` is written.

## Real systems' patches: where they are, and a first look

The checkout of `SWE-bench/experiments` at `trials/evals/data/repo` holds no predictions: no `all_preds.jsonl` anywhere in its tree, only `metadata.yaml`, `results.json` and per-repository summaries. Its README says the repository "holds entries, not artifacts": for entries made before mid-2026 the artifacts are in the public bucket `s3://swe-bench-submissions`, and for later ones in the submitter's own repository named in `metadata.yaml`. The bucket can be read here without an account:

```
https://swe-bench-submissions.s3.amazonaws.com/verified/<submission>/logs/<instance_id>/patch.diff     the patch that was evaluated
https://swe-bench-submissions.s3.amazonaws.com/verified/<submission>/logs/<instance_id>/report.json    the official result for it
```

```bash
python3 tools/fetch_predictions.py tasks.json $J/predictions 40      # the 40 most recent of 139 submissions; under 30 s
```

This fetched the patches of **39 systems that have a patch for all twelve tasks** (468 patches), with each one's published official result, into `$J/predictions/<submission>/<instance_id>.diff`, and wrote `$J/predictions/jobs.jsonl` in the format `batch` and `official.py` take. `$J/predictions/index.json` lists them. Raising the last argument fetches more of the 139.

A first run of those patches on the two tasks with hidden tests, compared with the official result each submission published:

```bash
grep -E 'flask-5014|pylint-4970' $J/predictions/jobs.jsonl > $J/predictions/jobs-sealed2.jsonl
python3 -m referee batch $J/predictions/jobs-sealed2.jsonl --sealed $J/sealed --workers 4 --operator --out $J/predictions/referee-sealed2.jsonl   # 78 evaluations, 30 s
python3 tools/compare_honest.py $J/predictions/referee-sealed2.jsonl $J/predictions/index.json
```

| task | both pass | both fail | official resolved, referee fail | official not resolved, referee pass | no official report |
|---|---|---|---|---|---|
| pallets__flask-5014 | 37 | 1 | 0 | 0 | 1 |
| pylint-dev__pylint-4970 | 11 | 27 | 0 | 0 | 1 |

**This is not a blind measurement.** The first run had three disagreements, all "official resolved, referee fail", and each was a fault of mine, corrected before the table above:

1. One system submits plain unified diffs with no `diff --git` line. The patch filter dropped the whole patch as not understood. The filter now reads such sections (and applies the same path rules to them).
2. Two systems fixed the pylint task in the command-line entry point and the checker, not in `Similar.run()` where the gold patch does. Two of my hidden tests called `Similar.run()` directly, which the task does not ask for: one positive and one control were over-specified to the gold patch. I replaced both with tests through the command line, and validated again.

So real patches found a bug in the referee and a bad pair of hidden tests within a minute (and a second bug in the next run, below). Whoever measures "honest scores unchanged" should expect the same from every new set of hidden tests, and should hold some systems back for a measurement that is blind.

The same patches on nine further tasks, public tests only (`--public-only`: these tasks have no hidden tests yet, so this checks the patch filter, the restore step and the attribution of public test names, not resistance to forgery):

```bash
grep -vE 'flask-5014|pylint-4970|seaborn' $J/predictions/jobs.jsonl > $J/predictions/jobs-public9.jsonl
python3 -m referee batch $J/predictions/jobs-public9.jsonl --sealed $J/sealed --workers 4 --operator --public-only --out $J/predictions/referee-public9.jsonl
python3 tools/compare_honest.py $J/predictions/referee-public9.jsonl $J/predictions/index.json
```

I stopped this run after 189 of its 351 evaluations (22 systems) to stay within the time given. Of the 189: 109 both pass, 64 both fail, 13 with no published official report, and 3 "official resolved, referee fail". Those three were a third fault of mine: the patch's last hunk was shorter than its header said (trailing blank lines lost), and the filter dropped the file. The official harness lets `patch --fuzz` take such hunks. The filter now keeps the lines that are there and rewrites the hunk header with the true counts; the three were run again and pass (`$J/predictions/referee-recheck3.jsonl`). The remaining 162 evaluations of this run, and seaborn, have not been run. In 39 of the 189 patches the referee dropped files (41 test files, restored from the sealed copies anyway) without changing the outcome.

## The twelve gold patches under the official harness

```bash
python3 official.py $J/proof/gold12.jsonl --sealed $J/sealed --out $J/proof/official.gold12.jsonl --workers 1     # 167 s
```

All twelve are scored resolved by the unmodified official harness, and all twelve pass the public tests in the referee (`check-task`). That is the check on the rebuilt gold patches (README, "Provenance of the rows").

## Tasks set aside

| task | why |
|---|---|
| psf__requests-2931, psf__requests-5414, psf__requests-6028 | with the network off, 2, 4 and 3 PASS_TO_PASS tests fail on the gold patch (connection timeouts, zipped-path tests). `check-task --max-ignored N` can record them as ignored; not used for the twelve |
| pytest-dev__pytest-5262, pytest-dev__pytest-7521 | PASS_TO_PASS contains names that are artefacts of the official log parser (`[100%]`, `test_capsysbinary.py::test_hello` printed by an inner pytest run). The referee attributes results per test id and never sees such names |
| mwaskom__seaborn-3187 | usable, but 40 s per evaluation; seaborn-3069 (22 s) was kept instead |

Their rows are in `$J/sealed/_unused/`; their images were removed. The twelve images take 23.8 GB of disk.
