"""Decide whether a numeric claim cites or implies a source, match it to one of the
downloaded source documents, and pull candidate supporting lines out of that source.

A source cue is one of: a footnote marker whose definition names a known report; a report
named in the sentence ("BEIS (2020)", "the Post Implementation Review"); "the survey" /
"business survey"; a table/figure in the same report; or sibling figures stated in the
same sentence (an internal / arithmetic check, source = the report itself).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from . import extract as X
from .textutil import norm, norm_text, line_at

# id -> keywords that identify this document when it is cited by title/author.
ALIASES = {
    "beis-2020-phase2": ["research on energy audits", "phase 2 report", "esos: phase 2",
                         "beis (2020)"],
    "esos-pir-2025": ["post implementation review", "post-implementation review", "desnz (2025)",
                      "pir of the esos", "the pir"],
    "esos-business-survey": ["business survey", "the survey"],
    "esos-phase3": ["interim evaluation", "this evaluation", "phase 3 interim"],
}


@dataclass
class Source:
    sid: str
    text: str
    nt: object            # NormText
    keywords: list[str]


def load_sources(sources_dir: str) -> dict[str, Source]:
    out: dict[str, Source] = {}
    for sub in sorted(Path(sources_dir).iterdir()):
        if not sub.is_dir():
            continue
        tf = sub / "text.txt"
        if tf.is_file():
            text = tf.read_text(encoding="utf-8")
        else:
            pdfs = list(sub.glob("*.pdf"))
            if not pdfs:
                continue
            text = "\n".join(l.text for l in X.read_pdf(str(pdfs[0])))
        kw = ALIASES.get(sub.name, []) + [sub.name.replace("-", " ")]
        out[sub.name] = Source(sub.name, text, norm_text(text), kw)
    return out


def match_source_by_title(cue_text: str, sources: dict[str, Source]) -> str | None:
    low = norm(cue_text).lower()
    best, score = None, 0
    for sid, src in sources.items():
        s = sum(1 for k in src.keywords if k in low)
        if s > score:
            best, score = sid, s
    return best if score else None


def claim_sources(claim: X.Claim, sentence: str, fn_markers: list[int], fdefs: dict[int, str],
                  self_id: str, sources: dict[str, Source]) -> tuple[list[str], str | None]:
    """(human cues, matched source id). The matched id is the most likely source document.
    fn_markers are the footnote numbers the extractor flagged in this claim's sentence
    (so "Phase 1" is a label, not footnote 1)."""
    cues: list[str] = []
    matched: str | None = None
    low = sentence.lower()

    # 1. footnote markers attached to this sentence.
    for n in fn_markers:
        if n in fdefs:
            cite = fdefs[n]
            cues.append(f"footnote {n}: {cite[:90]}")
            sid = match_source_by_title(cite, sources)
            if sid and sid != self_id:
                matched = matched or sid

    # 2. report named in the sentence by title/author.
    for sid, src in sources.items():
        if sid == self_id:
            continue
        if any(k in low for k in src.keywords if len(k) > 6):
            cues.append(f"names {sid}")
            matched = matched or sid

    # 3. survey / inline.
    if re.search(r"\bsurvey\b", low) and "esos-business-survey" in sources:
        cues.append("mentions the survey")
        matched = matched or ("esos-business-survey" if "esos-business-survey" != self_id else None)

    # 4. table/figure in the same report, or sibling figures in the same sentence.
    if re.search(r"(?i)\b(table|figure|annex)\s+\d", sentence):
        cues.append("refers to a table/figure in this report")
        matched = matched or self_id
    others = [t for t in re.findall(r"\d[\d,]*%?", sentence) if t != claim.text]
    if not matched and others:
        cues.append("sibling figures stated in the same sentence (internal check)")
        matched = self_id

    return cues, matched


def candidate_lines(src: Source, number: str, extra: list[str] = (), cap: int = 3) -> list[tuple[int, str]]:
    """Lines of the source that contain the claim's number verbatim (with its %/unit if it
    has one), 1-based, best first. Kept tight so the model's sheet does not balloon: an
    exact token match, ranked by how many sibling tokens also appear on the line."""
    lines = src.text.split("\n")
    num = number.strip()
    # exact-token matcher: the number as written and (for integers) its comma/plain variant.
    variants = {num}
    if "," in num:
        variants.add(num.replace(",", ""))
    elif re.fullmatch(r"\d{4,}", num):
        variants.add(f"{int(num):,}")
    pats = [re.compile(r"(?<![\d.])" + re.escape(v) + (r"" if v.endswith("%") else r"(?![\d])")) for v in variants]
    hits = []
    for i, ln in enumerate(lines, 1):
        if any(p.search(ln) for p in pats):
            score = sum(1 for x in extra if x and x.lower() in ln.lower())
            hits.append((score, i, ln.strip()[:160]))
    hits.sort(key=lambda t: (-t[0], t[1]))
    out, seen = [], set()
    for _, i, ln in hits:
        if ln not in seen:
            seen.add(ln)
            out.append((i, ln))
        if len(out) >= cap:
            break
    return out
