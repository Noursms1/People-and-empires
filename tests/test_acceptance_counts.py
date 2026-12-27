"""A status carrying a note is still undecided.

«غير مقرر» contains «مقرر», so a literal comparison reads "غير مقرر · فجوة مفتوحة" and
"غير مقرر — قراره" as decided. That mistake has returned twice; this test is what stops it returning
a third time, and it holds both the function and the artefact that is generated from it.
"""
import io, os, sys, unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import make_acceptance as acc  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
