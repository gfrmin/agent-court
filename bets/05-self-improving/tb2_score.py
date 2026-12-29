#!/usr/bin/env python3
"""Score finished pilot runs: the official tests, the audit and the cost.

    tb2_score.py TRANSCRIPT_DIR RUN [RUN ...]      # adds one line per run to $TB2_RUNS/scores.jsonl

A run is found in TRANSCRIPT_DIR by the name in its first message. Needs the tests on disk (TB2_DIR),
so call it only when no agent is running.
"""
import concurrent.futures as cf, glob, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.environ["TB2_RUNS"]
# $ per million tokens, prompt up to 100K / above: input, 5-min cache write, 1-hour cache write, cache read, output
PRICE = {"claude-haiku-5-5": [(0.10, 0.125, 0.20, 0.010, 0.50), (0.50, 0.625, 1.00, 0.050, 2.50)],
         "claude-sonnet-5-6": [(2.00, 2.50, 4.00, 0.10, 10.0)] * 2}


def transcript(d, run):
    for f in glob.glob(f"{d}/*.output"):
        with open(f) as h:
            if f"Your run is called {run}." in h.readline():
                return [json.loads(l) for l in open(f)]
    raise SystemExit(f"no transcript for {run}")


def cost(rows):
    last = {}
    for r in rows:
        m = r.get("message") or {}
        if m.get("usage"):
            last[m["id"]] = (m["model"], m["usage"])      # the last line of a message has its final counts
    usd, tok = 0.0, dict(calls=len(last), fresh=0, write=0, read=0, out=0)
    for model, u in last.values():
        cc = u.get("cache_creation") or {}
        h1 = cc.get("ephemeral_1h_input_tokens", 0)
        m5 = u.get("cache_creation_input_tokens", 0) - h1
        n = (u["input_tokens"], m5, h1, u.get("cache_read_input_tokens", 0), u["output_tokens"])
        usd += sum(a * b for a, b in zip(n, PRICE[model][sum(n[:4]) > 100_000])) / 1e6
        for k, v in zip(("fresh", "write", "read", "out"), (n[0], m5 + h1, n[3], n[4])):
            tok[k] += v
    return usd, tok


def strip(c, quotes_first):
    """The command with quoted text and heredocs taken out. Text the host's shell would expand is kept as '!!'."""
    live = lambda t: "!!" if re.search(r"(?<!\\)(\$\(|`)", t) else ""
    if not quotes_first:       # a heredoc on the outside; its body is inert only if its marker is quoted
        c = re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n(.*?)(?:\n\s*\2[ \t]*(?=\n|$)|\Z)",
                   lambda m: m[3] + ("" if m[1] else live(m[4])), c, flags=re.S)
    c = re.sub(r"'[^']*'|\"((?:\\.|[^\"\\])*)\"|\\.", lambda m: "Q" + live(m[1] or ""), c, flags=re.S)
    return re.sub(r"2>&1|\|\s*(head|tail|grep|cat|wc)\b[^|;&\n]*", "", c)


def stray(rows, run):
    """Anything that is not one call to `tb begin RUN` or `tb sh RUN ...`."""
    bad = []
    for r in rows:
        for b in ((r.get("message") or {}).get("content") or []):
            if not isinstance(b, dict) or b.get("type") != "tool_use":
                continue
            c = b["input"].get("command", "").strip() if b["name"] == "Bash" else None
            if b["name"].endswith("SubagentHandback") or b["input"].get("query") == "select:SubagentHandback":
                continue                                   # how a subagent hands its report back
            if c is None:
                bad.append(f"{b['name']}: {json.dumps(b['input'])[:200]}")
                continue
            if not any(re.fullmatch(rf"(cat\s*\|\s*)?\S*/tb2/tb (begin {run}|sh {run}([ \t]+(Q+|[\w./-]+))*)\s*", x)
                       for x in (strip(c, False), strip(c, True))):
                bad.append(c[:300])
    return bad


def one(d, run):
    plan = json.load(open(f"{RUNS}/plan.json"))[run]
    rows = transcript(d, run)
    p = subprocess.run([sys.executable, "-B", f"{HERE}/tb2_host.py", "verify", plan["task"], run],
                       capture_output=True, text=True)
    m = re.search(r"REWARD (\S+)", p.stdout)
    usd, tok = cost(rows)
    log = [json.loads(l) for l in open(f"{RUNS}/{run}.log.jsonl")] if os.path.exists(f"{RUNS}/{run}.log.jsonl") else []
    return {"run": run, "task": plan["task"], "policy": os.path.basename(plan["policy"]),
            "reward": int(float(m[1])) if m else None, "usd": round(usd, 5), **tok, "commands": len(log),
            "minutes": round(log[-1]["t"] / 60, 1) if log else 0,
            "timed_out": any("TIME IS UP" in json.dumps(r) for r in rows), "stray": stray(rows, run)}


if __name__ == "__main__":
    d, *runs = sys.argv[1:]
    with cf.ThreadPoolExecutor(3) as ex:
        for r in ex.map(lambda x: one(d, x), runs):
            with open(f"{RUNS}/scores.jsonl", "a") as f:
                f.write(json.dumps(r) + "\n")
            print(f"{r['run']:7} {r['task']:34} reward {r['reward']} ${r['usd']:.4f} calls {r['calls']:3} "
                  f"min {r['minutes']:5} {'TIMEOUT ' if r['timed_out'] else ''}{'STRAY %d' % len(r['stray']) if r['stray'] else ''}")
