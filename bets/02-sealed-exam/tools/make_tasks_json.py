"""Write tasks.json from the sealed rows and their task_check.json.  usage: make_tasks_json.py SEALED_DIR OUT"""
import json, pathlib, subprocess, sys
sealed, out = pathlib.Path(sys.argv[1]), sys.argv[2]
tasks = []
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
        hidden_tests=(dict(positives=val["positives"], controls=val["controls_passing_on_base"] + val["controls_failing_on_base"],
                           ready=val["ready"]) if val else None),
    ))
json.dump(dict(note="Twelve SWE-bench Verified tasks prepared for the sealed referee. Times are one gold evaluation, "
               "container start to verdict, measured with two evaluations running at once on a 4-core host.",
               tasks=tasks), open(out, "w"), indent=1)
print(len(tasks), "tasks;", len({t["repo"] for t in tasks}), "repos; image bytes (not deduplicated)", sum(t["image_bytes"] for t in tasks))
for t in tasks: print(t["id"], t["referee_seconds_one_evaluation"], t["gold_passes_public_tests_in_referee"], t["hidden_tests"])
