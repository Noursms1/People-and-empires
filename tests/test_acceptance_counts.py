"""A status carrying a note is still undecided.

«غير مقرر» contains «مقرر», so a literal comparison reads "غير مقرر · فجوة مفتوحة" and
"غير مقرر — قراره" as decided. That mistake has returned twice; this test is what stops it returning
a third time, and it holds both the function and the artefact that is generated from it.
"""
import io, os, re, subprocess, sys, tempfile, unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import count_sweep  # noqa: E402
import make_acceptance as acc  # noqa: E402
import page_bind  # noqa: E402
import test_count  # noqa: E402

DOC = os.path.join(ROOT, "docs", "life-plan-design.md")
ART = os.path.join(ROOT, "docs", "acceptance", "02-inventory.md")


class StatusWithANote(unittest.TestCase):
    def test_a_note_after_the_state_is_still_undecided(self):
        for cell in ("غير مقرر", "غير مقرر · فجوة مفتوحة: التعريف عند صاحب اللعبة",
                     "غير مقرر — قراره", "غير مقرر · **فجوة مفتوحة:** …"):
            self.assertTrue(acc.is_undecided(cell), cell)

    def test_a_decided_status_is_not_undecided(self):
        for cell in ("1.10", "توزيع فئات الطبقة المسمّاة", "0.50", "5,000 / 500"):
            self.assertFalse(acc.is_undecided(cell), cell)

    def test_the_three_noted_rows_in_the_document_are_undecided(self):
        rows = []
        for line in open(DOC, encoding="utf-8"):
            if line.startswith("| ") and line.count("|") >= 7:
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                if len(c) == 7 and not c[0].startswith("الثابت"):
                    rows.append(c)
        noted = [r[0] for r in rows if r[2].startswith("غير مقرر") and r[2] != "غير مقرر"]
        self.assertEqual(sorted(noted),
                         sorted(["أوزان الحرية المركبة", "تعريف طبقات العالم", "قاعدة دمج الخلايا"]))
        self.assertEqual(sum(1 for r in rows if acc.is_undecided(r[2])), 40)
        self.assertEqual(sum(1 for r in rows if not acc.is_undecided(r[2])), 19)

    def test_the_title_carries_the_count_the_table_carries(self):
        """A title that hardcodes its own count is a number with no owner, and it drifts silently."""
        fresh, rows, decided, undecided = acc.inventory_md(open(DOC, encoding="utf-8").read())
        title = fresh.splitlines()[0]
        self.assertIn("الـ%d" % len(rows), title)
        self.assertNotIn("الـ58", title)

    def test_the_artefact_is_byte_for_byte_a_fresh_generation(self):
        """Presence is not agreement: a file can carry 59 and the old 57 sentence at once.

        So the committed artefact is compared with what the generator produces right now, as bytes,
        over the whole file. This covers 02 only; 08 is a record of a run and is never compared here.
        """
        fresh, rows, decided, undecided = acc.inventory_md(open(DOC, encoding="utf-8").read())
        committed = open(ART, "rb").read()
        self.assertEqual(fresh.encode("utf-8"), committed,
                         "docs/acceptance/02-inventory.md differs from a fresh generation")


class ARedSuiteWritesNothing(unittest.TestCase):
    """A red suite must refuse before the first file is written, not write and then print the failure."""

    def test_a_red_suite_refuses_before_the_first_file(self):
        def snapshot():
            return {f: os.stat(os.path.join(os.path.dirname(ART), f)).st_mtime_ns
                    for f in sorted(os.listdir(os.path.dirname(ART)))}

        before = snapshot()
        built = []
        red = {"commit": "0" * 40, "tree_clean": True, "collected": 63, "passed": 62,
               "failed": 1, "errors": 0, "skipped": 0, "exit": 1, "modules": []}
        with mock.patch.object(acc, "run_suite", return_value=red), \
             mock.patch.object(acc, "build", side_effect=built.append), \
             redirect_stdout(io.StringIO()):
            code = acc.main()
        self.assertEqual(code, 2)
        self.assertEqual(built, [], "build() ran on a red suite")
        self.assertEqual(before, snapshot(), "an artefact file changed on a red suite")



class TheSweepNamesTheTreeItRead(unittest.TestCase):
    """07 read the working tree, so it cannot name the base commit as the tree it scanned."""

    def test_the_report_separates_the_tree_it_read_from_the_base(self):
        rep = count_sweep.report()
        head = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
        self.assertEqual(rep["tree_commit"], head)
        self.assertEqual(rep["base_commit"], acc.BASE_COMMIT)
        self.assertNotIn("commit", rep, "the old single commit key would name one where the other belongs")

    def test_the_artefact_names_a_tree_that_exists_and_never_calls_it_the_base(self):
        art = open(os.path.join(ROOT, "docs", "acceptance", "07-count-sweep.md"), encoding="utf-8").read()
        self.assertIn(acc.BASE_COMMIT, art)
        self.assertIn("working tree", art)
        self.assertNotIn("الفحص اتعمل على base commit", art)
        shas = set(re.findall(r"\b[0-9a-f]{40}\b", art))
        self.assertTrue(shas)
        for sha in shas:
            ok = subprocess.run(["git", "-C", ROOT, "merge-base", "--is-ancestor", sha, "HEAD"]).returncode
            self.assertEqual(ok, 0, "%s is not a commit in this history" % sha)


class TheCleanlinessReading(unittest.TestCase):
    """The clean-tree line has to be reproducible: measured before the run, bytecode left out."""

    def repo(self, with_test=False):
        tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(tmp, "tools", "__pycache__"))
        os.makedirs(os.path.join(tmp, "tests"))
        open(os.path.join(tmp, "tools", "a.py"), "w").write("x = 1\n")
        open(os.path.join(tmp, "tools", "__pycache__", "a.cpython-310.pyc"), "w").write("bytecode")
        open(os.path.join(tmp, "artifact.bin"), "w").write("before")
        if with_test:
            open(os.path.join(tmp, "tests", "test_touch.py"), "w").write(
                "import os, unittest\n"
                "ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n"
                "class T(unittest.TestCase):\n"
                "    def test_touch(self):\n"
                "        open(os.path.join(ROOT, 'artifact.bin'), 'w').write('after')\n")
        subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
        subprocess.run(["git", "add", "-A"], cwd=tmp, check=True)
        subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "one"],
                       cwd=tmp, check=True)
        return tmp

    def test_a_rewritten_pyc_is_not_a_dirty_tree(self):
        tmp = self.repo()
        open(os.path.join(tmp, "tools", "__pycache__", "a.cpython-310.pyc"), "w").write("rewritten")
        self.assertEqual(test_count.dirty_source_files(tmp), [])
        self.assertTrue(test_count.run(root=tmp)["tree_clean"])

    def test_a_real_edit_is_a_dirty_tree(self):
        tmp = self.repo()
        open(os.path.join(tmp, "tools", "a.py"), "w").write("x = 2\n")
        self.assertEqual(len(test_count.dirty_source_files(tmp)), 1)

    def test_a_suite_that_rewrites_a_tracked_file_still_reads_clean(self):
        """The reading is taken before the run, so the run's own write cannot make the tree look dirty."""
        tmp = self.repo(with_test=True)
        rep = test_count.run(root=tmp)
        self.assertTrue(rep["tree_clean"], rep["dirty_files"])
        self.assertEqual(rep["dirty_files"], [])
        self.assertEqual(rep["cleanliness_read"], "before the suite ran")
        self.assertEqual(rep["collected"], 1)
        self.assertEqual(rep["passed"], 1)
        self.assertEqual(open(os.path.join(tmp, "artifact.bin")).read(), "after")


class TheSealVerdict(unittest.TestCase):
    """Missing data is not evidence: no seal is unknown, not stale."""

    def test_missing_data_is_unknown(self):
        self.assertEqual(page_bind.seal_verdict(None, None, "abc"), "unknown")
        self.assertEqual(page_bind.seal_verdict("", "abc", "abc"), "unknown")
        self.assertEqual(page_bind.seal_verdict("s", None, "abc"), "unknown")
        self.assertEqual(page_bind.seal_verdict("s", "abc", None), "unknown")

    def test_two_blobs_are_compared_only_when_both_exist(self):
        self.assertEqual(page_bind.seal_verdict("s", "abc", "abc"), "same")
        self.assertEqual(page_bind.seal_verdict("s", "abc", "def"), "different")

    def test_the_unknown_row_does_not_assert_staleness(self):
        text = acc.SEAL_VERDICT["unknown"]
        self.assertIn("مجهول", text)
        self.assertNotIn("لأ", text)


if __name__ == "__main__":
    unittest.main()
