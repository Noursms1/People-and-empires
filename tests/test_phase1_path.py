"""Phase ١ is a path that runs and refuses by name. This file is what holds it to that.

كل ثابت غير مقرر وكل قرار هيكلي غير مقرر له اختبار بيثبت إن الرفض بيسمّيه. واختبارات الضمان بتمنع
الطريق اللي بيخترع: خلية بتتولد، عدد بيتحسب من مفتاح مفترض، أو قيمة افتراضية بتقف مكان الغايب.
"""
import ast
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import life_key, phase1, tick_zero  # noqa: E402

DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")
SIGNED = os.path.join(ROOT, "config", "values", "v0.4.json")

UNDECIDED_CONSTANTS = ["انتقائية الخصوبة", "توزيع الوفيات", "انتقائية الهجرة",
                       "التوزيع الابتدائي للخلايا", "إطار العشرات الابتدائي"]
STRUCTURAL = {"key": ["النوع", "حضر/ريف"],
              "frame": "وحدة إطار العشرات ومقامه",
              "flow": "تعريف تدفق الهجرة وإشارته وتركيبه",
              "fertility": "تركيبة الخصوبة"}
MODULES = ["engine/phase1.py", "engine/life_key.py", "engine/tick_zero.py"]


def payload(path=DRAFT):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def step(result, name):
    return [s for s in result.steps if s.name == name][0]


def names(s):
    return [b["name"] for b in s.blockers]


def code_only(path):
    """The module's lines without its docstrings and comments: what actually runs."""
    with open(path, encoding="utf-8") as f:
        src = f.read()
    tree = ast.parse(src)
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) \
                    and isinstance(first.value.value, str):
                skip.update(range(first.lineno, (first.end_lineno or first.lineno) + 1))
    return "\n".join(line for i, line in enumerate(src.splitlines(), 1)
                     if i not in skip and not line.strip().startswith("#"))


class TheFiveUndecidedConstants(unittest.TestCase):
    """One test per constant: the loader's refusal names it, and it is not replaced by anything."""

    def assert_named(self, name):
        result = phase1.run()
        self.assertIn(name, names(step(result, "load")))

    def test_انتقائية_الخصوبة_is_named(self):
        self.assert_named("انتقائية الخصوبة")

    def test_توزيع_الوفيات_is_named(self):
        self.assert_named("توزيع الوفيات")

    def test_انتقائية_الهجرة_is_named(self):
        self.assert_named("انتقائية الهجرة")

    def test_التوزيع_الابتدائي_للخلايا_is_named(self):
        self.assert_named("التوزيع الابتدائي للخلايا")

    def test_إطار_العشرات_الابتدائي_is_named(self):
        self.assert_named("إطار العشرات الابتدائي")


class TheFourStructuralDecisions(unittest.TestCase):
    """One test per decision: the path refuses and says which decision it is waiting on."""

    def test_sex_and_urban_are_named_by_the_key(self):
        result = phase1.run()
        self.assertEqual(sorted(names(step(result, "key"))), sorted(STRUCTURAL["key"]))
        for b in step(result, "key").blockers:
            self.assertIn("schema.life", b["absent_from"])

    def test_the_decile_frame_unit_is_named(self):
        self.assertIn(STRUCTURAL["frame"], names(step(phase1.run(), "tick_zero")))

    def test_the_migration_flow_definition_is_named(self):
        self.assertIn(STRUCTURAL["flow"], names(step(phase1.run(), "tick_zero")))

    def test_the_fertility_combination_is_named(self):
        self.assertIn(STRUCTURAL["fertility"], names(step(phase1.run(), "tick_zero")))


class ThePathRefusesInsteadOfInventing(unittest.TestCase):
    def test_no_cell_is_emitted_when_the_path_is_blocked(self):
        result = phase1.run()
        self.assertTrue(result.blocked)
        self.assertEqual(result.cells, 0)

    def test_the_generator_refuses_before_its_first_cell(self):
        gen = tick_zero.generate(payload(), shape=None)
        with self.assertRaises(tick_zero.TickZeroBlocked) as ctx:
            next(gen)
        self.assertEqual(len(ctx.exception.missing), 8)

    def test_the_key_refuses_instead_of_assuming_seven_or_nine_dimensions(self):
        with self.assertRaises(life_key.KeyUndecided) as ctx:
            life_key.key_shape(payload())
        self.assertEqual(len(ctx.exception.missing), 2)
        self.assertEqual(sorted(m["name"] for m in ctx.exception.missing), ["النوع", "حضر/ريف"])

    def test_no_cell_count_is_computed_anywhere_in_the_phase_one_modules(self):
        # 417,600 و208,800 و3,340,800 و8,352,000 و182,400 أرقام المستند: مفيش واحد فيهم في الكود
        for module in MODULES:
            with open(os.path.join(ROOT, module), encoding="utf-8") as f:
                text = f.read()
            for number in ("417600", "417,600", "208800", "208,800", "3340800", "3,340,800",
                           "8352000", "8,352,000", "182400", "182,400"):
                self.assertNotIn(number, text, "%s carries %s" % (module, number))

    def test_no_blocked_input_has_a_value_in_the_modules(self):
        blocked = UNDECIDED_CONSTANTS + STRUCTURAL["key"] + [STRUCTURAL["frame"],
                                                            STRUCTURAL["flow"],
                                                            STRUCTURAL["fertility"]]
        for module in MODULES:
            text = code_only(os.path.join(ROOT, module))
            for name in blocked:
                self.assertNotIn(name, text, "%s carries a value for %s" % (module, name))


class TheReport(unittest.TestCase):
    def test_the_run_records_the_payload_it_read_and_its_version(self):
        result = phase1.run()
        self.assertTrue(result.payload_path.endswith("v0.6.draft.json"))
        self.assertTrue(result.version)

    def test_every_blocker_carries_a_source(self):
        for s in phase1.run().steps:
            for b in s.blockers:
                self.assertTrue(b.get("source"), "%s has a blocker with no source: %r" % (s.name, b))
                self.assertIn("life-plan-design.md", b["source"])

    def test_the_needs_list_is_every_missing_input_once_in_path_order(self):
        result = phase1.run()
        needed = [b["name"] for b in result.needs()]
        self.assertEqual(len(needed), 10)
        self.assertEqual(len(set(needed)), 10)
        self.assertEqual(needed[0], "انتقائية الخصوبة")
        self.assertEqual(needed[-1], "تركيبة الخصوبة")


class TheSignedFileHoldsNoneOfIt(unittest.TestCase):
    def test_v0_4_is_refused_for_all_fifteen_rows(self):
        result = phase1.run(SIGNED)
        self.assertEqual(len(step(result, "load").blockers), 15)
        self.assertEqual(result.cells, 0)


if __name__ == "__main__":
    unittest.main()
