"""Text normalisation and verbatim-quote location.

Ported from tools/claim_sheet.py (norm_text / find_chain / line_at): a source quotation
is "verbatim" if, with smart quotes, emphasis marks and runs of whitespace flattened, all
its parts occur in order within the source. The quote may split at "..." / "[...]"; an
initial capital may be raised or lowered to fit. This lets a script confirm that a
model's quoted source words really do appear at the line it cited.
"""
from __future__ import annotations

import bisect
import re
from typing import NamedTuple


def norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2013", "-").replace("\u2014", "-")
    s = re.sub(r"[*_`]", "", s)
    return re.sub(r"\s+", " ", s).strip()


class NormText(NamedTuple):
    joined: str
    starts: tuple[int, ...]
    linenos: tuple[int, ...]


def norm_text(text: str) -> NormText:
    parts, starts, linenos, off = [], [], [], 0
    for i, line in enumerate(text.split("\n"), 1):
        n = norm(line)
        if n:
            starts.append(off)
            linenos.append(i)
            parts.append(n)
            off += len(n) + 1
    return NormText(" ".join(parts), tuple(starts), tuple(linenos))


def line_at(nt: NormText, offset: int) -> int:
    return nt.linenos[max(0, bisect.bisect_right(nt.starts, offset) - 1)] if nt.linenos else 1


def find_chain(nt: NormText, quote: str, start: int = 0) -> int | None:
    """Offset of a quotation's first part if all its parts occur in order from `start`."""
    parts = [norm(x) for x in re.split(r"\u2026|\.\.\.|\[[^\]]*\]", quote) if norm(x)]
    if not parts:
        return None
    pos, first = start, None
    for part in parts:
        i = nt.joined.find(part, pos)
        if i < 0 and part:
            i = nt.joined.find(part[0].swapcase() + part[1:], pos)
        if i < 0:
            return None
        first = i if first is None else first
        pos = i + len(part)
    return first


def quote_in(text: str, quote: str) -> int | None:
    """Line number (1-based) at which `quote` occurs verbatim in `text`, or None."""
    nt = norm_text(text)
    off = find_chain(nt, quote)
    return None if off is None else line_at(nt, off)
