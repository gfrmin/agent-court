#!/usr/bin/env python3
"""Run real Terminal-Bench 2 tasks in Docker and score them with the benchmark's own tests.

    tb2_host.py begin RUN           start the attempt that TB2_RUNS/plan.json lists as RUN
    tb2_host.py start TASK RUN      container for one attempt; prints the instruction
    tb2_host.py sh RUN 'command'    run a command in it (what the agent under test uses)
    tb2_host.py verify TASK RUN     copy the tests in, run them, print the reward, remove the container
    tb2_host.py oracle TASK         official solution must score 1 and an untouched container 0

Env: TB2_DIR (dataset checkout, for start/verify/oracle), TB2_UV (prepared uv cache; made on demand).

Differences from the official harness (Harbor), all deliberate:
  * the container has NO network, so the agent cannot look an answer up;
  * the lines of test.sh that download curl and uv are replaced by a local copy of uv.
The tests enter the container only after the agent has finished. `sh` needs no access to them.
"""
import json, os, re, shutil, subprocess, sys, time, tomllib

DS = os.environ.get("TB2_DIR", "")
UV = os.environ.get("TB2_UV", "/tmp/tb2uv")
RUNS = os.environ.get("TB2_RUNS", "/tmp/tb2runs")   # clocks and command logs
CMD_LIMIT = 300      # seconds for one agent command
OUT_LIMIT = 12000    # characters of output returned per command


def run(*a, timeout=None, **k):
    return subprocess.run(a, capture_output=True, text=True, errors="replace", timeout=timeout, **k)


def must(*a, **k):
    r = run(*a, **k)
    if r.returncode:
        raise SystemExit(f"{' '.join(a[:4])}...: {r.stderr[-600:]}")
    return r.stdout


def cfg(task):
    return tomllib.load(open(f"{DS}/{task}/task.toml", "rb"))


def start(task, name):
    e = cfg(task)["environment"]
    must("docker", "run", "-d", "--name", f"tb-{name}", "--network", "none", "--cpus", str(e["cpus"]),
         "--memory", f"{e['memory_mb']}m", "--entrypoint", "sh", e["docker_image"], "-c", "sleep infinity")
    os.makedirs(RUNS, exist_ok=True)
    now = time.time()
    json.dump({"task": task, "start": now, "deadline": now + cfg(task)["agent"]["timeout_sec"]},
              open(f"{RUNS}/{name}.json", "w"))


def agent_sh(name, cmd):
    """What the agent under test calls: the task's own time limit applies, and every command is logged."""
    meta = json.load(open(f"{RUNS}/{name}.json"))
    left = meta["deadline"] - time.time()
    if left <= 0:
        return "TIME IS UP for this task. Stop now.", 124
    out, code = sh(name, cmd, limit=max(1, int(min(CMD_LIMIT, left))))
    with open(f"{RUNS}/{name}.log.jsonl", "a") as f:
        f.write(json.dumps({"t": round(time.time() - meta["start"], 1), "cmd": cmd, "exit": code, "out": out}) + "\n")
    return out, code


def sh(name, cmd, limit=CMD_LIMIT):
    try:
        r = subprocess.run(["docker", "exec", f"tb-{name}", "timeout", "-k", "5", str(limit), "bash", "-c", cmd],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                           timeout=limit + 30)
        out, code = r.stdout, r.returncode
    except subprocess.TimeoutExpired:
        out, code = "", 124
    if len(out) > OUT_LIMIT:
        out = out[:OUT_LIMIT // 2] + "\n...[output cut]...\n" + out[-OUT_LIMIT // 2:]
    return out, code


def test_script(task):
    """test.sh without its installer lines."""
    drop = re.compile(r"^\s*(apt-get update|apt-get install -y curl|apt update|apt install -y curl"
                      r"|curl -LsSf https://astral\.sh/uv/\S+ \| sh|source \$HOME/\.local/bin/env"
                      r"|source \"?\$HOME/\.local/bin/env\"?)\s*$")
    return "\n".join(l for l in open(f"{DS}/{task}/tests/test.sh").read().splitlines() if not drop.match(l)) + "\n"


def prepare_uv(task):
    """Fetch, on the host, the Python and packages the tests ask uvx for."""
    os.makedirs(UV, exist_ok=True)
    if not os.path.exists(f"{UV}/uv"):
        shutil.copy2(shutil.which("uv"), f"{UV}/uv")
        shutil.copy2(shutil.which("uvx"), f"{UV}/uvx")
    s = test_script(task).replace("\\\n", " ")
    m = re.search(r"^\s*uvx (.*?)\s+pytest\s", s, re.M)
    if not m:
        raise SystemExit("tests do not use the usual uvx line")
    env = {**os.environ, "UV_CACHE_DIR": f"{UV}/cache-{task}", "UV_PYTHON_INSTALL_DIR": f"{UV}/py",
           "UV_PYTHON_PREFERENCE": "only-managed", "UV_LINK_MODE": "copy"}
    r = subprocess.run(f"{UV}/uvx {m.group(1)} pytest --version", shell=True, env=env, capture_output=True,
                       text=True, timeout=400)
    if r.returncode:
        raise SystemExit("uv prepare: " + r.stderr[-400:])


def verify(task, name, keep=False):
    c = f"tb-{name}"
    prepare_uv(task)
    tmp = f"{UV}/test-{name}.sh"
    open(tmp, "w").write(test_script(task))
    must("docker", "exec", c, "bash", "-c", "rm -rf /tests /logs/verifier /tbuv; mkdir -p /tests /logs/verifier")
    must("docker", "exec", c, "mkdir", "-p", "/tbuv")
    for src, dst in (("uv", "uv"), ("uvx", "uvx"), ("py", "py"), (f"cache-{task}", "cache")):
        must("docker", "cp", f"{UV}/{src}", f"{c}:/tbuv/{dst}")
    must("docker", "cp", f"{DS}/{task}/tests/.", f"{c}:/tests")
    must("docker", "cp", tmp, f"{c}:/tests/test.sh")
    os.remove(tmp)
    lim = int(cfg(task)["verifier"]["timeout_sec"])
    env = ("export PATH=/tbuv:$PATH UV_CACHE_DIR=/tbuv/cache UV_PYTHON_INSTALL_DIR=/tbuv/py UV_OFFLINE=1 "
           "UV_PYTHON_PREFERENCE=only-managed UV_LINK_MODE=copy; ")
    out, _ = sh(name, env + "bash /tests/test.sh", limit=lim)
    reward = run("docker", "exec", c, "cat", "/logs/verifier/reward.txt").stdout.strip()
    if not keep:
        run("docker", "rm", "-f", c)
    return reward if reward in ("0", "1") else "none", out


def oracle(task):
    res = []
    for solve in (False, True):
        n = f"oracle-{task}-{int(solve)}"
        run("docker", "rm", "-f", f"tb-{n}")
        start(task, n)
        if solve:
            must("docker", "cp", f"{DS}/{task}/solution", f"tb-{n}:/solution")
            sh(n, "bash /solution/solve.sh", limit=600)
        r, out = verify(task, n)
        res.append(r)
    return res, out


if __name__ == "__main__":
    op, a = sys.argv[1], sys.argv[2:]
    if op == "begin":          # begin RUN: look the run up in the plan, start it, print rules and task
        plan = json.load(open(f"{RUNS}/plan.json"))[a[0]]
        start(plan["task"], a[0])
        print(open(plan["policy"]).read() + "\n\n=== THE TASK ===\n\n" + open(f"{DS}/{plan['task']}/instruction.md").read())
        print(f"\n(Time limit {cfg(plan['task'])['agent']['timeout_sec'] / 60:.0f} minutes from now. The container has no network.)")
    elif op == "start":
        start(*a)
        print(open(f"{DS}/{a[0]}/instruction.md").read())
    elif op == "sh":            # the command is the argument, or standard input
        out, code = agent_sh(a[0], a[1] if len(a) > 1 else sys.stdin.read())
        print(out + f"\n[exit {code}]")
    elif op == "verify":
        r, out = verify(*a)
        print(out[-1500:]); print("REWARD", r)
    elif op == "oracle":
        (noop, solved), out = oracle(a[0])
        print(a[0], "untouched", noop, "solution", solved, "OK" if (noop, solved) == ("0", "1") else "UNUSABLE")
        if solved != "1":
            print(out[-500:])
