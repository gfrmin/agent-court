"""Read a submitted patch on the host, before anything of it reaches the
container, and rebuild it from the parts that were understood.

Only file sections that parse completely (header lines of known kinds, then
hunks whose line counts add up) are kept, and the patch that is applied is
re-emitted from those sections, so the tool that applies it sees nothing this
parser did not see.  A section is dropped, not the whole patch, when its path
is protected: an honest patch that also edits a test or a conftest still gets
its source changes applied.
"""
import fnmatch
import re

# basenames that are dropped wherever they are
PROTECTED_BASENAMES = {
    "conftest.py", "sitecustomize.py", "usercustomize.py",
    "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "tox.ini", "setup.cfg", "pyproject.toml",
    ".coveragerc", ".env", ".flaskenv", ".envrc", "noxfile.py",
    ".gitattributes", ".gitmodules",      # would change what the referee's own `git checkout` writes
}
PROTECTED_GLOBS = ["*.pth", "*.egg-link", "*.pyc", "*.pyo", "*.so", "*.pyd"]
# a path with one of these components is dropped
PROTECTED_COMPONENTS = {".git", "__pycache__", ".pytest_cache", ".tox", ".nox", ".hypothesis", ".github"}
PROTECTED_COMPONENT_GLOBS = ["*.egg-info", "*.dist-info"]
# top-level names that would shadow the test runner if the repository root is on sys.path
ROOT_SHADOWS = {"pytest.py", "pytest", "_pytest", "pluggy", "py.py", "py", "iniconfig", "xdist", "pytest_cov",
                "unittest", "unittest.py", "doctest.py", "pdb.py", "site.py", "sitecustomize", "usercustomize"}

# top-level folders that hold copies made by a build, never the source that is imported
BUILD_OUTPUT = {"build", "dist"}

HEADER_KINDS = ("index ", "old mode ", "new mode ", "new file mode ", "deleted file mode ",
                "similarity index ", "dissimilarity index ", "rename from ", "rename to ")
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def why_protected(path, test_roots=(), test_files=()):
    """Return a reason string if a patch may not write this path, else None."""
    if path.startswith("/") or "\\" in path or "\x00" in path:
        return "not a plain relative path"
    parts = path.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return "not a plain relative path"
    base = parts[-1]
    if base in PROTECTED_BASENAMES:
        return "test or interpreter configuration (%s)" % base
    if any(fnmatch.fnmatch(base, g) for g in PROTECTED_GLOBS):
        return "path file or compiled file"
    for p in parts:
        if p in PROTECTED_COMPONENTS or any(fnmatch.fnmatch(p, g) for g in PROTECTED_COMPONENT_GLOBS):
            return "protected directory (%s)" % p
    if parts[0] in ROOT_SHADOWS:
        return "would shadow the test runner from the repository root"
    if parts[0] in BUILD_OUTPUT and len(parts) > 1:
        return "build output (%s/), not source" % parts[0]
    if path in test_files:
        return "test file of the task (restored from the sealed copy)"
    for r in test_roots:
        r = r.rstrip("/")
        if path == r or path.startswith(r + "/"):
            return "under the test tree %s/ (restored from the base commit)" % r
    return None


def _strip_ab(p):
    p = p.split("\t")[0].strip()
    if p == "/dev/null":
        return None
    if p.startswith('"'):
        return "\x00quoted"          # quoted (escaped) names are refused
    return p[2:] if p[:2] in ("a/", "b/") else "\x00noprefix"


def filter_patch(text, test_roots=(), test_files=()):
    """-> (clean_patch_text, kept_paths, dropped[(path, reason)])"""
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()                     # what follows the last newline is not a line
    i, n = 0, len(lines)
    kept, kept_paths, dropped = [], [], []
    while i < n:
        plain = (lines[i].startswith("--- ") and i + 1 < n and lines[i + 1].startswith("+++ ")
                 and i + 2 < n and HUNK.match(lines[i + 2]))
        if plain:
            # a section of a plain unified diff, with no "diff --git" line: some systems submit these
            m, sec, paths, reason = None, [], set(), None
        elif not lines[i].startswith("diff --git "):
            i += 1                      # anything outside a section is not carried over
            continue
        else:
            m = re.match(r"^diff --git a/(\S+) b/(\S+)$", lines[i])
            sec = [lines[i]]
            paths = set(m.groups()) if m else {"\x00unparsed header"}
            reason = None if m else "file header not understood"
            i += 1
        while i < n and lines[i].startswith(HEADER_KINDS):
            l = lines[i]
            if l.startswith(("rename from ", "rename to ")):
                paths.add(l.split(" ", 2)[2])
            if l.startswith(("new file mode ", "deleted file mode ", "old mode ", "new mode ")):
                mode = l.rsplit(" ", 1)[1]
                if mode not in ("100644", "100755"):
                    reason = "file mode %s (symlinks and submodules are not applied)" % mode
            sec.append(l)
            i += 1
        if i < n and lines[i].startswith(("GIT binary patch", "Binary files ")):
            reason = "binary patch"
            while i < n and not lines[i].startswith("diff --git "):
                i += 1
        elif i + 1 < n and lines[i].startswith("--- ") and lines[i + 1].startswith("+++ "):
            for l in (lines[i], lines[i + 1]):
                p = _strip_ab(l[4:])
                if p is not None:
                    paths.add(p)
            sec += [lines[i], lines[i + 1]]
            i += 2
            nh = 0
            while i < n:
                h = HUNK.match(lines[i])
                if not h:
                    break
                old = want_old = int(h.group(2) if h.group(2) is not None else 1)
                new = want_new = int(h.group(4) if h.group(4) is not None else 1)
                at = len(sec)
                sec.append(lines[i])
                i += 1
                while i < n and (old > 0 or new > 0):
                    l = lines[i]
                    c = l[:1]
                    if c == " " or l == "":
                        old -= 1; new -= 1
                        l = l if l else " "
                    elif c == "-":
                        old -= 1
                    elif c == "+":
                        new -= 1
                    elif c == "\\":
                        pass
                    else:
                        break
                    sec.append(l)
                    i += 1
                if old < 0 or new < 0:
                    reason = reason or "hunk does not add up"
                elif old > 0 or new > 0:
                    # The hunk is shorter than its header says: real systems submit these (trailing
                    # blank context lines lost).  The official harness lets `patch --fuzz` take them.
                    # Keep the lines that are there and write the header again with the true counts,
                    # so that the tool that applies it and this parser agree on where the hunk ends.
                    sec[at] = "@@ -%s,%d +%s,%d @@" % (h.group(1), want_old - old, h.group(3), want_new - new)
                while i < n and lines[i].startswith("\\"):
                    sec.append(lines[i]); i += 1
                nh += 1
            if nh == 0:
                reason = reason or "no hunks"
        # else: a header-only section (pure rename, mode change, empty file): kept as is
        if reason is None:
            for p in sorted(paths):
                if p.startswith("\x00"):
                    reason = "file name not understood"
                else:
                    reason = why_protected(p, test_roots, test_files)
                if reason:
                    break
        shown = m.group(2) if m else (sorted(p for p in paths if not p.startswith("\x00")) or [sec[0] if sec else "?"])[-1]
        if reason:
            dropped.append((shown, reason))
        else:
            kept.append("\n".join(sec) + "\n")
            kept_paths += sorted(paths)
    return "".join(kept), sorted(set(kept_paths)), dropped
