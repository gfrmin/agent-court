#!/usr/bin/env python3
"""Lay each sentence of the book beside the source text its tags point at.

tools/check_book.py verifies that a seq number is on jack's log, that a quotation next to
a document tag is verbatim, and that registered figures recompute. It verifies nothing
about what a tagged sentence *says*: a rule from counsel's plan given to the charter, a
writ class misdescribed, both under a tag that resolves. This tool is for the readers who
audit the book sentence by sentence. It does not judge anything.

  sheet   one row per sentence of each prose file: the sentence, its neighbours, the log
          entries it names, the text of each document or file its tags point at (located
          to the section, clause or lead-in the tag names), each quotation and where it
          occurs, the numbers, and a few flags. Writes <stem>.rows.jsonl and
          <stem>.sheet.md under --out, and (apart, for the author) key/<stem>.key.jsonl.
  batch   cuts a file's rows into batches of at most --max-claims claim rows, between
          paragraphs only, with a verdicts template for each.
  find    for an auditor with no git: a phrase, or a seq, in the extracted trees.
  check   the author's coverage check on the verdicts an auditor returns.

FLAGS ARE HINTS FOR A READER, NEVER VERDICTS. "doc_mismatch", "actor_mismatch" and
"date_mismatch" are cheap comparisons that over-report; the absence of a flag says nothing
about whether the sentence is true. A tag whose status is not "ok" is a finding in itself:
the locator never guesses, and returns the whole section (sub_not_found) or nothing
(section_not_found) rather than a neighbour.

It reads jack only through Jack.show, .log, .resolve and .ls (git show, ls-tree and
rev-parse); it never calls Jack.worktree and never writes inside the clone or this
repository. Reading the book's sources, it calls cb.sources_index(), which fills
check_book.COAUTHORS as a side effect; it appends nothing to check_book.errors.
Standard library only (Python 3.11+).
"""
from __future__ import annotations

import argparse
import bisect
import difflib
import hashlib
import json
import re
import subprocess
import sys
import tomllib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_book as cb  # noqa: E402

EXCERPT = 1200          # characters of a source text a row carries
BODY_CUT = 400          # characters of a log entry's body a row carries
RANGE_LIST = 12         # a seq range up to this long is listed in full
OLD_COMMIT = "007a007"  # this repository before the author's work of 6 December 2026
MASKS = "\x01\x02\x03\x04"  # fillers: bracket, parenthesis, quotation, code

BRACKET = re.compile(r"\[[^\[\]\n]*\]")
COMMIT = re.compile(r"(?:@|\bat (?:jack |commit )?[`\[]*|\bjack `)((?=[0-9a-f]*\d)[0-9a-f]{7,40})\b")


# ================================================================ text helpers

class NormText(NamedTuple):
    """A file under cb.norm with its line structure kept: a phrase that wraps across
    lines is found, and the line it starts on is known."""
    joined: str
    starts: tuple[int, ...]   # offset in `joined` at which each non-empty line begins
    linenos: tuple[int, ...]  # the 1-based line number of each of those


def norm_text(text: str) -> NormText:
    parts, starts, linenos, off = [], [], [], 0
    for i, line in enumerate(text.split("\n"), 1):
        n = cb.norm(line)
        if n:
            starts.append(off)
            linenos.append(i)
            parts.append(n)
            off += len(n) + 1
    return NormText(" ".join(parts), tuple(starts), tuple(linenos))


def line_at(nt: NormText, offset: int) -> int:
    return nt.linenos[max(0, bisect.bisect_right(nt.starts, offset) - 1)] if nt.linenos else 1


def find_chain(nt: NormText, quote: str) -> int | None:
    """The offset of a quotation's first part if all its parts occur in order, as
    cb.check_quotes reads it: split at "…", "..." and "[…]", an initial capital
    lowered or raised to fit."""
    parts = [cb.norm(x) for x in re.split(r"…|\.\.\.|\[[^\]]*\]", quote) if cb.norm(x)]
    if not parts:
        return None
    pos, first = 0, None
    for part in parts:
        i = nt.joined.find(part, pos)
        if i < 0:
            i = nt.joined.find(part[0].swapcase() + part[1:], pos)
        if i < 0:
            return None
        first = i if first is None else first
        pos = i + len(part)
    return first


def cut(s: str, n: int) -> tuple[str, bool]:
    return (s, False) if len(s) <= n else (s[:n], True)


def words(s: str) -> int:
    return len(s.split())


def key_of(s: str) -> str:
    """A heading or lead-in as a comparison key: lower case, marks and punctuation gone."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", re.sub(r"[*_`]", "", s.lower()))).strip()


# ================================================================ splitting into sentences

ABBREV = re.compile(
    r"(?<![A-Za-z.])(?:app|ch|chs|cf|e\.g|i\.e|et al|p|pp|vol|no|nos|v|vs|ed|eds|fig|st|dr|mr|mrs|c|ca|approx|viz|sec|secs|incl)$",
    re.I)
INITIAL = re.compile(r"(?<![A-Za-z])[A-Za-z]$")
STARTERS = re.compile(r"[A-ZÀ-ÖØ-Þ0-9*\"“‘\x03\x04]")
LEADIN = re.compile(r"^(?:- |\d+\. )?(\*\*|\*|_)[^*_]+\1$")
LISTMARK = re.compile(r"^(\s*)(- |\d+\. )")


def mask(block: str) -> str:
    """A same-length copy of `block` in which what may hold a full stop without ending a
    sentence is filled over: inline code, anything in square brackets, quotations (unless
    the straight marks are odd, when pairing them is a guess) and one level of
    parentheses. Offsets stay true. A bracket keeps its own filler so that a tag after a
    full stop can be seen and attached to the sentence before it."""
    w = list(block)

    def paint(a: int, b: int, ch: str) -> None:
        for i in range(a, b):
            if w[i] not in MASKS:
                w[i] = ch

    for m in re.finditer(r"`[^`\n]*`", block):
        paint(m.start(), m.end(), "\x04")
    for m in BRACKET.finditer("".join(w)):
        paint(m.start(), m.end(), "\x01")
    if block.count('"') % 2 == 0:
        for m in cb.QUOTE.finditer(block):
            paint(m.start(), m.end(), "\x03")
    else:
        for m in re.finditer(r"“[^”\n]*”", block):
            paint(m.start(), m.end(), "\x03")
    depth, start = 0, 0
    for i, ch in enumerate(w):
        if ch == "(":
            depth, start = depth + 1, (i if depth == 0 else start)
        elif ch == ")" and depth:
            depth -= 1
            if depth == 0:
                paint(start, i + 1, "\x02")
    return "".join(w)


def boundaries(block: str, body_start: int) -> list[tuple[int, int]]:
    """Sentence spans of one block, by the brief's rule: a stop, closing marks, optional
    tags in brackets, whitespace, then a capital, an opening mark, `*`, backtick or digit;
    not after an abbreviation or a single initial, not after a lead-in that is the whole
    sentence so far, and never before `[` or `(`. Prefers under-splitting."""
    m = mask(block)
    first = len(block) - len(block.lstrip())
    spans, start = [], first
    for st in re.finditer(r"[.?!]", m):
        i = st.start()
        if i < body_start:
            continue
        j = i + 1
        while j < len(m) and m[j] in "\"”’')*":
            j += 1
        end = j
        while True:
            k = re.compile(r"\s+\x01+").match(m, end)
            if not k:
                break
            end = k.end()
        ws = re.compile(r"\s+").match(m, end)
        if not ws or ws.end() >= len(m) or not STARTERS.match(m[ws.end()]) or end <= start:
            continue
        before = block[:i]
        if ABBREV.search(before) or INITIAL.search(before) or LEADIN.match(block[start:end]):
            continue
        spans.append((start, end))
        start = ws.end()
    spans.append((start, len(block.rstrip())))
    return spans


class Block(NamedTuple):
    line: int
    text: str
    kind: str
    section: str
    spans: tuple[tuple[int, int], ...]


def block_kind(line: str) -> str:
    if re.match(r"#{1,6} ", line):
        return "heading"
    if re.match(r"\s*\|", line):
        return "table-row"
    if re.match(r"\*Draft note\b", line):
        return "draft-note"
    if LISTMARK.match(line):
        return "list-item"
    return "prose"


def split_block(line: str, kind: str) -> tuple[tuple[int, int], ...]:
    """A heading, a table row and the draft note are one row; a list item and a paragraph
    are split. The list marker belongs to the first sentence."""
    if kind in ("heading", "table-row", "draft-note"):
        return ((len(line) - len(line.lstrip()), len(line.rstrip())),)
    lm = LISTMARK.match(line)
    return tuple(boundaries(line, lm.end() if lm else 0))


def parse_blocks(text: str) -> list[Block]:
    blocks, section = [], ""
    for n, line in enumerate(text.split("\n"), 1):
        if not line.strip():
            continue
        kind = block_kind(line)
        if kind == "heading":
            section = re.sub(r"^#+\s*", "", line).strip()
        blocks.append(Block(n, line, kind, section, split_block(line, kind)))
    return blocks


def rejoin(block: str, spans: tuple[tuple[int, int], ...]) -> str:
    out, pos = "", 0
    for a, b in spans:
        out += block[pos:a] + block[a:b]
        pos = b
    return out + block[pos:]


def count_marks(s: str) -> tuple[int, int, int, int]:
    """(seq mentions, document names inside brackets, quotations of MIN_QUOTE or more,
    provenance tags): what a boundary must never cut in two."""
    return (len(cb.SEQS.findall(s)),
            sum(len(cb.DOC.findall(b)) for b in BRACKET.findall(s)),
            sum(len(m.group(1) or m.group(2) or "") >= cb.MIN_QUOTE for m in cb.QUOTE.finditer(s)),
            len(cb.TAG.findall(s)))


def self_check(text: str, blocks: list[Block]) -> list[str]:
    """Empty if the rows rejoin to every block exactly and no seq, document tag,
    quotation or provenance tag was cut: the self-check the sheet always runs and fails on."""
    bad, total = [], [0, 0, 0, 0]
    for b in blocks:
        parts = [b.text[a:z] for a, z in b.spans]
        if rejoin(b.text, b.spans) != b.text or not all(parts):
            bad.append(f"line {b.line}: the rows do not rejoin to the block")
        gaps = [b.text[:b.spans[0][0]]] + [b.text[b.spans[i][1]:b.spans[i + 1][0]] for i in range(len(b.spans) - 1)] \
            + [b.text[b.spans[-1][1]:]]
        if any(g.strip() for g in gaps):
            bad.append(f"line {b.line}: text lies between the rows")
        for p in parts:
            total = [x + y for x, y in zip(total, count_marks(p))]
    whole = count_marks(text)
    if tuple(total) != whole:
        bad.append(f"marks over the rows {tuple(total)} differ from the file's {whole} "
                   "(seqs, document names in brackets, quotations, provenance tags)")
    return bad


def sentences_of(text: str) -> list[str]:
    return [b.text[a:z] for b in parse_blocks(text) for a, z in b.spans]


# ================================================================ parsing a tag

DOCNAME = rf"(?:CHARTER|SPEC|LAW(?:\.md)?|RUNBOOK|{cb.BRIEF})"
DOC_PART = re.compile(rf"^(?P<doc>{DOCNAME})(?![\w-])(?P<rest>.*)$", re.S)
PATH_EXT = {"md", "py", "go", "json", "jsonl", "csv", "txt", "yml", "yaml", "toml", "sh"}
JUNK = re.compile(r"^(?:as|which|cited|at|and|in|on|not|where|that|with|read|recorded|quoted|to|from|for|reported|"
                  r"hence|counsel's|his|their|both|runs|lists|says|names|holds|records|shows|is|are|was|were|has|have|"
                  r"naming|counts|states|gives|over|an?)\b|^eighteen of|^…|^`-|^`?[0-9a-f]{7,40}`?(?!\w)", re.I)
ROMAN = re.compile(r"^\((i{1,3}|iv|v|vi{0,3}|ix|x)\)\s*[–-]\s*\((i{1,3}|iv|v|vi{0,3}|ix|x)\)$")


def is_docname(name: str) -> bool:
    return re.fullmatch(DOCNAME, name) is not None


def split_top(s: str, sep: str) -> list[str]:
    """Split at `sep` outside backticks and quotation marks."""
    out, cur, ticks, quote = [], "", False, None
    for ch in s:
        if ch == "`":
            ticks = not ticks
        elif not ticks and quote is None and ch in "\"“":
            quote = "”" if ch == "“" else '"'
        elif not ticks and quote == ch:
            quote = None
        if ch == sep and not ticks and quote is None:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return out + [cur]


def cut_colon(s: str) -> str:
    """What stands before the first colon outside backticks."""
    return split_top(s, ":")[0]


def path_like(tok: str) -> bool:
    if not re.fullmatch(r"[\w.-]+(?:/[\w.-]+)*/?", tok) or tok.startswith("-"):
        return False
    return "/" in tok or tok.rsplit(".", 1)[-1] in PATH_EXT and "." in tok


def drop_commit(s: str) -> str:
    return re.sub(r"\s*(?:at (?:jack )?[`\[]*|@)[0-9a-f]{7,40}`?\]?", "", s).strip()


def section_token(doc: str, token: str) -> tuple[str, str | None]:
    """(section, sub) from what follows a section mark. A number after CHARTER, SPEC or
    LAW is a section and, after a dot, a clause: 10.12–13 is item 12–13 of section 10."""
    token = token.strip().strip("§").strip()
    if re.fullmatch(r"\d+[a-z]?[–-]\d+[a-z]?", token):  # §6–7: two sections, a range
        return token, None
    if doc in ("CHARTER", "SPEC", "LAW"):
        m = re.match(r"^(\d+[a-z]?)(?:\.(\d+(?:[–-]\d+)?))?\b", token)
        if m:
            return m.group(1), m.group(2)
    return token, None


def acceptable_sub(chunk: str) -> str | None:
    c = chunk.strip()
    return None if not c or JUNK.match(c) or words(c) > 8 else c


def parse_rest(doc: str, rest: str) -> list[list]:
    """The references that follow a document name: sections, clauses, lead-ins."""
    rest = re.sub(r"^\s+v\d+\b", "", cut_colon(rest)).strip(" ,")
    refs: list[list] = []
    multi = False
    chunks = [p for c in split_top(rest, ",") for p in re.split(r"\s+and\s+(?=A\d)", c.strip())]
    for chunk in chunks:
        chunk = drop_commit(chunk)
        if not chunk:
            continue
        if chunk.startswith("§"):
            multi = chunk.startswith("§§")
            refs.append([doc, *section_token(doc, chunk)])
        elif multi and re.fullmatch(r"\d+[a-z]?(?:\.\d+)?", chunk):
            refs.append([doc, *section_token(doc, chunk)])
        elif doc == "CHARTER" and (am := re.match(r"^A(\d+)(?:\.(\d+(?:[–-]\d+)?))?\b", chunk)):
            multi = False
            refs.append([doc, f"A{am.group(1)}", am.group(2)])
        elif not refs:
            if (sec := acceptable_sub(chunk)):
                refs.append([doc, sec.strip("`"), None])
        elif refs[-1][2] is None:
            refs[-1][2] = acceptable_sub(chunk)
    return refs or [[doc, None, None]]


def parse_path_part(part: str) -> list[list]:
    """`path`, `path:symbol`, `path` locator, with further full paths after commas."""
    m = re.match(r"^(?:(jack|assize)\s+)?`([^`]+)`(.*)$", part, re.S)
    if not m:
        return []
    prefix, tok, rest = m.groups()
    sym = None
    if ":" in tok and path_like(tok.split(":", 1)[0]):
        tok, sym = tok.split(":", 1)
    if not path_like(tok):
        return []
    name = f"assize:{tok}" if prefix == "assize" else tok
    refs = [[name, None, sym]]
    rest = drop_commit(rest.lstrip(" :,"))
    multi = False
    for chunk in (c.strip() for c in split_top(rest, ",")):
        pm = re.match(r"^`([^`]+)`(.*)$", chunk)
        if pm and path_like(pm.group(1)) and not pm.group(1).startswith("-"):
            tok2 = pm.group(1)
            if "/" not in tok2 and "/" in tok:
                tok2 = tok.rsplit("/", 1)[0] + "/" + tok2
            more = pm.group(2).strip(" :,")
            refs.append([tok2, None, acceptable_sub(more) if more else None])
        elif chunk.startswith("§"):
            multi = chunk.startswith("§§")
            if len(refs) == 1 and refs[0][2] is None:
                refs[0][2] = chunk
            else:
                refs.append([name, None, chunk])
        elif multi and re.fullmatch(r"\d+(?:\.\d+)*", chunk):
            refs.append([name, None, "§" + chunk])
        elif chunk and (refs[-1][2] is None or not chunk.startswith("`")) and (sub := acceptable_sub(chunk)):
            refs[-1][2] = sub if refs[-1][2] is None else f"{refs[-1][2]}, {sub}"
    return refs


def bare_path(part: str) -> str:
    """A file named without backticks at the head of a part ("REPORT.md §8.4") written as
    if it were set in code, so that parse_path_part reads it."""
    m = re.match(rf"^(?:jack\s+)?([\w./-]+\.(?:{'|'.join(sorted(PATH_EXT))}))(?![\w-])(.*)$", part, re.S)
    return f"`{m.group(1)}`{m.group(2)}" if m and path_like(m.group(1)) else ""


def parse_tag(raw: str) -> list[tuple[str, str | None, str | None]]:
    """The references one bracketed tag holds, as (document or path, section, sub). A
    document is CHARTER, SPEC, LAW, RUNBOOK or a BRIEF-…; a bare amendment clause
    (A2.4) is CHARTER section A2, sub 4; a path is as written in backticks, section None
    and the locator, if any, as sub. One bracket may hold several references (";"),
    several sections ("§§4, 5, 9"), a clause range ("§10.12–13"). A seq, a `log@…` and
    anything else prose give none. Commit qualifiers are not part of the reference; see
    tag_commit."""
    body = raw.strip()
    if body.startswith("[") and body.endswith("]"):
        body = body[1:-1]
    out: list[list] = []
    doc: str | None = None
    for part in (p.strip() for p in split_top(body, ";")):
        if dm := DOC_PART.match(part):
            doc = re.sub(r"\.md$", "", dm.group("doc")) if dm.group("doc").startswith("LAW") else dm.group("doc")
            out += parse_rest(doc, dm.group("rest"))
        elif re.match(r"^A\d+\b", part):
            doc = "CHARTER"
            out += parse_rest(doc, part)
        elif part.startswith("§") and doc:
            out += parse_rest(doc, part)
        elif refs := parse_path_part(part) or parse_path_part(bare_path(part)):
            out += refs
    return [(a, b, c) for a, b, c in out]


def tag_commit(raw: str) -> str | None:
    """The first commit a tag names; later ones stay in the tag's `raw`."""
    m = COMMIT.search(raw)
    return m.group(1) if m else None


# ================================================================ locating text in a document

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")


def headings(lines: list[str], a: int = 0, b: int | None = None) -> list[tuple[int, int, str]]:
    b = len(lines) if b is None else b
    return [(i, len(m.group(1)), m.group(2)) for i in range(a, b) if (m := HEADING.match(lines[i]))]


def heading_end(lines: list[str], i: int, level: int, limit: int) -> int:
    """The line after a heading's section: up to the next heading of the same or higher
    rank, trailing blank lines dropped."""
    j = i + 1
    while j < limit and not ((m := HEADING.match(lines[j])) and len(m.group(1)) <= level):
        j += 1
    while j > i + 1 and not lines[j - 1].strip():
        j -= 1
    return j


def emphasised(line: str) -> str | None:
    """The text of a bold or italic lead-in that opens a line (after a list marker, or an
    article: "A **key declaration** is …")."""
    m = re.match(r"^\s*(?:- |\d+\. )?(?:(?:A|An|The) )?(\*\*|\*|_)(.+?)\1", line)
    return m.group(2) if m else None


def leadin_range(lines: list[str], i: int, limit: int) -> tuple[int, int]:
    """A bold lead-in's part: to the next lead-in or list item at the same or lower
    indentation, or the end of its block, or the next heading. A list item runs over
    blank lines only into deeper-indented continuation."""
    ind = len(lines[i]) - len(lines[i].lstrip())
    listy = bool(LISTMARK.match(lines[i]))
    j = i + 1
    while j < limit:
        ln = lines[j]
        if HEADING.match(ln):
            break
        if not ln.strip():
            k = j
            while k < limit and not lines[k].strip():
                k += 1
            if not listy or k >= limit or len(lines[k]) - len(lines[k].lstrip()) <= ind:
                break
            j = k
            continue
        lind = len(ln) - len(ln.lstrip())
        if listy and lind <= ind and (LISTMARK.match(ln) or emphasised(ln) is not None):
            break
        j += 1
    while j > i + 1 and not lines[j - 1].strip():
        j -= 1
    return i, j


def find_section(lines: list[str], section: str | None) -> tuple[int, int] | None:
    """A section's range (0-based, end exclusive): by number (## N. in CHARTER and SPEC,
    ## §N in LAW, ## Amendment An or N), by heading text (starts with the key, then
    contains it), else by a bold lead-in. `preamble` is what stands before the first ##.
    Never a guess: None if nothing fits."""
    if not section:
        return None
    sec = section.strip().strip("§").strip()
    n = len(lines)
    if sec.lower() == "preamble":
        h2 = [i for i, lv, _ in headings(lines) if lv == 2]
        return (0, h2[0]) if h2 else None
    hs = headings(lines)

    def take(pred: Callable[[int, str], bool]) -> tuple[int, int] | None:
        for i, lv, text in hs:
            if pred(lv, text):
                return i, heading_end(lines, i, lv, n)
        return None

    if (m := re.fullmatch(r"(?:Amendment )?(A\d+)", sec)):
        return take(lambda lv, t: re.match(rf"Amendment {m.group(1)}\b", t) is not None)
    if (m := re.fullmatch(r"Amendment (\d+)", sec)):
        return take(lambda lv, t: re.match(rf"Amendment {m.group(1)}\b", t) is not None)
    if (m := re.fullmatch(r"(\d+[a-z]?)[–-](\d+[a-z]?)", sec)):  # §6–7: from the start of one to the end of the other
        lo, hi = find_section(lines, m.group(1)), find_section(lines, m.group(2))
        return (lo[0], hi[1]) if lo and hi and lo[0] <= hi[0] else None
    if re.fullmatch(r"\d+[a-z]?(?:\.\d+)*", sec):
        esc = re.escape(sec)  # a numbered ## section first (LAW's ### 3. is an item, not section 3)
        for level, pat in ((2, rf"{esc}\.\s"), (2, rf"§{esc}\b"), (0, rf"(?:§\s*)?{esc}(?:[.)]|\s|$)")):
            if (r := take(lambda lv, t, p=pat, L=level: (L == 0 or lv == L) and re.match(p, t) is not None)):
                return r
        return None
    kn = key_of(sec)
    if len(kn) < 3:
        return None
    for variant in dict.fromkeys([kn, kn[:-1] if kn.endswith("s") else kn]):
        if (r := take(lambda lv, t, v=variant: key_of(t).startswith(v))):
            return r
        if (r := take(lambda lv, t, v=variant: v in key_of(t))):
            return r
        for i, ln in enumerate(lines):
            lead = emphasised(ln)
            if lead is not None and key_of(lead).startswith(variant) and not HEADING.match(ln):
                return leadin_range(lines, i, n)
    return None


def item_start(lines: list[str], a: int, b: int, m: int) -> int | None:
    pat = re.compile(rf"^\s{{0,3}}(?:#{{1,6}}\s+)?{m}\.\s")
    return next((i for i in range(a, b) if pat.match(lines[i])), None)


def item_end(lines: list[str], i: int, b: int) -> int:
    if (h := HEADING.match(lines[i])):
        return heading_end(lines, i, len(h.group(1)), b)
    ind = len(lines[i]) - len(lines[i].lstrip())
    nxt = re.compile(rf"^\s{{0,{ind}}}\d+\.\s")
    j = i + 1
    while j < b and not nxt.match(lines[j]) and not HEADING.match(lines[j]):
        j += 1
    while j > i + 1 and not lines[j - 1].strip():
        j -= 1
    return j


def block_range(lines: list[str], i: int, a: int, b: int) -> tuple[int, int]:
    """The paragraph, list item or table row containing line i."""
    if re.match(r"\s*\|", lines[i]):
        return i, i + 1
    s = i
    while s > a and lines[s].strip() and not LISTMARK.match(lines[s]) and lines[s - 1].strip():
        s -= 1
    e = i + 1
    while e < b and lines[e].strip() and not LISTMARK.match(lines[e]) and not HEADING.match(lines[e]):
        e += 1
    return s, e


ORDINALS = {"first": 0, "second": 1, "third": 2, "fourth": 3, "fifth": 4, "last": -1}


def table_row(lines: list[str], a: int, b: int, label: str) -> int | None:
    """The first table row whose first cell is the label (a number, F5, C3, `push`)."""
    want = key_of(label)
    tag = re.fullmatch(r"[A-Z]\d+[a-z]?", label.strip()) is not None  # F5 heads "F5 — the finding"
    for i in range(a, b):
        if (m := re.match(r"^\s*\|\s*([^|]*?)\s*\|", lines[i])):
            cell = key_of(m.group(1))
            if cell == want or (tag and cell.startswith(want + " ")):
                return i
    return None


def tables(lines: list[str], a: int, b: int) -> list[tuple[int, int]]:
    out, i = [], a
    while i < b:
        if lines[i].lstrip().startswith("|"):
            j = i
            while j < b and lines[j].lstrip().startswith("|"):
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def numbered(lines: list[str], a: int, b: int, lo: int, hi: int) -> tuple[int, int] | None:
    """Items lo to hi: numbered list items, else the table rows that bear those numbers."""
    i, j = item_start(lines, a, b, lo), item_start(lines, a, b, hi)
    if i is not None and j is not None and j >= i:
        return i, item_end(lines, j, b)
    i, j = table_row(lines, a, b, str(lo)), table_row(lines, a, b, str(hi))
    return (i, j + 1) if i is not None and j is not None and j >= i else None


def nth(blocks: list[tuple[int, int]], word: str) -> tuple[int, int] | None:
    want = ORDINALS[word.lower()]
    return blocks[want] if blocks and -len(blocks) <= want < len(blocks) else None


def find_sub(lines: list[str], a: int, b: int, sub: str) -> tuple[int, int] | None:
    """A part of the section lines[a:b]: a numbered item or range ("15", "12–13",
    "clause 4", "items 21–22", "5 and 6", "scope item 4"), a roman range "(i)–(iii)", a
    table row, an ordinal bullet, paragraph or table, the preamble, an absolute line
    range, a quoted phrase, a backticked term, a heading, bold or italic lead-in, a
    table row labelled F5 or C3, or a heading naming a time or date. None if it cannot be
    found: the caller never substitutes a neighbour."""
    s = sub.strip().rstrip(".")
    rng = r"(\d+)(?:\s*(?:[–-]|and|to)\s*(\d+))?"
    if (m := re.fullmatch(r"(?i)lines?\s+(\d+)(?:\s*[–-]\s*(\d+))?", s)):
        lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
        return (lo - 1, hi) if 1 <= lo <= hi <= len(lines) else None
    if (m := re.fullmatch(rf"(?i)rows?\s+{rng}", s)):
        i, j = (table_row(lines, a, b, m.group(k) or m.group(1)) for k in (1, 2))
        return (i, j + 1) if i is not None and j is not None and j >= i else None
    if (m := re.fullmatch(rf"(?i)(?:(?:clauses?|items?|criteri(?:on|a)|points?|answers?)\s+)?{rng}", s)):
        return numbered(lines, a, b, int(m.group(1)), int(m.group(2) or m.group(1)))
    if (m := re.fullmatch(rf"(?i)(.+?)\s+(?:items?|clauses?|criteri(?:on|a)|rows?)\s+{rng}", s)):
        lead = find_sub(lines, a, b, m.group(1))
        return numbered(lines, lead[0], lead[1], int(m.group(2)), int(m.group(3) or m.group(2))) if lead else None
    if (m := ROMAN.match(s)):
        i = next((k for k in range(a, b) if f"({m.group(1)})" in lines[k]), None)
        j = next((k for k in range(a, b) if f"({m.group(2)})" in lines[k]), None)
        return (i, block_range(lines, j, a, b)[1]) if i is not None and j is not None and j >= i else None
    if s.lower() == "preamble":
        first = next((k for k in range(a + 1, b) if re.match(r"^\s{0,3}\d+\.\s", lines[k])), b)
        return (a, first) if first > a + 1 else None
    if (m := re.fullmatch(r"(?i)(first|second|third|fourth|fifth|last)\s+(bullet|paragraph|item|table)", s)):
        kind = m.group(2).lower()
        if kind == "table":
            return nth(tables(lines, a, b), m.group(1))
        if kind == "paragraph":
            blocks = [block_range(lines, i, a, b) for i in range(a + 1, b)
                      if lines[i].strip() and not HEADING.match(lines[i]) and not lines[i].lstrip().startswith("|")
                      and (i == a + 1 or not lines[i - 1].strip())]
            return nth(blocks, m.group(1))
        starts = [i for i in range(a, b) if LISTMARK.match(lines[i])]
        top = min((len(lines[i]) - len(lines[i].lstrip()) for i in starts), default=0)
        return nth([leadin_range(lines, i, b) for i in starts if len(lines[i]) - len(lines[i].lstrip()) == top],
                   m.group(1))
    if (m := re.search(r"[\"“]([^\"”]+)[\"”]", s)):
        target = cb.norm(m.group(1))
        i = next((k for k in range(a, b) if target in cb.norm(lines[k])), None)
        return block_range(lines, i, a, b) if i is not None else None
    if (m := re.fullmatch(r"`([\w.]+)`", s)):  # a term set in code: the part that first uses it
        i = next((k for k in range(a, b) if re.search(rf"\b{re.escape(m.group(1))}\b", lines[k])), None)
        return block_range(lines, i, a, b) if i is not None else None
    phrase = key_of(s)
    if not phrase:
        return None
    label = re.fullmatch(r"[A-Z]\d+[a-z]?", s) is not None
    for i in range(a, b):
        if (h := HEADING.match(lines[i])) and i > a and (key_of(h.group(2)) + " ").startswith(phrase + " "):
            return i, heading_end(lines, i, len(h.group(1)), b)
        lead = emphasised(lines[i])
        if lead is not None and (key_of(lead) + " ").startswith(phrase + " "):
            return leadin_range(lines, i, b)
        if label and re.match(rf"^\s*(?:- )?{re.escape(s)}[.:)]", lines[i]):
            return leadin_range(lines, i, b)
    if (i := table_row(lines, a, b, s)) is not None:
        return i, i + 1
    if re.search(r"\d", s) and len(phrase) >= 4:  # a time or date: the one heading that names it
        hits = [i for i in range(a, b) if (h := HEADING.match(lines[i])) and phrase in key_of(h.group(2))]
        if len(hits) == 1:
            return hits[0], heading_end(lines, hits[0], len(HEADING.match(lines[hits[0]]).group(1)), b)
    for i in range(a, b):  # an emphasised name that holds the phrase
        lead = emphasised(lines[i])
        if lead is not None and phrase in key_of(lead) and len(phrase) >= 6:
            return leadin_range(lines, i, b)
    return None


def find_symbol(lines: list[str], sym: str) -> tuple[int, int] | None:
    """A definition (def, class, func, a constant assigned at the margin) or, in a file
    that has none, the first line naming the identifier as a word."""
    pat = rf"(?:(?:async\s+)?def|class|func(?:\s*\([^)]*\))?)\s+{re.escape(sym)}\b|{re.escape(sym)}\s*(?::[^=]+)?=[^=]"
    for i, ln in enumerate(lines):
        if re.match(rf"^\s*{pat}", ln):
            ind = len(ln) - len(ln.lstrip())
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > ind
                                      or (ind == 0 and re.match(r"^[)\]}]", lines[j]))):
                j += 1
            while j > i + 1 and not lines[j - 1].strip():
                j -= 1
            return i, j
    return next(((i, i + 1) for i, ln in enumerate(lines) if re.search(rf"\b{re.escape(sym)}\b", ln)), None)


def locate(text: str, section: str | None, sub: str | None = None) -> tuple[int | None, int | None, str]:
    """(start, end, status) of a tag's target in a document: 1-based inclusive line
    numbers. Section by number or text; a sub-part within it. Never guesses: no such
    section is ("section_not_found") with no range; a section without the sub-part
    returns the whole section ("sub_not_found")."""
    lines = text.split("\n")
    if section and (m := re.fullmatch(r"(?i)criteri(?:on|a)\s+(\d+)", section.strip())):
        crit = [t for _, _, t in headings(lines) if "criteria" in t.lower() and not t.startswith("Amendment")]
        if len(crit) != 1:  # none, or several to choose from: no guessing
            return None, None, "section_not_found"
        section, sub = crit[0], m.group(1)
    sec = find_section(lines, section)
    if sec is None and section and sub:  # a section title that itself holds a comma
        sec = find_section(lines, f"{section}, {sub}")
        sub = None if sec else sub
    if sec is None:
        return None, None, "section_not_found"
    a, b = sec
    if not sub:
        return a + 1, b, "ok"
    hit = find_sub(lines, a, b, sub)
    return (a + 1, b, "sub_not_found") if hit is None else (hit[0] + 1, hit[1], "ok")


def ln_count(line: str) -> int:
    return line.count('"""')


def numbered_section(lines: list[str], number: str) -> tuple[int, int] | None:
    """A section by its number, or, if no heading bears a dotted number, the item that its
    last part names in the section its head names (8.3.7 is item 7 of 8.3)."""
    hit = find_section(lines, number)
    if hit is None and "." in number:
        head, last = number.rsplit(".", 1)
        if (sec := find_section(lines, head)):
            hit = find_sub(lines, sec[0], sec[1], last)
    return hit


def locate_step(lines: list[str], loc: str, path: str) -> tuple[int, int] | None:
    """One link of a locator within `lines`: `line N`, a symbol of a code file, a scope
    such as "C1a §4.4" in a file of several reports, `§N.M` by heading number, else the
    sub-part rules; a bare identifier falls back to the first line that uses it."""
    n = len(lines)
    hit = None
    if loc.lower().startswith("docstring") and path.endswith(".py"):
        i = next((k for k, ln in enumerate(lines) if '"""' in ln), None)
        if i is not None:
            j = next((k for k in range(i, n) if k > i and '"""' in lines[k] or (k == i and ln_count(lines[k]) >= 2)), None)
            hit = (i, (j if j is not None else i) + 1) if loc.lower() == "docstring" else None
    if hit is None and re.fullmatch(r"`?\w+`?", loc) and not re.fullmatch(r"\d+", loc) \
            and path.rsplit(".", 1)[-1] in ("py", "go", "json", "sh"):
        hit = find_symbol(lines, loc.strip("`"))
    if hit is None and (m := re.fullmatch(r"(C\d[a-z0-9]*)\s*(?:§\s*(\d+(?:\.\d+)*))?", loc)):
        h1 = [(i, t) for i, lv, t in headings(lines) if lv == 1 and t.startswith(m.group(1))]
        if h1:
            lo = h1[0][0]
            hi = heading_end(lines, lo, 1, n)
            inner = None if not m.group(2) else numbered_section(lines[lo:hi], m.group(2))
            hit = (lo, hi) if not m.group(2) else ((inner[0] + lo, inner[1] + lo) if inner else None)
    if hit is None and (m := re.fullmatch(r"§§?\s*(\d+(?:\.\d+)*)(?:\s+(.+))?", loc)):
        hit = numbered_section(lines, m.group(1))
        if hit is not None and m.group(2):  # "§8.1 criterion 4": a part within the section
            hit = find_sub(lines, hit[0], hit[1], m.group(2))
    if hit is None:
        hit = find_sub(lines, 0, n, loc)
    if hit is None and (m := re.search(r"`([\w.]+)`", loc)):  # "the `amend` verb"
        hit = find_symbol(lines, m.group(1))
    return hit


def locate_path(text: str, locator: str | None, path: str) -> tuple[int, int, str]:
    """A file's whole range, or what a locator names in it, narrowing link by link
    ("C2a-prime, criterion 5"). A link that finds nothing is "sub_not_found" and the range
    is what the links before it narrowed to (the whole file if the first fails)."""
    lines = text.split("\n")
    lo, hi = 0, len(lines)
    if (m := re.search(r"(?i)\blines?\s+(\d+(?:\s*[–-]\s*\d+)?(?:,\s*\d+(?:\s*[–-]\s*\d+)?)*)", locator or "")):
        nums = [int(x) for x in re.findall(r"\d+", m.group(1))]  # absolute lines, however the chain began
        return (min(nums), max(nums), "ok") if 1 <= min(nums) and max(nums) <= hi else (1, hi, "sub_not_found")
    parts = [p.strip() for p in split_top(locator or "", ",") if p.strip()]
    if len(parts) > 1 and all(re.fullmatch(r"[A-Z]\d+[a-z]?", q) for q in parts):  # siblings: D48, D59
        hits = [find_sub(lines, 0, hi, q) for q in parts]
        if all(hits):
            return min(h[0] for h in hits) + 1, max(h[1] for h in hits), "ok"
    for part in parts:
        hit = locate_step(lines[lo:hi], part, path)
        if hit is None:
            return lo + 1, hi, "sub_not_found"
        lo, hi = lo + hit[0], lo + hit[1]
    return lo + 1, hi, "ok"


def amendment_bodies(lines: list[str], pattern: str) -> list[tuple[str, str]]:
    out = []
    for i, lv, text in headings(lines):
        if lv == 2 and re.match(pattern, text):
            out.append((text, "\n".join(lines[i:heading_end(lines, i, 2, len(lines))])))
    return out


def overridden_by(text: str, doc: str, section: str | None, sub: str | None = None) -> list[str]:
    """Headings of the amendments, in the same document, that name this section: for a
    brief, the section's key, "§key" or (for a criterion) "criterion N"; for CHARTER §N,
    "§N" followed by a non-digit. A hint: over-listing is fine, missing one is not."""
    if not section:
        return []
    lines = text.split("\n")
    sec = section.strip().strip("§").strip()
    if doc == "CHARTER":
        if not re.fullmatch(r"\d+[a-z]?", sec):
            return []
        return [h for h, body in amendment_bodies(lines, r"Amendment A\d+")
                if re.search(rf"§{re.escape(sec)}(?!\d)", body)]
    if not doc.startswith("BRIEF-") or sec.lower() == "preamble" or re.match(r"Amendment\b", sec):
        return []
    keys = [sec, f"§{sec}"]
    if sub and re.search(r"criteri", sec, re.I) and re.fullmatch(r"\d+", sub.strip()):
        keys.append(f"criterion {sub.strip()}")
    heading = next((t for _, _, t in headings(lines) if key_of(t).startswith(key_of(sec))), None)
    if heading:
        keys.append(heading)
    return [h for h, body in amendment_bodies(lines, r"Amendment \d+\b") if any(k in body for k in keys)]


# ================================================================ the log

class Ctx(NamedTuple):
    """What a run reads and what it has read: jack, the book's facts and sources, the
    whole log, and the caches (dicts passed down, filled as a side effect, never global)."""
    jack: Any
    facts: dict
    idx: dict
    entries: list
    default_pin: str
    root: Path
    shows: dict
    commits: dict
    pin_logs: dict
    corpora: dict
    book: dict
    fact_re: list


def make_ctx(jack: Any, facts: dict, idx: dict, root: Path = cb.ROOT) -> Ctx:
    entries = jack.log("HEAD")
    return Ctx(jack, facts, idx, entries, facts["pins"]["jack"], root, {}, {}, {}, {}, {}, fact_phrases(facts))


def show(ctx: Ctx, commit: str, path: str) -> str | None:
    if (commit, path) not in ctx.shows:
        ctx.shows[(commit, path)] = ctx.jack.show(commit, path)
    return ctx.shows[(commit, path)]


def resolve7(ctx: Ctx, ref: str) -> str | None:
    """A commit named in the prose, resolved and cut to seven hex digits; None if jack
    has no such commit."""
    if ref not in ctx.commits:
        try:
            ctx.commits[ref] = ctx.jack.resolve(ref)[:7]
        except subprocess.CalledProcessError:
            ctx.commits[ref] = None
    return ctx.commits[ref]


def pin_log(ctx: Ctx, pin: str) -> list[dict]:
    """jack's log at a pin. The log is append-only, so it must be a prefix of the whole
    log; if it is not, nothing the sheet says about the record can be trusted."""
    if pin not in ctx.pin_logs:
        log = ctx.jack.log(pin)
        if log != ctx.entries[:len(log)]:
            raise SystemExit(f"claim_sheet: the log at {pin} is not a prefix of the log at HEAD")
        ctx.pin_logs[pin] = log
    return ctx.pin_logs[pin]


def hkt(ts: str) -> str | None:
    try:
        return (datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ") + timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def seq_numbers(group: str) -> list[tuple[int, int]]:
    """The (low, high) pairs a SEQS capture names: "3–4, 28–30" is two ranges, "7, 32" two
    single seqs."""
    return [(int(a), int(b or a)) for a, b in re.findall(r"(\d+)(?:–(\d+))?", group)]


def seq_record(ctx: Ctx, by_seq: dict, pin_len: int, n: int) -> dict:
    e = by_seq.get(n)
    if e is None:
        return {"seq": n, "ts": None, "ts_hkt": None, "type": None, "kind": None, "proposer": None,
                "key": None, "body": None, "in_log_at_pin": False}
    body = json.dumps(e["body"], separators=(",", ":"), ensure_ascii=False)
    try:
        key = cb.signer(ctx.entries, e)
    except (KeyError, ValueError, IndexError):
        key = None
    shown, cutoff = cut(body, BODY_CUT)
    return {"seq": n, "ts": e["ts"], "ts_hkt": hkt(e["ts"]), "type": e["type"],
            "kind": e["body"].get("kind") or e["body"].get("type"), "proposer": e["proposer"], "key": key,
            "body": shown + ("…" if cutoff else ""), "in_log_at_pin": n < pin_len}


def seq_records(ctx: Ctx, sentence: str, pin: str) -> list[dict]:
    """One record per seq the sentence names. A range of at most RANGE_LIST is listed in
    full; a longer one by its first, its last and a summary of what lies between."""
    by_seq = {e["seq"]: e for e in ctx.entries}
    pin_len = len(pin_log(ctx, pin))
    out, seen = [], set()

    def add(n: int) -> None:
        if n not in seen:
            seen.add(n)
            out.append(seq_record(ctx, by_seq, pin_len, n))

    for m in cb.SEQS.finditer(sentence):
        for lo, hi in seq_numbers(m.group(1)):
            if hi - lo < RANGE_LIST:
                for n in range(lo, hi + 1):
                    add(n)
            else:
                add(lo)
                inside = [by_seq[n] for n in range(lo, hi + 1) if n in by_seq]
                out.append({"range": [lo, hi],
                            "types": tally(e["type"] for e in inside),
                            "proposers": tally(e["proposer"] for e in inside)})
                add(hi)
    return out


def tally(xs) -> dict[str, int]:
    out: dict[str, int] = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return out


# ================================================================ reading a tag's target

def excerpt_of(lines: list[str], start: int | None, end: int | None) -> tuple[str, bool]:
    return ("", False) if start is None else cut("\n".join(lines[start - 1:end]), EXCERPT)


def read_doctag(ctx: Ctx, doc: str, section: str | None, sub: str | None, commit: str, raw: str) -> dict:
    path = cb.doc_path(ctx.jack, commit, doc)
    text = show(ctx, commit, path) if path else None
    base = {"raw": raw, "doc": doc, "path": path, "section": section, "sub": sub, "commit": commit}
    if text is None:
        return {**base, "start": None, "end": None, "excerpt": "", "truncated": False,
                "status": "absent_at_judged_at", "overridden_by": []}
    if section is None:
        start, end, status = 1, len(text.split("\n")), "ok"
    else:
        start, end, status = locate(text, section, sub)
    ex, trunc = excerpt_of(text.split("\n"), start, end)
    over = overridden_by(text, doc, section, sub) if status != "section_not_found" else []
    return {**base, "start": start, "end": end, "excerpt": ex, "truncated": trunc, "status": status,
            "overridden_by": over}


def book_file(ctx: Ctx, path: str) -> str | None:
    p = ctx.root / path
    try:
        return p.read_text(encoding="utf-8") if p.is_file() and ctx.root in p.resolve().parents else None
    except (OSError, UnicodeDecodeError):
        return None


def root_names(ctx: Ctx, commit: str) -> set[str]:
    if (commit, "<root>") not in ctx.shows:
        ctx.shows[(commit, "<root>")] = set(ctx.jack.ls(commit, "."))
    return ctx.shows[(commit, "<root>")]


def unread(base: dict, where: str, status: str) -> dict:
    return {**base, "where": where, "start": None, "end": None, "excerpt": "", "truncated": False, "status": status}


def read_pathtag(ctx: Ctx, path: str, locator: str | None, commit: str, raw: str) -> dict:
    """A path is tried in jack at the commit, then in this repository; a bare file name
    that names exactly one file of jack at the commit is that file. Else it is "external"
    (a file this session cannot read), or, if its first directory is one jack has, "absent
    at the commit": a path the commit does not hold."""
    base = {"raw": raw, "path": path, "locator": locator, "commit": commit}
    if path.startswith("assize:"):
        return unread(base, "external", "external")
    if path.endswith("/"):
        names = ctx.jack.ls(commit, path)
        if names:
            ex, trunc = cut("\n".join(names), EXCERPT)
            return {**base, "where": "jack", "start": 1, "end": len(names), "excerpt": ex, "truncated": trunc,
                    "status": "ok"}
        return unread(base, "jack" if path.split("/")[0] in root_names(ctx, commit) else "external",
                      "absent_at_judged_at" if path.split("/")[0] in root_names(ctx, commit) else "external")
    text, where = show(ctx, commit, path), "jack"
    if text is None:
        text, where = book_file(ctx, path), "book"
    if text is None and "/" not in path:
        same = [p for p in jack_corpus(ctx, commit) if p.rsplit("/", 1)[-1] == path]
        if len(same) > 1:
            return unread({**base, "candidates": same}, "jack", "ambiguous")
        if same:
            path, where = same[0], "jack"
            base = {**base, "path": path}
            text = show(ctx, commit, path)
    if text is None:
        known = path.split("/")[0] in root_names(ctx, commit) or ("/" not in path and path in root_names(ctx, commit))
        return unread(base, "jack" if known else "external", "absent_at_judged_at" if known else "external")
    start, end, status = locate_path(text, locator, path)
    ex, trunc = excerpt_of(text.split("\n"), start, end)
    return {**base, "where": where, "start": start, "end": end, "excerpt": ex, "truncated": trunc, "status": status}


def read_tags(ctx: Ctx, sentence: str, judged_at: str) -> tuple[list[dict], list[dict]]:
    doctags, pathtags = [], []
    for m in BRACKET.finditer(sentence):
        raw = m.group(0)
        first = tag_commit(raw)
        commit = (resolve7(ctx, first) if first else None) or judged_at
        for a, b, c in parse_tag(raw):
            if is_docname(a):
                doctags.append(read_doctag(ctx, a, b, c, commit, raw))
            else:
                pathtags.append(read_pathtag(ctx, a, c, commit, raw))
    return doctags, pathtags


# ================================================================ quotations

def jack_corpus(ctx: Ctx, commit: str) -> dict[str, NormText]:
    """Every *.md, *.py and *.go file of jack at a commit outside transcripts/evidence/,
    under cb.norm. Directories are found by listing; built once per commit."""
    if commit in ctx.corpora:
        return ctx.corpora[commit]
    out: dict[str, NormText] = {}

    def walk(names: list[str]) -> None:
        for name in names:
            if name.startswith(("transcripts/evidence", ".git/")) or name == ".git":
                continue
            suffix = name.rsplit(".", 1)[-1] if "." in name.rsplit("/", 1)[-1] else ""
            if suffix in ("md", "py", "go"):
                body = show(ctx, commit, name)
                if body is not None:
                    out[name] = norm_text(body)
            elif suffix == "" or name.rsplit("/", 1)[-1].startswith("."):
                walk([c for c in ctx.jack.ls(commit, name + "/") if c != name])

    walk(ctx.jack.ls(commit, "."))
    ctx.corpora[commit] = out
    return out


def book_corpus(ctx: Ctx) -> dict[str, NormText]:
    if "data" not in ctx.book:
        ctx.book["data"] = {f"data/{p.name}": norm_text(p.read_text(encoding="utf-8"))
                            for p in sorted((ctx.root / "data").glob("*.md"))}
    return ctx.book["data"]


def quote_pairing(block: str, m: re.Match) -> bool:
    """Whether cb.check_quotes would pair this quotation with a document tag: a DOC match
    starting within 60 characters after it, else a TAG_BEFORE in the 60 before it."""
    d = cb.DOC.search(block[m.end():m.end() + 90])
    if d and d.start() <= 60:
        return True
    return cb.TAG_BEFORE.search(block[max(0, m.start() - 60):m.start()]) is not None


def quote_records(ctx: Ctx, block: str, a: int, z: int, tags: list[dict], judged_at: str) -> list[dict]:
    named = [(t["commit"], t["path"]) for t in tags if t.get("path") and t.get("status") in ("ok", "sub_not_found")
             and t.get("where", "jack") == "jack"]
    out = []
    for m in cb.QUOTE.finditer(block):
        q = m.group(1) or m.group(2) or ""
        if len(q) < cb.MIN_QUOTE or not (a <= m.start() < z):
            continue
        in_named = []
        for commit, path in dict.fromkeys(named):
            body = show(ctx, commit, path)
            if body is not None and (off := find_chain(norm_text(body), q)) is not None:
                in_named.append(f"{commit}:{path}:{line_at(norm_text(body), off)}")
        found, status = in_named[:5], "in_named_doc"
        if not in_named:
            elsewhere = []
            for path, nt in jack_corpus(ctx, judged_at).items():
                if (off := find_chain(nt, q)) is not None:
                    elsewhere.append(f"{judged_at}:{path}:{line_at(nt, off)}")
            for path, nt in book_corpus(ctx).items():
                if (off := find_chain(nt, q)) is not None:
                    elsewhere.append(f"book:{path}:{line_at(nt, off)}")
            found, status = elsewhere[:5], ("elsewhere_only" if elsewhere else "not_found")
        out.append({"text": q, "checked": quote_pairing(block, m), "found_at": found, "status": status})
    return out


# ================================================================ numbers, lexicons, flags

MONTH = "|".join(sorted(cb.MONTHS))
WORDS = "|".join(w for w in cb.NUMBER_WORDS if w != "one")  # "one" is nearly always a pronoun
NUMBER_PATTERNS: list[tuple[str, str]] = [
    ("instant", r"\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?Z?"),
    ("instant", r"(?<![\w:.])\d{1,2}:\d\d(?::\d\d)?(?:\s?(?:Z|UTC|HKT)\b)?(?![\w:])"),
    ("date", r"\d{4}-\d\d-\d\d"),
    ("date", rf"\b\d{{1,2}}(?:st|nd|rd|th)? (?:{MONTH})\b(?:,? \d{{4}})?"),
    ("date", rf"\b(?:{MONTH}) \d{{1,2}}\b(?:,? \d{{4}})?"),
    ("date", rf"\b(?:{MONTH}) \d{{4}}\b"),
    ("section", r"§§\s?\d+[a-z]?(?:\.\d+)*(?:(?:,\s|\sand\s)\d+[a-z]?(?:\.\d+)*)*"),
    ("section", r"§\s?\d+[a-z]?(?:\.\d+)*(?:[–-]\d+)?"),
    ("section", r"\bA\d+(?:\.\d+)*(?:[–-]\d+)?\b"),
    ("section", r"(?i:\b(?:chapters?|chs?\.|items?|clauses?|rows?|criteri(?:on|a)|steps?|answers?|points?|lines?|"
                r"parts?|sections?|appendix|amendments?)\s+\d+[a-z]?(?:\.\d+)*(?:(?:–|-|,\s|\sand\s)\d+)*)"),
    ("section", r"(?<![\w])#\d+"),
    ("year", r"(?<![\w.,#/-])(?:1[6-9]|20)\d\d(?![\w,]\d)(?![\w])"),
    ("quantity", r"(?<![\w.#/-])\d+/\d+(?![\w])"),
    ("quantity", r"(?<![\w.#/-])\d{1,3}(?:,\d{3})+(?:\.\d+)?%?(?![\w])"),
    ("quantity", r"(?<![\w.#/-])\d+(?:\.\d+)?%?(?![\w])"),
    ("quantity", rf"(?i:\b(?:{WORDS})\b)"),
]


def blank_code(s: str) -> str:
    """Inline code blanked, except a provenance tag, whose instant is a figure the
    sentence states; so that a path such as PLAN-20261030.md is not a quantity."""
    def one(m: re.Match) -> str:
        return m.group(0) if cb.TAG.fullmatch(m.group(0)) else " " * len(m.group(0))
    return re.sub(r"`[^`\n]*`", one, s)


def number_spans(sentence: str) -> list[tuple[int, int, str, str]]:
    """(start, end, class, text) of each number the sentence uses, found in order of
    specificity so that a date is not also a year and a seq is not also a quantity."""
    work = blank_code(sentence)
    found: list[tuple[int, int, str, str]] = []

    def claim(a: int, z: int, cls: str) -> None:
        found.append((a, z, cls, sentence[a:z]))
        nonlocal work
        work = work[:a] + " " * (z - a) + work[z:]

    for cls, pat in NUMBER_PATTERNS:
        for m in re.finditer(pat, work):
            claim(m.start(), m.end(), cls)
        if cls == "date":  # seqs come after dates and instants, before sections
            for m in cb.SEQS.finditer(work):
                for k in re.finditer(r"\d+", m.group(1)):
                    a = m.start(1) + k.start()
                    claim(a, a + len(k.group()), "seq")
    return sorted(found)


def fact_phrases(facts: dict) -> list[tuple[str, re.Pattern]]:
    """Each phrase of each fact and count in data/facts.toml as the pattern
    cb.check_phrases builds, so that a sentence's number can be tied to the figure it prints."""
    out = []
    for kind in ("fact", "count"):
        for fid, f in facts.get(kind, {}).items():
            for ph in f.get("phrase", []):
                m = re.search(r"\{(\w+)\}", ph["text"])
                if not m:
                    continue
                before, after = ph["text"][:m.start()], ph["text"][m.end():]
                out.append((fid, re.compile(re.escape(before).replace(r"\ ", r"\s+")
                                            + f"({cb.placeholder_re(m.group(1))})"
                                            + re.escape(after).replace(r"\ ", r"\s+"))))
    return out


def number_records(sentence: str, fact_re: list[tuple[str, re.Pattern]]) -> list[dict]:
    spans = [list(s) + [None] for s in number_spans(sentence)]
    for fid, rx in fact_re:
        for hit in rx.finditer(sentence):
            a, z = hit.span(1)
            row = next((s for s in spans if s[0] < z and a < s[1]), None)
            if row is None:
                spans.append([a, z, "quantity", sentence[a:z], fid])
            elif row[4] is None:
                row[4] = fid
    return [{"text": t, "class": c, "fact": f} for _, _, c, t, f in sorted(spans, key=lambda s: s[0])]


def prose_only(s: str) -> str:
    """The sentence without bracketed tags and inline code, for the lexicons."""
    return blank_code(BRACKET.sub(lambda m: " " * len(m.group(0)), s)).replace("`", " ")


ACTOR_LEXICON = [
    ("counsel", r"(?i:\bcounsel(?:['’]s)?\b)"), ("the sovereign", r"(?i:\bthe sovereign\b)"),
    ("the owner", r"(?i:\bthe owner\b)"), ("Guy", r"\bGuy\b"), ("the builder", r"(?i:\bthe builder\b)"),
    ("the reviewer", r"(?i:\bthe reviewer\b)"), ("the clerk", r"(?i:\bthe clerk\b)"),
    ("herald", r"(?i:\bherald\b)"), ("the founder", r"(?i:\bthe founder\b)"), ("the judge", r"(?i:\bthe judge\b)"),
    ("the author", r"(?i:\bthe author\b)"), ("the claim session", r"(?i:\bthe claim session\b)"),
    ("the outside session", r"(?i:\bthe outside session\b)"),
]
DOC_LEXICON = [
    ("charter", r"(?i:\bcharter\b)"), ("SPEC", r"\bSPEC\b|(?i:\bthe specification\b)"), ("LAW", r"\bLAW\b"),
    ("runbook", r"(?i:\brunbook\b)"), ("brief", r"(?i:\b(?:the|a) brief\b)|\bBRIEF-"), ("plan", r"(?i:\bthe plan\b)"),
    ("report", r"(?i:\bthe report\b)|\bREPORT\.md\b"), ("review", r"(?i:\bthe (?:formal |cold )?(?:review|read)\b|\bcold reads?\b)"),
    ("audit", r"(?i:\bthe audit\b)"), ("ruling", r"(?i:\bthe ruling\b)"), ("notes", r"(?i:\bthe notes\b)"),
]
QUANTIFIERS = ["every", "each", "all", "only", "no", "none", "never", "always", "first", "last", "sole", "nothing", "any"]
QUANT_RE = re.compile(r"(?i:\b(?:" + "|".join(QUANTIFIERS) + r")\b)")
SOVEREIGN = {"the sovereign", "the owner", "Guy"}
ROLE_PREFIX = {"counsel": "counsel", "the builder": "builder", "the reviewer": "reviewer", "herald": "herald"}


def lexicon_hits(lexicon: list[tuple[str, str]], s: str) -> list[str]:
    return [name for name, pat in lexicon if re.search(pat, s)]


def quantifiers_of(s: str) -> list[str]:
    return list(dict.fromkeys(m.group(0).lower() for m in QUANT_RE.finditer(s)))


def tag_matches_doc(name: str, tags: list[dict]) -> bool:
    """Whether some doctag or pathtag of the row is of the named document."""
    def of(t: dict) -> bool:
        ident = (t.get("doc") or "") + " " + (t.get("path") or "")
        return {"charter": "CHARTER" in ident, "SPEC": "SPEC" in ident, "LAW": "LAW" in ident,
                "runbook": "RUNBOOK" in ident, "brief": "BRIEF" in ident,
                "plan": bool(re.search(r"PLAN|plan\.md", ident)), "report": "REPORT" in ident,
                "review": "REVIEW" in ident, "audit": "AUDIT" in ident, "ruling": "RULING" in ident,
                "notes": bool(re.search(r"NOTES|notes", ident))}.get(name, False)
    return any(of(t) for t in tags)


def sovereign_principals(entries: list[dict]) -> set[str]:
    """The principals holding the genesis key: the log's own answer to who "the sovereign" is."""
    g = next((e for e in entries if e["type"] == "genesis"), None)
    return {k["principal"] for k in g["body"].get("keys", [])} if g else set()


def actor_mismatch(actors: list[str], seqs: list[dict], sovereign: set[str]) -> bool:
    """Exactly one lexicon actor with an unambiguous mapping, exactly one seq, and an
    entry whose proposer is not that actor. The clerk, the judge, the founder and the
    book's own roles map to no proposer and are never flagged."""
    if len(actors) != 1 or len(seqs) != 1 or seqs[0].get("proposer") is None:
        return False
    who, proposer = actors[0], seqs[0]["proposer"]
    if who in SOVEREIGN:
        return proposer not in sovereign
    if who in ROLE_PREFIX:
        return not proposer.startswith(ROLE_PREFIX[who])
    return False


DMY = re.compile(rf"\b(\d{{1,2}}) ({MONTH})(?: (\d{{4}}))?\b")


def date_mismatch(sentence: str, seqs: list[dict]) -> bool:
    ds = {m.group(0) for m in DMY.finditer(sentence)}
    if len(ds) != 1 or len(seqs) != 1 or not seqs[0].get("ts"):
        return False
    m = DMY.search(sentence)
    day, month, year = int(m.group(1)), m.group(2), m.group(3)
    for ts in (seqs[0]["ts"], seqs[0]["ts_hkt"]):
        if ts:
            d = datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")
            if d.day == day and d.strftime("%B") == month and (year is None or int(year) == d.year):
                return False
    return True


def seq_numbers_in(seqs: list[dict]) -> list[int]:
    return [s["seq"] for s in seqs if "seq" in s]


def row_flags(row: dict, sentence: str, ctx: Ctx) -> list[str]:
    tags = row["doctags"] + row["pathtags"]
    flags = []
    if tags and any(not tag_matches_doc(d, tags) for d in row["docs_named"]):
        flags.append("doc_mismatch")
    if actor_mismatch(row["actors"], row["seqs"], sovereign_principals(ctx.entries)):
        flags.append("actor_mismatch")
    if date_mismatch(sentence, row["seqs"]):
        flags.append("date_mismatch")
    if any(t["status"] != "ok" for t in tags):
        flags.append("tag_unresolved")
    if any(t.get("overridden_by") for t in row["doctags"]):
        flags.append("overridden")
    if any(not s["in_log_at_pin"] for s in row["seqs"] if "seq" in s):
        flags.append("seq_after_pin")
    marks = len(row["doctags"]) + len(row["pathtags"]) + len(row["tooltags"]) + len(cb.SEQS.findall(sentence))
    if words(sentence) > 60 or marks >= 3:
        flags.append("compound")
    return flags


def cites_of(ctx: Ctx, sentence: str) -> list[str]:
    out = []
    for m in cb.CITE.finditer(cb.strip_code(sentence)):
        names = re.split(r",\s+|\s+and\s+|\s+&\s+", m.group("names").replace(" et al.", ""))
        first = re.sub(r"['’]s$", "", names[0])
        for y in re.findall(r"\d{4}", m.group("years")):
            if (cb.surname_key(first), y) in ctx.idx:
                out.append(f"{first} {y}")
    return list(dict.fromkeys(out))


# ================================================================ one row

def judged_at_of(ctx: Ctx, sentence: str, pin: str) -> str:
    """The commit the row's tags are read at: the first the sentence names that jack has,
    else the file's pin."""
    for m in COMMIT.finditer(sentence):
        if (c := resolve7(ctx, m.group(1))):
            return c
    return pin


def build_row(ctx: Ctx, rel_path: str, block: Block, i: int, pin: str) -> dict:
    a, z = block.spans[i]
    sentence = block.text[a:z]
    text_hash = hashlib.sha1(sentence.encode()).hexdigest()[:8]
    stem = Path(rel_path).stem
    judged = judged_at_of(ctx, sentence, pin)
    seqs = seq_records(ctx, sentence, pin)
    doctags, pathtags = read_tags(ctx, sentence, judged)
    quotes = quote_records(ctx, block.text, a, z, doctags + pathtags, judged)
    numbers = number_records(sentence, ctx.fact_re)
    tooltags = [m.group(0) for m in cb.TAG.finditer(sentence)]
    cites = cites_of(ctx, sentence)
    prose = prose_only(sentence)
    row = {
        "rid": f"{stem}:{block.line}:{i}:{text_hash}", "file": rel_path, "line": block.line,
        "section": block.section, "kind": block.kind, "text": sentence,
        "prev": block.text[block.spans[i - 1][0]:block.spans[i - 1][1]] if i else "",
        "next": block.text[block.spans[i + 1][0]:block.spans[i + 1][1]] if i + 1 < len(block.spans) else "",
        "pin": pin, "judged_at": judged, "seqs": seqs, "doctags": doctags, "pathtags": pathtags,
        "quotes": quotes, "tooltags": tooltags, "cites": cites, "numbers": numbers,
        "actors": lexicon_hits(ACTOR_LEXICON, prose), "docs_named": lexicon_hits(DOC_LEXICON, prose),
        "quantifiers": quantifiers_of(prose),
    }
    row["flags"] = row_flags(row, sentence, ctx)
    row["claim"] = bool(seqs or doctags or pathtags or quotes or tooltags or cites
                        or any(n["class"] != "section" for n in numbers)
                        or (block.kind != "heading" and (row["actors"] or row["docs_named"])))
    return row


def build_rows(ctx: Ctx, rel_path: str, text: str) -> tuple[list[dict], list[str]]:
    """Every row of a file, in order, and the self-check's complaints (empty if sound)."""
    blocks = parse_blocks(text)
    problems = self_check(text, blocks)
    pin_ref = cb.pin_of(text, ctx.default_pin)
    pin = resolve7(ctx, pin_ref) or pin_ref[:7]
    rows = [build_row(ctx, rel_path, b, i, pin) for b in blocks for i in range(len(b.spans))]
    return rows, problems


# ================================================================ rendering

def indented(text: str) -> str:
    body = text.replace("~~~~", "~ ~ ~ ~")
    return "~~~~\n" + body + "\n~~~~"


def render_row(row: dict) -> str:
    out = [f"### {row['rid']}", f"kind: {row['kind']}   claim: {'yes' if row['claim'] else 'no'}",
           f"section: {row['section']}", f"file: {row['file']}:{row['line']}   pin: {row['pin']}   "
           f"judged_at: {row['judged_at']}", "", *(f"> {ln}" for ln in row["text"].split("\n")), "",
           f"prev: {row['prev']}", f"next: {row['next']}"]
    for s in row["seqs"]:
        if "range" in s:
            out += ["", f"seqs {s['range'][0]}–{s['range'][1]}: types {s['types']}, proposers {s['proposers']}"]
        elif s["type"] is None:
            out += ["", f"seq {s['seq']}: not on the log"]
        else:
            out += ["", f"seq {s['seq']}: {s['ts']} (HKT {s['ts_hkt']}) {s['type']}"
                    f"{'/' + s['kind'] if s['kind'] else ''} proposer {s['proposer']} key {s['key']}"
                    f"{'' if s['in_log_at_pin'] else ' [after the pin]'}", indented(s["body"])]
    for t in row["doctags"]:
        where = f"{t['path']} §{t['section']}" + (f", {t['sub']}" if t["sub"] else "")
        out += ["", f"doctag {t['raw']} -> {where} @{t['commit']} lines {t['start']}–{t['end']}: {t['status']}"
                    + (f" (overridden by: {'; '.join(t['overridden_by'])})" if t["overridden_by"] else ""),
                indented(t["excerpt"] + (" […cut]" if t["truncated"] else ""))]
    for t in row["pathtags"]:
        out += ["", f"pathtag {t['raw']} -> {t['where']}:{t['path']}"
                    + (f", {t['locator']}" if t["locator"] else "") + f" @{t['commit']} lines {t['start']}–{t['end']}: {t['status']}",
                indented(t["excerpt"] + (" […cut]" if t["truncated"] else ""))]
    for q in row["quotes"]:
        out += ["", f"quote \"{q['text']}\": {q['status']}{' (checked)' if q['checked'] else ''}"
                    + (f" at {', '.join(q['found_at'])}" if q["found_at"] else "")]
    if row["tooltags"]:
        out += ["", "tooltags: " + "  ".join(row["tooltags"])]
    if row["cites"]:
        out += ["", "cites: " + "; ".join(row["cites"])]
    if row["numbers"]:
        out += ["", "numbers: " + "; ".join(f"{n['text']} ({n['class']}{', ' + n['fact'] if n['fact'] else ''})"
                                           for n in row["numbers"])]
    out += ["", f"flags: {', '.join(row['flags']) or 'none'}", ""]
    return "\n".join(out)


def render_sheet(rows: list[dict]) -> str:
    return "\n".join(render_row(r) for r in rows)


# ================================================================ strata (the author's key)

def best_match(text: str, olds: list[str]) -> tuple[float, str]:
    sm = difflib.SequenceMatcher(autojunk=False)
    sm.set_seq2(text)
    best, which = 0.0, ""
    for o in olds:
        sm.set_seq1(o)
        if sm.real_quick_ratio() <= best or sm.quick_ratio() <= best:
            continue
        r = sm.ratio()
        if r > best:
            best, which = r, o
    return best, which


def added_words(new: str, old: str) -> int:
    a, b = old.split(), new.split()
    ops = difflib.SequenceMatcher(autojunk=False, a=a, b=b).get_opcodes()
    return sum(j2 - j1 for tag, _, _, j1, j2 in ops if tag in ("insert", "replace"))


def stratum(text: str, olds: list[str], old_set: set[str]) -> dict:
    """"old" if the sentence under cb.norm is a sentence of the same file at the old
    commit; "edited" if the best match has ratio 0.6 or more; else "new"."""
    w, n = words(text), cb.norm(text)
    if n in old_set:
        return {"stratum": "old", "words": w, "added_words": 0}
    ratio, which = best_match(n, olds)
    if ratio >= 0.6:
        return {"stratum": "edited", "words": w, "added_words": added_words(n, which)}
    return {"stratum": "new", "words": w, "added_words": w}


def strata(rows: list[dict], old_text: str | None) -> list[dict]:
    olds = [cb.norm(s) for s in sentences_of(old_text)] if old_text is not None else []
    old_set = set(olds)
    return [{"rid": r["rid"], **stratum(r["text"], olds, old_set)} for r in rows]


def old_file(path: str, commit: str) -> str | None:
    r = subprocess.run(["git", "-C", str(cb.ROOT), "show", f"{commit}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


# ================================================================ batches

def batches(rows: list[dict], max_claims: int) -> list[list[dict]]:
    """Consecutive batches of at most max_claims claim rows, cut only between blocks (a
    block is the rows of one line). A block alone over the limit is a batch by itself.
    Blocks without a claim that precede the cut go with what follows it, so that a
    heading is not parted from its paragraph; a run of them at the end joins the last batch."""
    blocks: list[list[dict]] = []
    for r in rows:
        if blocks and blocks[-1][0]["line"] == r["line"]:
            blocks[-1].append(r)
        else:
            blocks.append([r])
    claims = lambda b: sum(r["claim"] for r in b)  # noqa: E731
    out: list[list[list[dict]]] = [[]]
    for b in blocks:
        cur = out[-1]
        if sum(claims(x) for x in cur) + claims(b) > max_claims and any(claims(x) for x in cur):
            tail = []
            while cur and not claims(cur[-1]):
                tail.insert(0, cur.pop())
            out.append(tail)
        out[-1].append(b)
    return [[r for b in batch for r in b] for batch in out if batch]


VERDICT_FIELDS = {"verdict": "", "atoms": "", "source_loc": "", "source_words": "", "note": ""}
BATCH_HEADER = ("Give one verdict for every row below whose `claim` line is yes, and for no other; the rows "
                "marked no are context. Rids are in the .rids file.\n\n")


def write_batches(rows: list[dict], stem: str, out: Path, max_claims: int) -> int:
    parts = batches(rows, max_claims)
    for k, part in enumerate(parts, 1):
        name = f"{stem}-{k:02d}"
        rids = [r["rid"] for r in part if r["claim"]]
        (out / f"{name}.sheet.md").write_text(BATCH_HEADER + render_sheet(part), encoding="utf-8")
        (out / f"{name}.rids").write_text("".join(r + "\n" for r in rids), encoding="utf-8")
        (out / f"{name}.context-rids").write_text(
            "".join(r["rid"] + "\n" for r in part if not r["claim"]), encoding="utf-8")
        (out / f"{name}.verdicts.jsonl").write_text(
            "".join(json.dumps({"rid": r, **VERDICT_FIELDS}) + "\n" for r in rids), encoding="utf-8")
    return len(parts)


# ================================================================ find

def export_dirs(exports: Path) -> list[Path]:
    return sorted(p for p in exports.iterdir() if p.is_dir())


def newest_export(exports: Path) -> Path | None:
    """The export whose log.jsonl is longest."""
    def length(p: Path) -> int:
        f = p / "log.jsonl"
        return sum(1 for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()) if f.is_file() else -1
    dirs = export_dirs(exports)
    return max(dirs, key=length, default=None) if dirs and max(map(length, dirs)) >= 0 else None


def log_entry(exports: Path, seq: int) -> dict | None:
    d = newest_export(exports)
    if d is None:
        return None
    for ln in (d / "log.jsonl").read_text(encoding="utf-8").splitlines():
        if ln.strip() and (e := json.loads(ln))["seq"] == seq:
            return e
    return None


def glob_match(rel: str, globs: list[str]) -> bool:
    return any(Path(rel).match(g) for g in globs)


def find_phrase(root: Path, phrase: str, globs: list[str], limit: int) -> list[tuple[str, int, int, list[str]]]:
    """(path, first line, last line, the matched lines) for each place the phrase occurs
    under cb.norm in a file matching a glob, skipping transcripts/evidence/."""
    target = cb.norm(phrase)
    out = []
    for p in sorted(root.rglob("*")):
        rel = str(p.relative_to(root))
        if not p.is_file() or rel.startswith("transcripts/evidence/") or not glob_match(rel, globs):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        nt, lines, start = norm_text(text), text.split("\n"), 0
        while (off := nt.joined.find(target, start)) >= 0 and len(out) < limit:
            lo = line_at(nt, off)
            hi = line_at(nt, off + max(len(target) - 1, 0))
            out.append((rel, lo, hi, lines[lo - 1:hi]))
            start = off + 1
    return out


def cmd_find(a: argparse.Namespace) -> int:
    exports = Path(a.exports)
    if a.seq is not None:
        e = log_entry(exports, a.seq)
        if e is None:
            print(f"find: seq {a.seq} is not in the newest export's log.jsonl")
            return 1
        print(json.dumps(e, indent=2, ensure_ascii=False))
        return 0
    if not a.phrase or not a.at:
        print("find: give --at COMMIT and a PHRASE, or --seq N", file=sys.stderr)
        return 2
    root = exports / a.at[:7]
    if not root.is_dir():
        print(f"find: no export {a.at[:7]} under {exports}", file=sys.stderr)
        return 2
    hits = find_phrase(root, a.phrase, [g.strip() for g in a.glob.split(",")], a.max)
    for path, lo, hi, lines in hits:
        print(f"{path}:{lo}-{hi}")
        for ln in lines:
            print(f"  {ln}")
    return 0 if hits else 1


# ================================================================ check

VERDICTS = {"SUPPORTED", "UNSUPPORTED-HERE", "STALE", "NOT-RECORD", "SOURCE-UNAVAILABLE", "CANNOT-TELL",
            "CONSISTENT-WITH-SOURCES-MD"}
WRONG = {"WHO", "DOC", "TYPE", "WHEN", "WHAT", "QUANT", "QUOTE", "STATUS", "TAG"}
NO_SOURCE = {"NOT-RECORD", "SOURCE-UNAVAILABLE"}
WINDOW = 40


def verdict_ok(v: str) -> bool:
    if v in VERDICTS:
        return True
    m = re.fullmatch(r"WRONG-(\w+(?:\+(?:WRONG-)?\w+)*)", v)
    return bool(m) and all(c in WRONG for c in re.sub(r"WRONG-", "", m.group(1)).split("+"))


def words_near(nt_lines: list[str], line: int, phrase: str) -> bool:
    lo, hi = max(0, line - 1 - WINDOW), min(len(nt_lines), line + WINDOW)
    return cb.norm(phrase) in norm_text("\n".join(nt_lines[lo:hi])).joined


def check_source(row: dict, exports: Path, book: Path, entries: dict) -> str | None:
    """None if the row's source_loc names a place that holds its source_words."""
    loc, quoted = row["source_loc"].strip(), row["source_words"].strip()
    if not loc:
        return "source_loc is empty"
    if not quoted:
        return "source_words is empty"
    if words(quoted) > WINDOW:
        return f"source_words is {words(quoted)} words, over {WINDOW}"
    if (m := re.fullmatch(r"log:(\d+)", loc)):
        e = entries.get(int(m.group(1)))
        if e is None:
            return f"log:{m.group(1)} is not in the log"
        compact = json.dumps(e, separators=(",", ":"), ensure_ascii=False)
        fields = [str(v) for v in [*e.values(), *(e.get("body") or {}).values()] if isinstance(v, (str, int))]
        squash = lambda s: re.sub(r"\s+", "", cb.norm(s))  # noqa: E731  (JSON copied with or without spaces)
        if squash(quoted) in squash(compact) or quoted in fields or cb.norm(quoted) in map(cb.norm, fields):
            return None
        return f"source_words not in log entry {m.group(1)}"
    m = re.fullmatch(r"([0-9a-f]{7}):(.+):(\d+)", loc) or re.fullmatch(r"(book):(.+):(\d+)", loc)
    if not m:
        return f"source_loc {loc!r} is not <commit7>:<path>:<line>, log:<seq> or book:<path>:<line>"
    where, path, line = m.group(1), m.group(2), int(m.group(3))
    f = (book / path) if where == "book" else (exports / where / path)
    if not f.is_file():
        return f"{loc}: no such file in the {'book' if where == 'book' else 'export'}"
    text = f.read_text(encoding="utf-8", errors="replace").split("\n")
    if not 1 <= line <= len(text):
        return f"{loc}: line {line} is outside the file ({len(text)} lines)"
    return None if words_near(text, line, quoted) else f"source_words not found within {WINDOW} lines of {loc}"


def check_verdicts(rids: list[str], verdicts: list[str], exports: Path, book: Path,
                   context: list[str] = ()) -> list[str]:
    """One message per failure, "rid: what failed". Every rid exactly once, no other; a
    valid verdict word; and, but for NOT-RECORD and SOURCE-UNAVAILABLE, a source_loc and
    source_words that check out. A verdict for a rid in `context` (a row shown for context)
    is accepted and checked like the rest; a context rid with no verdict is no failure."""
    out, seen = [], {}
    entries: dict[int, dict] = {}
    d = newest_export(exports) if exports.is_dir() else None
    if d is not None:
        for ln in (d / "log.jsonl").read_text(encoding="utf-8").splitlines():
            if ln.strip():
                e = json.loads(ln)
                entries[e["seq"]] = e
    for n, ln in enumerate(verdicts, 1):
        if not ln.strip():
            continue
        try:
            row = json.loads(ln)
        except json.JSONDecodeError as e:
            out.append(f"verdicts line {n}: not JSON ({e.msg})")
            continue
        rid = row.get("rid", f"<line {n}>")
        if rid in seen:
            out.append(f"{rid}: appears more than once")
            continue
        seen[rid] = row
        if rid not in rids and rid not in context:
            out.append(f"{rid}: not in the rids")
    for rid in [*rids, *(r for r in context if r in seen)]:
        row = seen.get(rid)
        if row is None:
            out.append(f"{rid}: no verdict")
            continue
        v = str(row.get("verdict", "")).strip()
        if not verdict_ok(v):
            out.append(f"{rid}: {v!r} is not a verdict")
        elif v not in NO_SOURCE and (msg := check_source(row, exports, book, entries)):
            out.append(f"{rid}: {msg}")
    return out


def _rid_of(line: str) -> str | None:
    try:
        return json.loads(line).get("rid")
    except (json.JSONDecodeError, AttributeError):
        return None


def cmd_check(a: argparse.Namespace) -> int:
    rids = [r.strip() for r in Path(a.rids).read_text(encoding="utf-8").splitlines() if r.strip()]
    lines = Path(a.verdicts).read_text(encoding="utf-8").splitlines()
    context = [r.strip() for r in Path(a.context_rids).read_text(encoding="utf-8").splitlines() if r.strip()] \
        if a.context_rids else []
    fails = check_verdicts(rids, lines, Path(a.exports), Path(a.book) if a.book else cb.ROOT, context)
    extra = sum(1 for ln in lines if ln.strip() and _rid_of(ln) in context and _rid_of(ln) not in rids)
    for f in fails:
        print(f)
    print(f"check: {len(rids)} rows, {extra} extra, {len(fails)} failures")
    return 1 if fails else 0


# ================================================================ sheet and batch commands

def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def prose_files_at(root: Path) -> list[Path]:
    """cb.prose_files() for any tree: the chapters and the papers, symlinks and the
    summary left out."""
    return [p for p in sorted((root / "chapters").glob("*.md")) if not p.is_symlink() and p.name != "SUMMARY.md"] \
        + sorted((root / "papers").glob("*/*.md"))


def cmd_sheet(a: argparse.Namespace) -> int:
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "key").mkdir(exist_ok=True)
    facts = tomllib.loads((cb.ROOT / "data" / "facts.toml").read_text(encoding="utf-8"))
    jack = cb.Jack(Path(a.jack).resolve())
    try:
        ctx = make_ctx(jack, facts, cb.sources_index()[0])
        root = Path(a.book).resolve() if a.book else cb.ROOT
        files = [Path(f).resolve() for f in a.files] or prose_files_at(root)
        failed = 0
        for p in files:
            name = str(p.relative_to(root))
            rows, problems = build_rows(ctx, name, p.read_text(encoding="utf-8"))
            for msg in problems:
                print(f"{name}: SELF-CHECK FAILED: {msg}", file=sys.stderr)
            failed += len(problems)
            write_jsonl(out / f"{p.stem}.rows.jsonl", rows)
            (out / f"{p.stem}.sheet.md").write_text(render_sheet(rows), encoding="utf-8")
            write_jsonl(out / "key" / f"{p.stem}.key.jsonl", strata(rows, old_file(name, a.old)))
            print(f"{name}: {len(rows)} rows, {sum(r['claim'] for r in rows)} claims")
    finally:
        jack.close()
    print(f"sheet: {len(files)} files, {failed} self-check failures")
    return 1 if failed else 0


def cmd_batch(a: argparse.Namespace) -> int:
    src, out = Path(a.rows), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stems = a.stems or sorted(p.name[:-len(".rows.jsonl")] for p in src.glob("*.rows.jsonl"))
    total = 0
    for stem in stems:
        rows = [json.loads(ln) for ln in (src / f"{stem}.rows.jsonl").read_text(encoding="utf-8").splitlines() if ln]
        n = write_batches(rows, stem, out, a.max_claims)
        total += n
        print(f"{stem}: {len(rows)} rows, {sum(r['claim'] for r in rows)} claims, {n} batches")
    print(f"batch: {len(stems)} files, {total} batches")
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet", help="one row per sentence, with its sources")
    s.add_argument("--jack", required=True, help="a clone of renavondata/jack with full history")
    s.add_argument("--out", required=True)
    s.add_argument("--old", default=OLD_COMMIT, help="this repository's commit to measure new text against")
    s.add_argument("--book", help="read the prose files from ROOT/chapters and ROOT/papers (default: this repository); "
                   "rows name files relative to ROOT")
    s.add_argument("files", nargs="*")
    s.set_defaults(fn=cmd_sheet)
    b = sub.add_parser("batch", help="cut rows into batches with verdict templates")
    b.add_argument("--rows", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--max-claims", type=int, default=60)
    b.add_argument("stems", nargs="*")
    b.set_defaults(fn=cmd_batch)
    f = sub.add_parser("find", help="a phrase or a seq in the extracted trees")
    f.add_argument("--exports", required=True)
    f.add_argument("--at")
    f.add_argument("--seq", type=int)
    f.add_argument("--glob", default="*.md,*.py,*.go,*.txt,*.yml,*.toml")
    f.add_argument("--max", type=int, default=20)
    f.add_argument("phrase", nargs="?")
    f.set_defaults(fn=cmd_find)
    c = sub.add_parser("check", help="coverage and sources of an auditor's verdicts")
    c.add_argument("--rids", required=True)
    c.add_argument("--verdicts", required=True)
    c.add_argument("--exports", required=True)
    c.add_argument("--book")
    c.add_argument("--context-rids", help="rids of context rows an auditor may also give verdicts for")
    c.set_defaults(fn=cmd_check)
    return ap


def main(argv: list[str] | None = None) -> int:
    a = parser().parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
