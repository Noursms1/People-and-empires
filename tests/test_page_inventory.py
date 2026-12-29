"""The page inventory generator must fail when the document is broken, one break at a time.

Eight breaks, one per invariant. Each mutates a copy of the real document and asserts the generator refuses
it. Without these, the eight invariants are a claim; with them, they are a check.
"""
import os, re, shutil, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import page_inventory as gen  # noqa: E402

DOC = os.path.join(ROOT, "docs", "life-plan-design.md")


class Breaks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="doc-break-")
        self.path = os.path.join(self.dir, "doc.md")
        shutil.copy(DOC, self.path)
        self.text = open(self.path, encoding="utf-8").read()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def broken(self, text, invariant):
        open(self.path, "w", encoding="utf-8").write(text)
        with self.assertRaises(gen.Invariant) as ctx:
            gen.parse(self.path)
        # the break must fail the invariant it targets, not some other one by luck
        self.assertTrue(str(ctx.exception).startswith("%d:" % invariant),
                        "expected invariant %d, got: %s" % (invariant, ctx.exception))

    def first_row(self, text):
        start = text.index("| الثابت |")
        i = text.index("\n", text.index("\n", start) + 1) + 1
        return i, text[i:text.index("\n", i)]

    def test_1_a_row_loses_a_cell(self):
        i, row = self.first_row(self.text)
        cells = row.strip().strip("|").split("|")
        short = "|" + "|".join(cells[:-1]) + "|"
        self.broken(self.text[:i] + short + self.text[i + len(row):], 1)

    def test_2_a_row_loses_its_status(self):
        i, row = self.first_row(self.text)
        cells = row.strip().strip("|").split("|")
        cells[2] = " "
        self.broken(self.text[:i] + "|" + "|".join(cells) + "|" + self.text[i + len(row):], 6)

    def test_3_a_stage_outside_the_vocabulary(self):
        i, row = self.first_row(self.text)
        cells = row.strip().strip("|").split("|")
        cells[5] = " المرحلة ٩ "
        self.broken(self.text[:i] + "|" + "|".join(cells) + "|" + self.text[i + len(row):], 5)

    def test_4_the_prose_count_disagrees_with_the_table(self):
        self.broken(self.text.replace("جرد الصفوف الكامل، 59 صف", "جرد الصفوف الكامل، 57 صف", 1), 3)

    def test_5_a_row_is_deleted(self):
        i, row = self.first_row(self.text)
        self.broken(self.text[:i] + self.text[i + len(row) + 1:], 3)

    def test_6_the_unassigned_blocking_line_is_removed(self):
        m = re.search(r"\| غير مسند[^\n]*\n", self.text)
        self.assertIsNotNone(m)
        self.broken(self.text[:m.start()] + self.text[m.end():], 4)

    def test_7_the_signature_sentence_disagrees_with_the_table(self):
        self.broken(self.text.replace("على الـ19 صف المقررة، مش وعد بالـ59",
                                      "على الـ18 صف المقررة، مش وعد بالـ45", 1), 7)

    def test_8_the_page_loses_the_blocks_markers(self):
        directory = tempfile.mkdtemp(prefix="data-break-")
        path = os.path.join(directory, "data.ts")
        with open(path, "w", encoding="utf-8") as f:
            f.write("export const inventory = [];\n")
        old = gen.DATA
        gen.DATA = path
        try:
            with self.assertRaises(gen.Invariant) as ctx:
                gen.write_blocks(gen.parse(DOC))
            self.assertTrue(str(ctx.exception).startswith("8:"), str(ctx.exception))
        finally:
            gen.DATA = old
            shutil.rmtree(directory, ignore_errors=True)

    def test_the_real_document_passes(self):
        parsed = gen.parse(DOC)
        self.assertEqual(len(parsed["rows"]), 59)
        self.assertEqual(len(parsed["decided"]), 19)
        self.assertEqual(len(parsed["undecided"]), 40)


if __name__ == "__main__":
    unittest.main()
