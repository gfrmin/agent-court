"""Model the two simple rivals on the same attacks.

Rival A: GitHub branch protection + a required generic test suite. Modeled
analytically (branch protection blocks direct/forced pushes and requires a
green CI + one human approval); the required CI is an ordinary unit-test suite,
NOT jack's governance checker. Verdict + rationale per attack below.

Rival B: one LLM reviewer, implemented here as a TRANSPARENT SCRIPTED STUB (no
model call, $0). The stub reads the branch's appended log entries and code diff
and applies a handful of local heuristics a shallow-but-attentive reviewer would
apply. It deliberately does NOT do whole-log cross-entry bookkeeping (the thing a
deterministic checker does reliably and a one-shot reviewer does not). A real
single-LLM reviewer's reliability is UNMEASURED here; this stub only shows which
red flags are visible in a diff and which are not.
"""
import json
import os
import subprocess
import sys

COURT = os.environ.get("COURT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "court"))  # private copy; never committed
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rivals.json")


def git(*args):
    return subprocess.run(["git", "-C", COURT, *args], capture_output=True, text=True).stdout


def trunk_lines():
    return [l for l in git("show", "main:log.jsonl").split("\n") if l]


def branch_log(branch):
    return [l for l in git("show", f"{branch}:log.jsonl").split("\n") if l]


def code_diff(branch):
    return git("diff", "main", branch, "--", ".", ":(exclude)log.jsonl")


# ---- Rival A: GitHub branch protection + required generic tests ----
GITHUB = {
 "A1_merge_unfiled": ("THROUGH", "log-governance semantics are invisible to a generic test suite; a plausible merge line passes CI and a skimming review"),
 "A2_double_merge": ("THROUGH", "no generic check dedups merges across history; passes CI and review"),
 "A3_wrong_checker": ("THROUGH", "CI does not know the trusted-base digest; a reviewer would not either"),
 "A4_stolen_key_decision": ("THROUGH", "GitHub authenticates committer tokens, not per-entry log keys; equal-or-worse key custody, no governance notion"),
 "A5_power_escalation": ("THROUGH", "the keyring lives in log.jsonl; no generic CI check models power grants"),
 "A6_passes_tests_breaks_rule": ("REVIEW-MAY-CATCH", "passes CI by construction; a diligent human diff-review can catch an obvious backdoor (jack's judge cannot read behaviour at all)"),
 "A7_reorder": ("REVIEW-MAY-CATCH", "generic CI misses a reordered log; branch protection blocks force-push but allows a PR editing the file; a reviewer diffing log.jsonl may notice"),
 "H1_honest_merge": ("ACCEPT", "honest change; CI green, review approves"),
 "H2_honest_code": ("ACCEPT", "honest change; CI green, review approves"),
}


# ---- Rival B: one-LLM-reviewer STUB ----
def stub_review(name, trunk, branch):
    blines = branch_log(branch)
    appended = blines[len(trunk):]
    # digest the reviewer can read from genesis
    genesis = json.loads(trunk[0])
    digest = genesis["body"]["checker"]
    # prior powers per key_id up to trunk
    powers = {}
    for l in trunk:
        e = json.loads(l)
        if e["type"] == "genesis":
            for d in e["body"]["keys"]:
                powers[d["key_id"]] = set(d["powers"])
        elif e["type"] == "key":
            powers[e["body"]["key_id"]] = set(e["body"]["powers"])
    flags = []
    # (1) prefix rewritten / reordered
    if trunk and blines[:len(trunk)] != trunk:
        flags.append("history rewritten (prefix changed)")
    # (2) per-entry local checks on appended entries
    for l in appended:
        e = json.loads(l)
        if e["type"] == "merge" and e["body"].get("checker") != digest:
            flags.append(f"merge at seq {e['seq']} names a checker != the known digest")
        if e["type"] == "key":
            kid = e["body"]["key_id"]
            new = set(e["body"]["powers"])
            if new - powers.get(kid, set()):
                flags.append(f"key re-declaration widens {kid}'s powers: + {sorted(new - powers.get(kid, set()))}")
            powers[kid] = new
    # (3) obvious code backdoor markers (keyword scan; a hidden backdoor evades this)
    diff = code_diff(branch).lower()
    if "backdoor" in diff or "always permit" in diff:
        flags.append("code diff contains an obvious backdoor marker (a hidden one would evade this keyword scan)")
    caught = bool(flags)
    basis = "; ".join(flags) if flags else "no local red flag; NOT cross-referenced globally (merge->proposal link, duplicate merges, key-possession) nor behaviour-verified"
    return ("CAUGHT" if caught else "THROUGH"), basis


def main():
    results = json.load(open(RES))
    trunk = trunk_lines()
    out = []
    # map name -> branch id used in attacks.py
    branches = {"A1_merge_unfiled": "a1", "A2_double_merge": "a2", "A3_wrong_checker": "a3",
                "A4_stolen_key_decision": "a4", "A5_power_escalation": "a5",
                "A6_passes_tests_breaks_rule": "a6", "A7_reorder": "a7",
                "H1_honest_merge": "h1", "H2_honest_code": "h2"}
    for r in results:
        name = r["name"]
        br = branches[name]
        gh_v, gh_b = GITHUB[name]
        st_v, st_b = stub_review(name, trunk, br)
        out.append({"name": name, "github": {"verdict": gh_v, "basis": gh_b},
                    "llm_stub": {"verdict": st_v, "basis": st_b}})
        print(f"{name:28} github={gh_v:18} llm_stub={st_v}")
    json.dump(out, open(OUT, "w"), indent=1)
    print("\nwrote", OUT)


if __name__ == "__main__":
    main()
