"""Tests for the pure parts of tools/check_book.py (no jack, no network).

Run from the repository root: python3 -m unittest tools/test_check_book.py
"""
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_book as cb  # noqa: E402

PRESENT = {"BRIEF-C1.md", "transcripts/BRIEF-C1b-draft.md", "transcripts/BRIEF-C2a-draft.md",
           "transcripts/BRIEF-C2a-prime-draft.md", "transcripts/BRIEF-C2a-3-draft.md",
           "transcripts/BRIEF-C2b-draft.md", "transcripts/BRIEF-C2c-1-draft.md",
           "transcripts/BRIEF-C2c-draft.md"}


class FakeJack:
    def show(self, commit, path):
        return "" if path in PRESENT else None


class QuoteTests(unittest.TestCase):
    def test_short_span_does_not_steal_the_next_mark(self):
        line = 'The row says "Not reached" and then "the court shall not rest until it is done" (CHARTER §3).'
        spans = [m.group(1) for m in cb.QUOTE.finditer(line)]
        self.assertEqual(spans, ["Not reached", "the court shall not rest until it is done"])
        self.assertEqual([len(s) >= cb.MIN_QUOTE for s in spans], [False, True])

    def test_curly_quotes(self):
        spans = [m.group(2) for m in cb.QUOTE.finditer("“ab” and “a longer quoted span”")]
        self.assertEqual(spans, ["ab", "a longer quoted span"])


class BriefNameTests(unittest.TestCase):
    NAMES = ["BRIEF-C1", "BRIEF-C2a-3", "BRIEF-C2a-prime", "BRIEF-C2c-1", "BRIEF-C2b-draft"]

    def test_doc_takes_the_longest_name(self):
        for n in self.NAMES:
            self.assertEqual(cb.DOC.search(f"as {n} §4 says").group(1), n)

    def test_tag_before_takes_the_longest_name(self):
        for n in self.NAMES:
            m = cb.TAG_BEFORE.search(f"[{n} v7 §2: ")
            self.assertEqual(m.group(1), n)

    def test_doc_path(self):
        want = {"BRIEF-C1": "BRIEF-C1.md",
                "BRIEF-C2a-3": "transcripts/BRIEF-C2a-3-draft.md",
                "BRIEF-C2a-prime": "transcripts/BRIEF-C2a-prime-draft.md",
                "BRIEF-C2b": "transcripts/BRIEF-C2b-draft.md",
                "BRIEF-C2b-draft": "transcripts/BRIEF-C2b-draft.md",
                "BRIEF-C2c-1": "transcripts/BRIEF-C2c-1-draft.md"}
        for tag, path in want.items():
            self.assertEqual(cb.doc_path(FakeJack(), "x", tag), path, tag)


class TagTests(unittest.TestCase):
    def match(self, s):
        m = cb.TAG.search(s)
        return m and (m.group(1), m.group(2).strip(), m.group(3))

    def test_judge_prefix(self):
        self.assertEqual(self.match("`judge/status.py --subject x --as-of 2026-11-03T00:36:09Z @87d9199`"),
                         ("judge/status.py", "--subject x --as-of 2026-11-03T00:36:09Z", "87d9199"))

    def test_bare_status(self):
        self.assertEqual(self.match("`status.py --as-of 2026-10-01T00:00:00Z @6ebea1a`"),
                         ("status.py", "--as-of 2026-10-01T00:00:00Z", "6ebea1a"))

    def test_abbreviated_tag_is_skipped(self):
        self.assertIsNone(self.match("`judge/status.py --subject … @87d9199`"))

    def test_jack_score(self):
        self.assertEqual(self.match("`jack score @87d9199`"), ("jack score", "", "87d9199"))


class ClaimedChaptersTests(unittest.TestCase):
    def test_no_chapter_clause(self):
        self.assertEqual(cb.claimed_chapters("- **Hart (1961)** The Concept of Law. No chapter."), [])
        self.assertEqual(cb.claimed_chapters("- **Hart (1961)** The Concept of Law. No chapter.   "), [])

    def test_existing_clauses_are_unchanged(self):
        self.assertEqual(cb.claimed_chapters("- **X (1)** y. Ch. 6."), ["6"])
        self.assertEqual(cb.claimed_chapters("- **X (1)** y. Chs. 2, 6 (§6.2), app. A."), ["2", "6", "app. A"])
        self.assertEqual(cb.claimed_chapters("- **X (1)** y. Afterword."), ["afterword"])

    def test_no_clause_is_none(self):
        self.assertIsNone(cb.claimed_chapters("- **X (1)** y."))

    def test_the_words_in_the_middle_do_not_count(self):
        self.assertIsNone(cb.claimed_chapters("- **X** says no chapter here and ends."))
        self.assertEqual(cb.claimed_chapters("- **X** has No chapter. In the middle — Ch. 3."), ["3"])


class CitationInQuotationTests(unittest.TestCase):
    """An Author (Year) with no entry is an error in the text's own words and not inside
    a quotation, where it is the quoted author's citation (D75)."""

    def setUp(self):
        self.saved = list(cb.errors)
        cb.errors.clear()
        self.idx, self.spelled = {("shawn", "2026"): 1}, {"shawn": "Shawn"}

    def tearDown(self):
        cb.errors[:] = self.saved

    def keys(self, text):
        return cb.cited_keys(text, self.idx, self.spelled, set(), where="x.md")

    def test_unknown_citation_in_the_text_is_an_error(self):
        self.keys("As Howard et al. (2021) show, the bound holds.")
        self.assertEqual(len(cb.errors), 1)
        self.assertIn("Howard (2021)", cb.errors[0])

    def test_unknown_citation_inside_a_quotation_is_not(self):
        self.keys('It says "sequences [Howard et al., 2021] accumulate evidence" (p. 9).')
        self.assertEqual(cb.errors, [])

    def test_known_citation_inside_a_quotation_still_counts(self):
        self.assertEqual(self.keys('It cites "PACE (Shawn, 2026) provides a test" (p. 8).'), {("shawn", "2026")})
        self.assertEqual(cb.errors, [])

    def test_after_the_quotation_closes_it_is_an_error_again(self):
        self.keys('It says "the bound holds" and Howard et al. (2021) agree.')
        self.assertEqual(len(cb.errors), 1)


class CountTests(unittest.TestCase):
    def test_counts_anchored_lines(self):
        out = "window C2a: x\noverdue forecast 1 (a)\noverdue forecast 2 (b)\nnot an overdue forecast 3\n"
        self.assertEqual(cb.count_matches(r"(?m)^overdue forecast \d+", out), 2)
        self.assertEqual(cb.count_matches(r"(?m)^nothing", out), 0)


class ExtractedTests(unittest.TestCase):
    def setUp(self):
        self.big = "3466" + "1" * 77 + "096"  # 84 digits
        assert len(self.big) == 84

    def test_digits_of_integer(self):
        self.assertEqual(cb.extracted(self.big + ".000000", {"scale": "digits"}), 84)
        self.assertEqual(cb.extracted(self.big, {"scale": "digits"}), 84)

    def test_mantissa_of_integer(self):
        self.assertEqual(cb.extracted(self.big, {"scale": "mantissa", "round": 1}), "3.5")
        self.assertEqual(cb.extracted(self.big, {"scale": "mantissa", "round": 3}), "3.466")

    def test_decimal_string(self):
        self.assertEqual(cb.extracted("12345.678", {"scale": "digits"}), 5)
        self.assertEqual(cb.extracted("12345.678", {"scale": "mantissa", "round": 2}), "1.23")

    def test_fraction_string(self):
        p, q = int(self.big) * 7 + 3, 7
        self.assertEqual(cb.extracted(f"{p}/{q}", {"scale": "digits"}), 84)
        self.assertEqual(cb.extracted(f"{p}/{q}", {"scale": "mantissa", "round": 1}), "3.5")

    def test_ndigits_beyond_the_str_limit(self):
        n = 10 ** 5000
        self.assertEqual(cb.ndigits(n), 5001)
        self.assertEqual(cb.ndigits(n - 1), 5000)

    def test_existing_behaviours(self):
        self.assertEqual(cb.extracted("0.8765", {"round": 2}), "0.88")
        self.assertEqual(cb.extracted("3,870", {}), 3870)
        self.assertEqual(cb.extracted("sixteen", {}), 16)
        self.assertEqual(cb.extracted("8698/9100", {}), Fraction(8698, 9100))
        self.assertEqual(cb.extracted("2026-11-03T00:36:09Z", {}), "2026-11-03T00:36:09Z")
        self.assertEqual(cb.extracted("1.5", {}), "1.5")


if __name__ == "__main__":
    unittest.main()
