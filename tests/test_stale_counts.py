"""The retired counts, and the page's undecided blocks held to the document.

Each of these numbers was true at one commit and stayed readable after the inventory moved: 45 and 18
on the page, 38 in 05, 28 in the draft, 34 in the README. They are retired in one commit, and this file
is what stops them coming back by hand. It also holds the page's undecided blocks to the document's
blocking table byte for byte, the way 02 is held to its table.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import page_inventory as gen  # noqa: E402

DOC = os.path.join(ROOT, "docs", "life-plan-design.md")
DATA = os.path.join(ROOT, "page", "src", "data.ts")
DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")
README = os.path.join(ROOT, "README.md")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class Retired(unittest.TestCase):
    def test_the_page_carries_the_current_counts_and_not_the_retired_ones(self):
        src = read(DATA)
        self.assertNotIn("بالـ45", src)
        self.assertNotIn("الـ18 المقررة", src)
        self.assertIn("بالـ59", src)
        self.assertIn("الـ19 المقررة", src)

    def test_the_document_does_not_say_the_inventory_guards_thirty_eight(self):
        # the sentence carries the state, not a count: 38 was the phases plus the v0.5 row, and the
        # inventory guards 40. A count here is one more number to drift, so the sentence says where it lives.
        doc = read(DOC)
        self.assertNotIn("بيحرس الـ38", doc)
        self.assertIn("بيحرس عدد غير المقررة، وعدده في الجرد مش هنا", doc)

    def test_the_draft_note_carries_no_count(self):
        draft = read(DRAFT)
        self.assertNotIn("الـ28", draft)
        self.assertNotIn("الـ40 غير المقررة", draft)
        self.assertIn("وعددها في الجرد مش هنا", draft)

    def test_the_readme_does_not_carry_a_test_count(self):
        self.assertNotIn("34 اختبار", read(README))


class TheBlocksAreGenerated(unittest.TestCase):
    def test_the_page_block_is_the_document_table_rendered(self):
        src = read(DATA)
        start = src.index(gen.BLOCK_START)
        end = src.index(gen.BLOCK_END) + len(gen.BLOCK_END)
        self.assertEqual(src[start:end], gen.render_blocks(gen.parse(DOC)))

    def test_the_blocks_carry_every_blocking_row(self):
        parsed = gen.parse(DOC)
        rendered = gen.render_blocks(parsed)
        for row in parsed["blocking"]:
            self.assertIn("name: '%s'" % row["stage"].replace("'", "’"), rendered)
        self.assertIn("value: '13'", rendered)


if __name__ == "__main__":
    unittest.main()
