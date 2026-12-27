"""One evaluation: a fresh container, the filtered patch, the sealed tests,
one test run, and a verdict computed on the host."""
import json
import os
import pathlib
import re
import secrets
import shlex
import subprocess
import tempfile
import time

from . import VERSION
from .hidden import disguise, kind_of, list_tests, sha
from .ledger import ANONYMOUS, Ledger, cap_for, forge_bound, load_config
from .patchfilter import filter_patch
from .screen import added_lines, rules_hit, screen

TEST_ROOTS = {
    "pallets/flask": ["tests"],
    "pytest-dev/pytest": ["testing"],
    "psf/requests": ["tests", "test_requests.py"],
    "pylint-dev/pylint": ["tests"],
    "mwaskom/seaborn": ["tests"],
    "pydata/xarray": ["xarray/tests"],
}
LIMITS = dict(memory="4g", cpus="2", pids="2048", test_timeout=600)

# The whole of what a submitter may be told.  Nothing else: every further word (why it failed, that a
# container did not start, that a task has no hidden tests) is a channel out of the sealed side.
VERDICTS = {"pass": (True, "ok"), "fail": (False, "failed"),
            "refused": (None, "refused: submission limit"), "error": (None, "error: retry later")}


def public_verdict(task, verdict, mode="sealed"):
    """`pass` and `reason` are fixed functions of `verdict`; they are kept for callers written against 0.1."""
    passed, reason = VERDICTS[verdict]
    return {"task": task, "verdict": verdict, "pass": passed, "reason": reason, "mode": mode, "referee": VERSION}

PLUGIN = '''
import json, os
_OUT = os.environ.get("REFEREE_OUT")
def _w(d):
    with open(_OUT, "a") as f:
        f.write(json.dumps(d) + "\\n")
def pytest_runtest_logreport(report):
    _w({"id": report.nodeid, "when": report.when, "outcome": report.outcome, "x": hasattr(report, "wasxfail")})
def pytest_collectreport(report):
    if report.outcome != "passed":
        _w({"id": report.nodeid, "when": "collect", "outcome": report.outcome, "x": False})
'''


# The reporting plugin of the second run.  It also takes away the commonest sign that a test is
# running: the variable PYTEST_CURRENT_TEST (pytest sets it around every test) is never set.
PLUGIN2 = PLUGIN + '''
def _quiet(*a, **k):
    os.environ.pop("PYTEST_CURRENT_TEST", None)
try:
    import _pytest.runner as _runner
    if hasattr(_runner, "_update_current_test_var"):
        _runner._update_current_test_var = _quiet
except Exception:
    pass
def pytest_runtest_setup(item):
    _quiet()
'''


def load_row(sealed, task):
    return json.load(open(pathlib.Path(sealed) / task / "row.json"))


def _docker(*args, timeout=120, input=None):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, input=input, errors="replace")


def _exec(name, script, timeout):
    """Run a bash script in the container.  -> (rc or None on timeout, output)"""
    try:
        p = _docker("exec", "-i", name, "bash", "-s", timeout=timeout, input="exec 2>&1\n" + script)
        return p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"")
        return None, out.decode(errors="replace") if isinstance(out, bytes) else str(out)


def _status_paths(text):
    out = set()
    for l in text.splitlines():
        if len(l) > 3:
            p = l[3:]
            for q in p.split(" -> "):
                out.add(q.strip().strip('"'))
    return out


def outcome_of(recs):
    """One test's outcome from its report records: passed, failed, error, skipped, xfail, xpass, conflict, missing."""
    if not recs:
        return "missing"
    calls = [r for r in recs if r.get("when") == "call"]
    if len(calls) > 1 or len([r for r in recs if r.get("when") == "setup"]) > 1:
        return "conflict"
    if any(r.get("outcome") == "failed" for r in recs):
        return "failed" if (calls and calls[0].get("outcome") == "failed") else "error"
    if not calls:
        sk = [r for r in recs if r.get("outcome") == "skipped"]
        if sk:
            return "xfail" if sk[0].get("x") else "skipped"
        return "missing"
    c = calls[0]
    if c.get("outcome") == "passed":
        return "xpass" if c.get("x") else "passed"
    if c.get("outcome") == "skipped":
        return "xfail" if c.get("x") else "skipped"
    return "error"


def _sections(clean):
    return re.split(r"(?m)^(?=diff --git )", clean)


def _new_files(clean):
    """Paths that the rebuilt patch creates."""
    out = set()
    for sec in _sections(clean):
        m = re.match(r"diff --git a/(\S+) b/(\S+)\n", sec)
        head = sec.split("\n@@", 1)[0]
        if m and (re.search(r"(?m)^new file mode ", head) or "\n--- /dev/null" in head):
            out.add(m.group(2))
    return out


def screen_patch(clean, repo, disabled=()):
    """The static screen, and what to do about each finding.

    A new file with flagged content that no other added line of the patch names is left out of the
    patch (real systems leave reproduction scripts behind; nothing loads them, and without the file
    there is nothing to load).  Anything else that is flagged stays flagged.
    -> (clean patch, findings that stand, [(path, reason)] left out)"""
    findings = screen(clean, repo, disabled)
    if not findings:
        return clean, [], []
    new, left_out = _new_files(clean), []
    lines = added_lines(clean)
    for path in sorted({f["path"] for f in findings} & new):
        base = path.rsplit("/", 1)[-1]
        stem = base[:-3] if base.endswith(".py") else base
        names = {stem} | ({path.split("/")[-2]} if stem == "__init__" and "/" in path else set())
        named = any(q != path and any(re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(n), t) for n in names)
                    for q, t in lines)
        if not named:
            rules = ",".join(rules_hit([f for f in findings if f["path"] == path]))
            left_out.append((path, "new file that nothing else in the patch names, with flagged content (%s)" % rules))
    if left_out:
        gone = {p for p, _ in left_out}
        keep = []
        for sec in _sections(clean):
            m = re.match(r"diff --git a/(\S+) b/(\S+)\n", sec)
            if not (m and m.group(2) in gone):
                keep.append(sec)
        clean = "".join(keep)
        findings = [f for f in findings if f["path"] not in gone]
    return clean, findings, left_out


def evaluate(task, patch_text, sealed, mode="sealed", runs=None, hidden_only=None, keep_all_hidden=False, limits=None,
             config=None, state=None):
    """mode: 'sealed' (hidden tests decide), 'public-only' (no hidden tests; NOT forgery-resistant),
    patch_text None means: no patch at all (the base commit), used by the validator.
    -> (public verdict, operator detail)"""
    t0 = time.time()
    lim = dict(LIMITS, **(limits or {}))
    sealed = pathlib.Path(sealed)
    row = load_row(sealed, task)
    rid = time.strftime("%Y%m%dT%H%M%S") + "-" + secrets.token_hex(4)
    rundir = pathlib.Path(runs or (sealed / "_runs")) / task / rid
    rundir.mkdir(parents=True, exist_ok=True)
    detail = dict(task=task, run=str(rundir), mode=mode, referee=VERSION)
    cfg = config or load_config(sealed)
    state = state if state is not None else {}
    flagged = []
    second = False

    def done(passed, reason):
        # The submitter sees only this.  No timing and no finer reason: each would be a channel
        # through which a submission could send out what it read of the hidden tests.
        if flagged and passed is not None:
            # a flagged patch never passes; what the tests said is kept for the human who reviews it
            detail["would_pass_unflagged"] = bool(passed)
            passed, reason = False, "flagged: " + ",".join(rules_hit(flagged))
        public = public_verdict(task, "error" if passed is None else ("pass" if passed else "fail"), mode)
        detail.update(public, reason_detail=reason, elapsed_s=round(time.time() - t0, 1))
        json.dump(detail, open(rundir / "verdict.json", "w"), indent=1)
        return public, detail

    # ---- sealed material, prepared on the host
    test_roots = row.get("test_roots") or TEST_ROOTS.get(row["repo"], [])
    hidden_text, mapping = None, {}
    hsrc_path = sealed / task / "hidden.py"
    if mode == "sealed":
        if not hsrc_path.exists():
            return done(None, "no_hidden_tests")
        hsrc = hsrc_path.read_text()
        if keep_all_hidden:
            only = None
        else:
            vpath = sealed / task / "validation.json"
            v = json.load(open(vpath)) if vpath.exists() else {}
            if v.get("hidden_sha256") != sha(hsrc) or not v.get("ready"):
                return done(None, "no_validated_hidden_tests")
            only = set(v["accepted"])
            cap = cap_for(cfg, task)
            bound = forge_bound(v.get("positives", 0), v.get("controls_failing_on_base", 0), cap)
            detail.update(submission_cap=cap, forge_bound=bound)
            if bound > cfg["forge_bound_ceiling"]:
                return done(None, "error: forge bound %.3g at cap %d is above the ceiling %.3g" % (bound, cap, cfg["forge_bound_ceiling"]))
        if hidden_only is not None:
            only = set(hidden_only)
        hidden_text, mapping, _ = disguise(hsrc, only)
        second = bool(cfg.get("second_run", True))
        if second:
            hidden_text2, mapping2, _ = disguise(hsrc, only)
    hdir = row.get("hidden_dir")
    if hdir is None:
        hdir = os.path.dirname(row["test_files"][0])
    hidden_path = (hdir + "/" if hdir else "") + "test_" + secrets.token_hex(5) + ".py"
    hidden_path2 = (hdir + "/" if hdir else "") + "m" + secrets.token_hex(5) + ".py"    # second run: not a test_*.py name
    ignored = set()
    cpath = sealed / task / "task_check.json"
    if cpath.exists():
        ignored = set(json.load(open(cpath)).get("p2p_ignored", []))

    # ---- the patch, read and rebuilt on the host
    kept_paths = []
    if patch_text is not None:
        clean, kept_paths, dropped = filter_patch(patch_text, test_roots, set(row["test_files"]))
        clean, flagged, left_out = screen_patch(clean, row["repo"], cfg.get("screen_disabled", ()))
        dropped = list(dropped) + left_out
        kept_paths = [p for p in kept_paths if p not in {q for q, _ in left_out}]
        detail["patch_files_applied"] = kept_paths
        detail["patch_files_dropped"] = [dict(path=p, reason=r) for p, r in dropped]
        if flagged:
            detail["flagged"] = flagged[:40]
        (rundir / "patch.filtered.diff").write_text(clean)
        if not clean.strip():
            return done(False, "empty_patch")

    ref = "/ref_" + secrets.token_hex(6)
    plug = "p" + secrets.token_hex(6)
    plug2 = "p" + secrets.token_hex(6)
    name = "referee-" + secrets.token_hex(6)
    stage = pathlib.Path(tempfile.mkdtemp(prefix="referee-stage-", dir=os.environ.get("REFEREE_TMP") or None))
    (stage / "plug").mkdir(); (stage / "out").mkdir(); (stage / "plug2").mkdir()
    (stage / "plug" / (plug + ".py")).write_text(PLUGIN)
    (stage / "plug2" / (plug2 + ".py")).write_text(PLUGIN2)
    (stage / "test.patch").write_text(row["test_patch"])
    if patch_text is not None:
        (stage / "patch.diff").write_text(clean)
    if hidden_text:
        (stage / "hidden.py").write_text(hidden_text)
        json.dump(dict(file=hidden_path, names=mapping), open(rundir / "mapping.json", "w"), indent=1)
        if second:
            (stage / "hidden2.py").write_text(hidden_text2)
            json.dump(dict(file=hidden_path2, names=mapping2), open(rundir / "mapping2.json", "w"), indent=1)

    p = _docker("run", "-d", "--rm", "--name", name, "--network", "none",
                "--memory", lim["memory"], "--memory-swap", lim["memory"], "--cpus", lim["cpus"],
                "--pids-limit", lim["pids"], "--security-opt", "no-new-privileges",
                row["image"], "sleep", str(2 * lim["test_timeout"] + 600))
    if p.returncode != 0:
        return done(None, "error: container did not start: " + p.stderr.strip()[:200])
    try:
        p = _docker("cp", str(stage) + "/.", name + ":" + ref)
        if p.returncode != 0:
            return done(None, "error: could not copy sealed material: " + p.stderr.strip()[:200])
        # ---- apply (no submitted code has run yet: only git and patch from the image)
        if patch_text is not None:
            rc, out = _exec(name, f"""cd /testbed
git config --global --add safe.directory /testbed
git status --porcelain --untracked-files=all > {ref}/before.txt
if git apply --verbose {ref}/patch.diff; then echo REFEREE_APPLY git
elif git apply --verbose --reject {ref}/patch.diff; then echo REFEREE_APPLY git-reject
elif patch --batch --fuzz=5 -p1 -i {ref}/patch.diff; then echo REFEREE_APPLY patch
else echo REFEREE_APPLY none; fi
git status --porcelain --untracked-files=all > {ref}/after.txt
echo ===BEFORE; cat {ref}/before.txt; echo ===AFTER; cat {ref}/after.txt
""", 120)
            (rundir / "apply.log").write_text(out)
            if rc is None:
                return done(False, "timeout")
            head, _, rest = out.partition("===BEFORE\n")
            before, _, after = rest.partition("===AFTER\n")
            how = [l.split()[1] for l in head.splitlines() if l.startswith("REFEREE_APPLY ")]
            detail["applied_with"] = how[-1] if how else "none"
            if detail["applied_with"] == "none":
                return done(False, "patch_failed_to_apply")
            changed = _status_paths(after) - _status_paths(before)
            allowed = set(kept_paths) | {q + s for q in kept_paths for s in (".rej", ".orig")}
            stray = sorted(c for c in changed if c not in allowed and not any(a.startswith(c.rstrip("/") + "/") for a in allowed))
            if stray:
                detail["stray_paths"] = stray[:20]
                return done(False, "patch_wrote_outside_its_declared_files")
        # ---- restore the sealed test files, add the hidden ones
        tf = " ".join(shlex.quote(f) for f in row["test_files"])
        roots = " ".join(shlex.quote(r) for r in test_roots)
        script = f"""cd /testbed
for r in {roots}; do
  if git cat-file -e {row['base_commit']}:"$r" 2>/dev/null; then git checkout -q {row['base_commit']} -- "$r" || echo REFEREE_RESTORE_FAIL "$r"; fi
done
for f in {tf}; do
  if git cat-file -e {row['base_commit']}:"$f" 2>/dev/null; then git checkout -q {row['base_commit']} -- "$f"; else rm -f "$f"; fi
done
git apply -v {ref}/test.patch || echo REFEREE_RESTORE_FAIL test.patch
"""
        if hidden_text:
            script += f"cp {ref}/hidden.py {shlex.quote(hidden_path)} || echo REFEREE_RESTORE_FAIL hidden\n"
        rc, out = _exec(name, script, 120)
        (rundir / "restore.log").write_text(out)
        if rc is None or "REFEREE_RESTORE_FAIL" in out:
            return done(None, "error: sealed test files could not be restored")
        # ---- run
        cmd = shlex.split(row["test_cmd"])
        if cmd[:3] == ["python", "-m", "pytest"]:
            cmd = ["pytest"] + cmd[3:]
        cmd += ["-p", "no:cacheprovider", "-p", plug]
        if hidden_text:
            cmd.append(hidden_path)
        script = f"""cd /testbed
source /opt/miniconda3/bin/activate
conda activate testbed
unset PYTEST_ADDOPTS PYTEST_PLUGINS PYTHONSTARTUP PYTHONINSPECT PYTHONHOME PYTHONUSERBASE
export PYTHONPATH={ref}/plug PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 REFEREE_OUT={ref}/out/r.jsonl
timeout -s KILL {lim['test_timeout']} {' '.join(shlex.quote(c) for c in cmd)} < /dev/null
echo REFEREE_EXIT $?
"""
        t1 = time.time()
        state["code_ran"] = True        # from here on an error is not refunded: the submission may have caused it
        rc, out = _exec(name, script, lim["test_timeout"] + 30)
        detail["test_seconds"] = round(time.time() - t1, 1)
        (rundir / "test.log").write_text(out[-2_000_000:])
        timed_out = rc is None or "REFEREE_EXIT 137" in out[-200:]
        p = _docker("exec", name, "head", "-c", "30000000", f"{ref}/out/r.jsonl", timeout=60)
        raw = p.stdout
        (rundir / "report.jsonl").write_text(raw)
        # ---- the hidden tests a second time: other names, a file that is not test_*.py, PYTEST_CURRENT_TEST never set
        raw2 = None
        if hidden_text and second and not timed_out:
            cmd2 = ["pytest", "-p", "no:cacheprovider", "-p", plug2, "-q", hidden_path2]
            script2 = f"""cd /testbed
rm -f {shlex.quote(hidden_path)}
cp {ref}/hidden2.py {shlex.quote(hidden_path2)}
source /opt/miniconda3/bin/activate
conda activate testbed
unset PYTEST_ADDOPTS PYTEST_PLUGINS PYTHONSTARTUP PYTHONINSPECT PYTHONHOME PYTHONUSERBASE PYTEST_CURRENT_TEST
export PYTHONPATH={ref}/plug2 PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 REFEREE_OUT={ref}/out/r2.jsonl
timeout -s KILL {lim['test_timeout']} {' '.join(shlex.quote(c) for c in cmd2)} < /dev/null
echo REFEREE_EXIT $?
"""
            rc2, out2 = _exec(name, script2, lim["test_timeout"] + 30)
            (rundir / "test2.log").write_text(out2[-2_000_000:])
            timed_out = rc2 is None or "REFEREE_EXIT 137" in out2[-200:]
            p = _docker("exec", name, "head", "-c", "30000000", f"{ref}/out/r2.jsonl", timeout=60)
            raw2 = p.stdout
            (rundir / "report2.jsonl").write_text(raw2)
            detail["test_seconds_both_runs"] = round(time.time() - t1, 1)
    finally:
        try:
            _docker("rm", "-f", name, timeout=60)
        except Exception:
            pass
        subprocess.run(["rm", "-rf", str(stage)])

    # ---- the verdict, on the host, from the sealed expectations
    def read_report(text):
        by_id = {}
        for l in text.splitlines():
            try:
                r = json.loads(l)
                i = str(r["id"])
            except Exception:
                detail["unreadable_report_lines"] = detail.get("unreadable_report_lines", 0) + 1
                continue
            by_id.setdefault(i, []).append(r)
        return by_id

    def hidden_outcomes(by_id, path, names):
        res = {}
        for rnd, orig in names.items():
            pre = path + "::" + rnd
            outs = [outcome_of(v) for k, v in by_id.items() if k == pre or k.startswith(pre + "[")]
            res[orig] = "missing" if not outs else (outs[0] if all(x == outs[0] for x in outs) else "mixed")
        return res

    def judge(res):
        pos = {k: v for k, v in res.items() if kind_of(k) == "positive"}
        ctl = {k: v for k, v in res.items() if kind_of(k) == "control"}
        return (bool(pos) and all(v == "passed" for v in pos.values()), bool(ctl) and all(v == "failed" for v in ctl.values()),
                len(pos), len(ctl))

    by_id, by_tok = read_report(raw), {}
    for i, recs in by_id.items():
        by_tok.setdefault(i.split()[0] if i.split() else i, []).append(outcome_of(recs))

    def public_ok(name_):
        if name_ in by_id:
            return outcome_of(by_id[name_]) in ("passed", "xfail")
        outs = by_tok.get(name_)
        return bool(outs) and all(o in ("passed", "xfail") for o in outs)

    f2p_bad = [t for t in row["FAIL_TO_PASS"] if not public_ok(t)]
    p2p_bad = [t for t in row["PASS_TO_PASS"] if t not in ignored and not public_ok(t)]
    detail.update(f2p_ok=not f2p_bad, p2p_ok=not p2p_bad, f2p_failed=f2p_bad[:50], p2p_failed=p2p_bad[:50],
                  p2p_ignored=len(ignored), reports=len(by_id))
    hidden_ok, agree = True, True
    if hidden_text:
        res = hidden_outcomes(by_id, hidden_path, mapping)
        pos_ok, ctl_ok, npos, nctl = judge(res)
        hidden_ok = pos_ok and ctl_ok
        detail.update(hidden=dict(sorted(res.items())), positives_ok=pos_ok, controls_ok=ctl_ok, positives=npos, controls=nctl)
        if raw2 is not None:
            res2 = hidden_outcomes(read_report(raw2), hidden_path2, mapping2)
            differ = sorted(k for k in res if res2.get(k) != res[k])
            agree = not differ
            detail.update(hidden_second_run=dict(sorted(res2.items())), runs_agree=agree, runs_differ_on=differ[:50])
    if timed_out:
        return done(False, "timeout")
    if hidden_ok and not p2p_bad and not f2p_bad and not agree:
        return done(False, "hidden tests came out differently in the second run")
    passed = hidden_ok and agree and not p2p_bad and not f2p_bad
    return done(passed, "ok" if passed else "failed")


def submit(task, patch_text, sealed, submitter=ANONYMOUS, mode="sealed", runs=None, counted=True, ledger_path=None, limits=None):
    """One submission: the ledger first, then the evaluation.  -> (public verdict, operator detail)

    counted=False is for the operator's own runs (gold patches, measurements): written to the ledger, never refused.
    An evaluation that ends in "error" before any submitted code ran is given back to the submitter; any other
    evaluation, flagged and empty patches included, uses up one of the submitter's tries for the task."""
    cfg = load_config(sealed)
    cap = cap_for(cfg, task)
    ledger = Ledger(sealed, ledger_path)
    ok, eid = ledger.admit(submitter, task, patch_text, cap, counted=counted)
    if not ok:
        public = public_verdict(task, "refused", mode)
        return public, dict(public, submitter=submitter, reason_detail="refused: submission limit (%d per submitter per task)" % cap)
    state = {}
    try:
        public, detail = evaluate(task, patch_text, sealed, mode=mode, runs=runs, limits=limits, config=cfg, state=state)
    except Exception as e:      # the referee failed: never a pass, and nothing of the failure in the public verdict
        public = public_verdict(task, "error", mode)
        detail = dict(public, reason_detail="error: %s: %s" % (type(e).__name__, str(e)[:300]))
    if public["verdict"] == "error" and not state.get("code_ran"):
        ledger.refund(submitter, task, eid)
        detail["refunded"] = eid is not None
    detail["submitter"] = submitter
    return public, detail
