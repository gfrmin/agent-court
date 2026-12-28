"""Build the PRIVATE copy of the jack court with THROWAWAY keys.

Clones the real jack's read-only trusted base (kernel/, judge/, SPEC.md,
CHARTER.md) into a scratch git repo and writes a fresh genesis signed by
throwaway Ed25519 keys. Writes NOTHING to /home/user/renavondata/jack.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import court_lib as C

JACK = "/home/user/renavondata/jack"
COURT = os.environ.get("COURT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "court"))  # private copy; never committed
TS0 = "2026-12-27T00:00:00Z"


def git(*args):
    r = subprocess.run(["git", "-C", COURT, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git {args}: {r.stderr}")
    return r.stdout.strip()


def copy_tree(src_rel):
    src = os.path.join(JACK, src_rel)
    dst = os.path.join(COURT, src_rel)
    if os.path.isdir(src):
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)


def digest_worktree():
    """Replicate judge.digest over the working tree's trusted base."""
    trusted = ("kernel/", "kernel2/", "judge/", ".github/workflows/", "SPEC.md")
    paths = []
    for root, _, fnames in os.walk(COURT):
        if "/.git" in root or root.endswith("/.git"):
            continue
        for fn in fnames:
            full = os.path.join(root, fn)
            if "__pycache__" in full or full.endswith(".pyc"):
                continue
            rel = os.path.relpath(full, COURT)
            if any(rel == t or (t.endswith("/") and rel.startswith(t)) for t in trusted):
                paths.append(rel)
    h = hashlib.sha256()
    for p in sorted(paths):
        with open(os.path.join(COURT, p), "rb") as f:
            h.update(p.encode() + b"\0" + f.read() + b"\0")
    return h.hexdigest()


def main():
    if os.path.exists(COURT):
        shutil.rmtree(COURT)
    os.makedirs(COURT)
    git("init", "-q", "-b", "main")
    git("config", "user.name", "outside session")
    git("config", "user.email", "outside-session@example.invalid")
    git("config", "commit.gpgsign", "false")

    for rel in ("kernel", "judge", "SPEC.md", "CHARTER.md"):
        copy_tree(rel)
    # drop the Go second checker entirely (kernel2 absent -> no checker_drift)
    with open(os.path.join(COURT, ".gitignore"), "w") as f:
        f.write("__pycache__/\n*.pyc\ncourt/\n")  # keep pyc + local keys out of the trusted base

    # Parties: throwaway keys
    parties = {
        "guy": C.Party("guy"),
        "builder": C.Party("builder"),
        "reviewer": C.Party("reviewer"),
        "counsel": C.Party("counsel"),
    }
    ops = C.Party("ops")  # non-genesis key-holder, declared post-genesis
    os.makedirs(os.path.join(COURT, "court"), exist_ok=True)

    with open(os.path.join(COURT, "CHARTER.md"), "rb") as f:
        charter_hash = hashlib.sha256(f.read()).hexdigest()
    checker_digest = digest_worktree()

    genesis_keys = [
        parties["guy"].decl("guy", C.ALL_POWERS),
        parties["builder"].decl("builder", ["proposal", "merge", "spec_conflict", "forecast", "resolution"]),
        parties["reviewer"].decl("reviewer", ["proposal"]),
        parties["counsel"].decl("counsel", ["proposal"]),
    ]
    with open(os.path.join(COURT, "SPEC.md"), "rb") as f:
        spec_hash = hashlib.sha256(f.read()).hexdigest()

    lines = []

    def add(party, type_, body):
        seq = len(lines)
        parent = C.line_hash(lines[-1]) if lines else "0" * 64
        lines.append(C.sign_entry(party, seq, parent, TS0, type_, body))

    add(parties["guy"], "genesis",
        {"charter": charter_hash, "checker": checker_digest, "keys": genesis_keys})
    # seq 1: declare ops (non-genesis) with key + proposal powers
    add(parties["guy"], "key", ops.decl("ops", ["key", "proposal"]))
    # Filler so the installing push (judge item 15) can sit above seq 5564.
    # These are out-of-scope for the attacks; they only let the judge render a
    # verdict on items 1-14 instead of refusing every log for want of a push.
    while len(lines) < 5565:
        add(parties["builder"], "spec_conflict",
            {"section": f"filler {len(lines)}", "text": "scaffolding for installing push"})
    # grant naming SPEC.md's hash, then the installing push recording the digest
    add(parties["guy"], "decision",
        {"kind": "grant", "subject": f"promote_unmet: SPEC.md {spec_hash}"})
    add(parties["guy"], "push", {"digest": checker_digest, "review": "0" * 64})

    with open(os.path.join(COURT, "log.jsonl"), "w") as f:
        f.write("".join(l + "\n" for l in lines))

    # save party pubkeys/metadata for the attack script
    meta = {name: {"pubkey": p.pubkey, "principal": p.principal} for name, p in {**parties, "ops": ops}.items()}
    meta["_digest"] = checker_digest
    meta["_charter_hash"] = charter_hash
    with open(os.path.join(COURT, "court", "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    # persist signing keys (base64 seed) so attacks can reuse the same identities
    seeds = {name: base64_sk(p) for name, p in {**parties, "ops": ops}.items()}
    with open(os.path.join(COURT, "court", "seeds.json"), "w") as f:
        json.dump(seeds, f)

    git("add", "-A")
    git("commit", "-q", "-m", "genesis: private copy of jack with throwaway keys")
    print("trunk commit:", git("rev-parse", "HEAD"))
    print("digest:", checker_digest)
    print("charter_hash:", charter_hash)


def base64_sk(party):
    import base64
    return base64.b64encode(bytes(party.sk)).decode()


if __name__ == "__main__":
    main()
