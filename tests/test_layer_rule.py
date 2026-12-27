"""Acceptance evidence for the layer rule: a fixture, a golden, and a test that breaks when it is violated.

The rule is the inventory row "تعريف طبقات العالم" in docs/life-plan-design.md: undecided, owner
UNASSIGNED, one row for all layers. A world that declares layers while that holds must be refused with
the exact message in tests/fixtures/layer_rule/expected_refusal.txt.
"""
import json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.layer_rule import refusal  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "layer_rule")
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")


def row():
    for line in open(DOC, encoding="utf-8"):
        if line.startswith("| تعريف طبقات العالم |"):
            return [c.strip() for c in line.strip().strip("|").split("|")]
    raise AssertionError("الصف مش موجود في المستند")


def world(name):
    return json.load(open(os.path.join(FIX, name), encoding="utf-8"))


class LayerRule(unittest.TestCase):
    def test_the_row_is_in_the_document_undecided_and_unassigned(self):
        c = row()
        self.assertTrue(c[2].startswith("غير مقرر"))
        self.assertEqual(c[4], "UNASSIGNED")
        self.assertEqual(c[5], "UNASSIGNED")

    def test_a_world_declaring_layers_is_refused_with_the_golden_message(self):
        c = row()
        golden = open(os.path.join(FIX, "expected_refusal.txt"), encoding="utf-8").read()
        self.assertEqual(refusal(world("world_with_layers.json"), c[2], c[4]), golden)

    def test_a_world_without_layers_is_accepted(self):
        c = row()
        self.assertIsNone(refusal(world("world_without_layers.json"), c[2], c[4]))

    def test_the_rule_is_what_refuses_and_removing_it_lets_the_world_through(self):
        # with the rule switched off the same world must no longer be refused; if this assertion fails,
        # the refusal came from something other than the rule, and the test would be measuring nothing
        c = row()
        os.environ["LAYER_RULE_OFF"] = "1"
        try:
            self.assertIsNone(refusal(world("world_with_layers.json"), c[2], c[4]))
        finally:
            os.environ.pop("LAYER_RULE_OFF", None)


if __name__ == "__main__":
    unittest.main()
