"""numbercheck -- check every number in a report against the sources it cites.

  python -m numbercheck REPORT.pdf --sources DIR --out verdicts.jsonl
        extract numeric claims, match each to a cited source, pull candidate supporting
        lines, and write: claims.jsonl, a claim sheet (.sheet.md) for a model to verdict,
        and a verdicts template (--out). REPORT may be a .pdf or a pre-extracted .txt.

  python -m numbercheck check --verdicts V.jsonl --sources DIR
        verify every verdict's quoted source words appear at the cited location; flag any
        that do not (the script-side check, like claim_sheet.py's `check`).

  python -m numbercheck report --claims claims.jsonl --verdicts V.jsonl --out report.md
        render the human-readable report: every number, the source words beside it, verdict.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from . import extract as X
from . import sources as S
from .check import check_all, VERDICTS


def _report_name(path: str) -> str:
    p = Path(path)
    return p.parent.name if p.name in ("text.txt",) else p.stem


def _lines(path: str) -> list[X.Line]:
    return X.read_text_file(path) if path.endswith(".txt") else X.read_pdf(path)


def cmd_sheet(a: argparse.Namespace) -> int:
    name = a.report_name or _report_name(a.report)
    claims, fdefs = X.extract(name, _lines(a.report))
    srcs = S.load_sources(a.sources)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    # footnote markers flagged per sentence, so a claim knows which footnotes attach to it.
    fn_by_sent: dict[str, list[int]] = {}
    for c in claims:
        if c.cls == "footnote" and c.text.strip().isdigit():
            fn_by_sent.setdefault(c.sentence, []).append(int(c.text.strip()))

    rows = []
    for c in claims:
        if c.is_claim:
            cues, matched = S.claim_sources(c, c.sentence, fn_by_sent.get(c.sentence, []),
                                            fdefs, name, srcs)
            c.sources, c.matched = cues, matched
        rows.append(c)

    # claims.jsonl (everything, incl. set-aside).
    claims_path = out.with_suffix(".claims.jsonl")
    with claims_path.open("w", encoding="utf-8") as f:
        for c in rows:
            f.write(json.dumps({
                "cid": c.cid, "page": c.page, "line": c.line, "number": c.text, "unit": c.unit,
                "class": c.cls, "is_claim": c.is_claim, "matched_source": c.matched,
                "source_cues": c.sources, "sentence": c.sentence}, ensure_ascii=False) + "\n")

    # the sheet a model reads. Two tiers so a table-dense report stays affordable:
    #  - cross-document claims (matched to another document): full candidate excerpts;
    #  - internal-consistency claims (matched to this report): one compact line, since the
    #    supporting sibling figures are already in the sentence (an arithmetic check).
    sheet, internal, tmpl = [], [], []
    sourced = [c for c in rows if c.is_claim and c.matched]
    for c in sourced:
        tmpl.append({"cid": c.cid, "verdict": "", "source": c.matched,
                     "source_loc": "", "source_words": "", "reason": ""})
        if c.matched == name:
            internal.append(f"- {c.cid}  {c.text} {c.unit} ({c.cls}): {c.sentence[:200]}")
            continue
        src = srcs[c.matched]
        extra = [t for t in re.findall(r"\d[\d,]*%?", c.sentence) if t != c.text][:4]
        cands = S.candidate_lines(src, c.text, extra)
        sheet.append(f"### {c.cid}\nclass: {c.cls}  number: {c.text} {c.unit}\n"
                     f"sentence: {c.sentence[:400]}\nsource: {c.matched}\ncues: {'; '.join(c.sources)}\n"
                     "candidate source lines:\n"
                     + ("\n".join(f"  {c.matched}:{i}: {ln}" for i, ln in cands) or "  (none found)")
                     + "\n")
    body = ("# Cross-document claims (model: verdict against the cited source)\n\n"
            + "\n".join(sheet)
            + "\n\n# Internal-consistency claims (arithmetic / same-report check)\n\n"
            + "\n".join(internal) + "\n")
    out.with_suffix(".sheet.md").write_text(body, encoding="utf-8")
    out.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tmpl), encoding="utf-8")

    n_claim = sum(c.is_claim for c in rows)
    aside = {}
    for c in rows:
        if not c.is_claim:
            aside[c.cls] = aside.get(c.cls, 0) + 1
    byclass = {}
    for c in rows:
        if c.is_claim:
            byclass[c.cls] = byclass.get(c.cls, 0) + 1
    print(f"{name}: {len(rows)} numbers; {n_claim} numeric claims {byclass}; "
          f"set aside {sum(aside.values())} {aside}; {len(sourced)} claims got a source")
    print(f"wrote {claims_path}, {out.with_suffix('.sheet.md')}, {out} (template)")
    return 0


def cmd_check(a: argparse.Namespace) -> int:
    srcs = S.load_sources(a.sources)
    verdicts = [json.loads(ln) for ln in Path(a.verdicts).read_text(encoding="utf-8").splitlines() if ln.strip()]
    fails = check_all(verdicts, srcs)
    for cid, msg in fails:
        print(f"FAIL {cid}: {msg}")
    tally = {}
    for v in verdicts:
        tally[v.get("verdict", "?")] = tally.get(v.get("verdict", "?"), 0) + 1
    verified = len(verdicts) - len(fails)
    print(f"check: {len(verdicts)} verdicts {tally}; {verified} verify, {len(fails)} flagged")
    return 1 if fails else 0


def cmd_report(a: argparse.Namespace) -> int:
    claims = {json.loads(ln)["cid"]: json.loads(ln)
              for ln in Path(a.claims).read_text(encoding="utf-8").splitlines() if ln.strip()}
    verdicts = {v["cid"]: v for v in
                (json.loads(ln) for ln in Path(a.verdicts).read_text(encoding="utf-8").splitlines() if ln.strip())}
    srcs = S.load_sources(a.sources) if a.sources else {}
    fails = dict(check_all(list(verdicts.values()), srcs)) if srcs else {}
    out = ["# Number check: human-readable report", ""]
    for cid, c in claims.items():
        if not c["is_claim"]:
            continue
        v = verdicts.get(cid)
        verdict = v["verdict"] if v else ("(unsourced)" if not c["matched_source"] else "(no verdict)")
        flag = "  [QUOTE UNVERIFIED]" if cid in fails else ""
        out.append(f"## {c['number']} {c['unit']}  -- {verdict}{flag}")
        out.append(f"- claim: {c['sentence']}")
        out.append(f"- at: {cid}")
        if v and v.get("source_words"):
            out.append(f"- source ({v.get('source_loc','')}): \u201c{v['source_words']}\u201d")
        if v and v.get("reason"):
            out.append(f"- reason: {v['reason']}")
        out.append("")
    Path(a.out).write_text("\n".join(out), encoding="utf-8")
    print(f"report: {Path(a.out)} ({sum(c['is_claim'] for c in claims.values())} claims, "
          f"{len(verdicts)} verdicts, {len(fails)} quotes unverified)")
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in ("sheet", "check", "report", "-h", "--help"):
        argv.insert(0, "sheet")
    ap = argparse.ArgumentParser(prog="numbercheck", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet", help="extract claims and match sources")
    s.add_argument("report")
    s.add_argument("--sources", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--report-name")
    s.set_defaults(fn=cmd_sheet)
    c = sub.add_parser("check", help="verify verdict quotes")
    c.add_argument("--verdicts", required=True)
    c.add_argument("--sources", required=True)
    c.set_defaults(fn=cmd_check)
    r = sub.add_parser("report", help="render the human report")
    r.add_argument("--claims", required=True)
    r.add_argument("--verdicts", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--sources")
    r.set_defaults(fn=cmd_report)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
