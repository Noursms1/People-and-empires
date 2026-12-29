"""The loader contract: a stage announces what it reads, and a payload missing a row is refused.

`docs/life-plan-design.md:440` is the contract, and this file is what holds it. Two things are tested:
the refusal (by name, for every absent row, with no partial result) and the declaration's agreement with
the document (one row per stage-١ row, both ways), so the fixture cannot drift from the inventory.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from engine import stage_constants as sc  # noqa: E402
import page_inventory as gen  # noqa: E402

DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")
DECL = os.path.join(ROOT, "config", "life", "stage_1.json")
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")

STAGE_ONE_UNDECIDED = ["انتقائية الخصوبة", "توزيع الوفيات", "انتقائية الهجرة",
                       "التوزيع الابتدائي للخلايا", "إطار العشرات الابتدائي"]


def draft():
    with open(DRAFT, encoding="utf-8") as f:
        return json.load(f)


class TheRefusal(unittest.TestCase):
    def test_stage_one_is_refused_by_the_draft_and_the_five_are_named(self):
        with self.assertRaises(sc.MissingConstant) as ctx:
            sc.load(draft(), sc.declaration(DECL))
        self.assertEqual(sorted(ctx.exception.missing), sorted(STAGE_ONE_UNDECIDED))

    def test_a_missing_decided_row_is_refused_by_its_name(self):
        payload = draft()
        del payload["schema"]["life"]["age_bands"]
        with self.assertRaises(sc.MissingConstant) as ctx:
            sc.load(payload, sc.declaration(DECL))
        self.assertIn("شرائح العمر", ctx.exception.missing)

    def test_an_empty_value_is_refused_the_same_way_as_a_missing_key(self):
        payload = draft()
        payload["performance"]["tick_ms_per_country"]["value"] = None
        with self.assertRaises(sc.MissingConstant) as ctx:
            sc.load(payload, sc.declaration(DECL))
        self.assertIn("زمن التكة للدولة", ctx.exception.missing)

    def test_nothing_is_returned_when_one_row_is_missing(self):
        # a partial dict would let a stage run on half a payload, which is the fallback the rule forbids
        payload = draft()
        del payload["schema"]["life"]["professions"]
        with self.assertRaises(sc.MissingConstant):
            sc.load(payload, sc.declaration(DECL))


class TheValues(unittest.TestCase):
    def decided_only(self):
        decl = sc.declaration(DECL)
        return {"stage": decl["stage"], "reads": [r for r in decl["reads"] if r["path"]]}

    def test_the_ten_decided_rows_load_with_the_payload_values(self):
        values = sc.load(draft(), self.decided_only())
        self.assertEqual(len(values), 10)
        self.assertEqual(values["شرائح العمر"], 18)
        self.assertEqual(values["ميزانية التكة"], 90)
        self.assertEqual(values["الأقاليم"], 8)

    def test_a_declaration_with_a_duplicate_name_is_refused(self):
        decl = sc.declaration(DECL)
        decl["reads"].append(dict(decl["reads"][0]))
        directory = tempfile.mkdtemp(prefix="decl-")
        path = os.path.join(directory, "dup.json")
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(decl, f, ensure_ascii=False)
            with self.assertRaises(sc.DeclarationError):
                sc.declaration(path)
        finally:
            shutil.rmtree(directory, ignore_errors=True)


class TheDeclarationMatchesTheDocument(unittest.TestCase):
    def test_one_row_per_stage_one_row_both_ways(self):
        parsed = gen.parse(DOC)
        in_document = [r["cells"][0] for r in parsed["rows"] if r["cells"][5] == "١"]
        declared = [r["name"] for r in sc.declaration(DECL)["reads"]]
        self.assertEqual(sorted(declared), sorted(in_document))
        self.assertEqual(len(declared), 15)


if __name__ == "__main__":
    unittest.main()
