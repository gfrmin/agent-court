#!/usr/bin/env python3
"""Differential agreement harness: kernel/check.py vs jackfast.

Compares the parsed JSON verdict minus `detail` (SPEC.md §9a) and the exit
status. Covers: the real log, a batch of altered copies (flip a byte, drop an
entry, reorder two, swap a signature, change a field, and more), and every
proper prefix of a base slice.
"""
import json, os, subprocess, sys, tempfile, copy

JACK = "/home/user/renavondata/jack"
LOG = os.path.join(JACK, "log.jsonl")
JF = "/home/user/agent-court/bets/08-cannot-forge/checker/jackfast"

def run(cmd, data):
    with tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False) as f:
        f.write(data); path = f.name
    try:
        r = subprocess.run(cmd + [path], capture_output=True)
    finally:
        os.unlink(path)
    return r.returncode, r.stdout.decode("utf-8", "replace").strip()

def verdict(rc, out):
    try:
        o = json.loads(out)
    except Exception:
        return ("NON_VERDICT", rc, out)
    o.pop("detail", None)
    return (rc, o)

def py(data):  return verdict(*run([sys.executable, "-m", "kernel.check"], data))
def go(data):  return verdict(*run([JF], data))

results = {"compared": 0, "agree": 0, "disagree": []}
def compare(label, data):
    p, g = py(data), go(data)
    results["compared"] += 1
    if p == g:
        results["agree"] += 1
    else:
        results["disagree"].append((label, p, g))
    return p, g

raw = open(LOG, "rb").read()
lines = raw.split(b"\n")
if lines and lines[-1] == b"":
    lines.pop()

def join(ls):
    return b"".join(l + b"\n" for l in ls)

# --- 1. The real log (full). ---
p, g = compare("real_full_13211", raw)
print(f"real log (13211): python={p[1] if p[0]!='NON_VERDICT' else p} go={g[1] if g[0]!='NON_VERDICT' else g}")

BASE_N = 300
base = lines[:BASE_N]
base_bytes = join(base)
p, g = compare(f"base_prefix_{BASE_N}", base_bytes)
print(f"base prefix ({BASE_N}): agree={p==g}  verdict={p}")

# --- 2. Altered copies of the base slice. ---
def mut(label, ls):
    compare(label, join(ls))

# flip a byte at various offsets in the serialized base
import random
random.seed(1)
bb = bytearray(base_bytes)
for off in [10, 120, 500, 1500, 4000, 9000, len(bb)//2, len(bb)-30]:
    m = bytearray(bb); m[off] ^= 0x01
    compare(f"flipbyte@{off}", bytes(m))
# flip a byte inside a signature specifically
for idx in [1, 5, 50, 200]:
    e = json.loads(base[idx])
    sig = e["sig"]; pos = len(sig)//2
    e2 = copy.deepcopy(e)
    e2["sig"] = sig[:pos] + ("A" if sig[pos] != "A" else "B") + sig[pos+1:]
    ls = base[:idx] + [json.dumps(e2, sort_keys=True, separators=(",", ":")).encode()] + base[idx+1:]
    mut(f"corrupt_sig_entry{idx}", ls)

# drop an entry (chain break)
for idx in [1, 7, 150, 299]:
    mut(f"drop_entry{idx}", base[:idx] + base[idx+1:])
# reorder two adjacent entries
for idx in [1, 100, 250]:
    ls = base[:]; ls[idx], ls[idx+1] = ls[idx+1], ls[idx]
    mut(f"reorder_{idx}_{idx+1}", ls)
# swap signatures of two valid entries (same type pair where possible)
for a, b in [(10, 20), (50, 51), (100, 200)]:
    ea, eb = json.loads(base[a]), json.loads(base[b])
    ea2, eb2 = copy.deepcopy(ea), copy.deepcopy(eb)
    ea2["sig"], eb2["sig"] = eb["sig"], ea["sig"]
    ls = base[:]
    ls[a] = json.dumps(ea2, sort_keys=True, separators=(",", ":")).encode()
    ls[b] = json.dumps(eb2, sort_keys=True, separators=(",", ":")).encode()
    mut(f"swap_sig_{a}_{b}", ls)
# change a field, re-serialized canonically (sig no longer matches)
for idx, field, val in [(5, "proposer", "mallory"), (30, "ts", "2000-01-01T00:00:00Z"),
                        (60, "seq", 99999), (80, "parent", "f"*64)]:
    e = copy.deepcopy(json.loads(base[idx])); e[field] = val
    ls = base[:idx] + [json.dumps(e, sort_keys=True, separators=(",", ":")).encode()] + base[idx+1:]
    mut(f"change_{field}_entry{idx}", ls)
# change a body field (canonical), e.g. a power or a commit
for idx in [1, 2, 3]:
    e = copy.deepcopy(json.loads(base[idx]))
    if "commit" in e["body"]:
        e["body"]["commit"] = "a"*40
    elif "powers" in e["body"]:
        e["body"]["powers"] = ["merge"]
    elif "charter" in e["body"]:
        e["body"]["charter"] = "b"*64
    else:
        e["body"]["zzz"] = "x"
    ls = base[:idx] + [json.dumps(e, sort_keys=True, separators=(",", ":")).encode()] + base[idx+1:]
    mut(f"change_body_entry{idx}", ls)
# non-canonical reformat (spaces) of one entry
for idx in [4, 40]:
    e = json.loads(base[idx])
    ls = base[:idx] + [json.dumps(e, sort_keys=True).encode()] + base[idx+1:]  # spaces -> not_canonical
    mut(f"noncanonical_entry{idx}", ls)
# duplicate an entry (chain break at the duplicate)
for idx in [5, 120]:
    mut(f"dup_entry{idx}", base[:idx+1] + [base[idx]] + base[idx+1:])
# truncate the last line mid-way (malformed json)
m = bytearray(join(base)); m = m[:-15]
compare("truncate_last_line", bytes(m))
# append a garbage line
compare("append_garbage", join(base) + b'{"seq":"x"}\n')
# empty log
compare("empty", b"")
# flip a byte in the genesis body (entry 0)
e = copy.deepcopy(json.loads(base[0])); e["body"]["checker"] = "c"*64
ls = [json.dumps(e, sort_keys=True, separators=(",", ":")).encode()] + base[1:]
mut("change_genesis_checker", ls)
# tamper a pubkey in genesis (weak/owned path or schema)
e = copy.deepcopy(json.loads(base[0]))
e["body"]["keys"][0]["pubkey"] = "ssh-ed25519 " + "A"*68
ls = [json.dumps(e, sort_keys=True, separators=(",", ":")).encode()] + base[1:]
mut("tamper_genesis_pubkey", ls)

# --- 3. A few late-alteration copies of the FULL log (expensive on Python). ---
full = lines
# drop the last entry (should still be a valid prefix -> both accept)
compare("full_drop_last", join(full[:-1]))
# corrupt the signature of the last entry
e = copy.deepcopy(json.loads(full[-1])); s = e["sig"]; e["sig"] = s[:len(s)//2] + ("A" if s[len(s)//2] != "A" else "B") + s[len(s)//2+1:]
ls = full[:-1] + [json.dumps(e, sort_keys=True, separators=(",", ":")).encode()]
compare("full_corrupt_last_sig", join(ls))
# flip a byte near the end of the full serialized log
m = bytearray(raw); m[len(m)-50] ^= 0x01
compare("full_flipbyte_near_end", bytes(m))

# --- 4. Every proper prefix of the base slice (SPEC.md §9a prefix rule). ---
pref_disagree = 0
for k in range(0, BASE_N):
    p, g = compare(f"prefix_{k}", join(base[:k]))
    if p != g:
        pref_disagree += 1
print(f"prefixes 0..{BASE_N-1}: {BASE_N} compared, disagreements={pref_disagree}")

# --- summary ---
print()
print(f"TOTAL compared: {results['compared']}")
print(f"agree: {results['agree']}")
print(f"disagreements: {len(results['disagree'])}")
for label, p, g in results["disagree"]:
    print(f"  DISAGREE [{label}]\n    python={p}\n    go={g}")
print()
# show a sample of altered-copy verdicts to prove they actually reject
print("sample altered-copy verdicts (python == go):")
sample = ["flipbyte@120","corrupt_sig_entry50","drop_entry7","reorder_100_101",
          "swap_sig_50_51","change_proposer_entry5","noncanonical_entry4",
          "truncate_last_line","full_corrupt_last_sig","tamper_genesis_pubkey"]
# rerun a few cheaply for display
sys.exit(0 if not results["disagree"] else 1)
