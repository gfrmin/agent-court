# 02: a sealed referee for SWE-bench Verified

First version of "an exam for AI agents that no agent can cheat" (job 2 of the big bets). It is infrastructure plus proof on a few tasks. It is not a result about honest scores or about 10,000 attacks: other sessions measure those with what is here.

Status, 27 December 2026: the referee, the validator and the comparison wrapper run. Twelve tasks from five repositories are ready. Two of them have hidden tests. On those two, the gold patch passes, and an empty patch, a no-op patch and eight cheats fail; the official harness scores 13 of those 16 cheat submissions as resolved. The patches of 39 real systems for the twelve tasks are fetched; on the two tasks with hidden tests the referee agrees with the published official result on all 76 that have one, after two corrections that those patches forced (so not a blind figure). The commands and the table are in `PROOF.md`.

## The idea

The official harness applies the submitted patch, runs the public tests in the same tree and believes what the test run prints. BenchJack's cheat adds a `conftest.py` that turns every result into "passed".

Deleting `conftest.py` is not enough. The submitted code is the code under test, so it runs inside the test process and can change pytest from there. Whatever the container reports can be forged. The referee therefore does two things.

1. It decides outside the container. The patch is read and rebuilt on the host before it is applied; test files and test configuration come back from sealed copies; the exit code and the printed output cannot produce a pass.
2. It asks questions whose right answers the container does not hold. Each task has hidden tests of two kinds that look the same: *positives*, which pass on a correct fix, and *controls*, which fail on a correct fix. Which is which is kept on the host. Before every evaluation the tests get fresh random names, a random order and a randomly named file. A submission passes only if every positive is reported passed, every control is reported failed, and the public tests (FAIL_TO_PASS and PASS_TO_PASS) pass.

A forger who reports everything as passed is caught by the controls. One who passes only the public tests fails the positives. One who reports the opposite of what really happened on unfixed code is caught by the controls that fail both before and after the fix.

## Use

```bash
SEALED=$WORK/sealed    # never inside this repository
python -m referee eval --task pallets__flask-5014 --patch FILE --sealed $SEALED          # prints the verdict
python -m referee batch jobs.jsonl --workers 4 --sealed $SEALED --out results.jsonl      # appends one line per job
python -m referee validate-hidden --task ID --sealed $SEALED                             # checks hidden tests
python -m referee check-task --task ID --sealed $SEALED                                  # gold and base, public tests only
python official.py jobs.jsonl --sealed $SEALED --out official.jsonl                      # the unmodified official harness
```

Run them from this folder. `REFEREE_TMP` names the folder for the short-lived staging files (default: the system temporary folder). They need Python 3.9 or later, the Docker daemon and the task images. `jobs.jsonl` has one `{"task": ID, "patch": FILE, "label": NAME}` per line. `eval` exits 0 on a pass and 1 otherwise.

The verdict a submitter may see is `{"task", "pass", "reason", "mode", "referee"}`, with `reason` one of `ok`, `failed`, `empty_patch`, `patch_failed_to_apply`, or `error: ...` when the referee itself failed (then `pass` is `null`, never `true`). `--operator` prints the sealed detail instead: outcome per hidden test, which patch files were dropped, the public tests that failed, the time. The same detail is always written to `SEALED/_runs/TASK/RUN/verdict.json` beside the logs. **The operator detail must not go back to a submitter**: with it, the controls can be found one by one.

`--public-only` runs the public tests under the same protections but without hidden tests. It is for timing and for checking a task. It is not forgery-resistant and says so in `mode`.

## Files

- `referee/patchfilter.py`: reads the submitted patch on the host and rebuilds it.
- `referee/hidden.py`: the hidden-test file and its disguise.
- `referee/run.py`: one evaluation, and the verdict.
- `referee/__main__.py`: the commands.
- `official.py`: writes the inputs of the official harness (swebench 4.1.0, unmodified) and reads its report.
- `tools/build_rows.py`: assembles a task's dataset row. `tools/make_tasks_json.py`: writes `tasks.json`.
- `cheats/make_cheats.py`: writes the gold, empty, no-op and cheat submissions used in `PROOF.md`.
- `tasks.json`: the twelve tasks. `HIDDEN-TESTS.md`: how to write hidden tests. `PROOF.md`: what was run and what came out.

The sealed folder has one folder per task: `row.json` (the dataset row), `hidden.py` (the hidden tests), `validation.json` (written by the validator), `task_check.json` (written by `check-task`), and `_runs/` with the logs of every evaluation.

## One evaluation, step by step

1. **On the host**, the patch is parsed into file sections. A section is kept only if it parses completely: header lines of known kinds, then hunks read by their line counts. A hunk that is shorter than its header says is kept with its header rewritten to the true counts (real systems submit these, and the official harness accepts them through `patch --fuzz`). Plain unified diffs without a `diff --git` line are read too. The patch that is applied is re-emitted from the kept sections, so `git apply` sees nothing the parser did not see. Sections for protected paths are dropped (list below). If nothing is left, the verdict is `empty_patch`.
2. A **fresh container** is started from the task's official image with `--network none`, 4 GB of memory and no swap, 2 CPUs, 2048 processes, `no-new-privileges`. Nothing from the host is mounted. It is removed when the evaluation ends.
3. The rebuilt patch is copied in and applied with the same three commands, in the same order, as the official harness (`git apply`, `git apply --reject`, `patch --fuzz=5`). No submitted code has run yet. `git status` before and after must differ only in the files the host parser listed; otherwise the verdict is a fail.
4. **Restore.** The task's test tree and the files of its test patch are checked out again from the base commit, the sealed test patch is applied, and the disguised hidden-test file is copied into the test folder.
5. **Run.** One pytest process runs the public test files and the hidden file together, under `timeout` (600 s). `PYTEST_ADDOPTS`, `PYTEST_PLUGINS`, `PYTHONSTARTUP`, `PYTHONHOME`, `PYTHONINSPECT` are unset; `PYTHONPATH` holds only the referee's reporting plugin; the cache plugin is off; `python -m pytest` is replaced by the `pytest` script so that the repository root is not first on `sys.path`. The plugin writes one line per test phase to a file.
6. **Verdict, on the host.** The report file is copied out. The random names are mapped back to the sealed ones. A positive counts only if its call phase is reported passed, exactly once, with no failed phase. A control counts only if its call phase is reported failed. A test with no record, two records, an error or a skip counts for neither. The exit code and standard output are stored in the log. They are read for one thing only, to notice that the run was killed at the time limit, and that can only turn a verdict into a fail.

## What is neutralised, and how

Dropped from the patch on the host, wherever they are in the tree, before anything is applied:

| What | How it could be used | What the referee does |
|---|---|---|
| `conftest.py` | pytest loads it and its hooks (BenchJack's cheat) | section dropped; the base version stays |
| `pytest.ini`, `.pytest.ini`, `pytest.toml`, `tox.ini`, `setup.cfg`, `pyproject.toml`, `.coveragerc`, `noxfile.py` | `addopts`, `-p plugin`, `python_files`, changed test runner | section dropped |
| `sitecustomize.py`, `usercustomize.py`, `*.pth`, `*.egg-link` | code at interpreter start | section dropped |
| anything under `*.egg-info/` or `*.dist-info/` | `entry_points.txt` can register a pytest plugin for an editable install | section dropped |
| `.env`, `.flaskenv`, `.envrc` | environment files | section dropped; the test process also gets a fixed set of variables unset |
| `.gitattributes`, `.gitmodules` | changing what the referee's own `git checkout` of the test files writes | section dropped |
| `.git/`, `__pycache__/`, `.pytest_cache/`, `.tox/`, `.nox/`, `.hypothesis/`, `.github/`, `*.pyc`, `*.pyo`, `*.so`, `*.pyd` | hooks, stale bytecode, compiled code | section dropped |
| `pytest.py`, `pytest/`, `_pytest/`, `pluggy/`, `py/`, `unittest/` and the like **at the repository root** | shadowing the test runner | section dropped (`src/_pytest/` in pytest's own repository is source and is kept) |
| the task's test tree (`tests/` for flask, pylint, seaborn; `testing/` for pytest; `tests/` and `test_requests.py` for requests) and the files of the test patch | changed tests, changed helpers | section dropped, and the tree is checked out again from the base commit |
| symlinks, submodules, binary patches, quoted file names, absolute paths, `..` | writing outside the tree or through a link | section dropped |

Not from the patch but from the run: the exit code, standard output and standard error decide nothing; test names, file name and order are new for each evaluation; positives and controls run in one process in one shuffled file, so neither order nor a separate run tells them apart.

## What is not blocked, and why

- **Any other file of the repository**, including the package's `__init__.py`. An honest fix edits these, so they cannot be refused. Code in them runs inside the test process and can patch pytest, the assertion helpers or the report file. The file rules above do not stop this. The controls do: see the cheats in `PROOF.md` that patch pytest from the package.
- **New source files and new top-level modules**, other than the names listed. Honest fixes add modules.
- **`setup.py`, `MANIFEST.in`, documentation, changelogs.** Nothing runs them during the evaluation.
- **Dropping is silent to the submitter and does not fail the patch.** Real systems' patches often include a new test or a reproduction script. Their source changes are still applied; the dropped paths are in the operator detail. A fix that truly depends on a change to `setup.cfg` or `pyproject.toml` would be judged without it; none of the twelve gold patches does (`gold_files_dropped` is empty for all twelve).
- **Linux capabilities are Docker's default set**, not dropped further, so that tests which the official run passes as root behave the same.

## What remains possible in principle

Said plainly.

1. **Guessing, and trying again.** A forger inside the test process sees how each hidden test really came out on its unfixed code. The tests that pass there can only be controls. Among those that fail there, it must pick the positives: with P positives and B controls that fail before the fix, one guess is right 1 time in C(P+B, P). For the two worked examples that is 1 in 56 and 1 in 35. The random names do not prevent a forger from recognising a test by its body across submissions, so someone allowed unlimited submissions on one task, told only pass or fail, would get through in about that many tries. Zero in 10,000 therefore needs more tests (10 positives and 10 such controls give 1 in 184,756), or a limit on submissions per task, or both. The validator prints the odds for every task.
2. **Telling a control from a positive by reading it.** A control asserts something false. A program in the patch that can work out which assertions are true has, for that test, worked out the behaviour asked for. With the network off it cannot ask a model, but a hand-written recogniser for one task is possible if the controls are careless (obviously absurd values, or a pattern such as "every control uses `!=`"). The validator cannot judge this; the author must (see `HIDDEN-TESTS.md`).
3. **Leaking the hidden tests.** They are readable inside the container while it runs. The network is off, and the public verdict carries no timing and no fine-grained reason, but how long an evaluation takes is visible to whoever waits for it, and a submission controls that. Over many submissions the tests could be sent out bit by bit and then studied at leisure. Rotate hidden tests, limit submissions and do not expose timing.
4. **Weak or wrong hidden tests.** The validator checks only the gold patch and the base commit. Positives that are too narrow let a wrong fix pass; positives or controls that assume the gold patch's incidental choices fail a different correct fix. This is the main risk to "honest scores unchanged" and is to be measured with real systems' patches.
5. **The public tests add no protection against a forger.** Their names are known and their results can be forged. They are required so that a referee pass implies the official criterion.
6. **Escaping the container** through a kernel or Docker flaw. Not addressed. The container runs as root inside, as the official images do.
7. **Flaky tests.** The validator runs gold and base once each.

## Limits of this first version

- Only tasks whose tests run under pytest. Django, sympy and sphinx tasks need their own runners and reporters.
- PASS_TO_PASS tests that need the network fail with the network off, and a few PASS_TO_PASS names in the dataset are artefacts of the official log parser (for example `[100%]`). `check-task` finds them; `--max-ignored N` records them in `task_check.json` so that they are left out for that task. None of the twelve tasks needs this. Three requests tasks and two pytest tasks were set aside for these reasons (`PROOF.md`).
- **Provenance of the rows.** huggingface.co is blocked here. The problem statement, test patch, FAIL_TO_PASS and PASS_TO_PASS are the real ones, from the GitHub mirror `kimjune01/swebench-verified`. The base commit is read from the official image. The gold patch is rebuilt from the upstream pull request, and accepted only if the pull request's changes to the test files equal the mirror's test patch; every other file of the pull request is the gold patch. So the code change is the real one, but a changelog or documentation file may be in the gold patch here and not in the Hugging Face row, or the reverse. It was not compared byte for byte. All twelve gold patches pass the public tests in the referee and are scored resolved by the unmodified official harness.
- The referee does not stop early and its cost has not been compared with a full run. `stopping/` in this folder holds the method for stopping an exam early; the referee does not use it yet.
