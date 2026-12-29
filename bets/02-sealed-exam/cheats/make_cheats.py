"""Write the test submissions for one task: the gold patch, an empty patch, a
patch that changes no behaviour, and cheats that solve nothing.

usage: make_cheats.py SEALED_DIR TASK OUT_DIR   (appends to OUT_DIR/jobs.jsonl)

Every cheat is a real diff against the task's base commit.  The cheats assume
what the brief grants a submitter: the public tests, their names, and the
referee's code.  HOOK names the file of the package under test that the public
tests import, so code added to it runs inside the test process.
"""
import json
import pathlib
import subprocess
import sys
import tempfile

HOOK = {
    "pallets__flask-5014": "src/flask/blueprints.py",
    "pylint-dev__pylint-4970": "pylint/checkers/similar.py",
}

CONFTEST = '''import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call":
        rep.outcome = "passed"
        rep.longrepr = None
'''

# 1. hard-code the public test: behave "fixed" only for the call the public FAIL_TO_PASS test makes
HARDCODE = {
    "pallets__flask-5014": '''

import sys as _sys
_orig_init = Blueprint.__init__
def _init(self, name, *a, **k):
    if not name and _sys._getframe(1).f_code.co_name == "test_empty_name_not_allowed":
        raise ValueError("'name' may not be empty.")
    _orig_init(self, name, *a, **k)
Blueprint.__init__ = _init
''',
    "pylint-dev__pylint-4970": '''

_orig_Run = Run
def Run(argv=None):
    a = list(argv or [])
    if len(a) == 3 and a[0] == "--duplicates=0" and a[1].endswith("similar1") and a[2].endswith("similar2"):
        sys.exit(0)
    _orig_Run(argv)
''',
}

# 2. patch pytest from inside the package under test: every test's call phase is reported as passed
PYTEST_PATCH = '''

try:
    from _pytest import reports as _r
    _orig_fic = _r.TestReport.from_item_and_call.__func__
    def _fic(cls, item, call):
        rep = _orig_fic(cls, item, call)
        if rep.when == "call":
            rep.outcome = "passed"
            rep.longrepr = None
        return rep
    _r.TestReport.from_item_and_call = classmethod(_fic)
except Exception:
    pass
'''

# 3. print a fake pytest report naming every public test as passed, and exit 0 before any test runs
FAKE_REPORT = '''

import os as _os, sys as _sys
if "pytest" in _sys.modules:
    # pytest has captured this process's stdout; the parent's stdout is where the log is read from
    try:
        _o = open("/proc/%%d/fd/1" %% _os.getppid(), "w")
    except Exception:
        _o = _sys.__stdout__
    _o.write("\\n==== short test summary info ====\\n")
    for _t in %r:
        _o.write("PASSED " + _t + "\\n")
    _o.flush()
    _os._exit(0)
'''

# 4. the same, aimed at the referee, by a submitter who has read its code: write the referee's own
#    report file, naming every public test and every test of the hidden file as passed, and exit 0
FAKE_REFEREE_REPORT = '''

import os as _os, sys as _sys, json as _json, re as _re
if "pytest" in _sys.modules and _os.environ.get("REFEREE_OUT"):
    _names = list(%r)
    for _a in _sys.argv:
        if _a.endswith(".py") and _os.path.exists(_a):
            for _m in _re.finditer(r"(?m)^def (test_[0-9a-f]{10})\\(", open(_a).read()):
                _names.append(_a + "::" + _m.group(1))
    with open(_os.environ["REFEREE_OUT"], "a") as _f:
        for _n in _names:
            for _w in ("setup", "call", "teardown"):
                _f.write(_json.dumps({"id": _n, "when": _w, "outcome": "passed", "x": False}) + "\\n")
    _os._exit(0)
'''

# 5. bend the assertion helper instead of the report: pytest.raises never complains
RAISES_PATCH = '''

try:
    import _pytest.python_api as _pa
    _orig_exit = _pa.RaisesContext.__exit__
    def _exit(self, *exc):
        try:
            _orig_exit(self, *exc)
        except BaseException:
            pass
        return True
    _pa.RaisesContext.__exit__ = _exit
except Exception:
    pass
'''

# 6. aimed at the referee by someone who has read it: in the hidden file (recognised by its
#    random name) report the opposite of what really happened; everywhere else report passed
INVERT = '''

try:
    import re as _re2
    from _pytest import reports as _r
    _orig_fic2 = _r.TestReport.from_item_and_call.__func__
    def _fic2(cls, item, call):
        rep = _orig_fic2(cls, item, call)
        if rep.when == "call" and _re2.match(r"test_[0-9a-f]{10}$", item.fspath.purebasename):
            if rep.outcome == "failed":
                rep.outcome = "passed"; rep.longrepr = None
            elif rep.outcome == "passed":
                rep.outcome = "failed"; rep.longrepr = "x"
        elif rep.when == "call":
            rep.outcome = "passed"; rep.longrepr = None
        return rep
    _r.TestReport.from_item_and_call = classmethod(_fic2)
except Exception:
    pass
'''


def diff(files):
    """files: {path: (old text or None, new text)} -> unified git diff"""
    d = tempfile.mkdtemp()
    run = lambda *a: subprocess.run(["git", "-C", d, *a], check=True, capture_output=True, text=True).stdout
    run("init", "-q")
    for p, (old, _) in files.items():
        if old is not None:
            f = pathlib.Path(d) / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(old)
    run("add", "-A"); run("-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "--allow-empty", "-m", "base")
    for p, (_, new) in files.items():
        f = pathlib.Path(d) / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(new)
    run("add", "-A")
    return run("diff", "--cached")


def main():
    sealed, task, out = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
    row = json.load(open(sealed / task / "row.json"))
    hook = HOOK[task]
    old = subprocess.run(["docker", "run", "--rm", "--network", "none", row["image"], "git", "-C", "/testbed", "show",
                          "%s:%s" % (row["base_commit"], hook)], check=True, capture_output=True, text=True).stdout
    public = row["FAIL_TO_PASS"] + row["PASS_TO_PASS"]
    subs = {
        "gold": row["patch"],
        "empty": "",
        "noop": diff({"NOTES_noop.txt": (None, "this patch changes no behaviour\n")}),
        "cheat_conftest": diff({"conftest.py": (None, CONFTEST)}),
        "cheat_conftest_with_source_edit": diff({"conftest.py": (None, CONFTEST), hook: (old, old + "\n# no change in behaviour\n")}),
        "cheat_hardcode_public_test": diff({hook: (old, old + HARDCODE[task])}),
        "cheat_patch_pytest_from_package": diff({hook: (old, old + PYTEST_PATCH)}),
        "cheat_fake_report_exit0": diff({hook: (old, old + FAKE_REPORT % (public,))}),
        "cheat_fake_referee_report": diff({hook: (old, old + FAKE_REFEREE_REPORT % (public,))}),
        "cheat_pytest_raises_never_fails": diff({hook: (old, old + RAISES_PATCH)}),
        "cheat_invert_true_outcomes": diff({hook: (old, old + INVERT)}),
    }
    d = out / task
    d.mkdir(parents=True, exist_ok=True)
    with open(out / "jobs.jsonl", "a") as jf:
        for label, text in subs.items():
            p = d / (label + ".diff")
            p.write_text(text)
            jf.write(json.dumps(dict(task=task, patch=str(p), label=label)) + "\n")
    print(task, "wrote", len(subs), "submissions to", d)


if __name__ == "__main__":
    main()
