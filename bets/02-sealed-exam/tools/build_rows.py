"""Build the sealed dataset rows for the chosen tasks.

huggingface.co is not reachable from here, so a row is assembled from three
public sources and cross-checked:

  problem_statement, test_patch, FAIL_TO_PASS, PASS_TO_PASS, test_cmd
      the GitHub mirror kimjune01/swebench-verified (tasks/*.json)
  base_commit
      in the official image swebench/sweb.eval.x86_64.<id>: the parent of the
      commit authored "SWE-bench" at HEAD of /testbed
  patch (the gold patch)
      the upstream pull request the task was made from (pull/<n>/head),
      `git diff <base>...<head>`.  The files named in the mirror's test_patch
      are the test half and must equal the mirror's test_patch, hunk for hunk;
      if they do not, the row is refused.  Every other file of the pull
      request is the gold patch.  (So the code change is the real one; a
      changelog or docs file may be present here and absent from the
      Hugging Face row, or the reverse.  This could not be compared byte for
      byte because huggingface.co is blocked.)

usage: build_rows.py MIRROR_DIR SRC_DIR SEALED_DIR TASK_ID...
"""
import glob, json, pathlib, re, subprocess, sys

UPSTREAM = {"pallets__flask": "flask", "pytest-dev__pytest": "pytest", "psf__requests": "requests",
            "pylint-dev__pylint": "pylint", "mwaskom__seaborn": "seaborn", "pydata__xarray": "xarray"}
PKG = {"pallets__flask": "flask", "pytest-dev__pytest": "pytest", "psf__requests": "requests",
       "pylint-dev__pylint": "pylint", "mwaskom__seaborn": "seaborn", "pydata__xarray": "xarray"}


def sh(*a, **k):
    return subprocess.run(a, check=True, capture_output=True, text=True, **k).stdout


def split_files(diff):
    parts = re.split(r"(?m)^(?=diff --git )", diff)
    return [p for p in parts if p.startswith("diff --git ")]


def path_of(section):
    return re.match(r"diff --git a/(\S+) b/(\S+)", section).group(2)


def body(section):
    # the index line and the function name after the second @@ depend on the git that made the diff
    return "\n".join(re.sub(r"^(@@ [^@]* @@).*", r"\1", l) for l in section.splitlines() if not l.startswith("index ")).strip()


def main():
    mirror, src, sealed = map(pathlib.Path, sys.argv[1:4])
    rows = {}
    for f in sorted(glob.glob(str(mirror / "tasks" / "*.json"))):
        for r in json.load(open(f)):
            rows[r["instance_id"]] = r
    for tid in sys.argv[4:]:
        try:
            m = rows[tid]
            repo_key, num = tid.rsplit("-", 1)
            image = "swebench/sweb.eval.x86_64.%s:latest" % tid.replace("__", "_1776_")
            base = sh("docker", "run", "--rm", "--network", "none", image, "bash", "-c",
                      "cd /testbed && if [ \"$(git log -1 --format=%an)\" = SWE-bench ]; then git rev-parse HEAD~1; else git rev-parse HEAD; fi").strip()
            ver = sh("docker", "run", "--rm", "--network", "none", image, "bash", "-c",
                     "source /opt/miniconda3/bin/activate testbed && cd / && python -c 'import %s as m; print(m.__version__)'" % PKG[repo_key]).strip().splitlines()[-1]
            g = str(src / UPSTREAM[repo_key])
            subprocess.run(["git", "-C", g, "fetch", "-q", "origin", "pull/%s/head" % num], check=True, capture_output=True, timeout=100)
            head = sh("git", "-C", g, "rev-parse", "FETCH_HEAD").strip()
            diff = sh("git", "-C", g, "diff", "--no-color", "%s...%s" % (base, head))
            secs = split_files(diff)
            mt = split_files(m["test_patch"])
            tfiles = {path_of(s) for s in mt}
            test = [s for s in secs if path_of(s) in tfiles]
            gold = [s for s in secs if path_of(s) not in tfiles]
            same = sorted(body(s) for s in test) == sorted(body(s) for s in mt)
            if not same or not gold:
                print(tid, "REFUSED: test half of upstream PR differs from the mirror's test_patch" if gold else "REFUSED: no gold")
                continue
            cfg = m["install_config"]
            cfg = cfg if isinstance(cfg, dict) else eval(cfg, {})
            row = dict(
                repo=repo_key.replace("__", "/"), instance_id=tid, base_commit=base,
                patch="".join(gold), test_patch=m["test_patch"] if m["test_patch"].endswith("\n") else m["test_patch"] + "\n",
                problem_statement=m["problem_statement"], hints_text="",
                FAIL_TO_PASS=list(m["FAIL_TO_PASS"]), PASS_TO_PASS=list(m["PASS_TO_PASS"]),
                version_at_base=ver, image=image, test_cmd=cfg["test_cmd"],
                test_files=[path_of(s) for s in mt],
                provenance=dict(mirror="github.com/kimjune01/swebench-verified", upstream_pr_head=head,
                                test_half_matches_mirror=True),
            )
            d = sealed / tid
            d.mkdir(parents=True, exist_ok=True)
            json.dump(row, open(d / "row.json", "w"), indent=1)
            print(tid, "ok base", base[:10], "version", ver, "gold files", [path_of(s) for s in gold], "F2P", len(row["FAIL_TO_PASS"]), "P2P", len(row["PASS_TO_PASS"]))
        except Exception as e:  # noqa
            print(tid, "ERROR", type(e).__name__, str(e)[:300], getattr(e, "stderr", "")[:300] if hasattr(e, "stderr") else "")


if __name__ == "__main__":
    main()
