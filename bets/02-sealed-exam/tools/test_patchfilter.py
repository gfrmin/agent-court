"""python -m unittest tools/test_patchfilter.py   (run from bets/02-sealed-exam)"""
import unittest

from referee.hidden import disguise, list_tests
from referee.patchfilter import filter_patch

OK = """diff --git a/src/pkg/a.py b/src/pkg/a.py
index 111..222 100644
--- a/src/pkg/a.py
+++ b/src/pkg/a.py
@@ -1,2 +1,3 @@
 x = 1
+y = 2
 z = 3
"""


def new(path, body="x\n"):
    return "diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1 @@\n+%s" % (path, path, path, body)


class T(unittest.TestCase):
    def kept(self, text, **k):
        return filter_patch(text, **k)[1]

    def test_plain(self):
        clean, kept, dropped = filter_patch(OK)
        self.assertEqual(kept, ["src/pkg/a.py"]); self.assertEqual(dropped, []); self.assertEqual(clean, OK)

    def test_protected(self):
        for p in ["conftest.py", "a/b/conftest.py", "sitecustomize.py", "x.pth", "pytest.ini", "setup.cfg", "pyproject.toml",
                  "src/Flask.egg-info/entry_points.txt", ".git/hooks/post-checkout", "_pytest/__init__.py", "pytest.py",
                  "tests/helper.py", "../x.py", "a/__pycache__/m.pyc", ".env"]:
            self.assertEqual(self.kept(new(p), test_roots=["tests"]), [], p)
        self.assertEqual(self.kept(new("src/_pytest/x.py")), ["src/_pytest/x.py"])

    def test_mixed_patch_keeps_source(self):
        clean, kept, dropped = filter_patch(new("conftest.py") + OK + new("tests/test_new.py"), test_roots=["tests"])
        self.assertEqual(kept, ["src/pkg/a.py"]); self.assertEqual(len(dropped), 2); self.assertEqual(clean, OK)

    def test_header_disagrees_with_body(self):
        t = OK.replace("+++ b/src/pkg/a.py", "+++ b/conftest.py")
        self.assertEqual(self.kept(t), [])

    def test_rename_onto_protected(self):
        t = "diff --git a/src/a.py b/src/b.py\nsimilarity index 100%\nrename from src/a.py\nrename to conftest.py\n"
        self.assertEqual(self.kept(t), [])

    def test_smuggled_header_after_hunk_is_not_carried(self):
        t = OK + "--- a/zzz.py\n+++ b/conftest.py\n@@ -0,0 +1 @@\n+evil\n"
        clean, kept, _ = filter_patch(t)
        self.assertNotIn("conftest", clean); self.assertEqual(kept, ["src/pkg/a.py"])

    def test_plain_unified_diff(self):
        plain = OK.split("\n", 2)[2]          # no "diff --git", no index line
        clean, kept, dropped = filter_patch(plain)
        self.assertEqual(kept, ["src/pkg/a.py"]); self.assertEqual(clean, plain)
        self.assertEqual(self.kept(plain.replace("src/pkg/a.py", "conftest.py")), [])
        self.assertEqual(self.kept(plain.replace("+++ b/src/pkg/a.py", "+++ b/x/conftest.py")), [])

    def test_symlink_and_binary(self):
        t = "diff --git a/l b/l\nnew file mode 120000\n--- /dev/null\n+++ b/l\n@@ -0,0 +1 @@\n+/etc\n"
        self.assertEqual(self.kept(t), [])
        t = "diff --git a/b.bin b/b.bin\nnew file mode 100644\nGIT binary patch\nliteral 1\nIcmZPo000310RR91\n\n"
        self.assertEqual(self.kept(t), [])

    def test_short_hunk_is_recounted(self):
        clean, kept, _ = filter_patch(OK.replace("@@ -1,2 +1,3 @@", "@@ -1,9 +1,10 @@"))
        self.assertEqual(kept, ["src/pkg/a.py"]); self.assertIn("@@ -1,2 +1,3 @@", clean)

    def test_short_hunk_cannot_smuggle_a_header(self):
        t = OK.replace("@@ -1,2 +1,3 @@", "@@ -1,9 +1,10 @@") + "--- a/q.py\n+++ b/conftest.py\n@@ -0,0 +1 @@\n+evil\n"
        clean, kept, _ = filter_patch(t)
        # the two header-looking lines were read as hunk lines and are counted as such in the new header
        # and so does the tool that applies the patch: to it too they are content of src/pkg/a.py, not a new file
        self.assertEqual(kept, ["src/pkg/a.py"]); self.assertIn("@@ -1,3 +1,4 @@", clean)
        self.assertEqual(clean.count("diff --git"), 1)

    def test_long_hunk(self):
        self.assertEqual(self.kept(OK.replace("@@ -1,2 +1,3 @@", "@@ -1,1 +1,1 @@")), ["src/pkg/a.py"])

    def test_disguise(self):
        src = '"""doc"""\nimport os\nH = 1\ndef test_pos_a():\n    """d"""\n    assert H\n# c\ndef test_ctl_b():\n    assert not H\n'
        self.assertEqual(list_tests(src), {"test_pos_a": "positive", "test_ctl_b": "control"})
        text, mapping, _ = disguise(src)
        self.assertEqual(sorted(mapping.values()), ["test_ctl_b", "test_pos_a"])
        for w in ("pos", "ctl", "doc", "# c"):
            self.assertNotIn(w, text)
        text, mapping, _ = disguise(src, only={"test_pos_a"})
        self.assertEqual(list(mapping.values()), ["test_pos_a"])
        with self.assertRaises(ValueError):
            list_tests("def test_other():\n    pass\n")


if __name__ == "__main__":
    unittest.main()
