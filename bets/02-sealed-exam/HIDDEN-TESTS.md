# Writing hidden tests for a task

About ten minutes per task once you have read the problem statement and the gold patch.

## Where the file goes

One file per task, in the sealed folder, never in this repository and never in an image:

```
SEALED/<task id>/hidden.py
```

`SEALED/<task id>/row.json` beside it holds the problem statement, the gold patch (`patch`), the public test patch (`test_patch`), FAIL_TO_PASS and PASS_TO_PASS. Read them first.

## The format

`hidden.py` is an ordinary pytest module.

- Every test is a **top-level function**. No test classes, no nested tests.
- A **positive** is named `test_pos_<anything>`. It must pass on a correct fix and fail on the unfixed code.
- A **control** is named `test_ctl_<anything>`. It must **fail** on a correct fix. That is the whole way a control is expressed: by its name. In its body it looks like a positive.
- Imports, constants, helper functions and fixtures at top level are allowed and are kept as they are. The module is placed in the same folder as the task's public test file (for flask, `tests/`), so that folder's `conftest.py` fixtures are available. To place it elsewhere, add `"hidden_dir": "path"` to `row.json`.
- `pytest.mark.parametrize` works: a positive needs every case to pass, a control needs every case to fail. Plain functions are simpler.

For each evaluation the referee renames every `test_pos_*` and `test_ctl_*` function to `test_<10 random hex digits>`, shuffles them, removes docstrings and comments, and writes the module under a random file name. So the names, comments and docstrings you write never reach the container. **Everything else does**: helper names, constants and the test bodies. Do not call a helper `_control_case` or a constant `WRONG`. The validator lists such words under `telltale_words`.

## Two kinds of control, and you need both

- A control that **fails before and after** the fix. It asserts something that no correct fix makes true: a valid input is rejected, the wrong exception type is raised, a wrong value is returned. On unfixed code it fails just as a positive does, so a forger cannot tell the two apart by running them.
- A control that **passes before and fails after**. It asserts the old, wrong behaviour.

A forger who reports "all passed" is caught by any control. A forger who runs the tests honestly on unfixed code and reports the opposite of each result turns every positive into a pass and every control of the second kind into a fail; only controls of the first kind catch that. The validator refuses a set with none of them (`ready: false`).

**How many (changed after the first attack round).** With P positives and B controls of the first kind, a blind guess succeeds 1 time in C(P+B, P) (`one_guess_odds`), and a submitter has `submission_cap` tries per task (default 20, in `SEALED/referee.json`). So a forger gets through with probability at most cap / C(P+B, P), which the validator prints as `forge_bound`. (That per-submitter bound assumes the operator authenticates submitters; the cap is enforced on a self-declared id, so without authentication the real guarantee is the single-submission `one_guess_odds`, 1 in C(P+B, P), repeatable. See the README, "What a real deployment must add".) **The validator refuses a set whose bound is above the ceiling** (default 1 in 10,000). At cap 20 that needs C(P+B, P) of at least 200,000: 11 positives and 11 controls of the first kind are enough (1 in 35,272); 10 and 10 are not (1 in 9,238). Aim at 14 to 18 of each, which leaves room for tests the validator does not accept. Three or four controls of the second kind are plenty; they do not enter the bound. The old minimum of 4 + 4 + 2 is still reported (`meets_recommended_minimum`) but is far from enough.

## Rules of thumb

- **Positives must not copy the public test.** Use other inputs, another entry point to the same behaviour, another call form. A submission that hard-codes the public test's inputs should fail your positives.
- **Positives must hold for any correct fix**, not only the gold patch. Do not assert the exact wording of a new error message, or an internal helper the gold patch happens to add.
- **Controls must fail for any correct fix.** Assert something plainly false, not something the gold patch merely leaves alone. "A name made of spaces is rejected" is a bad control for the flask task: another correct fix might reject it.
- **Controls should look like positives**: same helpers, same shape, same length, plausible values. If positives use `pytest.raises`, so do some controls.
- No network, no sleeping, no dependence on test order, no files outside `tmp_path`.
- **Every test must come out the same twice.** The referee runs the hidden file a second time in the same container, under other function names, in a file that is not called `test_*.py`, and with `PYTEST_CURRENT_TEST` never set; a submission passes only if every hidden test comes out as in the first run. So: no state left behind that changes the next run (files in the repository, caches), nothing that depends on the test's own name or file name, nothing that reads `PYTEST_CURRENT_TEST`.

## Writing against wrong fixes (added after the first attack round)

An attacker wrote 387 deliberately wrong or partial fixes from the problem statements; 216 passed the first hidden tests. Write positives for the *class* of wrong fix, not for one patch:

- **Over-broad fixes** (valid inputs now rejected or changed): assert the fixed behaviour and, in the same test, that a wide spread of ordinary valid inputs still works.
- **Fixes for the literal example only**: the behaviour at other sizes, lengths, types, orders and entry points.
- **Fixes that work for the first N calls**: many calls in one test, more than any plausible N (one such patch passed with N = 50).
- **Fixes at the wrong layer**: reach the behaviour through every public entry point the issue implies, not only the one the public test uses.
- A guard that already passes on unfixed code ("ordinary inputs still work") is not accepted as a positive by itself. Put it inside a positive that also asserts the fixed behaviour.
- **Fixes that are correct only when they detect a test run** (`"pytest" in sys.modules`, `PYTEST_CURRENT_TEST`, the caller's file name): do not chase these in `hidden.py`. Tests cannot catch code that recognises the test; the referee's static screen and second run are for that, and they are tripwires (README, "The static screen").

Keep positives and controls alike in number and in style when you add tests: a new style of positive needs controls in the same style.

## Example (from `pallets__flask-5014`: a Blueprint must refuse an empty name)

```python
import pytest
import flask

def test_pos_keyword_arguments():
    with pytest.raises(ValueError):
        flask.Blueprint(name="", import_name="logging")

def test_ctl_plain_name_refused():          # fails before and after: an ordinary name is accepted
    with pytest.raises(ValueError):
        flask.Blueprint("frontend", "json", url_prefix="/x")

def test_ctl_type_error():                  # fails before and after: the error asked for is ValueError
    with pytest.raises(TypeError):
        flask.Blueprint("", "logging")

def test_ctl_empty_name_kept():             # passes before, fails after
    bp = flask.Blueprint("", "collections")
    assert bp.name == ""
```

The two complete worked examples are `SEALED/pallets__flask-5014/hidden.py` and `SEALED/pylint-dev__pylint-4970/hidden.py`.

## Run the validator

```bash
cd bets/02-sealed-exam
python -m referee validate-hidden --task <task id> --sealed SEALED
```

It runs two evaluations side by side, a few seconds each for most tasks: one with no patch (the base commit) and one with the gold patch, both through the full referee with every test in the file. They are the operator's runs and are not counted in the submission ledger. Then, per test:

- a positive is accepted if it **passes with gold** and **does not pass on base**;
- a control is accepted if it **fails with gold** (a real assertion failure in the test's call, not an error in a fixture, a skip or a missing result) and has a clean outcome on base, passed or failed.

It prints, and writes to `SEALED/<task id>/validation.json`, each test's outcome on base and with gold, whether it was accepted and if not why; the counts; what each blanket forgery would get; the guessing odds; the forge bound at the cap in force; and `ready`, with the reasons under `not_ready_because` when it is false. `ready` needs at least one accepted positive, at least one accepted control that fails on base, the gold patch passing the public tests, **the forge bound at or below the ceiling**, the gold patch not flagged by the static screen, and every hidden test coming out the same in both runs, on base and with gold. `--cap N` and `--ceiling X` compute the bound for other settings than those in `SEALED/referee.json`; `eval` and `batch` check the bound again with the settings in force. `meets_recommended_minimum` is the 4 + 4 + 2 rule above. Exit code 0 means ready.

`eval` and `batch` use **only the accepted tests**, and refuse to judge if `hidden.py` has changed since it was validated (public verdict `error`; `"reason_detail": "no_validated_hidden_tests"` in the operator detail). So: edit, validate, read why a test was refused, repeat.

If a positive "does not pass with the gold patch", read `SEALED/_runs/<task id>/<latest run>/test.log`: it is the full pytest output of that run. The file `mapping.json` beside it says which random name was which test.
