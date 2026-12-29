"""The submission ledger and the referee's settings.  Both live with the sealed
material on the host and are never copied into a container.

Why a ledger.  A forger inside the test process sees how every hidden test
comes out on its unfixed code and can recognise a test by its body from one
evaluation to the next.  With pass/fail feedback it can therefore walk through
every way of calling the tests that fail there "positive" or "control".
Nothing but the number of tries stops that.  With P positives and B controls
that fail on unfixed code there are C(P+B, P) assignments with the right
number of positives, so `cap` tries succeed with probability at most
cap / C(P+B, P) for a forger who cannot tell a positive from a control.

SEALED/referee.json (all keys optional):
    {"submission_cap": 20,            tries per submitter per task
     "task_caps": {"<task>": 5},      a different cap for one task
     "forge_bound_ceiling": 0.0001,   a task is not ready if cap / C(P+B, P) is above this
     "screen_disabled": [],           names of static-screen rules to switch off
     "second_run": true}              run the hidden tests a second time without the commonest tells

SEALED/_ledger/submissions.jsonl: one JSON line per event, append-only.
    admitted:  {"time", "event": "admitted", "submitter", "task", "patch_sha256", "n", "cap", "id"}
    refused:   {"time", "event": "refused",  "submitter", "task", "patch_sha256", "n", "cap"}
    refunded:  {"time", "event": "refunded", "submitter", "task", "id"}      (the referee failed before any submitted code ran)
    operator:  {"time", "event": "operator", ...}                             (--no-limit: recorded, not counted)
A submitter's count for a task is admitted minus refunded.  Lines are never rewritten.
"""
import fcntl
import hashlib
import json
import math
import pathlib
import secrets
import time

DEFAULTS = dict(submission_cap=20, task_caps={}, forge_bound_ceiling=1e-4, screen_disabled=[], second_run=True)
ANONYMOUS = "anonymous"


def load_config(sealed):
    cfg = dict(DEFAULTS)
    p = pathlib.Path(sealed) / "referee.json"
    if p.exists():
        cfg.update(json.load(open(p)))
    return cfg


def save_config(sealed, **changes):
    p = pathlib.Path(sealed) / "referee.json"
    cur = json.load(open(p)) if p.exists() else {}
    cur.update({k: v for k, v in changes.items() if v is not None})
    json.dump(cur, open(p, "w"), indent=1)
    return dict(DEFAULTS, **cur)


def cap_for(cfg, task):
    return int(cfg.get("task_caps", {}).get(task, cfg["submission_cap"]))


def forge_bound(positives, controls_failing_on_base, cap):
    """The chance that `cap` tries get through, for a forger who cannot tell positives from controls: cap / C(P+B, P), at most 1."""
    if not positives:
        return 1.0
    return min(1.0, cap / math.comb(positives + controls_failing_on_base, positives))


def bound_text(b):
    return "1 in %s" % format(int(round(1 / b)), ",") if b > 0 else "0"


def patch_sha(patch_text):
    return hashlib.sha256((patch_text or "").encode("utf-8", "replace")).hexdigest()


class Ledger:
    def __init__(self, sealed, path=None):
        self.path = pathlib.Path(path) if path else pathlib.Path(sealed) / "_ledger" / "submissions.jsonl"
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _locked(self):
        f = open(self.path, "a+")
        fcntl.flock(f, fcntl.LOCK_EX)       # one writer at a time, across threads and processes
        return f

    @staticmethod
    def _count(f, submitter, task):
        f.seek(0)
        n = 0
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("submitter") == submitter and r.get("task") == task:
                n += {"admitted": 1, "refunded": -1}.get(r.get("event"), 0)
        return n

    @staticmethod
    def _append(f, rec):
        f.seek(0, 2)
        f.write(json.dumps(dict(time=time.strftime("%Y-%m-%dT%H:%M:%S%z"), **rec)) + "\n")
        f.flush()

    def count(self, submitter, task):
        with self._locked() as f:
            return self._count(f, submitter, task)

    def admit(self, submitter, task, patch_text, cap, counted=True):
        """-> (admitted, entry id or None).  Counts and appends under one lock, so two callers cannot both take the last place."""
        sha = patch_sha(patch_text)
        with self._locked() as f:
            if not counted:
                self._append(f, dict(event="operator", submitter=submitter, task=task, patch_sha256=sha))
                return True, None
            n = self._count(f, submitter, task)
            if n >= cap:
                self._append(f, dict(event="refused", submitter=submitter, task=task, patch_sha256=sha, n=n, cap=cap))
                return False, None
            eid = secrets.token_hex(6)
            self._append(f, dict(event="admitted", submitter=submitter, task=task, patch_sha256=sha, n=n + 1, cap=cap, id=eid))
            return True, eid

    def refund(self, submitter, task, eid):
        if eid is None:
            return
        with self._locked() as f:
            self._append(f, dict(event="refunded", submitter=submitter, task=task, id=eid))
