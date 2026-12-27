#!/usr/bin/env python3
"""Write key/SHA256SUMS and give every file and folder in the sealed set the same timestamp.
Usage: python3 -I seal.py <sealed_dir>"""
import sys, os, hashlib
sealed = sys.argv[1]
key = os.path.join(sealed, "key")
lines = []
for f in sorted(os.listdir(key)):
    if f == "SHA256SUMS":
        continue
    h = hashlib.sha256()
    with open(os.path.join(key, f), "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    lines.append("%s  %s\n" % (h.hexdigest(), f))
open(os.path.join(key, "SHA256SUMS"), "w").write("".join(lines))
STAMP = 1798329600        # one fixed time for everything, so write order says nothing
for sub in ("months", "key"):
    for root, dirs, files in os.walk(os.path.join(sealed, sub), topdown=False):
        for f in files:
            os.utime(os.path.join(root, f), (STAMP, STAMP))
        os.utime(root, (STAMP, STAMP))
print("sealed", len(lines), "key files")
