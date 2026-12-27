"""A status carrying a note is still undecided.

«غير مقرر» contains «مقرر», so a literal comparison reads "غير مقرر · فجوة مفتوحة" and
"غير مقرر — قراره" as decided. That mistake has returned twice; this test is what stops it returning
a third time, and it holds both the function and the artefact that is generated from it.
"""
import os, sys, unittest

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

    def test_the_artefact_agrees_with_the_document(self):
        art = open(ART, encoding="utf-8").read()
        self.assertIn("| إجمالي الثوابت | 59 |", art)
        self.assertIn("| غير مقرر | 40 |", art)
        self.assertIn("| مقرر | 19 |", art)
        self.assertIn("| منها مقرر | 18 |", art)
        self.assertIn("| صفوف اتضافت | 14 |", art)
        self.assertIn("| منها مقرر | 1 |", art)
        self.assertIn("**الصف المقرر الوحيد بينهم: توزيع فئات الطبقة المسمّاة**", art)


if __name__ == "__main__":
    unittest.main()
