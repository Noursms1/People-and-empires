"""The creature record: identity across lives, an ordered biography, and the ascent gate.

Fixtures first. The contract these tests hold is the owner's, quoted where it decides a shape:

- a creature has three possible paths in the seventh layer: heaven, hell, or service of the throne;
- reaching the higher layers does not put a creature into the seventh layer: it makes it eligible to
  file a joining request, and the joining itself is by permission;
- the outcome matches the biography: its conscious decisions, the layers it crossed, its experiences
  in the lives it entered, every part in its order, and its feeling during each part;
- the biography record is not reset with a new life;
- no criteria, weights or thresholds for the judgment are invented.

The layer definition is not this module's to decide. docs/life-plan-design.md carries the row
"تعريف طبقات العالم" as undecided with its owner UNASSIGNED, and engine/layer_rule.py refuses a world
that declares layers while that holds. So a biography entry records the layer as unknown with that
reason instead of a guessed label, and entering a layer is refused while the row is undecided. The
last test in this file reads the row from the document, so the two cannot drift apart.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.creature import (  # noqa: E402
    Ascent,
    Biography,
    CreatureError,
    JUDGMENT_REFUSAL,
    LAYER_ENTRY_REFUSAL,
    PATHS,
    SeventhLayerPaths,
    LayerDefinition,
)

FIX = os.path.join(ROOT, "tests", "fixtures", "creature")
DOC = os.path.join(ROOT, "docs", "life-plan-design.md")


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return json.load(handle)


def golden(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return handle.read().strip()


def layer_row():
    with open(DOC, encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("| تعريف طبقات العالم |"):
                return [cell.strip() for cell in line.strip().strip("|").split("|")]
    raise AssertionError("صف «تعريف طبقات العالم» مش موجود في المستند")


def filled_biography():
    data = fx("biography_lives.json")
    biography = Biography(data["creature"]["id"])
    definition = LayerDefinition(**data["layer_definition"])
    for life in data["lives"]:
        if life["life"] > 1:
            biography.begin_life()
        for part in life["parts"]:
            biography.add(definition, feeling=part["feeling"], deed=part["deed"],
                          decision=part["decision"])
    return data, biography


class BiographyRecord(unittest.TestCase):
    def test_parts_keep_their_order_life_and_feeling(self):
        _, biography = filled_biography()
        self.assertEqual([entry.part for entry in biography.entries], [1, 2, 3])
        self.assertEqual([entry.life for entry in biography.entries], [1, 1, 2])
        self.assertEqual(biography.entries[2].feeling, "غضب")
        self.assertEqual(biography.entries[0].decision, "يسيب البيت")

    def test_a_new_life_does_not_reset_the_record(self):
        _, biography = filled_biography()
        before = len(biography.entries)
        biography.begin_life()
        self.assertEqual(len(biography.entries), before)
        self.assertEqual(biography.life, 3)

    def test_a_part_without_a_feeling_is_refused(self):
        biography = Biography("creature-01")
        with self.assertRaises(CreatureError):
            biography.add(LayerDefinition("مقرر", "صاحب اللعبة"), feeling="", deed="مشي")

    def test_a_decision_and_its_reaction_are_recorded_together(self):
        biography = Biography("creature-01")
        entry = biography.add(LayerDefinition("مقرر", "صاحب اللعبة"), feeling="سيطرة",
                              deed="فرض", decision="bind", reaction="التزمت", layer="layer-1")
        self.assertEqual(entry.decision, "bind")
        self.assertEqual(entry.reaction, "التزمت")

    def test_a_part_without_a_deed_is_refused(self):
        biography = Biography("creature-01")
        with self.assertRaises(CreatureError):
            biography.add(LayerDefinition("مقرر", "صاحب اللعبة"), feeling="خوف", deed="")


class LayerOnTheRecord(unittest.TestCase):
    def test_an_undecided_layer_definition_records_unknown_with_its_reason(self):
        _, biography = filled_biography()
        entry = biography.entries[0]
        self.assertIsNone(entry.layer)
        self.assertEqual(entry.layer_status, "unknown")
        self.assertIn("تعريف طبقات العالم", entry.layer_reason)

    def test_a_decided_layer_definition_records_the_label(self):
        biography = Biography("creature-01")
        entry = biography.add(LayerDefinition("مقرر", "صاحب اللعبة"), feeling="خوف",
                              deed="خرج", layer="layer-1")
        self.assertEqual(entry.layer, "layer-1")
        self.assertEqual(entry.layer_status, "recorded")


    def test_a_decided_definition_keeps_a_label_for_every_part(self):
        biography = Biography("creature-01")
        decided = LayerDefinition(**fx("layer_definition_decided.json"))
        biography.add(decided, feeling="خوف", deed="خرج", layer="layer-1")
        biography.begin_life()
        biography.add(decided, feeling="رهبة", deed="طلع", layer="layer-2")
        self.assertEqual([entry.layer for entry in biography.entries], ["layer-1", "layer-2"])
        self.assertEqual([entry.layer_status for entry in biography.entries],
                         ["recorded", "recorded"])


class AscentGate(unittest.TestCase):
    def test_reaching_a_higher_layer_makes_eligible_and_does_not_enter(self):
        ascent = Ascent("creature-01")
        ascent.become_eligible(reached_layer_above=True, source="سيرة: طلع من طبقة أدنى")
        self.assertEqual(ascent.state, "eligible")
        biography = Biography("creature-01")
        with self.assertRaises(CreatureError):
            ascent.enter(LayerDefinition("مقرر", "صاحب اللعبة"), "layer-7", biography,
                         feeling="رهبة", deed="دخل")

    def test_a_creature_that_did_not_reach_a_higher_layer_cannot_become_eligible(self):
        ascent = Ascent("creature-01")
        with self.assertRaises(CreatureError):
            ascent.become_eligible(reached_layer_above=False, source="لا حاجة")

    def test_a_request_before_eligibility_is_refused(self):
        ascent = Ascent("creature-01")
        with self.assertRaises(CreatureError):
            ascent.request_join("seventh_layer", reason="اجتهاد", evidence=("سجل",))

    def test_joining_is_by_permission_with_a_scope_reason_and_evidence(self):
        ascent = Ascent("creature-01")
        ascent.become_eligible(reached_layer_above=True, source="سيرة")
        ascent.request_join("seventh_layer", reason="اجتهاد واستحقاق", evidence=("سجل الأفعال",))
        self.assertEqual(ascent.state, "requested")
        with self.assertRaises(CreatureError):
            ascent.grant(scope="promotion", reason="", evidence=("سجل الأفعال",))
        with self.assertRaises(CreatureError):
            ascent.grant(scope="promotion", reason="اجتهاد", evidence=())
        with self.assertRaises(CreatureError):
            ascent.grant(scope="على طول", reason="اجتهاد", evidence=("سجل الأفعال",))
        ascent.grant(scope="promotion", reason="اجتهاد واستحقاق", evidence=("سجل الأفعال",))
        self.assertEqual(ascent.state, "granted")
        self.assertEqual(ascent.permission["scope"], "promotion")

    def test_entry_is_refused_while_the_layer_definition_is_undecided(self):
        ascent = Ascent("creature-01")
        ascent.become_eligible(reached_layer_above=True, source="سيرة")
        ascent.request_join("seventh_layer", reason="اجتهاد", evidence=("سجل الأفعال",))
        ascent.grant(scope="visit", reason="اجتهاد", evidence=("سجل الأفعال",))
        biography = Biography("creature-01")
        with self.assertRaises(CreatureError) as caught:
            ascent.enter(LayerDefinition("غير مقرر", "UNASSIGNED"), "layer-7", biography,
                         feeling="رهبة", deed="دخل")
        self.assertEqual(str(caught.exception), golden("expected_layer_entry_refusal.txt"))

    def test_entry_on_a_decided_layer_is_recorded_in_the_biography(self):
        ascent = Ascent("creature-01")
        ascent.become_eligible(reached_layer_above=True, source="سيرة")
        ascent.request_join("seventh_layer", reason="اجتهاد", evidence=("سجل الأفعال",))
        ascent.grant(scope="residence", reason="اجتهاد", evidence=("سجل الأفعال",))
        biography = Biography("creature-01")
        entry = ascent.enter(LayerDefinition("مقرر", "صاحب اللعبة"), "layer-7", biography,
                            feeling="رهبة", deed="دخل")
        self.assertEqual(entry.layer, "layer-7")
        self.assertEqual(len(biography.entries), 1)


class TheThreePaths(unittest.TestCase):
    def test_the_three_paths_are_represented_with_their_criteria_undecided(self):
        paths = SeventhLayerPaths()
        self.assertEqual(tuple(paths.paths), PATHS)
        for path in PATHS:
            self.assertIsNone(paths.paths[path]["outcome"])
            self.assertEqual(paths.paths[path]["criteria"], "undecided")

    def test_the_judgment_basis_is_built_from_the_record_s_decisions_and_deeds(self):
        # delegated: the seventh-layer judgment comes from the full biography with reasons and
        # evidence, no scalar and no thresholds. The criteria themselves stay undecided.
        _, biography = filled_biography()
        paths = SeventhLayerPaths()
        record = paths.judge(biography)
        self.assertEqual(record["creature"], "creature-01")
        self.assertEqual(record["parts"], 3)
        self.assertEqual(record["lives"], 2)
        # reasons are the record's conscious decisions, in order, with the part and the life
        self.assertEqual([reason["part"] for reason in record["reasons"]], [1, 3])
        self.assertEqual([reason["decision"] for reason in record["reasons"]],
                         ["يسيب البيت", "يرفض الأمر"])
        # evidence is the record's deeds, all of them, in order
        self.assertEqual([item["part"] for item in record["evidence"]], [1, 2, 3])
        self.assertEqual(record["evidence"][1]["deed"], "وصل المدينة")
        self.assertIsNone(record["path"])
        self.assertEqual(record["criteria"], "undecided")
        self.assertIsNone(record["scalar"])
        self.assertEqual(record["scalar_status"], "no_scalar_by_decision")

    def test_a_biography_with_no_recorded_decision_shows_that_in_its_basis(self):
        biography = Biography("creature-01")
        biography.add(LayerDefinition("مقرر", "صاحب اللعبة"), feeling="هدوء", deed="قعد")
        record = SeventhLayerPaths().judge(biography)
        self.assertEqual(record["reasons"], ())
        self.assertEqual(record["decisions_recorded"], 0)
        self.assertEqual(len(record["evidence"]), 1)

    def test_an_empty_biography_is_not_a_basis_for_a_judgment(self):
        paths = SeventhLayerPaths()
        with self.assertRaises(CreatureError):
            paths.judge(Biography("creature-01"))

    def test_a_decision_without_criteria_refuses_and_with_them_needs_reasons_and_evidence(self):
        paths = SeventhLayerPaths()
        with self.assertRaises(CreatureError) as caught:
            paths.decide("heaven", reasons=("اجتهاد",), evidence=("سجل",), criteria_source="")
        self.assertEqual(str(caught.exception), golden("expected_judgment_refusal.txt"))
        self.assertEqual(str(caught.exception), JUDGMENT_REFUSAL)
        with self.assertRaises(CreatureError):
            paths.decide("heaven", reasons=(), evidence=("سجل",), criteria_source="قراره")
        with self.assertRaises(CreatureError):
            paths.decide("heaven", reasons=("اجتهاد",), evidence=(), criteria_source="قراره")
        record = paths.decide("heaven", reasons=("اجتهاد",), evidence=("سجل",),
                              criteria_source="قرار صاحب اللعبة")
        self.assertEqual(record["path"], "heaven")
        self.assertEqual(record["reasons"], ("اجتهاد",))
        self.assertEqual(record["evidence"], ("سجل",))

    def test_an_outcome_without_a_criteria_source_is_refused(self):
        paths = SeventhLayerPaths()
        with self.assertRaises(CreatureError):
            paths.record_outcome("heaven", "جنة", criteria_source="")
        paths.record_outcome("heaven", "جنة", criteria_source="قرار صاحب اللعبة في تاريخ")
        self.assertEqual(paths.paths["heaven"]["outcome"], "جنة")
        self.assertEqual(paths.paths["heaven"]["criteria"], "قرار صاحب اللعبة في تاريخ")

    def test_a_path_outside_the_three_is_refused(self):
        paths = SeventhLayerPaths()
        with self.assertRaises(CreatureError):
            paths.record_outcome("limbo", "مكان رابع", criteria_source="مصدر")


class TheRowThisModuleDependsOn(unittest.TestCase):
    def test_the_layer_definition_row_is_still_undecided_and_unassigned(self):
        cells = layer_row()
        self.assertTrue(cells[2].startswith("غير مقرر"))
        self.assertEqual(cells[4], "UNASSIGNED")
        self.assertEqual(cells[5], "UNASSIGNED")


if __name__ == "__main__":
    unittest.main()
