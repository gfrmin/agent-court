"""Tests for tools/claim_sheet.py (no jack clone, no git, no network).

Run from the repository root: python3 -B -m unittest tools/test_claim_sheet.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_book as cb  # noqa: E402
import claim_sheet as cs  # noqa: E402

SPEC = """# SPEC — the record and the checker

## 9a. The differential

Body of nine-a.

## 10. Outside the checker (informative)

Intro paragraph of section ten.

12. **push_during_amendment** — a `push` entry
    that runs over two lines.
13. **amend_untransmuted** — an `amend`
14. **decision_by_other** — a `decision`
15. **promote_unmet** — a `decision` of kind `promote`
    whose evaluator is not met.

## 11. Vectors

Vectors.
"""

CHARTER = """# A small core that governs — charter

## 2. Four maxims

Maxims.

## Amendment A2: the opening of C1 (18 October 2026)

Preamble of the second amendment.

1. **Primary rules.** One.
2. **Timestamps.** Two.
3. Three.
4. **Briefs.** A layer's brief may pre-state criteria.
   They bind that layer only.
5. Five.

## Amendment A3: the ledger before the clerk (25 October 2026)

Overrides §2 as to the ledger.

1. **Ledger.** First.
"""

BRIEF = """# BRIEF-C2b — the election (draft v6)

Preamble text before any section.

## Precondition

The precondition text.

## Scope
- **The entrants (arms).** A fixed roster of three.
- **The draw.** The arm is drawn
  by the weights, (i) first, (ii) second, (iii) third.
- **Rounds.** One round per window.

## Pre-stated criteria for C2b

1. First criterion.
2. Second criterion.

## Amendment 10 (10 November, counsel-3; no live round in C2b)

- **The finding.** Criterion 7 cannot be held as the brief stands.
- **His decision.** B.

**The clauses.**
1. **Criterion 7** reads: "built and not run".
2. **Criterion 4** reads: "green".

**Why clauses 1–4.** Because §Precondition no longer holds.
"""


def rows_of(text):
    return [b.text[a:z] for b in cs.parse_blocks(text) for a, z in b.spans]


class SplitTests(unittest.TestCase):
    def test_abbreviation_does_not_split(self):
        rows = rows_of("The evaluator is in app. A §A.15 of the book. Next sentence follows.")
        self.assertEqual(rows, ["The evaluator is in app. A §A.15 of the book.", "Next sentence follows."])

    def test_single_initial_and_ch(self):
        self.assertEqual(len(rows_of("See Ch. 5 for the loop and J. Smith for the rest. Then stop.")), 2)

    def test_decimal_does_not_split(self):
        rows = rows_of("The score was 0.593 at the exit. It then fell.")
        self.assertEqual(rows, ["The score was 0.593 at the exit.", "It then fell."])

    def test_tag_after_full_stop_belongs_to_the_sentence_before(self):
        rows = rows_of("The window ended unmet. [CHARTER A5.1; seq 50] The next one opened.")
        self.assertEqual(rows, ["The window ended unmet. [CHARTER A5.1; seq 50]", "The next one opened."])

    def test_quotation_holding_a_full_stop(self):
        rows = rows_of('The charter says "Windows are committed. They do not move". [CHARTER §6] Then it ends.')
        self.assertEqual(rows, ['The charter says "Windows are committed. They do not move". [CHARTER §6]',
                                "Then it ends."])
        # a stop inside the closing mark is masked with the quotation: under-splitting, as the brief prefers
        self.assertEqual(len(rows_of('It says "Windows are committed. They do not move." Then it ends.')), 1)

    def test_parenthesis_holding_a_full_stop(self):
        rows = rows_of("The rule holds (it was added later. See the log) in every case. Next.")
        self.assertEqual(rows, ["The rule holds (it was added later. See the log) in every case.", "Next."])

    def test_code_holding_a_full_stop(self):
        self.assertEqual(len(rows_of("It runs `a. B` once. Then stops.")), 2)

    def test_list_item_is_split_and_keeps_its_marker(self):
        rows = rows_of("- **Rounds.** One round per window. A second one follows.\n1. First thing. Second thing.")
        self.assertEqual(rows, ["- **Rounds.** One round per window.", "A second one follows.",
                                "1. First thing.", "Second thing."])

    def test_lead_in_is_not_a_sentence(self):
        self.assertEqual(rows_of("**The draw.** The arm is drawn by weight."), ["**The draw.** The arm is drawn by weight."])

    def test_table_row_and_draft_note_kept_whole(self):
        text = "| a. B | c. D |\n|---|---|\n*Draft note. Draft 1, the author session. Nothing is split here.*\n"
        blocks = cs.parse_blocks(text)
        self.assertEqual([b.kind for b in blocks], ["table-row", "table-row", "draft-note"])
        self.assertEqual([len(b.spans) for b in blocks], [1, 1, 1])

    def test_heading_one_row_and_section_tracking(self):
        blocks = cs.parse_blocks("# Title\n\nSome words. More words.\n\n## Next part\n\nUnder it.\n")
        self.assertEqual([(b.kind, b.section) for b in blocks],
                         [("heading", "Title"), ("prose", "Title"), ("heading", "Next part"), ("prose", "Next part")])

    def test_round_trip_and_self_check(self):
        text = ("# H\n\nOne claim [SPEC §10.1] here. Two says \"a quotation of some length. Inside.\" [CHARTER §3] ok. "
                "Three: seqs 7, 32 and `status.py --as-of 2026-11-03T00:00:00Z @87d9199`.\n\n"
                "- an item. Another sentence.\n")
        blocks = cs.parse_blocks(text)
        for b in blocks:
            self.assertEqual(cs.rejoin(b.text, b.spans), b.text)
        self.assertEqual(cs.self_check(text, blocks), [])

    def test_self_check_fails_on_a_cut_tag(self):
        text = "A claim [SPEC §10. 1] here.\n"
        blocks = [cs.Block(1, text.rstrip("\n"), "prose", "", ((0, 17), (18, 26)))]
        self.assertNotEqual(cs.self_check(text, blocks), [])


class ParseTagTests(unittest.TestCase):
    def test_document_and_section(self):
        self.assertEqual(cs.parse_tag("[SPEC §8]"), [("SPEC", "8", None)])
        self.assertEqual(cs.parse_tag("CHARTER §1"), [("CHARTER", "1", None)])

    def test_two_references_in_one_bracket(self):
        self.assertEqual(cs.parse_tag("[BRIEF-C2b, preamble; SPEC §5]"),
                         [("BRIEF-C2b", "preamble", None), ("SPEC", "5", None)])

    def test_several_sections(self):
        self.assertEqual(cs.parse_tag("[SPEC §§4, 5, 9]"), [("SPEC", "4", None), ("SPEC", "5", None), ("SPEC", "9", None)])
        self.assertEqual(cs.parse_tag("[SPEC §4, §7]"), [("SPEC", "4", None), ("SPEC", "7", None)])

    def test_clause_range(self):
        self.assertEqual(cs.parse_tag("[SPEC §10.12–13]"), [("SPEC", "10", "12–13")])

    def test_amendment_clause_in_both_forms(self):
        self.assertEqual(cs.parse_tag("[CHARTER A6.3]"), [("CHARTER", "A6", "3")])
        self.assertEqual(cs.parse_tag("[A2.4]"), [("CHARTER", "A2", "4")])
        self.assertEqual(cs.parse_tag("[A5.1–2]"), [("CHARTER", "A5", "1–2")])
        self.assertEqual(cs.parse_tag("[A3.4, A4.5, A5.3, A6.3]"),
                         [("CHARTER", "A3", "4"), ("CHARTER", "A4", "5"), ("CHARTER", "A5", "3"), ("CHARTER", "A6", "3")])

    def test_seq_beside_a_document_is_not_a_document_tag(self):
        self.assertEqual(cs.parse_tag("[CHARTER A6.3; seq 7132]"), [("CHARTER", "A6", "3")])
        self.assertEqual(cs.parse_tag("[seq 201]"), [])
        self.assertEqual(cs.parse_tag("[log@4f1a9ea]"), [])
        self.assertEqual(cs.parse_tag("[log@4f1a9ea: forecasts by type]"), [])

    def test_brief_forms(self):
        self.assertEqual(cs.parse_tag("[BRIEF-C2b §The draw]"), [("BRIEF-C2b", "The draw", None)])
        self.assertEqual(cs.parse_tag("[BRIEF-C2b, the round's gain]"), [("BRIEF-C2b", "the round's gain", None)])
        self.assertEqual(cs.parse_tag("[BRIEF-C2b Amendment 10, clause 1]"), [("BRIEF-C2b", "Amendment 10", "clause 1")])
        self.assertEqual(cs.parse_tag("[BRIEF-C2b Amendment 10, *The finding*]"),
                         [("BRIEF-C2b", "Amendment 10", "*The finding*")])
        self.assertEqual(cs.parse_tag("[BRIEF-C2a §Scope, the entrants]"), [("BRIEF-C2a", "Scope", "the entrants")])
        self.assertEqual(cs.parse_tag("[BRIEF-C2a-3 §Pre-stated criteria]"), [("BRIEF-C2a-3", "Pre-stated criteria", None)])
        self.assertEqual(cs.parse_tag("[BRIEF-C2b v6, with its Amendments 1 to 13]"), [("BRIEF-C2b", None, None)])

    def test_paths(self):
        self.assertEqual(cs.parse_tag("[`transcripts/REVIEW-C2a-v1.md`, F3]"), [("transcripts/REVIEW-C2a-v1.md", None, "F3")])
        self.assertEqual(cs.parse_tag("[`transcripts/PLAN-20261030.md`]"), [("transcripts/PLAN-20261030.md", None, None)])
        self.assertEqual(cs.parse_tag("[`transcripts/COUNSEL-OPEN.md`, items 21–22]"),
                         [("transcripts/COUNSEL-OPEN.md", None, "items 21–22")])
        self.assertEqual(cs.parse_tag("[REPORT.md §8.4, as transcript]"), [("REPORT.md", None, "§8.4")])
        self.assertEqual(cs.parse_tag("[REPORT.md, C1a §4.4, as transcript]"), [("REPORT.md", None, "C1a §4.4")])
        self.assertEqual(cs.parse_tag("[assize `REPORT.md`, L2 line]"), [("assize:REPORT.md", None, "L2 line")])

    def test_path_with_commit_qualifiers(self):
        raw = "[`kernel2/NOTES.md` at jack `a6f36b4`, which lists its sources, and at `12fc4ee`, `8fcd821` and `432e385`]"
        self.assertEqual(cs.parse_tag(raw), [("kernel2/NOTES.md", None, None)])
        self.assertEqual(cs.tag_commit(raw), "a6f36b4")
        self.assertEqual(cs.tag_commit("[`x/y.md` @523e7da]"), "523e7da")
        self.assertEqual(cs.tag_commit("[SPEC §5]"), None)

    def test_path_with_symbol_and_section_locator(self):
        self.assertEqual(cs.parse_tag("[`kernel/check.py:check_entry`]"), [("kernel/check.py", None, "check_entry")])
        self.assertEqual(cs.parse_tag("[`wald-charter/HANDOFF.md` §1]"), [("wald-charter/HANDOFF.md", None, "§1")])
        self.assertEqual(cs.parse_tag("[`a/b.py`, `c/d.py`]"), [("a/b.py", None, None), ("c/d.py", None, None)])

    def test_tool_tag_and_prose_give_nothing(self):
        self.assertEqual(cs.parse_tag("[`status.py --subject C2a --as-of 2026-11-03T04:34:00Z @6b800e14`]"), [])
        self.assertEqual(cs.parse_tag("[chapter 6 §6.4]"), [])


class LocateTests(unittest.TestCase):
    def lines(self, text, hit):
        start, end, status = hit
        return (status, text.split("\n")[start - 1:end] if start else None)

    def test_section_by_number_and_item(self):
        status, got = self.lines(SPEC, cs.locate(SPEC, "10", "15"))
        self.assertEqual(status, "ok")
        self.assertIn("promote_unmet", got[0])
        self.assertIn("evaluator is not met", got[-1])
        self.assertEqual(len(got), 2)

    def test_item_range(self):
        status, got = self.lines(SPEC, cs.locate(SPEC, "10", "12–13"))
        text = "\n".join(got)
        self.assertEqual(status, "ok")
        self.assertIn("push_during_amendment", text)
        self.assertIn("amend_untransmuted", text)
        self.assertNotIn("decision_by_other", text)

    def test_section_9a_and_whole_section(self):
        status, got = self.lines(SPEC, cs.locate(SPEC, "9a"))
        self.assertEqual(status, "ok")
        self.assertIn("Body of nine-a.", got)
        self.assertNotIn("Intro paragraph of section ten.", got)

    def test_charter_amendment_clause(self):
        status, got = self.lines(CHARTER, cs.locate(CHARTER, "A2", "4"))
        self.assertEqual(status, "ok")
        self.assertEqual(got[0].split()[0], "4.")
        self.assertIn("They bind that layer only.", got[-1])
        self.assertEqual(len(got), 2)

    def test_amendment_preamble(self):
        status, got = self.lines(CHARTER, cs.locate(CHARTER, "A2", "preamble"))
        self.assertEqual(status, "ok")
        self.assertIn("Preamble of the second amendment.", got)
        self.assertNotIn("1. **Primary rules.** One.", got)

    def test_brief_bold_lead_in_under_scope(self):
        status, got = self.lines(BRIEF, cs.locate(BRIEF, "Scope", "The draw"))
        self.assertEqual(status, "ok")
        self.assertEqual(len(got), 2)
        self.assertTrue(got[0].startswith("- **The draw.**"))

    def test_brief_lead_in_as_section(self):
        status, got = self.lines(BRIEF, cs.locate(BRIEF, "the draw"))
        self.assertEqual(status, "ok")
        self.assertTrue(got[0].startswith("- **The draw.**"))

    def test_roman_range(self):
        status, got = self.lines(BRIEF, cs.locate(BRIEF, "The draw", "(i)–(iii)"))
        self.assertEqual(status, "ok")
        self.assertIn("(iii) third", "\n".join(got))

    def test_amendment_clause_and_italic_lead_in(self):
        status, got = self.lines(BRIEF, cs.locate(BRIEF, "Amendment 10", "clause 1"))
        self.assertEqual(status, "ok")
        self.assertIn("**Criterion 7** reads", got[0])
        self.assertEqual(len(got), 1)
        status, got = self.lines(BRIEF, cs.locate(BRIEF, "Amendment 10", "*The finding*"))
        self.assertEqual(status, "ok")
        self.assertIn("Criterion 7 cannot be held", got[0])

    def test_preamble(self):
        status, got = self.lines(BRIEF, cs.locate(BRIEF, "preamble"))
        self.assertEqual(status, "ok")
        self.assertIn("Preamble text before any section.", got)
        self.assertNotIn("The precondition text.", got)

    def test_criterion_by_number_when_one_criteria_section_exists(self):
        status, got = self.lines(BRIEF, cs.locate(BRIEF, "criterion 2"))
        self.assertEqual(status, "ok")
        self.assertEqual(got, ["2. Second criterion."])

    def test_section_that_does_not_exist(self):
        self.assertEqual(cs.locate(SPEC, "13"), (None, None, "section_not_found"))
        self.assertEqual(cs.locate(BRIEF, "The weather"), (None, None, "section_not_found"))
        self.assertEqual(cs.locate(CHARTER, "A9", "1"), (None, None, "section_not_found"))

    def test_sub_part_that_does_not_exist_returns_the_whole_section(self):
        start, end, status = cs.locate(SPEC, "10", "99")
        self.assertEqual(status, "sub_not_found")
        self.assertEqual(SPEC.split("\n")[start - 1], "## 10. Outside the checker (informative)")
        self.assertIn("evaluator is not met", SPEC.split("\n")[end - 1])
        self.assertEqual(cs.locate(BRIEF, "Scope", "The weather")[2], "sub_not_found")

    def test_numbered_section_is_not_confused_with_a_numbered_item(self):
        law = "## §2 Four maxims\n\n### 1. One\n\ntext one\n\n### 3. Three\n\ntext three\n\n## §3 Minimal law\n\n### Change\n\nchange text\n"
        status, got = self.lines(law, cs.locate(law, "2", "3"))
        self.assertEqual((status, got[0]), ("ok", "### 3. Three"))
        status, got = self.lines(law, cs.locate(law, "3", "Change"))
        self.assertEqual((status, got[0]), ("ok", "### Change"))

    def test_table_row_labels_and_numbers(self):
        doc = "## 1. Evidence\n\n| | Failure |\n|---|---|\n| F5 | Force-push |\n| F6 | Counsel |\n"
        status, got = self.lines(doc, cs.locate(doc, "1", "F5"))
        self.assertEqual((status, got), ("ok", ["| F5 | Force-push |"]))
        rows = "# Open\n\n| # | item |\n|---|---|\n| 21 | A forecast |\n| 22 | Models |\n"
        self.assertEqual(cs.locate_path(rows, "items 21–22", "x.md"), (5, 6, "ok"))

    def test_path_locators(self):
        code = "import x\n\n\ndef check(log):\n    return 1\n\n\ndef other():\n    pass\n"
        self.assertEqual(cs.locate_path(code, "check", "kernel/check.py"), (4, 5, "ok"))
        self.assertEqual(cs.locate_path(code, "lines 1–2", "kernel/check.py"), (1, 2, "ok"))
        self.assertEqual(cs.locate_path(code, "nothing_here", "kernel/check.py")[2], "sub_not_found")
        self.assertEqual(cs.locate_path(code, None, "kernel/check.py"), (1, 9 + 1, "ok"))


    def test_report_scope_and_dotted_section(self):
        report = "# C0 report\n\n## 4. Decisions\n\nc0 four\n\n# C1a report\n\n## 4. Precedents\n\nc1a four\n\n1. one\n2. two\n"
        self.assertEqual(cs.locate_path(report, "C1a §4", "REPORT.md"), (9, 14, "ok"))
        self.assertEqual(cs.locate_path(report, "C1a", "REPORT.md")[0], 7)
        self.assertEqual(cs.locate_path(report, "C1a, item 2", "REPORT.md"), (14, 14, "ok"))


class OverriddenTests(unittest.TestCase):
    def test_brief_amendment_naming_a_section(self):
        self.assertEqual(cs.overridden_by(BRIEF, "BRIEF-C2b", "Precondition"),
                         ["Amendment 10 (10 November, counsel-3; no live round in C2b)"])
        self.assertEqual(cs.overridden_by(BRIEF, "BRIEF-C2b", "Scope"), [])

    def test_an_amendment_is_not_overridden_by_itself_nor_the_preamble(self):
        self.assertEqual(cs.overridden_by(BRIEF, "BRIEF-C2b", "Amendment 10"), [])
        self.assertEqual(cs.overridden_by(BRIEF, "BRIEF-C2b", "preamble"), [])

    def test_charter_section_named_by_an_amendment(self):
        self.assertEqual(cs.overridden_by(CHARTER, "CHARTER", "2"), ["Amendment A3: the ledger before the clerk (25 October 2026)"])
        self.assertEqual(cs.overridden_by(CHARTER, "CHARTER", "20"), [])  # §2 is not §20


class FakeJack:
    """show, resolve, ls and log over fixtures; resolving a name that starts with 'zz' fails."""

    def __init__(self, files, entries):
        self.files, self.entries = files, entries

    def show(self, commit, path):
        return self.files.get(path)

    def resolve(self, ref):
        if ref.startswith("zz"):
            raise subprocess.CalledProcessError(128, "git")
        return (ref + "0" * 40)[:40]

    def ls(self, commit, path=""):
        if path in ("", "."):
            return sorted({p.split("/")[0] for p in self.files})
        return sorted(p for p in self.files if p.startswith(path))

    def log(self, commit):
        return self.entries if commit == "HEAD" else self.entries[:int(commit[:3], 16) % 1000 or len(self.entries)]


def entries(n=40):
    return [{"seq": i, "type": "forecast" if i % 2 else "resolution", "proposer": "counsel" if i < 20 else "builder",
             "ts": f"2026-11-{1 + i // 10:02d}T0{i % 10}:00:00Z", "body": {"n": i}, "sig": "", "parent": "0" * 64}
            for i in range(n)]


def ctx_of(files=None, n=40, root=None):
    jack = FakeJack(files or {}, entries(n))
    return cs.make_ctx(jack, {"pins": {"jack": "0200000"}}, {("hart", "1961"): 3},
                       Path(root) if root else cb.ROOT)


class SeqTests(unittest.TestCase):
    def test_short_range_is_listed_in_full(self):
        recs = cs.seq_records(ctx_of(), "The span at seqs 7–9 is short.", "0200000")
        self.assertEqual([r["seq"] for r in recs], [7, 8, 9])
        self.assertEqual(recs[0]["type"], "forecast")
        self.assertEqual(recs[0]["ts_hkt"], "2026-11-01T15:00:00Z")
        self.assertTrue(all(r["in_log_at_pin"] for r in recs))

    def test_a_list_and_a_range_with_no_duplicates(self):
        recs = cs.seq_records(ctx_of(), "seqs 3–4, 28–30 and again seq 3", "0200000")
        self.assertEqual([r["seq"] for r in recs], [3, 4, 28, 29, 30])

    def test_long_range_is_summarised(self):
        recs = cs.seq_records(ctx_of(), "The window seqs 3–30 is long.", "0200000")
        self.assertEqual([r.get("seq") for r in recs], [3, None, 30])
        summary = recs[1]
        self.assertEqual(summary["range"], [3, 30])
        self.assertEqual(sum(summary["types"].values()), 28)
        self.assertEqual(summary["proposers"], {"counsel": 17, "builder": 11})

    def test_seq_after_the_pin_and_off_the_log(self):
        ctx = ctx_of()
        recs = cs.seq_records(ctx, "seqs 5, 38 and 99", "0200000")
        pin_len = len(cs.pin_log(ctx, "0200000"))
        self.assertEqual(pin_len, 32)
        self.assertEqual([r["in_log_at_pin"] for r in recs], [True, False, False])
        self.assertIsNone(recs[2]["type"])

    def test_a_log_that_is_not_a_prefix_is_refused(self):
        ctx = ctx_of()
        ctx.jack.entries[3] = dict(ctx.jack.entries[3], proposer="other")
        bad = cs.make_ctx(ctx.jack, {"pins": {"jack": "0200000"}}, {})
        bad.jack.log = lambda commit: ctx.jack.entries if commit == "HEAD" else [dict(e, ts="x") for e in ctx.jack.entries[:5]]
        with self.assertRaises(SystemExit):
            cs.pin_log(bad, "0200000")


class RowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        (Path(self.tmp.name) / "data").mkdir()
        files = {"SPEC.md": SPEC, "CHARTER.md": CHARTER, "transcripts/BRIEF-C2b-draft.md": BRIEF}
        self.ctx = ctx_of(files, root=self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, text):
        rows, problems = cs.build_rows(self.ctx, "chapters/x.md", text)
        self.assertEqual(problems, [])
        return rows

    def test_a_tagged_quotation_and_a_seq(self):
        rows = self.build('# Title\n\nSPEC says "promote_unmet — a decision of kind promote" [SPEC §10.15]. The merge came at seq 5.\n')
        self.assertEqual([r["kind"] for r in rows], ["heading", "prose", "prose"])
        r = rows[1]
        self.assertEqual(r["section"], "Title")
        self.assertEqual(r["doctags"][0]["status"], "ok")
        self.assertEqual(r["doctags"][0]["path"], "SPEC.md")
        self.assertEqual(r["quotes"][0]["status"], "in_named_doc")
        self.assertTrue(r["quotes"][0]["checked"])
        self.assertEqual(rows[2]["seqs"][0]["seq"], 5)
        self.assertEqual(rows[1]["next"], "The merge came at seq 5.")
        self.assertTrue(rows[1]["claim"] and rows[2]["claim"] and not rows[0]["claim"])
        self.assertTrue(r["rid"].startswith("x:3:0:"))

    def test_judged_at_is_the_commit_the_sentence_names_else_the_pin(self):
        rows = self.build("Read at jack `abc1234` this is so [SPEC §10.15]. And this one is plain [SPEC §10.15].\n")
        self.assertEqual([r["judged_at"] for r in rows], ["abc1234", "0200000"])

    def test_an_unknown_commit_is_not_taken(self):
        rows = self.build("Read at jack `zz12345` this [SPEC §10.15].\n")
        self.assertEqual(rows[0]["judged_at"], "0200000")

    def test_unresolved_and_overridden_flags(self):
        rows = self.build("The criterion [BRIEF-C2b §Precondition] holds. The clause [SPEC §10.99] is absent. "
                          "A missing one [SPEC §13].\n")
        self.assertIn("overridden", rows[0]["flags"])
        self.assertIn("tag_unresolved", rows[1]["flags"])
        self.assertEqual(rows[2]["doctags"][0]["status"], "section_not_found")

    def test_doc_mismatch_and_actor_mismatch_are_hints(self):
        rows = self.build("The charter forbids it [SPEC §10.15]. Counsel entered it at seq 25.\n")
        self.assertIn("doc_mismatch", rows[0]["flags"])
        self.assertIn("actor_mismatch", rows[1]["flags"])  # seq 25 is the builder's in this fixture

    def test_a_path_in_neither_repository_is_external(self):
        rows = self.build("See [`claude/literature-review.md` §6] for it.\n")
        self.assertEqual((rows[0]["pathtags"][0]["where"], rows[0]["pathtags"][0]["status"]), ("external", "external"))

    def test_a_quotation_found_nowhere(self):
        rows = self.build('Nobody wrote "a sentence that no document holds" [SPEC §10.15].\n')
        self.assertEqual(rows[0]["quotes"][0]["status"], "not_found")

    def test_numbers_are_classed(self):
        rows = self.build("On 18 November at 12:01:17Z seq 5879 had 0.593 of 1,000 in 2026, §10 and A2.4 and four more.\n")
        got = {n["text"]: n["class"] for n in rows[0]["numbers"]}
        self.assertEqual(got["18 November"], "date")
        self.assertEqual(got["12:01:17Z"], "instant")
        self.assertEqual(got["5879"], "seq")
        self.assertEqual((got["0.593"], got["1,000"], got["four"]), ("quantity",) * 3)
        self.assertEqual(got["2026"], "year")
        self.assertEqual((got["§10"], got["A2.4"]), ("section", "section"))

    def test_lexicons(self):
        rows = self.build("Only counsel read the charter and the brief, never the notes.\n")
        r = rows[0]
        self.assertEqual(r["actors"], ["counsel"])
        self.assertEqual(r["docs_named"], ["charter", "brief", "notes"])
        self.assertEqual(r["quantifiers"], ["only", "never"])

    def test_a_party_or_a_document_makes_a_claim_but_not_in_a_heading(self):
        rows = self.build("# The charter and counsel\n\nThe phrase is the charter's own. A plain remark.\n")
        self.assertEqual([r["claim"] for r in rows], [False, True, False])

    def test_cites_need_a_key_in_sources(self):
        rows = self.build("Hart (1961) said so, and Nobody (1999) did not.\n")
        self.assertEqual(rows[0]["cites"], ["Hart 1961"])

    def test_render_is_plain_text_with_a_rid_line(self):
        rows = self.build("A claim [SPEC §10.15] at seq 5.\n")
        out = cs.render_row(rows[0])
        self.assertTrue(out.startswith(f"### {rows[0]['rid']}\n"))
        self.assertIn("promote_unmet", out)
        self.assertIn("flags:", out)


class BookOptionTests(unittest.TestCase):
    def test_prose_files_at_matches_prose_files_for_the_real_tree(self):
        self.assertEqual(cs.prose_files_at(cb.ROOT), cb.prose_files())

    def test_a_copy_gives_the_same_names(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "chapters").mkdir()
            (root / "papers" / "n").mkdir(parents=True)
            (root / "chapters" / "ch-01.md").write_text("# T\n", encoding="utf-8")
            (root / "chapters" / "SUMMARY.md").write_text("x\n", encoding="utf-8")
            (root / "chapters" / "plan.md").symlink_to(root / "chapters" / "ch-01.md")
            (root / "papers" / "n" / "n.md").write_text("# N\n", encoding="utf-8")
            self.assertEqual([str(p.relative_to(root)) for p in cs.prose_files_at(root)],
                             ["chapters/ch-01.md", "papers/n/n.md"])


class StrataTests(unittest.TestCase):
    OLD = "The window ended at the stated end. The clerk files the writ by hand. Nothing else was kept in the file."

    def rows(self, *texts):
        return [{"rid": f"r{i}", "text": t} for i, t in enumerate(texts)]

    def test_old_edited_new(self):
        got = cs.strata(self.rows("The clerk files the writ by hand.",
                                  "The clerk files the writ by hand, and then logs it twice.",
                                  "Entirely unrelated words about carried wealth and the sovereign."), self.OLD)
        self.assertEqual([g["stratum"] for g in got], ["old", "edited", "new"])
        self.assertEqual(got[0]["added_words"], 0)
        self.assertEqual(got[1]["added_words"], 6)  # "hand," differs from "hand." and five words are inserted
        self.assertEqual(got[2]["added_words"], got[2]["words"])

    def test_old_is_compared_under_norm(self):
        got = cs.strata(self.rows("The *clerk* files the writ by hand."), self.OLD)
        self.assertEqual(got[0]["stratum"], "old")

    def test_a_file_absent_at_the_old_commit_is_all_new(self):
        got = cs.strata(self.rows("Anything at all."), None)
        self.assertEqual((got[0]["stratum"], got[0]["words"], got[0]["added_words"]), ("new", 3, 3))


class BatchTests(unittest.TestCase):
    def test_cuts_between_blocks_and_keeps_a_heading_with_what_follows(self):
        def row(i, line, claim, kind="prose"):
            return {"rid": f"r{i}", "line": line, "claim": claim, "kind": kind}
        rows = [row(0, 1, False, "heading"), row(1, 3, True), row(2, 3, True), row(3, 5, True),
                row(4, 7, False, "heading"), row(5, 9, True), row(6, 9, True), row(7, 11, False)]
        got = cs.batches(rows, 3)
        self.assertEqual([[r["rid"] for r in b] for b in got], [["r0", "r1", "r2", "r3"], ["r4", "r5", "r6", "r7"]])

    def test_a_block_over_the_limit_stays_whole(self):
        rows = [{"rid": f"r{i}", "line": 1, "claim": True, "kind": "prose"} for i in range(5)]
        self.assertEqual([len(b) for b in cs.batches(rows, 2)], [5])

    def test_write_batches(self):
        rows = [{"rid": f"r{i}", "line": i, "claim": i % 2 == 0, "kind": "prose", "file": "f", "section": "s", "text": "t",
                 "prev": "", "next": "", "pin": "p", "judged_at": "p", "seqs": [], "doctags": [], "pathtags": [],
                 "quotes": [], "tooltags": [], "cites": [], "numbers": [], "flags": []} for i in range(6)]
        with tempfile.TemporaryDirectory() as d:
            n = cs.write_batches(rows, "ch", Path(d), 2)
            self.assertEqual(n, 2)
            self.assertEqual((Path(d) / "ch-01.rids").read_text().split(), ["r0", "r2"])
            tmpl = [json.loads(ln) for ln in (Path(d) / "ch-02.verdicts.jsonl").read_text().splitlines()]
            self.assertEqual(tmpl, [{"rid": "r4", "verdict": "", "atoms": "", "source_loc": "", "source_words": "", "note": ""}])
            self.assertIn("### r4", (Path(d) / "ch-02.sheet.md").read_text())


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "exports" / "87d9199").mkdir(parents=True)
        (root / "exports" / "4f329cf").mkdir()
        (root / "book").mkdir()
        doc = ["# Charter", "", "## 3. The minimal law", "", "The promulgated charter is the latest valid amend,",
               "else genesis."] + [f"filler line {i}" for i in range(100)] + ["a far away line about the lock"]
        (root / "exports" / "87d9199" / "CHARTER.md").write_text("\n".join(doc), encoding="utf-8")
        log = [{"seq": 0, "type": "genesis", "proposer": "guy", "ts": "2026-10-14T05:41:39Z", "body": {}},
               {"seq": 5879, "type": "decision", "proposer": "guy", "ts": "2026-11-18T12:01:17Z",
                "body": {"kind": "veto", "subject": "C2a-prime"}}]
        (root / "exports" / "4f329cf" / "log.jsonl").write_text("\n".join(json.dumps(e) for e in log) + "\n", encoding="utf-8")
        (root / "book" / "sources.md").write_text("one\ntwo\n- **Hart, H. L. A. (1961)** The Concept of Law.\n", encoding="utf-8")
        self.exports, self.book = root / "exports", root / "book"

    def tearDown(self):
        self.tmp.cleanup()

    def run_check(self, rids, *verdicts):
        return cs.check_verdicts(rids, [json.dumps(v) for v in verdicts], self.exports, self.book)

    def v(self, rid, verdict="SUPPORTED", loc="87d9199:CHARTER.md:5", words="latest valid amend"):
        return {"rid": rid, "verdict": verdict, "atoms": "", "source_loc": loc, "source_words": words, "note": ""}

    def test_a_good_line(self):
        self.assertEqual(self.run_check(["r1"], self.v("r1")), [])

    def test_wrapped_source_words_are_found(self):
        self.assertEqual(self.run_check(["r1"], self.v("r1", words="valid amend, else genesis")), [])

    def test_a_missing_rid_and_an_unknown_one_and_a_duplicate(self):
        got = self.run_check(["r1", "r2"], self.v("r1"), self.v("r9"), self.v("r1"))
        self.assertIn("r2: no verdict", got)
        self.assertIn("r9: not in the rids", got)
        self.assertIn("r1: appears more than once", got)

    def test_a_bad_verdict_word(self):
        got = self.run_check(["r1"], self.v("r1", verdict="TRUE"))
        self.assertEqual(len(got), 1)
        self.assertIn("not a verdict", got[0])

    def test_compound_wrong_codes(self):
        self.assertEqual(self.run_check(["r1"], self.v("r1", verdict="WRONG-WHO+WHEN")), [])
        self.assertEqual(self.run_check(["r1"], self.v("r1", verdict="WRONG-WHO+WRONG-DOC")), [])
        self.assertNotEqual(self.run_check(["r1"], self.v("r1", verdict="WRONG-WHO+SUN")), [])

    def test_source_words_not_found(self):
        got = self.run_check(["r1"], self.v("r1", words="a sentence the charter never contains"))
        self.assertIn("source_words not found", got[0])

    def test_source_words_beyond_forty_lines_are_not_found(self):
        got = self.run_check(["r1"], self.v("r1", words="far away line about the lock"))
        self.assertIn("source_words not found", got[0])
        self.assertEqual(self.run_check(["r1"], self.v("r1", loc="87d9199:CHARTER.md:100", words="far away line about the lock")), [])

    def test_too_many_source_words(self):
        got = self.run_check(["r1"], self.v("r1", words=" ".join(["word"] * 41)))
        self.assertIn("over 40", got[0])

    def test_log_seq_found_in_json_or_as_a_field_value(self):
        self.assertEqual(self.run_check(["r1"], self.v("r1", loc="log:5879", words='"kind":"veto"')), [])
        self.assertEqual(self.run_check(["r1"], self.v("r1", loc="log:5879", words="2026-11-18T12:01:17Z")), [])
        self.assertEqual(self.run_check(["r1"], self.v("r1", loc="log:5879", words="decision")), [])
        self.assertIn("not in the log", self.run_check(["r1"], self.v("r1", loc="log:1", words="x"))[0])
        self.assertIn("not in log entry", self.run_check(["r1"], self.v("r1", loc="log:5879", words="a veto of someone else"))[0])

    def test_log_json_copied_with_spaces_is_found(self):
        # `find --seq` prints the entry indented, with a space after each colon.
        self.assertEqual(self.run_check(["r1"], self.v("r1", loc="log:5879", words='"kind": "veto", "subject": "C2a-prime"')), [])
        self.assertEqual(self.run_check(["r1"], self.v("r1", loc="log:5879", words='"kind": "veto",\n    "subject": "C2a-prime"')), [])
        self.assertIn("not in log entry", self.run_check(["r1"], self.v("r1", loc="log:5879", words='"kind": "grant"'))[0])

    def test_book_location(self):
        self.assertEqual(self.run_check(["r1"], self.v("r1", loc="book:sources.md:3", words="Concept of Law")), [])

    def test_not_record_needs_no_source(self):
        self.assertEqual(self.run_check(["r1"], self.v("r1", verdict="NOT-RECORD", loc="", words="")), [])
        self.assertEqual(self.run_check(["r1"], self.v("r1", verdict="SOURCE-UNAVAILABLE", loc="", words="")), [])
        self.assertIn("source_loc is empty", self.run_check(["r1"], self.v("r1", loc=""))[0])

    def test_a_malformed_location(self):
        self.assertIn("is not <commit7>", self.run_check(["r1"], self.v("r1", loc="CHARTER.md:5"))[0])
        self.assertIn("no such file", self.run_check(["r1"], self.v("r1", loc="87d9199:SPEC.md:5"))[0])
        self.assertIn("outside the file", self.run_check(["r1"], self.v("r1", loc="87d9199:CHARTER.md:9999"))[0])

    def test_context_rids(self):
        got = cs.check_verdicts(["r1"], [json.dumps(self.v("r1")), json.dumps(self.v("c1")), json.dumps(self.v("x9"))],
                                self.exports, self.book, ["c1", "c2"])
        self.assertEqual(got, ["x9: not in the rids"])  # c1 accepted, c2 needs none
        bad = cs.check_verdicts(["r1"], [json.dumps(self.v("r1")), json.dumps(self.v("c1", words="nothing of the kind"))],
                                self.exports, self.book, ["c1"])
        self.assertIn("c1: source_words not found", bad[0])

    def test_find_seq_uses_the_newest_export(self):
        self.assertEqual(cs.log_entry(self.exports, 5879)["body"]["kind"], "veto")
        self.assertIsNone(cs.log_entry(self.exports, 7))

    def test_find_phrase_across_a_wrapped_line(self):
        hits = cs.find_phrase(self.exports / "87d9199", "latest valid amend, else genesis", ["*.md"], 20)
        self.assertEqual([(h[0], h[1], h[2]) for h in hits], [("CHARTER.md", 5, 6)])
        self.assertEqual(cs.find_phrase(self.exports / "87d9199", "nothing like this", ["*.md"], 20), [])


if __name__ == "__main__":
    unittest.main()
