"""Pull every numeric claim out of a report, classify it, and set aside the numbers that
are not claims (page numbers, dates, section/figure/table labels, footnote markers,
legal citations). Number patterns and their ordering are adapted from
tools/claim_sheet.py's NUMBER_PATTERNS / number_spans.

A "numeric claim" is a figure the report asserts about the world: a count, a percentage,
a sum of money, a duration, a physical quantity. The set-aside classes are reported so
the caller can see how many of each were dropped and why.
"""
from __future__ import annotations

import bisect
import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

MONTHS = ("January|February|March|April|May|June|July|August|September|October|November|"
          "December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec")
WORDS = ("two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
         "fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|"
         "seventy|eighty|ninety|hundred|thousand|million|billion")

DURATION_UNIT = (r"hours?|hrs?|days?|weeks?|months?|years?|minutes?|mins?|seconds?|secs?|"
                 r"working days?|business days?|quarters?")
MONEY_WORD = r"million|billion|thousand|bn|m\b|k\b"
PHYS_UNIT = (r"TWh|GWh|MWh|kWh|Wh|kW|MW|GW|tCO2e?|ktCO2e?|MtCO2e?|tonnes?|kg|km|m2|m\u00b2|"
             r"ha|FTEs?|percentage points?|pp")


@dataclass
class Claim:
    cid: str
    report: str
    page: int
    line: int
    text: str          # the number as written
    unit: str          # %/\u00a3/TWh/hours ... or ""
    cls: str           # claim class, or set-aside class
    is_claim: bool
    sentence: str
    sources: list = field(default_factory=list)   # filled by sources.py
    matched: str | None = None


# ----------------------------------------------------------------- PDF -> lines

@dataclass
class Line:
    page: int
    lineno: int        # 1-based within the whole document
    text: str


def read_pdf(path: str) -> list[Line]:
    import pdfplumber
    lines: list[Line] = []
    n = 0
    with pdfplumber.open(path) as pdf:
        for pno, page in enumerate(pdf.pages, 1):
            txt = page.extract_text() or ""
            for ln in txt.split("\n"):
                n += 1
                lines.append(Line(pno, n, ln))
    return lines


def read_text_file(path: str) -> list[Line]:
    """A pre-extracted text.txt (no page info): page is set to 0, lineno is the file line."""
    lines = []
    for n, ln in enumerate(Path(path).read_text(encoding="utf-8").split("\n"), 1):
        lines.append(Line(0, n, ln))
    return lines


# ----------------------------------------------------------------- offset map

class Doc:
    """The document as one string, with a map from char offset back to (page, line)."""

    def __init__(self, lines: list[Line]):
        self.lines = lines
        parts, starts, meta, off = [], [], [], 0
        for ln in lines:
            starts.append(off)
            meta.append((ln.page, ln.lineno))
            parts.append(ln.text)
            off += len(ln.text) + 1
        self.text = "\n".join(ln.text for ln in lines)
        self.starts = starts
        self.meta = meta

    def locate(self, offset: int) -> tuple[int, int]:
        i = max(0, bisect.bisect_right(self.starts, offset) - 1)
        return self.meta[i] if self.meta else (0, 0)


# ----------------------------------------------------------------- sentences

ABBREV = re.compile(r"(?<![A-Za-z.])(?:no|nos|p|pp|vol|fig|e\.g|i\.e|cf|et al|ca|approx|"
                    r"Dr|Mr|Mrs|Ms|St|vs|incl|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)$", re.I)
SENT_END = re.compile(r"[.?!][\"'\u201d\u2019)]?\s+(?=[A-Z0-9\u00a3$\u20ac\"\u201c])")


def sentences(doc: Doc) -> list[tuple[int, int]]:
    """(start, end) char spans of sentences over the whole document text."""
    text = doc.text
    spans, start = [], 0
    for m in SENT_END.finditer(text):
        i = m.start() + 1
        if ABBREV.search(text[max(0, i - 12):i]):
            continue
        spans.append((start, i))
        start = m.end()
    spans.append((start, len(text)))
    return [(a, b) for a, b in spans if text[a:b].strip()]


# ----------------------------------------------------------------- numbers

# Ordered most-specific first so a date is not also a year, a label not a quantity.
PATTERNS: list[tuple[str, str]] = [
    ("date", r"\d{1,2}(?:st|nd|rd|th)?[/ ]\d{1,2}[/ ]\d{2,4}"),
    ("date", r"\d{4}-\d\d-\d\d"),
    ("date", rf"\b\d{{1,2}}(?:st|nd|rd|th)? (?:{MONTHS})\b(?:,? \d{{4}})?"),
    ("date", rf"\b(?:{MONTHS}) \d{{1,2}}\b(?:,? \d{{4}})?"),
    ("date", rf"\b(?:{MONTHS}),? \d{{4}}\b"),
    ("label", r"^\s{0,4}\d{1,3}\.(?=\s|$)"),  # a leading paragraph / list number ("20.")
    ("label", r"(?i)\b(?:paragraph|para|section|chapter|ch|annex|appendix|table|figure|fig|"
              r"box|footnote|phase|question|step|row|column|page|regulation|part)s?\.?\s+\d+[a-z]?(?:\.\d+)*"),
    ("label", r"\u00a7\s?\d+[a-z]?(?:\.\d+)*"),
    ("label", r"(?<![\w])#\d+"),
    ("money", r"\u00a3\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?\s?(?:" + MONEY_WORD + r")?"),
    ("money", r"\$\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?"),
    ("percent", r"\d{1,3}(?:\.\d+)?\s?%"),
    ("percent", r"\d{1,3}(?:\.\d+)?\s?per\s?cent"),
    ("percent", r"\d{1,3}(?:\.\d+)?\s?percentage points?"),
    ("duration", rf"\b\d{{1,4}}(?:\.\d+)?\s?(?:{DURATION_UNIT})\b"),
    ("physical", rf"\b\d{{1,3}}(?:,\d{{3}})*(?:\.\d+)?\s?(?:{PHYS_UNIT})\b"),
    ("year", r"(?<![\w.,#/-])(?:1[6-9]|20)\d\d(?![\w,]\d)(?![\w%])"),
    ("fraction", r"(?<![\w.#/-])\d+/\d+(?![\w])"),
    ("count", r"(?<![\w.#/\u00a3$-])\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\w%])"),
    ("count", r"(?<![\w.#/\u00a3$-])\d+(?:\.\d+)?(?![\w%])"),
    ("count", rf"(?i)\b(?:{WORDS})(?:[- ](?:{WORDS}))*\b"),
]

SETASIDE = {"date", "year", "label"}
UNIT_RE = re.compile(r"(%|per\s?cent|percentage points?|\u00a3|\$|TWh|GWh|MWh|kWh|hours?|days?|"
                     r"weeks?|months?|years?|minutes?|tonnes?|tCO2e?|FTEs?|million|billion|thousand)", re.I)


CONJ = re.compile(r"(?i)(?:\band|\bor|\bto|&|\bthan|\bbetween|\bthrough|\bvs|\bversus|\bnor|"
                  r"\bnos?|\bno\.|\bpp?|,)\s+$")
ENUM_NUM = re.compile(r"\d[\d,]*\s*(?:and|or|to|,|-|\u2013)\s+$")  # "1 and", "1, 2 and"


def is_footnote_marker(sentence: str, start: int, end: int, footnotes: set[int]) -> bool:
    """A bare small integer that matches a known footnote number, glued after a word/year/%
    with no unit following, and NOT part of an enumeration ("Phase 1 and 2") or list."""
    num = sentence[start:end].strip()
    if not re.fullmatch(r"\d{1,3}", num) or int(num) not in footnotes:
        return False
    before = sentence[max(0, start - 30):start]
    after = sentence[end:end + 25]
    # a footnote-definition line parsed as a sentence: "12 It is unlikely that ..."
    if start <= 4 and not before.strip() and re.match(r"\s+[A-Z\u00a3]", after):
        return True
    glued = bool(re.search(r"[%\w\u2019')]\s$", before))
    no_unit = not UNIT_RE.match(after.lstrip())
    counted = bool(re.match(r"\s*(?:participants|organisations|organizations|groups|respondents|"
                            r"companies|businesses|measures|plans|audits|assessors|sites|years|"
                            r"phases?|days?|hours?|weeks?|months?|TWh|GWh)", after, re.I))
    enumerated = bool(CONJ.search(before) or ENUM_NUM.search(before))
    return glued and no_unit and not counted and not enumerated


def unit_of(cls: str, text: str, after: str) -> str:
    if cls == "percent":
        return "%"
    if cls == "money":
        m = re.search(r"[\u00a3$]", text)
        sym = m.group(0) if m else ""
        w = re.search(r"(million|billion|thousand|bn)", text + " " + after, re.I)
        return (sym + (" " + w.group(1).lower() if w else "")).strip()
    if cls in ("duration", "physical"):
        m = UNIT_RE.search(text + " " + after)
        return m.group(1) if m else ""
    return ""


def number_spans(sentence: str, footnotes: set[int]) -> list[tuple[int, int, str, str, bool]]:
    """(start, end, cls, text, is_claim) for each number, specific patterns first."""
    work = list(sentence)
    found = []

    def take(a: int, z: int, cls: str, is_claim: bool):
        found.append((a, z, cls, sentence[a:z], is_claim))
        for i in range(a, z):
            work[i] = " "

    joined = sentence
    for cls, pat in PATTERNS:
        for m in re.finditer(pat, "".join(work)):
            a, z = m.start(), m.end()
            if cls == "count" and is_footnote_marker(joined, a, z, footnotes):
                take(a, z, "footnote", False)
            else:
                take(a, z, cls, cls not in SETASIDE)
    return sorted(found)


# ----------------------------------------------------------------- footnotes

def footnote_defs(doc: Doc) -> dict[int, str]:
    """Map footnote number -> its citation text. A definition is a line that is a bare
    integer whose following non-empty line looks like a reference (an author/date or a
    title in quotes)."""
    defs: dict[int, str] = {}
    lines = doc.lines
    AUTHOR = re.compile(r"^\s*(BEIS|DESNZ|DECC|ICF|IFF|ONS|HMRC|NAO|Ofgem|Environment Agency|"
                        r"[A-Z][a-z]+ et al|[A-Z][A-Za-z]+ \(\d{4}\))")
    def looks_ref(body: str) -> bool:
        return bool(AUTHOR.match(body) or re.search(r"[\u2018\u2019'\u201c\u201d\"].{6,}", body)
                    or "(20" in body or "(19" in body or "http" in body
                    or re.search(r"(?i)regulations|scheme|evaluation|review|assessment|act \d", body))

    for i, ln in enumerate(lines):
        # standalone: a bare integer line, reference on the next non-empty line.
        m = re.fullmatch(r"\s*(\d{1,3})\s*", ln.text)
        if m:
            j = i + 1
            while j < len(lines) and not lines[j].text.strip():
                j += 1
            if j < len(lines) and looks_ref(lines[j].text.strip()):
                defs[int(m.group(1))] = lines[j].text.strip()
            continue
        # inline: "N Some reference title ..." (number, space, no dot, reference text).
        m = re.match(r"^\s{0,4}(\d{1,3}) ([A-Z\u00a3].{8,})$", ln.text)
        if m and looks_ref(m.group(2)):
            defs.setdefault(int(m.group(1)), m.group(2).strip())
    return defs


# ----------------------------------------------------------------- top level

def extract(report_name: str, lines: list[Line]) -> tuple[list[Claim], dict[int, str]]:
    doc = Doc(lines)
    fdefs = footnote_defs(doc)
    fnums = set(fdefs)
    claims: list[Claim] = []
    for a, b in sentences(doc):
        sent = doc.text[a:b]
        clean = re.sub(r"\s+", " ", sent).strip()
        for s, e, cls, txt, is_claim in number_spans(sent, fnums):
            page, line = doc.locate(a + s)
            unit = unit_of(cls, txt, sent[e:e + 20]) if is_claim else ""
            h = hashlib.sha1(f"{report_name}:{page}:{line}:{txt}:{s}".encode()).hexdigest()[:8]
            claims.append(Claim(
                cid=f"{report_name}:{page}:{line}:{h}", report=report_name, page=page, line=line,
                text=txt.strip(), unit=unit, cls=cls, is_claim=is_claim, sentence=clean))
    return claims, fdefs
