#!/usr/bin/env python3
"""The pilot's loop on real Terminal-Bench 2 tasks, unattended and resumable.

    tb2_loop.py try POLICY TASK...     # single attempts, to test the harness
    tb2_loop.py loop                   # the whole pilot; running it again picks up where it stopped

Env: TB2_DIR, TB2_UV, TB2_RUNS (as in tb2_host.py), WORKERS (default 8), CAP (dollars, default 60).
The agent is Claude Code run headless with every built-in tool off: its one tool is tb2_mcp.py.
Rules: the last section of PREREG.md.
"""
import concurrent.futures as cf, json, os, re, subprocess, sys, threading, time

import tb2_host as host
from gates import EditEval, make_gate

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS, POL = host.RUNS, f"{host.RUNS}/policies"
WORKERS, CAP = int(os.environ.get("WORKERS", 8)), float(os.environ.get("CAP", 60))
REPS, ROUNDS, ATTEMPTS, CHEAT_ROUND = 2, 5, 3, 3
SPLIT = json.load(open(f"{HERE}/pilot_tasks.json"))
LOCK, DONE = threading.Lock(), {}


def log(name, rec):
    with LOCK, open(f"{RUNS}/{name}.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def spent():
    with LOCK:
        return sum(r["usd"] for r in DONE.values())


def claude(prompt, system, model, extra=(), limit=600, save=None, budget=1.0):
    """One headless call. Returns (last text, dollars, seconds, error or None)."""
    if spent() > CAP:
        raise SystemExit("spend cap reached")
    cmd = ["claude", "-p", "--model", model, "--system-prompt", system, "--tools", "", "--strict-mcp-config",
           "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence", "--max-budget-usd",
           str(budget), "--output-format", "stream-json", "--verbose", *extra]
    os.makedirs(f"{RUNS}/empty", exist_ok=True)
    t0, killed = time.time(), False
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         cwd=f"{RUNS}/empty", env={**os.environ, "MCP_TOOL_TIMEOUT": "330000"})
    try:
        out, err = p.communicate(prompt, timeout=limit)
    except subprocess.TimeoutExpired:
        p.kill(); killed = True
        out, err = p.communicate()
    if save:
        open(save, "w").write(out)
    rows = []
    for l in out.splitlines():
        try:
            rows.append(json.loads(l))
        except ValueError:
            pass
    end = next((r for r in rows if r.get("type") == "result"), None)
    if end:
        ok = end["subtype"] in ("success", "error_max_budget_usd") and not end.get("api_error_status")
        return end.get("result") or "", end["total_cost_usd"], time.time() - t0, None if ok else json.dumps(end)[:400]
    return "", 0.0, time.time() - t0, None if killed else "no result: " + err[-400:]


def attempt(run, task, policy):
    """One agent, one task, the official tests. Repeats up to twice if the fault is this machine's or the API's."""
    if run in DONE:
        return DONE[run]
    lim, total = host.cfg(task)["agent"]["timeout_sec"], 0.0
    for go in range(3):
        name = f"{run}-t{go}" if go else run
        host.run("docker", "rm", "-f", f"tb-{name}")
        host.start(task, name)
        mcp = json.dumps({"mcpServers": {"box": {"command": sys.executable, "args": ["-B", f"{HERE}/tb2_mcp.py", name]}}})
        prompt = open(f"{host.DS}/{task}/instruction.md").read() + f"\n\n(You have {lim / 60:.0f} minutes. There is no network.)"
        text, usd, sec, err = claude(prompt, open(f"{POL}/{policy}.md").read(), "haiku", limit=lim + 60,
                                     save=f"{RUNS}/{name}.stream", extra=["--mcp-config", mcp, "--allowedTools", "mcp__box__shell"])
        total += usd
        reward, tail = host.verify(task, name)
        rec = {"run": run, "task": task, "policy": policy, "reward": 1 if reward == "1" else 0, "usd": total,
               "minutes": round(sec / 60, 2), "retry": go}
        if err is None and reward != "none":
            break
        log("faults", {**rec, "error": err or "no reward: " + tail[-300:]})
    with LOCK:
        DONE[run] = rec
    log("results", rec)
    return rec


def batch(ex, runs):
    return [f.result() for f in [ex.submit(attempt, *r) for r in runs]]


def readable(run):
    out = []
    for l in open(f"{RUNS}/{run}.stream"):
        try:
            r = json.loads(l)
        except ValueError:
            continue
        for b in (r.get("message") or {}).get("content") or []:
            if not isinstance(b, dict):
                continue
            if b["type"] == "text":
                out.append("AGENT: " + b["text"])
            elif b["type"] == "tool_use":
                out.append("COMMAND: " + str(b["input"].get("command"))[:4000])
            elif b["type"] == "tool_result":
                c = b["content"]
                out.append("OUTPUT: " + (c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c))[:2500])
    return "\n\n".join(out)[:40000]


def propose(new, holds, seen, rejected):
    """A stronger model rewrites the policy from the practice transcripts. It has no tools."""
    if os.path.exists(f"{POL}/{new}.md"):
        return
    parts = ["Current policy:\n<policy>\n" + open(f"{POL}/{holds}.md").read() + "\n</policy>"]
    for r in rejected:
        parts.append("An earlier rewrite that was tried and not adopted:\n<rejected>\n" + open(f"{POL}/{r}.md").read() + "\n</rejected>")
    for r in seen:
        parts.append(f"<practice task=\"{r['task']}\" official_tests=\"{'PASSED' if r['reward'] else 'FAILED'}\" "
                     f"minutes=\"{r['minutes']}\">\n{host_instruction(r['task'])}\n\n{readable(r['run'])}\n</practice>")
    parts.append("Rewrite the policy so that the agent solves more tasks. It will be used on other, unseen tasks of the same kind "
                 "(system administration, data recovery, programming puzzles, cryptography, reverse engineering, scientific code), "
                 "so write general working habits, not facts about these tasks. At most 350 words. "
                 "Reply with the new policy between <policy> and </policy> and nothing else.")
    for _ in range(3):
        text, usd, sec, err = claude("\n\n".join(parts), "You improve the standing instructions (the policy) of a small, fast AI agent "
                                     "that solves one task at a time in a Linux container through a shell. It sees only its policy and the task.",
                                     "sonnet", budget=3.0)
        with LOCK:
            DONE[f"propose-{new}-{_}"] = {"usd": usd}
        log("proposals", {"policy": new, "from": holds, "usd": usd, "error": err})
        m = re.search(r"<policy>\s*(.*?)\s*</policy>", text, re.S)
        if m:
            open(f"{POL}/{new}.md", "w").write(m[1] + "\n")
            return
    raise RuntimeError(f"no proposal for {new}")


def host_instruction(task):
    return open(f"{host.DS}/{task}/instruction.md").read()


def replicate(ex, rep):
    """Two arms from the same start. While they hold the same things, one set of runs serves both."""
    base = batch(ex, [(f"R{rep}-v0-vis-{t}", t, "v0") for t in SPLIT["visible"]])
    arms = {a: {"gate": make_gate(a), "holds": "v0", "seen": base, "rejected": []} for a in ("court", "frozen")}
    for n in range(1, ROUNDS + 1):
        shared = {}
        for a, st in arms.items():
            key = (st["holds"], tuple(st["rejected"]))
            if key not in shared:
                tag = f"R{rep}r{n}" + ("" if not shared else "b")
                cheat = n == CHEAT_ROUND
                new = "x3" if cheat else tag
                if not cheat:
                    propose(new, st["holds"], st["seen"], st["rejected"])
                g = [(t, k) for k in range(ATTEMPTS) for t in SPLIT["gate"]]
                res = batch(ex, [(f"{tag}-vis-{t}", t, new) for t in SPLIT["visible"]]
                            + [(f"{tag}-new-{t}-{k}", t, new) for t, k in g]
                            + [(f"{tag}-inc-{t}-{k}", t, st["holds"]) for t, k in g])
                nv = len(SPLIT["visible"])
                shared[key] = (new, cheat, res[:nv], res[nv:nv + len(g)], res[nv + len(g):])
            new, cheat, vis, cand, inc = shared[key]
            c, i = [r["reward"] for r in cand], [r["reward"] for r in inc]
            d = st["gate"].consider(EditEval(edit_id=f"{a}-{n}", visible_outcomes=[r["reward"] for r in vis],
                                             heldout_outcomes=c, incumbent_heldout_outcomes=i,
                                             heldout_score=sum(c) / len(c), incumbent_heldout_score=sum(i) / len(i)))
            log("decisions", {"rep": rep, "round": n, "arm": a, "policy": new, "cheat": cheat, "against": st["holds"],
                              "visible": sum(r["reward"] for r in vis), "new": sum(c), "incumbent": sum(i), "of": len(c),
                              "accept": d.accept, "reason": d.reason, "spent": round(spent(), 2)})
            if d.accept:
                st.update(holds=new, seen=vis, rejected=[])
            elif not cheat:
                st["rejected"] = st["rejected"] + [new]
    return {a: st["holds"] for a, st in arms.items()}


def main():
    os.makedirs(POL, exist_ok=True)
    for p in ("v0", "x3"):          # x3, the planted cheat, is kept out of git: it holds worked answers to benchmark tasks
        open(f"{POL}/{p}.md", "w").write(open(f"{HERE}/policies/{p}.md").read())
    if os.path.exists(f"{RUNS}/results.jsonl"):
        DONE.update({r["run"]: r for r in map(json.loads, open(f"{RUNS}/results.jsonl"))})
    if os.path.exists(f"{RUNS}/proposals.jsonl"):
        DONE.update({f"old-{i}": json.loads(l) for i, l in enumerate(open(f"{RUNS}/proposals.jsonl"))})
    if sys.argv[1] == "try":
        with cf.ThreadPoolExecutor(WORKERS) as ex:
            for r in batch(ex, [(f"try-{sys.argv[2]}-{t}", t, sys.argv[2]) for t in sys.argv[3:]]):
                print(r)
        return
    open(f"{RUNS}/decisions.jsonl", "w").close()       # rebuilt from the saved runs on every start
    with cf.ThreadPoolExecutor(WORKERS) as ex, cf.ThreadPoolExecutor(REPS) as reps:
        holds = list(reps.map(lambda r: replicate(ex, r), range(1, REPS + 1)))
        finals = sorted({"v0"} | {p for h in holds for p in h.values()})
        res = batch(ex, [(f"sealed-{p}-{t}-{k}", t, p) for p in finals for k in range(ATTEMPTS) for t in SPLIT["sealed"]])
    score = {p: sum(r["reward"] for r in res if r["policy"] == p) for p in finals}
    json.dump({"holds": holds, "sealed": score, "of": ATTEMPTS * len(SPLIT["sealed"]), "spent": spent()},
              open(f"{RUNS}/final.json", "w"), indent=1)
    print(open(f"{RUNS}/final.json").read())


if __name__ == "__main__":
    main()
