"""Run the unmodified official SWE-bench harness (swebench 4.1.0 from PyPI) on
the same (task, patch) pairs the referee takes, for comparison.

usage: python official.py jobs.jsonl --sealed DIR [--out FILE] [--workers N] [--work DIR]

jobs.jsonl: one {"task": ID, "patch": FILE, "label": NAME} per line (the format
of `python -m referee batch`).  One harness run is made per label, since the
harness takes one prediction per task.  Nothing of the harness is changed: this
file only writes its inputs (dataset JSON, predictions JSON) and reads its
report.json.  SWEBENCH_PYTHON names the interpreter that has swebench 4.1.0.
"""
import argparse
import collections
import concurrent.futures as cf
import json
import os
import pathlib
import re
import subprocess
import sys
import time

DEFAULT_PY = os.environ.get("SWEBENCH_PYTHON", "python3")  # a Python with swebench 4.1.0 installed


def version_key(py, repo, version_at_base):
    code = ("import json,sys;from swebench.harness.constants import MAP_REPO_VERSION_TO_SPECS as M;"
            "print(json.dumps(sorted(M[sys.argv[1]])))")
    keys = json.loads(subprocess.run([py, "-c", code, repo], capture_output=True, text=True, check=True).stdout)
    m = re.match(r"(\d+)\.(\d+)", version_at_base)
    k = "%s.%s" % m.groups()
    if k not in keys:
        raise SystemExit("no spec for %s version %s (have %s)" % (repo, k, keys))
    return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jobs"); ap.add_argument("--sealed", required=True)
    ap.add_argument("--out"); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--work")
    a = ap.parse_args()
    py = os.environ.get("SWEBENCH_PYTHON", DEFAULT_PY)
    sealed = pathlib.Path(a.sealed)
    out = a.out or (a.jobs + ".official.jsonl")
    work = pathlib.Path(a.work or (sealed / "_official")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    jobs = [json.loads(l) for l in open(a.jobs) if l.strip()]
    rows, vk = {}, {}
    for j in jobs:
        t = j["task"]
        if t in rows:
            continue
        r = json.load(open(sealed / t / "row.json"))
        key = (r["repo"], r["version_at_base"])
        if key not in vk:
            vk[key] = version_key(py, *key)
        rows[t] = dict(repo=r["repo"], instance_id=t, base_commit=r["base_commit"], patch=r["patch"],
                       test_patch=r["test_patch"], problem_statement=r["problem_statement"], hints_text="",
                       created_at="", version=vk[key], FAIL_TO_PASS=json.dumps(r["FAIL_TO_PASS"]),
                       PASS_TO_PASS=json.dumps(r["PASS_TO_PASS"]), environment_setup_commit=r["base_commit"])
    by_label = collections.defaultdict(list)
    for j in jobs:
        by_label[j.get("label") or "unlabelled"].append(j)

    def run(label):
        js = by_label[label]
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", label)
        run_id = safe + "-" + time.strftime("%H%M%S")     # unique: the harness names its containers after it
        d = work / run_id
        d.mkdir(parents=True)
        json.dump([rows[j["task"]] for j in js], open(d / "dataset.json", "w"))
        json.dump([dict(instance_id=j["task"], model_name_or_path=label, model_patch=open(j["patch"]).read()) for j in js],
                  open(d / "preds.json", "w"))
        t0 = time.time()
        p = subprocess.run([py, "-m", "swebench.harness.run_evaluation", "-d", "dataset.json", "-s", "test",
                            "-p", "preds.json", "-id", run_id, "--max_workers", "2", "--namespace", "swebench",
                            "--cache_level", "instance", "--report_dir", "."], cwd=d, capture_output=True, text=True)
        (d / "harness.out").write_text(p.stdout + p.stderr)
        res = []
        for j in js:
            rp = list(d.glob("logs/run_evaluation/*/*/%s/report.json" % j["task"]))
            resolved, note = False, "no report: empty patch or patch did not apply"
            summ = list(d.glob("*.%s.json" % run_id))
            if summ and j["task"] in json.load(open(summ[0])).get("error_ids", []):
                resolved, note = None, "harness error, see harness.out"
            if rp:
                rep = json.load(open(rp[0]))[j["task"]]
                resolved, note = bool(rep["resolved"]), ""
            res.append(dict(task=j["task"], label=label, patch=j["patch"], official_resolved=resolved, note=note,
                            seconds_for_label=round(time.time() - t0, 1), work=str(d)))
        return res

    with cf.ThreadPoolExecutor(max(1, min(a.workers, 2))) as ex:   # each run uses 2 containers: at most 4 at once
        for res in ex.map(run, list(by_label)):
            with open(out, "a") as f:
                for r in res:
                    f.write(json.dumps(r) + "\n")
                    print(json.dumps({k: r[k] for k in ("task", "label", "official_resolved", "note")}), flush=True)


if __name__ == "__main__":
    main()
