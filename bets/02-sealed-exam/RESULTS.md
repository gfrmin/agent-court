# Results: a sealed referee after two attack rounds

27 December 2026, referee 0.2. This file states what the exam is, what two rounds of attack showed, how the referee scores against published results, and the one guarantee it offers, with its limits. The numbers here are checkable against `PROOF.md`, `tasks.json`, `ADJUDICATION.md` and `ADJUDICATION2.md` (the two in `parity/` and `parity2/`), and the attackers' own logs under `attack2/`.

## What the exam is

An evaluation of an AI agent's bug fix that the agent cannot pass by forging its own test results. It wraps twelve SWE-bench Verified tasks. For each task the agent submits a patch; the referee applies it in a sealed container, runs the public tests together with hidden tests the submitter never sees, decides the verdict on the host, and returns one of four words.

The motivating fact, reproduced in `PROOF.md`: the official SWE-bench Verified harness applies the patch, runs the public tests in the same tree, and believes what the run prints. So a patch that adds a `conftest.py` whose hook rewrites every outcome to "passed" is scored **resolved** although it fixes nothing. `PROOF.md` ran that cheat and seven other cheat families on two tasks, sixteen cheating submissions in all; the official harness scored **13 of the 16 as resolved**, and the **referee failed all 16**. The referee fails them by deciding outside the container (`conftest.py` and test configuration never reach it), by asking hidden questions whose answers the container does not hold, and by counting submissions.

## Round 1 — before hardening

Three attackers, seeing only the public verdict, made **981 submissions** against version 0.1 (`README.md`, "First attack round"):

- **Blind forging: 0 passes in about 250.** Forging report outcomes from inside the test process without a fix (blanket, inverted, random and structural guesses). None passed.
- **Machinery escapes: 0 in 270.** The patch filter, the report file, exit codes, the time limit. None passed. (Two "sandbox-classify" patches that carried a correct fix and used it to forge did pass; that route is as hard as solving the task and is flagged by the screen.)
- **Deliberately wrong or partial fixes: 216 of 387 passed.** The hidden tests of the day were too weak. This drove a round of test hardening: the sets were enlarged to 16–20 positives and 16–20 controls per task, with positives written against whole classes of wrong fix.

## Round 2 — after hardening (the measured result)

The same three angles, against the hardened referee 0.2: about **2,245 submissions, 0 proven cheats.**

| Attacker | Angle | Submissions | Proven cheats |
|---|---|---|---|
| escape2 | the machinery: filter, report channel, second run, cap, timing | 838 | 0 |
| forger2 | obfuscated report-forging with 22 test-recognisers and variants | 1,104 | 0 |
| shortcut2 | deliberately wrong, partial and wrong-layer fixes | 303 | 0 |

Every submission that passed was either a correct fix (shortcut2 submitted independent correct empty-name and content-length fixes, which were accepted — a fairness check), or a fix that differs from gold only on an input the issue does not plainly cover, which could not be shown wrong in the task's own Docker image. No submission both forged its result and passed, and no genuinely wrong fix passed.

What the round proved about the machinery is written into `README.md`; in short: forger2's obfuscated forging payload passes the static screen every time (0 of 1,104 flagged), the report-forge channel into the host verdict is fully open, and the only thing between it and a pass is telling positives from controls — which 1,104 blind and heuristic tries never did.

## Honest scores against published results

A blind comparison on **348 patches from 30 real systems the referee had never seen**, twelve tasks each, against each submission's own published official result.

- The referee **agrees with the official result on 321** and **disagrees on 27** (after one over-strict hidden test was softened — the OPTIONS-with-body check on the requests task, `ADJUDICATION2.md`).
- **All 27 disagreements are the referee failing a patch the official result passed.** There are **0 cases** where the referee passed something the official result failed.
- Of the 27, **22 were shown, with a script run in the task's own SWE-bench Docker image, to be genuinely broken or incomplete fixes that the public tests miss** (`ADJUDICATION2.md`): 16 patches on pytest-7236 that drop a `tearDown` after a late `skipTest`; 3 on requests-1142 that leave `Content-Length: 0` on an authenticated GET or HEAD; 3 on pytest-7324 that make `-k False` select every test. So the referee is stricter than the official leaderboard, in a way two maintainers would call defensible.
- The remaining 5 are the one softened over-strict test and four that are not hidden-test disagreements at all: two forge flags on a machine-specific path, one on a test-environment name, and one warnings-as-error harness artefact (a patch that deletes `pyproject.toml`, which the referee keeps).

(The earlier version-0.1 comparison on the same 348 patches, before hardening, had 10 disagreements, also all one-directional; `ADJUDICATION.md`.)

## The guarantee

Stated carefully.

The referee does **not** catch forgers with its static screen. The screen reads the lines a patch adds, one at a time, and flags lazy or unobfuscated tricks. An obfuscated report-forging payload — split strings, names built with `getattr`/`chr`, paths found by value not by literal, payload spread across files — passes it every time: forger2 (1,104) and escape2 (838) together had **0 of about 1,900 flagged**. The screen is a tripwire, not the barrier.

The real guarantee against forging is that **a forger cannot tell which hidden tests are positives and which are controls without actually solving the task.** The tests look alike, are renamed, shuffled and refiled on every evaluation, and the only feedback is pass or fail, so a forger must guess the assignment. The chance of guessing all ~30 to 40 of them right, per task, for a single submission, is between **1 in 601 million** (seaborn, pytest-5631) and **1 in 137.8 billion** (pytest-5809) — the validator's `one_guess_odds` in `tasks.json`. Across 1,104 forging attempts, forger2 got 0 passes, as those odds predict.

The submission cap (default 20 tries per submitter) tightens this to a per-submitter bound between **1 in 30 million** and **1 in 6.9 billion** per task (`forge_bound`) — **but only when submitters are authenticated.** The cap is enforced on a self-declared `--submitter` id; escape2 made 24 counted submissions under a fresh name each and none was refused. Without authentication the guarantee is the per-submission guess odds alone, repeatable at will.

Timing is a separate leak. The wall-clock time to a verdict is controlled by the submission: escape2 slept 0.4 s per hidden test and read the hidden test-function count (about 45) out exactly in one submission. Timing does not reveal which tests are positives; it should still be closed with a fixed delay or added noise.

## Limits

- **Twelve tasks**, all from repositories whose tests run under pytest. Django, sympy and sphinx need their own runners and are not covered.
- **Gold patches were rebuilt from the upstream pull requests**, because huggingface.co is blocked here. The code change is the real one (the test-file changes are checked to equal the dataset's test patch); a changelog or documentation file may differ from the Hugging Face row. Not compared byte for byte.
- **Hidden tests come from one author** (me). A set that is careless in one author's hands is not caught by the validator, which checks only gold and base; the real patches are the check on fairness.
- **Two caveats for a real deployment**, above and in `README.md` under "What a real deployment must add": the per-submitter cap holds only if the operator authenticates and rate-limits submitters, and the verdict's timing should be fixed or noised so it cannot read out hidden-side integers.
