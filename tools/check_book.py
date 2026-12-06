#!/usr/bin/env python3
"""Check that the book's prose agrees with the record, with itself and with its sources.

The prose keeps literal numbers, names and quotations — it is read raw on GitHub, in
review diffs and in the book mdBook renders. Nothing is substituted. Instead this script fails when the prose and the thing it
reports disagree. These checks:

  facts      every figure in data/facts.toml is recomputed from renavondata/jack at
             the commit it is pinned to, and every phrase that prints it prints the
             recomputed value — wherever the phrase occurs, so a stale copy fails too.
  counts     numbers the book states about itself ("the fifteen rows above") are
             counted from the book's own files.
  citations  every "Author (Year)" in a chapter has an entry in sources.md,
             and every entry there is cited somewhere or listed as uncited on purpose.
  quotes     every quotation attributed to a jack document (CHARTER, SPEC, LAW, a
             BRIEF, a bare amendment clause such as A2.10), by a tag after it or a
             [TAG: "…"] before it, occurs verbatim in that document at the commit the
             citing file pins.
  seqs       every "seq N" is on the log, and `verb …` [seq N] names an entry of that type.
  tags       every complete status.py, value.py or jack score tag reruns at its commit,
             and a status.py or value.py tag names its instant with --as-of.
  authors    a commit's author is the role that made it (plan.md §1.7, D57): no commit
             of this repository since the rule carries a Claude-Session or
             Co-Authored-By: Claude trailer under one of the owner's names. It needs
             this repository's full history and fails without it.

Usage:
  tools/check_book.py --jack PATH      # every check; PATH is a clone of renavondata/jack
                                       # with full history (status.py needs it)
  tools/check_book.py --no-jack        # counts, citations and authors, for a quick local run

Exit status 0 when every check passes, 1 otherwise. Nothing is written anywhere.
Standard library only (Python 3.11+, for tomllib).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import tomllib
import unicodedata
from fractions import Fraction
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent

NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
                "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
                "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
WORD_RE = "|".join(sorted(NUMBER_WORDS, key=len, reverse=True))
MONTHS = {"January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"}

errors: list[str] = []


def err(where: str, msg: str) -> None:
    errors.append(f"{where}: {msg}")


# ---------------------------------------------------------------- the book's files

def prose_files() -> list[Path]:
    """The chapters and the papers: the files a reader sees. Symlinks (plan.md,
    sources.md in chapters/) and the summary are excluded; plan.md is the author's
    working record. The papers (papers/<slug>/*.md, D60) are checked as the chapters
    are; they are not chapters, so sources.md's "Ch. …" clauses do not name them."""
    out = []
    for p in sorted((ROOT / "chapters").glob("*.md")):
        if p.is_symlink() or p.name == "SUMMARY.md":
            continue
        out.append(p)
    out += sorted((ROOT / "papers").glob("*/*.md"))
    return out


def rel(p: Path) -> str:
    return str(p.relative_to(ROOT))


def strip_code(text: str) -> str:
    """Blank out fenced blocks, inline code and link targets, keeping line numbers."""
    text = re.sub(r"```.*?```", lambda m: re.sub(r"[^\n]", " ", m.group()), text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group()), text)
    text = re.sub(r"\]\([^)\s]*\)", lambda m: "]" + " " * (len(m.group()) - 1), text)
    return text


def line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


# ---------------------------------------------------------------- number rendering

def render(value, style: str) -> str:
    if style == "words":
        return NUMBER_WORDS[value]
    if style == "Words":
        return NUMBER_WORDS[value].capitalize()
    if style == "comma":
        return f"{value:,}"
    return str(value)


def placeholder_re(style: str) -> str:
    if style in ("words", "Words"):
        return rf"(?i:{WORD_RE})"
    if style == "comma":
        return r"\d{1,3}(?:,\d{3})+|\d+"
    if style == "fraction":
        return r"\d+/\d+"
    if style == "instant":
        return r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ"
    return r"\d+(?:\.\d+)?"  # not [\d.]+, which takes a sentence's full stop as part of "82."


def check_phrases(fid: str, value, phrases: list[dict], files: list[Path]) -> None:
    """Each phrase is a template with one {style} placeholder. Every occurrence of the
    template, with any number in the placeholder, in any prose file, must carry the
    value; and each file the phrase names must contain at least one occurrence."""
    texts = {p: p.read_text(encoding="utf-8") for p in files}
    for ph in phrases:
        tmpl = ph["text"]
        m = re.search(r"\{(\w+)\}", tmpl)
        if not m:
            err(f"facts.toml [{fid}]", f"phrase has no placeholder: {tmpl!r}")
            continue
        style = m.group(1)
        before, after = tmpl[:m.start()], tmpl[m.end():]
        pat = re.compile(re.escape(before).replace(r"\ ", r"\s+") + f"({placeholder_re(style)})"
                         + re.escape(after).replace(r"\ ", r"\s+"))
        want = render(value, style)
        named = {ROOT / f for f in ph.get("in", [])}
        found_in = set()
        for p, t in texts.items():
            for hit in pat.finditer(t):
                found_in.add(p)
                got = hit.group(1)
                ok = got.lower() == want.lower() if style in ("words", "Words") else got == want
                if not ok:
                    err(f"{rel(p)}:{line_of(t, hit.start())}",
                        f"[{fid}] prints {got!r} where the record gives {want!r}: …{hit.group()}…")
        for p in named - found_in:
            if p.exists():
                err(rel(p), f"[{fid}] expected the phrase {before + want + after!r} and found none")


# ---------------------------------------------------------------- jack

class Jack:
    def __init__(self, path: Path):
        self.path = path
        self._worktrees: dict[str, Path] = {}
        self._tmp = tempfile.TemporaryDirectory(prefix="check-book-")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", str(self.path), *args], check=True,
                              capture_output=True, text=True).stdout

    def resolve(self, commit: str) -> str:
        return self.git("rev-parse", "--verify", f"{commit}^{{commit}}").strip()

    def show(self, commit: str, path: str) -> str | None:
        r = subprocess.run(["git", "-C", str(self.path), "show", f"{commit}:{path}"],
                           capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else None

    def ls(self, commit: str, path: str = "") -> list[str]:
        return self.git("ls-tree", "--name-only", commit, path).split()

    def log(self, commit: str) -> list[dict]:
        return [json.loads(l) for l in self.show(commit, "log.jsonl").splitlines() if l.strip()]

    def worktree(self, commit: str) -> Path:
        if commit not in self._worktrees:
            wt = Path(self._tmp.name) / commit
            self.git("worktree", "add", "--detach", "--quiet", str(wt), commit)
            self._worktrees[commit] = wt
        return self._worktrees[commit]

    def close(self) -> None:
        for wt in self._worktrees.values():
            subprocess.run(["git", "-C", str(self.path), "worktree", "remove", "--force", str(wt)],
                           capture_output=True)
        self._tmp.cleanup()


def signer(entries: list[dict], e: dict) -> str | None:
    """The key_id whose public key is inside e's SSH signature: who signed it, as
    distinct from the principal it names. herald-1 and herald-2 share a principal."""
    import base64
    blob = base64.b64decode(e["sig"])
    for k in entries:
        if k["type"] == "key" and base64.b64decode(k["body"]["pubkey"].split()[1]) in blob:
            return k["body"]["key_id"]
    return None


def fold(entries: list[dict], spec: dict) -> int:
    """A count over the log. Filters: type, proposer (the principal), key (the key_id
    that signed), seq_gt, seq_le, claim (a regex a forecast's claim must start with),
    world_type (a forecast of that type, or a resolution of one)."""
    by_seq = {e["seq"]: e for e in entries}

    def stream(e: dict) -> str | None:
        f = by_seq.get(e["body"].get("forecast")) if e["type"] == "resolution" else e
        return f["body"].get("type") if f and f["type"] == "forecast" else None

    n = 0
    for e in entries:
        if "world_type" in spec and stream(e) != spec["world_type"]:
            continue
        if "claim" in spec and not re.match(spec["claim"], e["body"].get("claim", "")):
            continue
        if "key" in spec and signer(entries, e) != spec["key"]:
            continue
        if "type" in spec and e["type"] != spec["type"]:
            continue
        if "proposer" in spec and e["proposer"] != spec["proposer"]:
            continue
        if "seq_gt" in spec and not e["seq"] > spec["seq_gt"]:
            continue
        if "seq_le" in spec and not e["seq"] <= spec["seq_le"]:
            continue
        n += 1
    return n


RUN_TIMEOUT = 3600  # seconds; the promote-time evaluator run takes eleven minutes on an idle
# machine and was seen to take well over that on a fresh clone under load (plan D69)


class Run(NamedTuple):
    stdout: str
    stderr: str
    rc: int | None  # None: the run timed out

    @property
    def text(self) -> str:
        return self.stdout + self.stderr


_RUNS: dict[tuple[str, tuple[str, ...]], Run] = {}


def run_once(jack: "Jack", commit: str, argv: list[str]) -> Run:
    """Run `python argv` in jack's worktree at `commit` once, whoever asks: facts and
    provenance tags often name the same invocation, and the slow ones take minutes.
    Output and return code are cached together; a timeout is a Run with rc None."""
    key = (commit, tuple(argv))
    if key not in _RUNS:
        try:
            r = subprocess.run([sys.executable, *argv], cwd=jack.worktree(commit),
                               capture_output=True, text=True, timeout=RUN_TIMEOUT)
            _RUNS[key] = Run(r.stdout, r.stderr, r.returncode)
        except subprocess.TimeoutExpired:
            _RUNS[key] = Run("", f"timed out after {RUN_TIMEOUT} s", None)
    return _RUNS[key]


def count_matches(pattern: str, out: str) -> int:
    """How many times a tool's output matches `pattern`: a command fact with `count = true`
    states a figure as the number of lines of one kind the tool printed ("sixteen
    `overdue forecast` lines"), which no single captured number gives. Use (?m)^ to anchor."""
    return len(re.findall(pattern, out))


def ndigits(n: int) -> int:
    """Digits of a non-negative integer, counted without converting it to a string
    (Python refuses str() of more than 4,300 digits by default)."""
    k = max(1, int(n.bit_length() * 0.30102999566398120) - 1)  # a lower bound, within two of the answer
    while n >= 10 ** k:
        k += 1
    return k


def extracted(g: str, f: dict):
    """A figure as captured from a tool's output or a document: rounded when the prose
    prints it to fixed decimals, a decimal or an instant as printed, a ratio as a
    Fraction, a number word or a digit string as an integer.

    An optional `scale` reports a wealth too long to quote, from the captured value
    (an integer string, a decimal string or `p/q`, taken exactly):
      scale = "digits"    the number of digits of its integer part, an int;
      scale = "mantissa"  the value over 10^(digits - 1), as a string to `round`
                          decimals (3.466…×10^83 with round = 1 is "3.5")."""
    if "scale" in f:
        v = Fraction(g)
        d = ndigits(v.numerator // v.denominator)
        if f["scale"] == "digits":
            return d
        if f["scale"] == "mantissa":
            return f"{float(v / 10 ** (d - 1)):.{f.get('round', 1)}f}"
        raise ValueError(f"unknown scale {f['scale']!r}")
    if "round" in f:
        return f"{float(Fraction(g)):.{f['round']}f}"
    if "." in g:
        return g
    if "/" in g:
        return Fraction(g)
    if g.lower() in NUMBER_WORDS:
        return NUMBER_WORDS.index(g.lower())
    return int(g.replace(",", "")) if re.fullmatch(r"[\d,]+", g) else g


def recompute(jack: Jack, fid: str, f: dict):
    commit = jack.resolve(f["commit"])
    how = f["how"]
    if how == "fold":
        return fold(jack.log(commit), f["where"])
    if how == "files":
        total = 0
        for name in jack.ls(commit, f["dir"]):
            if re.search(f["match"], name):
                d = json.loads(jack.show(commit, name))
                v = d[f["field"]]
                total += len(v) if isinstance(v, list) else v
        return total
    if how == "command":
        run = run_once(jack, commit, f["argv"])  # several facts read one invocation
        if run.rc is None:
            err(f"facts.toml [{fid}]", f"`{' '.join(f['argv'])}` at {commit[:8]} {run.stderr}")
            return None
        out = run.text
        if f.get("count"):  # the figure is how many lines the tool printed, not a number on one
            return count_matches(f["extract"], out)
        m = re.search(f["extract"], out)
        if not m:
            err(f"facts.toml [{fid}]", f"`{' '.join(f['argv'])}` at {commit[:8]} printed nothing "
                f"matching {f['extract']!r}:\n{out.strip()[-600:]}")
            return None
        return extracted(m.group(1), f)
    if how == "liveness_items":  # items of a status.py --json run, optionally with a forecast of a type
        run = run_once(jack, commit, f["argv"])
        if run.rc is None:
            err(f"facts.toml [{fid}]", f"`{' '.join(f['argv'])}` at {commit[:8]} {run.stderr}")
            return None
        items = json.loads(run.stdout)["continued_liveness"]["items"]
        if "forecast_type" not in f:
            return len(items)
        by_seq = {e["seq"]: e for e in jack.log(commit)}
        return sum(any(by_seq[s]["body"].get("type") == f["forecast_type"] for s in i.get("forecasts", []))
                   for i in items)
    if how == "text":  # a figure a jack document states: `extract` one, or `count` matches
        body = jack.show(commit, f["path"])
        if body is None:
            err(f"facts.toml [{fid}]", f"{f['path']} is not in jack at {commit[:8]}")
            return None
        if "count" in f:
            return len(re.findall(f["count"], body))
        m = re.search(f["extract"], body)
        if not m:
            err(f"facts.toml [{fid}]", f"{f['path']} at {commit[:8]} has nothing matching {f['extract']!r}")
            return None
        return extracted(m.group(1), f)
    err(f"facts.toml [{fid}]", f"unknown method {how!r}")
    return None


def check_facts(facts: dict, jack: Jack | None, files: list[Path]) -> None:
    for fid, f in facts.get("fact", {}).items():
        value = f["value"]
        if isinstance(value, str) and "/" in value and "round" not in f:
            value = Fraction(value)
        if jack is not None:
            got = recompute(jack, fid, f)
            if got is not None and got != value:
                err(f"facts.toml [{fid}]", f"recomputes to {got} at jack {f['commit'][:8]}, "
                    f"but the file says {value}")
        check_phrases(fid, f["value"], f.get("phrase", []), files)


# ---------------------------------------------------------------- counts

def check_counts(facts: dict, files: list[Path]) -> None:
    for cid, c in facts.get("count", {}).items():
        text = (ROOT / c["file"]).read_text(encoding="utf-8")
        n = len(re.findall(c["pattern"], text, flags=re.M))
        if "expect" in c and n != c["expect"]:
            err(f"facts.toml [{cid}]", f"{c['file']} has {n} matches of {c['pattern']!r}; "
                f"the file expects {c['expect']} — update the expectation and the prose together")
        check_phrases(cid, n, c.get("phrase", []), files)


# ---------------------------------------------------------------- citations

def plain(s: str) -> str:
    """Accents stripped and apostrophes straightened; case kept."""
    s = unicodedata.normalize("NFKD", s)
    return "".join(ch for ch in s if not unicodedata.combining(ch)).replace("’", "'")


def surname_key(s: str) -> str:
    return plain(s).lower()


COAUTHORS: set[str] = set()  # surnames that appear as a later author of some entry


def sources_index() -> tuple[dict[tuple[str, str], int], dict[str, str]]:
    """(first author's surname, year) -> line in sources.md, for every entry and every
    extra year the entry carries in bold, e.g. Nachbar (1997) ... **(2005)**; and each
    surname key -> the surname as sources.md spells it, case kept."""
    idx = {}
    spelled = {}
    for i, line in enumerate((ROOT / "sources.md").read_text(encoding="utf-8").splitlines(), 1):
        m = re.match(r"- \*\*(.+?)\*\*", line)
        if not m:
            continue
        head = m.group(1)
        sm = re.match(r"([^,(]+?),", head)
        if not sm:
            continue
        name = surname_key(sm.group(1).strip())
        spelled[name] = plain(sm.group(1).strip())
        for co in re.findall(r"(?:, |& )((?:de |van |von )?[A-Z][^,&()]*?), (?:[A-Z]\.\s?)+", head)[0:]:
            if surname_key(co) != name:
                COAUTHORS.add(surname_key(co))
        years = re.findall(r"\((\d{4})", head) + re.findall(r"\*\*\((\d{4})\)\*\*", line)
        for y in years:
            idx[(name, y)] = i
    return idx, spelled


NAME = r"(?:de |van |von |Van |De )?[A-Z][\w’']*?[\w](?:-[A-Z][\w]+)?(?:['’]s)?"
CITE = re.compile(
    rf"(?P<names>{NAME}(?:(?:,\s+|\s+and\s+|\s+&\s+){NAME})*(?:\s+et al\.)?)"
    rf",?\s+\(?(?P<years>\d{{4}}[a-z]?(?:,\s*\d{{4}}[a-z]?)*)\b")


def cited_keys(text: str, idx: dict, spelled: dict, ignore: set,
               where: str | None = None) -> set[tuple[str, str]]:
    """The sources.md keys one text cites: an Author (Year) whose key is in sources.md,
    or a bare surname that no other entry shares, spelled as sources.md spells it
    (capital included, so that an entry for Good, Price or Bell is not taken as cited
    by the ordinary word). With `where`, an Author (Year) not in sources.md is an error,
    unless it stands inside a quotation: there it is the quoted author's citation and
    not this text's (D75). Quotations are paired within a line, as check_quotes pairs
    them."""
    text = strip_code(text)
    keys: set[tuple[str, str]] = set()
    quoted = [(q.start(), q.end()) for q in QUOTE.finditer(text)]
    for m in CITE.finditer(text):
        names = re.split(r",\s+|\s+and\s+|\s+&\s+", m.group("names").replace(" et al.", ""))
        first = re.sub(r"['’]s$", "", names[0])
        if first in MONTHS or first in ignore or first.split()[-1] in ignore:
            continue
        for y in re.findall(r"\d{4}", m.group("years")):
            if not 1600 <= int(y) <= 2030:
                continue
            key = (surname_key(first), y)
            if key in idx:
                keys.add(key)
            elif where is not None and not any(a < m.start() < b for a, b in quoted):
                err(f"{where}:{line_of(text, m.start())}",
                    f"cites {first} ({y}), which has no entry in sources.md")
    flat = plain(text)
    by_name: dict[str, int] = {}
    for (name, _y) in idx:
        by_name[name] = by_name.get(name, 0) + 1
    for key in idx:
        # A surname that is also a later author elsewhere (Vovk, in Shafer and Vovk) is
        # ambiguous bare, so it counts only with its year.
        if by_name[key[0]] == 1 and key[0] not in COAUTHORS and re.search(rf"\b{re.escape(spelled[key[0]])}\b", flat):
            keys.add(key)
    return keys


def chapter_label(p: Path) -> str | None:
    """How sources.md names a chapter file: "0"…"16", "app. A", "afterword"."""
    m = re.match(r"ch-(\d\d)-", p.name)
    if m:
        return str(int(m.group(1)))
    return {"app-a-the-necessities.md": "app. A", "afterword.md": "afterword",
            "front.md": "front matter"}.get(p.name)


def claimed_chapters(line: str) -> list[str] | None:
    """The chapters an entry's closing "Ch. …" clause names, section refs dropped; a
    closing "No chapter." names none and gives the empty list."""
    if re.search(r"(?:^|\s)No chapter\.\s*$", line):
        return []
    m = re.search(r"(?:^|\s)((?:Chs?\. |App\. A|Afterword|Front matter)[^—]*?)\.?\s*$", line)
    if not m:
        return None
    body = re.sub(r"\s*\([^)]*\)", "", re.sub(r"^Chs?\. ", "", m.group(1)))
    out = [t.strip() for t in body.split(",") if t.strip()]
    return [t[0].lower() + t[1:] if not t[0].isdigit() else t for t in out]


def check_citations(facts: dict, files: list[Path]) -> None:
    conf = facts.get("citations", {})
    ignore = set(conf.get("not_names", []))
    uncited_ok = set(conf.get("uncited_ok", []))
    idx, spelled = sources_index()
    used: set[tuple[str, str]] = set()
    cited_in: dict[tuple[str, str], set[str]] = {}
    for p in files:
        keys = cited_keys(p.read_text(encoding="utf-8"), idx, spelled, ignore, where=rel(p))
        used |= keys
        label = chapter_label(p)
        if label is not None:
            for k in keys:
                cited_in.setdefault(k, set()).add(label)
    for key, line in sorted(idx.items(), key=lambda kv: kv[1]):
        label = f"{key[0]} {key[1]}"
        if key not in used and label not in uncited_ok:
            err(f"sources.md:{line}", f"{label} is cited by no chapter "
                "(cite it, drop it, or list it under [citations] uncited_ok)")
    # Each entry's "Ch. …" clause must name exactly the chapters that cite the work:
    # a chapter it names that does not cite it is stale, and a chapter that cites it
    # and is not named is missing. An entry with several years (Nachbar 1997, 2005)
    # is cited where any of its years is.
    lines = (ROOT / "sources.md").read_text(encoding="utf-8").splitlines()
    by_line: dict[int, set[str]] = {}
    for key, ln in idx.items():
        by_line.setdefault(ln, set()).update(cited_in.get(key, set()))
    for ln, actual in sorted(by_line.items()):
        claimed = claimed_chapters(lines[ln - 1])
        if claimed is None:
            err(f"sources.md:{ln}", "entry has no closing \"Ch. …\" clause")
            continue
        stale = [c for c in claimed if c not in actual]
        missing = sorted(actual - set(claimed), key=chapter_sort)
        if stale or missing:
            err(f"sources.md:{ln}", "chapters " + ", ".join(
                ([f"named but not citing: {', '.join(stale)}"] if stale else []) +
                ([f"citing but not named: {', '.join(missing)}"] if missing else [])))


def chapter_sort(label: str):
    return (0, int(label), "") if label.isdigit() else (1, 0, label)


# ---------------------------------------------------------------- quotations

# Every quoted span is consumed, short ones too, so that a short span ("Not reached")
# cannot pair its closing mark with the next opening one; check_quotes skips the short.
QUOTE = re.compile(r'"([^"\n]*)"|“([^”\n]*)”')
MIN_QUOTE = 12
BRIEF = r"BRIEF-[A-Z0-9a-z]+(?:-[A-Z0-9a-z]+)*"  # BRIEF-C1, BRIEF-C2a-3, BRIEF-C2a-prime
DOC = re.compile(rf"\b(CHARTER|SPEC|LAW(?:\.md)?|{BRIEF}|A\d+\.\d+|RUNBOOK)\b")


# A quotation whose document tag comes first: [CHARTER §3: "…"].
TAG_BEFORE = re.compile(rf"\[\s*(CHARTER|SPEC|LAW(?:\.md)?|{BRIEF}|A\d+\.\d+|RUNBOOK)\b[^\]\n\"“”;]*:\s*$")


def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[*_`]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def doc_path(jack: Jack, commit: str, tag: str) -> str | None:
    if re.fullmatch(r"A\d+\.\d+", tag) or tag == "CHARTER":
        return "CHARTER.md"
    if tag == "SPEC":
        return "SPEC.md"
    if tag.startswith("LAW"):
        return "LAW.md"
    if tag == "RUNBOOK":
        return "RUNBOOK.md"
    if tag.startswith("BRIEF-"):
        for cand in (f"{tag}.md", f"transcripts/{tag}.md", f"transcripts/{tag}-draft.md"):
            if jack.show(commit, cand) is not None:
                return cand
    return None


def pin_of(text: str, default: str) -> str:
    m = (re.search(r"`renavondata/jack` at `([0-9a-f]{7,40})`", text)
         or re.search(r"at commit \[`([0-9a-f]{7,40})`\]", text))
    return m.group(1) if m else default


def check_quotes(facts: dict, jack: Jack, files: list[Path]) -> None:
    default = facts["pins"]["jack"]
    cache: dict[tuple[str, str], str | None] = {}
    for p in files:
        text = p.read_text(encoding="utf-8")
        commit = jack.resolve(pin_of(text, default))
        for m in QUOTE.finditer(text):
            q = m.group(1) or m.group(2) or ""
            if len(q) < MIN_QUOTE:
                continue
            tail = text[m.end():m.end() + 90]
            d = DOC.search(tail)
            if not d or d.start() > 60:
                d = TAG_BEFORE.search(text[max(0, m.start() - 60):m.start()])
            if not d:
                continue
            path = doc_path(jack, commit, d.group(1))
            where = f"{rel(p)}:{line_of(text, m.start())}"
            if path is None:
                err(where, f"quotes {d.group(1)}, which is not in jack at {commit[:8]}")
                continue
            if (commit, path) not in cache:
                body = jack.show(commit, path)
                cache[(commit, path)] = norm(body) if body is not None else None
            body = cache[(commit, path)]
            if body is None:
                err(where, f"{path} is not in jack at {commit[:8]}")
                continue
            parts = [norm(x) for x in re.split(r"…|\.\.\.|\[[^\]]*\]", q) if norm(x)]
            pos = 0
            for part in parts:
                i = body.find(part, pos)
                if i < 0 and part:  # an initial capital may be lowered or raised to fit
                    alt = part[0].swapcase() + part[1:]
                    i = body.find(alt, pos)
                if i < 0:
                    err(where, f"quotation not verbatim in {path} at {commit[:8]}: \"{part}\"")
                    break
                pos = i + len(part)


# ---------------------------------------------------------------- seq references

SEQS = re.compile(r"\bseqs? (\d+(?:(?:, | and |–|, and )\d+)*)(?![\d-])")
# The verb must carry an argument: a bare `merge` or `decision` beside a seq is usually a power.
TYPED_SEQ = re.compile(r"`(transmute|amend|push|merge|key|decision) [^`]+`[^\[\n]{0,12}\[seq (\d+)\]")
ENTRY_TYPE = {"transmute": "decision"}


def check_seqs(jack: Jack, files: list[Path]) -> int:
    """Every `seq N` names an entry that exists on the log, and where the prose names an
    entry's verb directly before its tag (`amend A3` [seq 30]), an entry of that type."""
    entries = jack.log("HEAD")
    types = {e["seq"]: e["type"] for e in entries}
    n = 0
    for p in files:
        text = strip_code_keep_verbs(p.read_text(encoding="utf-8"))
        for m in SEQS.finditer(text):
            for s in map(int, re.findall(r"\d+", m.group(1))):
                n += 1
                if s not in types:
                    err(f"{rel(p)}:{line_of(text, m.start())}", f"seq {s} is not on the log (last {max(types)})")
        for m in TYPED_SEQ.finditer(text):
            want, s = ENTRY_TYPE.get(m.group(1), m.group(1)), int(m.group(2))
            if types.get(s) != want:
                err(f"{rel(p)}:{line_of(text, m.start())}", f"names `{m.group(1)}` at seq {s}, "
                    f"which is a {types.get(s)} entry")
    return n


def strip_code_keep_verbs(text: str) -> str:
    """Fenced blocks blanked; inline code kept, since a verb in backticks is what is checked."""
    return re.sub(r"```.*?```", lambda m: re.sub(r"[^\n]", " ", m.group()), text, flags=re.S)


# ---------------------------------------------------------------- provenance tags

# From jack's push at seq 7281 the promotion evaluator is judge/status.py and judge/value.py;
# a bare status.py is tools/status.py, as at the older commits.
TAG = re.compile(r"`((?:tools/|judge/)?(?:status|value|count_kernel)\.py|jack score)((?:\s+[^`@…<]+?)?)\s+@([0-9a-f]{7,40})`")


def check_tags(jack: Jack, files: list[Path]) -> int:
    """Every complete provenance tag — a jack tool, its arguments, and the commit after
    "@" — is run at that commit, and must succeed. A tag abbreviated with "…" or a
    placeholder is not runnable by itself and is skipped; the figures it stands for
    are held by data/facts.toml. Returns the number of tags run."""
    seen: dict[tuple[str, str, str], str | None] = {}
    for p in files:
        text = p.read_text(encoding="utf-8")
        for m in TAG.finditer(text):
            tool, args, commit = m.group(1), m.group(2).split(), m.group(3)
            if tool.endswith(("status.py", "value.py")) and "--as-of" not in args:
                err(f"{rel(p)}:{line_of(text, m.start())}", f"provenance tag `{m.group(0).strip('`')}` "
                    "names no --as-of, so it prints a different figure on every later day")
            key = (tool, " ".join(args), commit)
            if key not in seen:
                try:
                    full = jack.resolve(commit)
                except subprocess.CalledProcessError:
                    seen[key] = f"commit {commit} is not in jack"
                else:
                    script = ["tools/jack", "score"] if tool == "jack score" else [
                        tool if tool.startswith(("tools/", "judge/")) else f"tools/{tool}"]
                    run = run_once(jack, full, script + args)
                    last = run.text.strip().splitlines()[-1][:200] if run.text.strip() else ""
                    seen[key] = (None if run.rc == 0 else run.stderr if run.rc is None
                                 else f"exited {run.rc}: {last}" if last else f"exited {run.rc}")
            if seen[key]:
                err(f"{rel(p)}:{line_of(text, m.start())}", f"provenance tag `{m.group(0).strip('`')}` "
                    f"does not rerun: {seen[key]}")
    return len(seen)


# ---------------------------------------------------------------- main

# ---------------------------------------------------------------- the book's own history

CLAUDE_TRAILER = re.compile(r"^(?:Claude-Session:|Co-Authored-By:[ \t]*Claude\b)", re.I | re.M)


def check_authors(facts: dict) -> int:
    """plan.md §1.7 (D57): a commit's author is the role that made it. Every commit in
    the history of this tree that the anchor (the last commit before the rule) does not
    contain is read, and one whose message carries a Claude trailer while its author's
    name is one of the owner's is an error. History that cannot be read is an error
    too, never a pass. Returns the number of commits read."""
    conf = facts["authorship"]
    anchor, owner = conf["after"], {n.casefold() for n in conf["owner_names"]}

    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)

    if git("rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        err("authors", "this is not a full clone of the book's repository, so the commits since the "
                       "rule cannot all be read (git fetch --unshallow; fetch-depth: 0 in a workflow)")
        return 0
    if git("merge-base", "--is-ancestor", anchor, "HEAD").returncode != 0:
        err("authors", f"HEAD does not descend from {anchor[:7]}, the last commit before the rule")
        return 0
    log = git("log", "-z", "--format=%H%x1f%an%x1f%B", f"{anchor}..HEAD")
    if log.returncode != 0:
        err("authors", f"git log failed: {log.stderr.strip()}")
        return 0
    n = 0
    for rec in filter(None, (r.strip("\n") for r in log.stdout.split("\0"))):
        sha, name, body = rec.split("\x1f", 2)
        n += 1
        if name.strip().casefold() in owner and CLAUDE_TRAILER.search(body):
            err("authors", f"commit {sha[:7]} carries a Claude trailer and is authored as \"{name}\": "
                           "a session commits under its own role (plan.md §1.7)")
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--jack", type=Path, help="a clone of renavondata/jack with full history")
    g.add_argument("--no-jack", action="store_true", help="skip the checks that need jack")
    a = ap.parse_args()

    facts = tomllib.loads((ROOT / "data" / "facts.toml").read_text(encoding="utf-8"))
    files = prose_files()
    jack = Jack(a.jack.resolve()) if a.jack else None
    if jack is not None and jack.git("rev-parse", "--is-shallow-repository").strip() == "true":
        print(f"check_book: {a.jack} is a shallow clone; status.py and the pinned commits need full history "
              "(git fetch --unshallow)", file=sys.stderr)
        return 1
    try:
        check_facts(facts, jack, files)
        check_counts(facts, files)
        check_citations(facts, files)
        nauthors = check_authors(facts)
        ntags = 0
        if jack is not None:
            check_quotes(facts, jack, files)
            ntags = check_tags(jack, files)
            nseqs = check_seqs(jack, files)
    finally:
        if jack is not None:
            jack.close()

    scope = (f"facts, counts, citations, quotes, {ntags} provenance tags rerun, {nseqs} seqs" if jack
             else "counts, citations, phrases (no jack)") + f", authors of {nauthors} commits since the rule"
    if errors:
        print(f"check_book: {len(errors)} problem(s) [{scope}]")
        for e in errors:
            print("  " + e)
        return 1
    print(f"check_book: ok [{scope}] over {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
