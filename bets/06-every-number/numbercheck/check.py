"""The script-side check: a model gives each verdict and copies the source's own words;
this confirms those words really appear in the cited source near the cited line, and flags
any verdict whose quote does not verify. Mirrors claim_sheet.py's check_source: the model
is never trusted to quote accurately; the quote is the thing a script can verify.
"""
from __future__ import annotations

import re

from .sources import Source
from .textutil import norm, norm_text, line_at, find_chain

WINDOW = 40
VERDICTS = {"right", "wrong", "needs-a-caveat", "source-not-found"}
NO_QUOTE = {"source-not-found"}


def words_near(text: str, line: int, phrase: str) -> bool:
    lines = text.split("\n")
    lo, hi = max(0, line - 1 - WINDOW), min(len(lines), line + WINDOW)
    return norm(phrase) in norm_text("\n".join(lines[lo:hi])).joined


def check_verdict(v: dict, sources: dict[str, Source]) -> str | None:
    """None if the verdict verifies; else a one-line reason it does not."""
    verdict = str(v.get("verdict", "")).strip()
    if verdict not in VERDICTS:
        return f"{verdict!r} is not a verdict"
    if verdict in NO_QUOTE:
        return None
    loc = str(v.get("source_loc", "")).strip()
    quote = str(v.get("source_words", "")).strip()
    if not quote:
        return "source_words is empty"
    if len(quote.split()) > WINDOW:
        return f"source_words is {len(quote.split())} words, over {WINDOW}"
    m = re.fullmatch(r"([\w.-]+):(\d+)", loc)
    if not m:
        return f"source_loc {loc!r} is not <source-id>:<line>"
    sid, line = m.group(1), int(m.group(2))
    if sid not in sources:
        return f"source {sid!r} is not among the loaded sources"
    text = sources[sid].text
    nlines = len(text.split("\n"))
    if not 1 <= line <= nlines:
        return f"{loc}: line {line} is outside the source ({nlines} lines)"
    if not words_near(text, line, quote):
        return f"source_words not found within {WINDOW} lines of {loc}"
    return None


def check_all(verdicts: list[dict], sources: dict[str, Source]) -> list[tuple[str, str]]:
    """(cid, reason) for every verdict whose quote does not verify."""
    out = []
    for v in verdicts:
        msg = check_verdict(v, sources)
        if msg:
            out.append((str(v.get("cid", "?")), msg))
    return out
