"""The payload holds each fact once, and the loader refuses it when it does not."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import values_validate as vv  # noqa: E402

DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")


def draft():
    return json.load(open(DRAFT, encoding="utf-8"))


class OneOwner(unittest.TestCase):
    def test_the_draft_is_valid(self):
        self.assertEqual(vv.violations(draft()), [])

    def test_the_detail_adds_up_to_the_cap(self):
        self.assertEqual(vv.category_totals(draft()), {"full": 1205, "light": 157})

    def test_a_second_total_is_refused(self):
        d = draft()
        d["samples"]["life"]["named_cap_full"] = {"value": 1205, "unit": "persons", "meaning": "dup", "doc_name": "سقف الطبقة المسمّاة"}
        self.assertTrue(any("one owner" in v for v in vv.violations(d)))

    def test_a_detail_that_does_not_add_up_is_refused(self):
        d = draft()
        d["samples"]["life"]["named_category_spies"]["value"] = 31
        self.assertTrue(any("does not add up" in v for v in vv.violations(d)))

    def test_advisers_above_the_government_category_are_refused(self):
        d = draft()
        d["samples"]["life"]["advisers_light"]["value"] = 13
        self.assertTrue(any("advisers_light" in v for v in vv.violations(d)))

    def test_an_undecided_value_inside_the_payload_is_refused(self):
        d = draft()
        d["formulas"]["life"]["creation_demand_ratio"]["value"] = None
        self.assertTrue(any("undecided constant inside" in v for v in vv.violations(d)))
