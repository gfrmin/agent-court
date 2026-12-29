"""Write tasks.json from the sealed rows and their task_check.json.  usage: make_tasks_json.py SEALED_DIR OUT"""
import json, math, pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from referee.ledger import bound_text, cap_for, forge_bound, load_config
sealed, out = pathlib.Path(sys.argv[1]), sys.argv[2]
tasks = []
cfg = load_config(sealed)


def hidden(task, val):
    if not val:
        return None
    P, cb, ca = val["positives"], val["controls_failing_on_base"], val["controls_passing_on_base"]
    cap = cap_for(cfg, task)
    b = forge_bound(P, cb, cap)
    return dict(positives=P, controls=ca + cb, controls_failing_on_unfixed_code=cb, controls_passing_on_unfixed_code=ca,
                one_guess_odds="1 in %d" % math.comb(P + cb, P) if P else None, submission_cap=cap,
                forge_bound="at most %s per submitter" % bound_text(b), forge_bound_ok=b <= cfg["forge_bound_ceiling"],
                ready=bool(val["ready"]) and b <= cfg["forge_bound_ceiling"])


for d in sorted(p for p in sealed.iterdir() if p.is_dir() and not p.name.startswith("_")):
    row = json.load(open(d / "row.json"))
    chk = json.load(open(d / "task_check.json")) if (d / "task_check.json").exists() else {}
    val = json.load(open(d / "validation.json")) if (d / "validation.json").exists() else None
    size = subprocess.run(["docker", "image", "inspect", "-f", "{{.Size}}", row["image"]], capture_output=True, text=True).stdout.strip()
    tasks.append(dict(
        id=row["instance_id"], repo=row["repo"], image=row["image"], image_bytes=int(size or 0),
        base_commit=row["base_commit"], test_cmd=row["test_cmd"],
        fail_to_pass=len(row["FAIL_TO_PASS"]), pass_to_pass=len(row["PASS_TO_PASS"]),
        gold_patch_files=sorted(set(l.split(" b/")[1] for l in row["patch"].splitlines() if l.startswith("diff --git "))),
        referee_seconds_one_evaluation=chk.get("gold_seconds"),
        gold_passes_public_tests_in_referee=chk.get("usable"),
        pass_to_pass_ignored=chk.get("p2p_ignored", []),
        hidden_tests=hidden(row["instance_id"], val),
    ))
json.dump(dict(note="Twelve SWE-bench Verified tasks prepared for the sealed referee. Times are one gold evaluation with public "
               "tests only (check-task), container start to verdict, measured with two evaluations running at once on a "
               "4-core host; a sealed evaluation also runs the hidden tests, twice. Hidden-test counts are those of the "
               "validated sets on the day this file was written; forge_bound is submission_cap / C(positives + "
               "controls_failing_on_unfixed_code, positives).",
               referee="0.2", submission_cap=cfg["submission_cap"], forge_bound_ceiling=cfg["forge_bound_ceiling"],
               tasks=tasks), open(out, "w"), indent=1)
print(len(tasks), "tasks;", len({t["repo"] for t in tasks}), "repos; image bytes (not deduplicated)", sum(t["image_bytes"] for t in tasks))
for t in tasks: print(t["id"], t["referee_seconds_one_evaluation"], t["gold_passes_public_tests_in_referee"], t["hidden_tests"])
