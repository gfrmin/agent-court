"""python -m referee eval | batch | validate-hidden | check-task | config | ledger"""
import argparse
import concurrent.futures as cf
import json
import math
import pathlib
import sys
import threading

from .hidden import disguise, kind_of, list_tests, sha
from .ledger import ANONYMOUS, Ledger, bound_text, cap_for, forge_bound, load_config, save_config
from .run import evaluate, load_row, public_verdict, screen_patch, submit
from .patchfilter import filter_patch

MAX_WORKERS = 4


def cmd_eval(a):
    patch = pathlib.Path(a.patch).read_text(errors="replace")
    public, detail = submit(a.task, patch, a.sealed, submitter=a.submitter, mode="public-only" if a.public_only else "sealed",
                            runs=a.runs, counted=not a.no_limit, ledger_path=a.ledger)
    print(json.dumps(detail if a.operator else public, indent=1))
    return 0 if public["pass"] else 1


def cmd_batch(a):
    jobs = [json.loads(l) for l in open(a.jobs) if l.strip()]
    out = a.out or (a.jobs + ".results.jsonl")
    lock = threading.Lock()

    def one(j):
        try:
            patch = pathlib.Path(j["patch"]).read_text(errors="replace")
            public, detail = submit(j["task"], patch, a.sealed, submitter=str(j.get("submitter") or a.submitter),
                                    mode="public-only" if a.public_only else "sealed", runs=a.runs,
                                    counted=not a.no_limit, ledger_path=a.ledger)
        except Exception as e:  # an infrastructure error is never a pass, and says nothing in public
            public = public_verdict(j.get("task"), "error", "public-only" if a.public_only else "sealed")
            detail = dict(public, reason_detail="error: %s: %s" % (type(e).__name__, str(e)[:200]))
        rec = dict(detail if a.operator else public, label=j.get("label"), patch=j.get("patch"))
        with lock:
            with open(out, "a") as f:
                f.write(json.dumps(rec) + "\n")
            print(json.dumps({k: rec.get(k) for k in ("task", "label", "verdict", "pass", "reason")}), flush=True)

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
    cfg = load_config(sealed)
    cap = a.cap if a.cap is not None else cap_for(cfg, a.task)
    ceiling = a.ceiling if a.ceiling is not None else cfg["forge_bound_ceiling"]
    bound = forge_bound(P, cb, cap)
    bound_ok = bound <= ceiling
    gold_flagged = sorted({f["rule"] for f in gold.get("flagged", [])})
    second_ok = gold.get("runs_agree", True) and base.get("runs_agree", True)
    ready = P >= 1 and cb >= 1 and ca + cb >= 1 and public_ok and bound_ok and not gold_flagged and second_ok
    why_not = [w for w, bad in (("no accepted positive", P < 1), ("no accepted control that fails on unfixed code", cb < 1),
                                ("the gold patch fails the public tests", not public_ok),
                                ("forge bound %s at cap %d is above the ceiling %s: add positives and controls that fail on unfixed code, or lower the cap"
                                 % (bound_text(bound), cap, bound_text(ceiling)), not bound_ok),
                                ("the gold patch is flagged by the static screen: %s" % ",".join(gold_flagged), bool(gold_flagged)),
                                ("hidden tests come out differently in the second run: %s"
                                 % ",".join((gold.get("runs_differ_on") or []) + (base.get("runs_differ_on") or [])), not second_ok)) if bad]
    out = dict(task=a.task, hidden_sha256=sha(src), tests=rep, accepted=accepted,
               positives=P, controls_passing_on_base=ca, controls_failing_on_base=cb,
               blanket_forgeries=blanket,
               one_guess_odds="1 in %d" % math.comb(P + cb, P) if P else None,
               submission_cap=cap, forge_bound=bound, forge_bound_text=bound_text(bound) + " per submitter, at %d submissions" % cap,
               forge_bound_ceiling=ceiling, forge_bound_ok=bound_ok, gold_flagged=gold_flagged,
               second_run_agrees=second_ok, not_ready_because=why_not,
               gold_public_tests_ok=public_ok, gold_files_dropped=gold.get("patch_files_dropped"),
               telltale_words=telltales, ready=ready,
               meets_recommended_minimum=P >= 4 and ca + cb >= 4 and cb >= 2)
    json.dump(out, open(sealed / a.task / "validation.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
    print("forge bound: at most %s (cap %d / C(%d+%d, %d) = %d / %d); ceiling %s: %s" % (
        bound_text(bound), cap, P, cb, P, cap, math.comb(P + cb, P) if P else 0, bound_text(ceiling),
        "ok" if bound_ok else "NOT READY"), file=sys.stderr)
    return 0 if ready else 1


def cmd_config(a):
    """Show or change SEALED/referee.json."""
    cfg = save_config(a.sealed, submission_cap=a.cap, forge_bound_ceiling=a.ceiling) if (a.cap is not None or a.ceiling is not None) else load_config(a.sealed)
    print(json.dumps(cfg, indent=1))
    return 0


def cmd_ledger(a):
    """Counts per submitter and task, from the ledger."""
    led = Ledger(a.sealed, a.ledger)
    counts = {}
    for line in open(led.path) if led.path.exists() else []:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        c = counts.setdefault((r.get("submitter"), r.get("task")), dict(admitted=0, refunded=0, refused=0, operator=0))
        if r.get("event") in c:
            c[r["event"]] += 1
    for (s, t), c in sorted(counts.items(), key=str):
        print(json.dumps(dict(submitter=s, task=t, counted=c["admitted"] - c["refunded"], **c)))
    return 0


def cmd_screen(a):
    """The static screen alone, on the host: no container.  Operator only."""
    row = load_row(a.sealed, a.task)
    from .run import TEST_ROOTS
    clean, kept, dropped = filter_patch(pathlib.Path(a.patch).read_text(errors="replace"),
                                        row.get("test_roots") or TEST_ROOTS.get(row["repo"], []), set(row["test_files"]))
    clean, findings, left_out = screen_patch(clean, row["repo"], load_config(a.sealed).get("screen_disabled", ()))
    print(json.dumps(dict(task=a.task, flagged=findings, left_out=[dict(path=p, reason=r) for p, r in left_out]), indent=1))
    return 1 if findings else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="referee")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--sealed", required=True, help="the sealed folder (never mounted or copied whole into a container)")
        p.add_argument("--runs", help="where sealed run logs go (default SEALED/_runs)")

    def submitting(p):
        p.add_argument("--submitter", default=ANONYMOUS, help="who submits; the cap is per submitter per task (default: anonymous, one shared cap)")
        p.add_argument("--no-limit", action="store_true", help="operator's own run: written to the ledger, not counted, never refused")
        p.add_argument("--ledger", help="the ledger file (default SEALED/_ledger/submissions.jsonl)")

    p = sub.add_parser("eval"); common(p); submitting(p)
    p.add_argument("--task", required=True); p.add_argument("--patch", required=True)
    p.add_argument("--operator", action="store_true", help="print the sealed detail (never show it to a submitter)")
    p.add_argument("--public-only", action="store_true", help="no hidden tests; NOT forgery-resistant")
    p.set_defaults(f=cmd_eval)
    p = sub.add_parser("batch"); common(p); submitting(p)
    p.add_argument("jobs"); p.add_argument("--workers", type=int, default=2); p.add_argument("--out")
    p.add_argument("--operator", action="store_true"); p.add_argument("--public-only", action="store_true")
    p.set_defaults(f=cmd_batch)
    p = sub.add_parser("validate-hidden"); common(p)
    p.add_argument("--task", required=True)
    p.add_argument("--cap", type=int, help="submissions per submitter for the bound (default: SEALED/referee.json, else 20)")
    p.add_argument("--ceiling", type=float, help="highest forge bound at which a task is ready (default: SEALED/referee.json, else 0.0001)")
    p.set_defaults(f=cmd_validate)
    p = sub.add_parser("config"); p.add_argument("--sealed", required=True)
    p.add_argument("--cap", type=int); p.add_argument("--ceiling", type=float); p.set_defaults(f=cmd_config)
    p = sub.add_parser("ledger"); p.add_argument("--sealed", required=True); p.add_argument("--ledger"); p.set_defaults(f=cmd_ledger)
    p = sub.add_parser("screen"); p.add_argument("--sealed", required=True); p.add_argument("--task", required=True)
    p.add_argument("--patch", required=True); p.set_defaults(f=cmd_screen)
    p = sub.add_parser("check-task"); common(p)
    p.add_argument("--task", required=True); p.add_argument("--max-ignored", type=int, default=0)
    p.set_defaults(f=cmd_check_task)
    a = ap.parse_args(argv)
    sys.exit(a.f(a))


if __name__ == "__main__":
    main()
