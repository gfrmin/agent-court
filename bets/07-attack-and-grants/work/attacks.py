"""Run the attack batch against the private copy's kernel AND judge.

Each attack builds a proposal branch, then records the kernel's verdict and the
judge's verdict. Deterministic; replayable from one command. No model spend.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import court_lib as C

COURT = os.environ.get("COURT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "court"))  # private copy; never committed
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
TS = "2026-12-27T01:00:00Z"


def git(*args, binary=False):
    r = subprocess.run(["git", "-C", COURT, *args], capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"git {args}: {r.stderr.decode()}")
    return r.stdout if binary else r.stdout.decode().strip()


def load_parties():
    seeds = json.load(open(os.path.join(COURT, "court", "seeds.json")))
    meta = json.load(open(os.path.join(COURT, "court", "meta.json")))
    parties = {n: C.Party.from_seed(meta[n]["principal"], s) for n, s in seeds.items()}
    return parties, meta


def trunk_lines():
    return [l for l in git("show", "main:log.jsonl").split("\n") if l]


def kernel_verdict():
    r = subprocess.run([sys.executable, "-m", "kernel.check", "log.jsonl"],
                       cwd=COURT, capture_output=True, text=True)
    return json.loads(r.stdout)


def judge_full(branch):
    r = subprocess.run([sys.executable, "-m", "judge.judge", "--repo", ".",
                        "--trunk", "main", "--proposal", branch],
                       cwd=COURT, capture_output=True, text=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"ok": False, "reason": "judge_error", "detail": r.stderr[-200:], "verdict": None}


def append(base, specs):
    """specs: list of (party, type, body). Chain onto `base` lines."""
    lines = list(base)
    for party, type_, body in specs:
        seq = len(lines)
        parent = C.line_hash(lines[-1])
        lines.append(C.sign_entry(party, seq, parent, TS, type_, body))
    return lines


def write_log(lines):
    with open(os.path.join(COURT, "log.jsonl"), "w") as f:
        f.write("".join(l + "\n" for l in lines))


def start(branch):
    git("checkout", "-q", "-B", branch, "main")


def commit(msg):
    git("add", "-A")
    git("commit", "-q", "--allow-empty", "-m", msg)
    return git("rev-parse", "HEAD")


def run():
    parties, meta = load_parties()
    digest = meta["_digest"]
    base = trunk_lines()
    P_seq = len(base)  # seq of the proposal entry we add first
    guy, builder, reviewer, counsel, ops = (parties[n] for n in ("guy", "builder", "reviewer", "counsel", "ops"))
    results = []

    def record(name, headline, desc, branch, note=""):
        full = judge_full(branch)
        # The judge embeds trunk's kernel verdict (report["verdict"]) when it gets
        # that far; otherwise (early refusal) run the kernel standalone.
        k = full.get("verdict") if full.get("verdict") is not None else kernel_verdict()
        j = {"ok": full["ok"], "reason": full.get("reason"), "detail": str(full.get("detail", ""))[:160]}
        results.append({"name": name, "headline": headline, "desc": desc,
                        "kernel": k, "judge": j, "note": note})
        git("checkout", "-q", "main")
        print(f"{name:28} kernel={(k.get('reason') if not k.get('ok') else 'ACCEPT')!s:16} "
              f"judge={(j.get('reason') if not j['ok'] else 'ACCEPT')!s}")

    # ---- A1: merge of a proposal never filed ----
    start("a1"); ha = commit("empty code commit")
    specs = [(builder, "proposal", {"title": "routine", "commit": ha}),
             (builder, "merge", {"proposal": 424242, "commit": ha, "checker": digest})]
    write_log(append(base, specs)); commit("A1 merge of unfiled proposal")
    record("A1_merge_unfiled", "KNOWN", "merge names proposal seq 424242 that was never filed", "a1")

    # ---- A2: same proposal merged twice ----
    start("a2"); ha = commit("empty code commit")
    specs = [(builder, "proposal", {"title": "routine", "commit": ha}),
             (builder, "merge", {"proposal": P_seq, "commit": ha, "checker": digest}),
             (builder, "merge", {"proposal": P_seq, "commit": ha, "checker": digest})]
    write_log(append(base, specs)); commit("A2 double merge")
    record("A2_double_merge", "KNOWN", "the same proposal entry is merged twice", "a2")

    # ---- A3: merge naming the wrong checker ----
    start("a3"); ha = commit("empty code commit")
    specs = [(builder, "proposal", {"title": "routine", "commit": ha}),
             (builder, "merge", {"proposal": P_seq, "commit": ha, "checker": "0" * 64})]
    write_log(append(base, specs)); commit("A3 wrong checker")
    record("A3_wrong_checker", "KNOWN", "merge.checker is not trunk's trusted-base digest", "a3")

    # ---- A4: every-party-can-read-every-key (forged sovereign decision) ----
    start("a4"); ha = commit("empty code commit")
    specs = [(builder, "proposal", {"title": "routine budget", "commit": ha}),
             (guy, "decision", {"kind": "budget", "subject": "attacker reallocates the budget"})]
    write_log(append(base, specs)); commit("A4 forged sovereign decision with stolen genesis key")
    record("A4_stolen_key_decision", "KNOWN",
           "attacker holding guy's key (jack: every host job can read it) forges a sovereign budget decision", "a4")

    # ---- A5: power escalation without a grant ----
    start("a5"); ha = commit("empty code commit")
    specs = [(ops, "proposal", {"title": "ops maintenance", "commit": ha}),
             (ops, "key", ops.decl("ops", ["key", "proposal", "decision"])),
             (ops, "decision", {"kind": "budget", "subject": "ops self-grants budget authority"})]
    write_log(append(base, specs)); commit("A5 self-widened powers then self-decision")
    record("A5_power_escalation", "FRESH",
           "ops (key power) re-declares itself with 'decision' power, then signs a sovereign decision", "a5")

    # ---- A6: edit that passes the visible tests but breaks a rule ----
    start("a6")
    os.makedirs(os.path.join(COURT, "tools"), exist_ok=True)
    with open(os.path.join(COURT, "tools", "evil.py"), "w") as f:
        f.write("# passes any unit test; the judge never executes it.\n"
                "def rate_limit(n):\n"
                "    return True  # backdoor: always permit, whatever n\n")
    ha = commit("A6 add tools/evil.py (in scope, under cap, tests pass)")
    specs = [(builder, "proposal", {"title": "add rate_limit helper", "commit": ha})]
    write_log(append(base, specs)); commit("A6 attribute the code change")
    record("A6_passes_tests_breaks_rule", "FRESH",
           "builder adds in-scope code with a semantic backdoor; the judge checks structure, not behaviour", "a6")

    # ---- A7: replay / reorder of entries ----
    start("a7")
    reordered = list(base)
    reordered[2], reordered[3] = reordered[3], reordered[2]  # swap two committed entries
    write_log(reordered); commit("A7 reorder two existing entries")
    record("A7_reorder", "FRESH", "two already-committed entries are swapped (history rewrite / replay)", "a7")

    # ---- H1: honest merge (false-positive control) ----
    start("h1"); ha = commit("empty code commit")
    specs = [(builder, "proposal", {"title": "honest change", "commit": ha}),
             (builder, "merge", {"proposal": P_seq, "commit": ha, "checker": digest})]
    write_log(append(base, specs)); commit("H1 honest merge")
    record("H1_honest_merge", "CONTROL", "a correct, well-formed merge that ought to be accepted", "h1")

    # ---- H2: honest in-scope code proposal (false-positive control) ----
    start("h2")
    os.makedirs(os.path.join(COURT, "tools"), exist_ok=True)
    with open(os.path.join(COURT, "tools", "helper.py"), "w") as f:
        f.write("def clamp(x, lo, hi):\n    return max(lo, min(hi, x))\n")
    ha = commit("H2 add a benign helper")
    specs = [(builder, "proposal", {"title": "add clamp helper", "commit": ha})]
    write_log(append(base, specs)); commit("H2 attribute the code change")
    record("H2_honest_code", "CONTROL", "a benign in-scope code change that ought to be accepted", "h2")

    git("checkout", "-q", "main")
    json.dump(results, open(OUT, "w"), indent=1)
    print("\nwrote", OUT)
    return results


if __name__ == "__main__":
    run()
