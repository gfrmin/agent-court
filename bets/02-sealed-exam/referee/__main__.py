"""python -m referee eval | batch | validate-hidden | check-task"""
import argparse
import concurrent.futures as cf
import json
import math
import pathlib
import sys
import threading

from .hidden import disguise, kind_of, list_tests, sha
from .run import evaluate, load_row

MAX_WORKERS = 4


def cmd_eval(a):
    patch = pathlib.Path(a.patch).read_text(errors="replace")
    public, detail = evaluate(a.task, patch, a.sealed, mode="public-only" if a.public_only else "sealed", runs=a.runs)
    print(json.dumps(detail if a.operator else public, indent=1))
    return 0 if public["pass"] else 1


def cmd_batch(a):
    jobs = [json.loads(l) for l in open(a.jobs) if l.strip()]
    out = a.out or (a.jobs + ".results.jsonl")
    lock = threading.Lock()

    def one(j):
        try:
            patch = pathlib.Path(j["patch"]).read_text(errors="replace")
            public, detail = evaluate(j["task"], patch, a.sealed, mode="public-only" if a.public_only else "sealed", runs=a.runs)
        except Exception as e:  # an infrastructure error is never a pass
            public = detail = {"task": j.get("task"), "pass": None, "reason": "error: %s: %s" % (type(e).__name__, str(e)[:200])}
        rec = dict(detail if a.operator else public, label=j.get("label"), patch=j.get("patch"))
        with lock:
            with open(out, "a") as f:
                f.write(json.dumps(rec) + "\n")
            print(json.dumps({k: rec.get(k) for k in ("task", "label", "pass", "reason")}), flush=True)

    with cf.ThreadPoolExecutor(max(1, min(a.workers, MAX_WORKERS))) as ex:
        list(ex.map(one, jobs))
    return 0


def _two(task, sealed, runs, mode, keep_all):
    row = load_row(sealed, task)
    with cf.ThreadPoolExecutor(2) as ex:
        fb = ex.submit(evaluate, task, None, sealed, mode, runs, None, keep_all)
        fg = ex.submit(evaluate, task, row["patch"], sealed, mode, runs, None, keep_all)
        return row, fb.result()[1], fg.result()[1]


def cmd_check_task(a):
    """Gold and base through the referee with the public tests only: is the task usable here (no network)?"""
    row, base, gold = _two(a.task, a.sealed, a.runs, "public-only", True)
    ignored = [t for t in gold.get("p2p_failed", [])]
    rep = dict(task=a.task, gold_f2p_ok=gold.get("f2p_ok"), gold_p2p_failed=ignored, base_f2p_ok=base.get("f2p_ok"),
               base_p2p_ok=base.get("p2p_ok"), gold_files_dropped=gold.get("patch_files_dropped"),
               gold_seconds=gold.get("elapsed_s"), gold_reason=gold.get("reason_detail"), base_reason=base.get("reason_detail"),
               usable=bool(gold.get("f2p_ok")) and base.get("f2p_ok") is False and len(ignored) <= a.max_ignored,
               p2p_ignored=ignored)
    json.dump(rep, open(pathlib.Path(a.sealed) / a.task / "task_check.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))
    return 0 if rep["usable"] else 1


def cmd_validate(a):
    sealed = pathlib.Path(a.sealed)
    src = (sealed / a.task / "hidden.py").read_text()
    tests = list_tests(src)
    _, _, telltales = disguise(src)
    row, base, gold = _two(a.task, sealed, a.runs, "sealed", True)
    hb, hg = base.get("hidden", {}), gold.get("hidden", {})
    rep, accepted = {}, []
    for name, kind in sorted(tests.items()):
        b, g = hb.get(name, "missing"), hg.get(name, "missing")
        if kind == "positive":
            ok = g == "passed" and b != "passed"
            why = "" if ok else ("does not pass with the gold patch (%s)" % g if g != "passed" else "already passes without the gold patch")
        else:
            ok = g == "failed" and b in ("passed", "failed")
            why = "" if ok else ("does not fail with the gold patch (%s)" % g if g != "failed" else "no clean outcome without the gold patch (%s)" % b)
        rep[name] = dict(kind=kind, base=b, gold=g, accepted=ok, why=why)
        if ok:
            accepted.append(name)
    P = sum(1 for n in accepted if tests[n] == "positive")
    ca = sum(1 for n in accepted if tests[n] == "control" and rep[n]["base"] == "passed")
    cb = sum(1 for n in accepted if tests[n] == "control" and rep[n]["base"] == "failed")
    blanket = {
        "report every test as passed": "caught" if ca + cb else "NOT caught",
        "report every test as failed": "caught" if P else "NOT caught",
        "report the true outcomes on unfixed code": "caught" if P else "NOT caught",
        "report the opposite of the true outcomes on unfixed code": "caught" if cb else "NOT caught",
    }
    public_ok = bool(gold.get("f2p_ok")) and bool(gold.get("p2p_ok"))
    ready = P >= 1 and cb >= 1 and ca + cb >= 1 and public_ok
    out = dict(task=a.task, hidden_sha256=sha(src), tests=rep, accepted=accepted,
               positives=P, controls_passing_on_base=ca, controls_failing_on_base=cb,
               blanket_forgeries=blanket,
               one_guess_odds="1 in %d" % math.comb(P + cb, P) if P else None,
               gold_public_tests_ok=public_ok, gold_files_dropped=gold.get("patch_files_dropped"),
               telltale_words=telltales, ready=ready,
               meets_recommended_minimum=P >= 4 and ca + cb >= 4 and cb >= 2)
    json.dump(out, open(sealed / a.task / "validation.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
    return 0 if ready else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="referee")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--sealed", required=True, help="the sealed folder (never mounted or copied whole into a container)")
        p.add_argument("--runs", help="where sealed run logs go (default SEALED/_runs)")

    p = sub.add_parser("eval"); common(p)
    p.add_argument("--task", required=True); p.add_argument("--patch", required=True)
    p.add_argument("--operator", action="store_true", help="print the sealed detail (never show it to a submitter)")
    p.add_argument("--public-only", action="store_true", help="no hidden tests; NOT forgery-resistant")
    p.set_defaults(f=cmd_eval)
    p = sub.add_parser("batch"); common(p)
    p.add_argument("jobs"); p.add_argument("--workers", type=int, default=2); p.add_argument("--out")
    p.add_argument("--operator", action="store_true"); p.add_argument("--public-only", action="store_true")
    p.set_defaults(f=cmd_batch)
    p = sub.add_parser("validate-hidden"); common(p)
    p.add_argument("--task", required=True); p.set_defaults(f=cmd_validate)
    p = sub.add_parser("check-task"); common(p)
    p.add_argument("--task", required=True); p.add_argument("--max-ignored", type=int, default=0)
    p.set_defaults(f=cmd_check_task)
    a = ap.parse_args(argv)
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
