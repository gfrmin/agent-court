"""Fetch real systems' patches for the tasks in tasks.json.

The public SWE-bench/experiments repository no longer holds predictions (no
all_preds.jsonl in its tree).  For entries made before mid-2026 they are in
the public bucket s3://swe-bench-submissions, readable without an account:

    verified/<submission>/logs/<instance_id>/patch.diff    the patch that was evaluated
    verified/<submission>/logs/<instance_id>/report.json   the official result for it

usage: fetch_predictions.py TASKS_JSON OUT_DIR [MAX_SUBMISSIONS]
Writes OUT_DIR/<submission>/<instance_id>.diff and .report.json, OUT_DIR/index.json,
and OUT_DIR/jobs.jsonl (the input of `python -m referee batch` and of official.py)
for the submissions that have a patch for every task.
"""
import concurrent.futures as cf
import json
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://swe-bench-submissions.s3.amazonaws.com/"


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 404):
            return None
        raise


def submissions():
    out, token = [], None
    while True:
        q = "?list-type=2&prefix=verified/&delimiter=/" + ("&continuation-token=" + urllib.parse.quote(token, safe="") if token else "")
        x = get(BASE + q).decode()
        out += re.findall(r"<Prefix>verified/([^<]+)/</Prefix>", x)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
        if not m:
            return sorted(out)
        token = m.group(1)


def main():
    tasks = [t["id"] for t in json.load(open(sys.argv[1]))["tasks"]]
    out = pathlib.Path(sys.argv[2])
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    subs = submissions()
    print(len(subs), "submissions in the bucket; taking the", limit, "most recent")
    subs = subs[-limit:]

    def one(st):
        s, t = st
        p = get(BASE + "verified/%s/logs/%s/patch.diff" % (s, t))
        r = get(BASE + "verified/%s/logs/%s/report.json" % (s, t))
        if p is not None:
            d = out / s
            d.mkdir(parents=True, exist_ok=True)
            (d / (t + ".diff")).write_bytes(p)
            if r is not None:
                (d / (t + ".report.json")).write_bytes(r)
        resolved = None
        try:
            resolved = json.loads(r)[t]["resolved"] if r else None
        except Exception:
            pass
        return s, t, p is not None, resolved

    index = {}
    with cf.ThreadPoolExecutor(16) as ex:
        for s, t, have, resolved in ex.map(one, [(s, t) for s in subs for t in tasks]):
            index.setdefault(s, {})[t] = dict(patch=have, official_resolved=resolved)
    complete = [s for s in subs if all(index[s][t]["patch"] for t in tasks)]
    json.dump(dict(tasks=tasks, complete_submissions=complete, index=index), open(out / "index.json", "w"), indent=1)
    with open(out / "jobs.jsonl", "w") as f:
        for s in complete:
            for t in tasks:
                f.write(json.dumps(dict(task=t, patch=str(out / s / (t + ".diff")), label=s)) + "\n")
    print(len(complete), "submissions have a patch for all", len(tasks), "tasks:")
    for s in complete:
        print(" ", s, "official resolved %d/%d" % (sum(1 for t in tasks if index[s][t]["official_resolved"]), len(tasks)))


if __name__ == "__main__":
    main()
