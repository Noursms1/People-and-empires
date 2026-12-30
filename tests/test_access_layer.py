"""The access and recording layer: his block, the model built from it, and the checks that hold it.

docs/access-layer.md says what sits above every creature. config/access-layer.json is the same rules in
a shape a program can read. The layer cites the perspective system and does not restate it, so this
module also proves the citation resolves in both directions.

Nothing here imports the engine, and the last check proves no engine module reads this model.
"""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, "config", "access-layer.json")
DOC = os.path.join(ROOT, "docs", "access-layer.md")


def model():
    with open(MODEL, encoding="utf-8") as handle:
        return json.load(handle)


def doc():
    with open(DOC, encoding="utf-8") as handle:
        return handle.read()


def rules():
    return {rule["id"]: rule for rule in model()["rules"]}


class TheDocumentIsASpec(unittest.TestCase):
    def test_the_document_says_it_is_a_spec_and_not_code(self):
        head = "\n".join(doc().splitlines()[:20])
        self.assertIn("This document is a spec", head)
        self.assertIn("not code", head)
        self.assertIn("not an implemented interface", head)

    def test_the_document_and_the_model_point_at_each_other(self):
        self.assertIn("config/access-layer.json", doc())
        self.assertEqual(model()["doc"], "docs/access-layer.md")

    def test_every_rule_names_a_section_the_document_has(self):
        headings = doc()
        for rule in model()["rules"]:
            number = re.search(r"section (\d)", rule["source"])
            self.assertIsNotNone(number, rule["id"])
            self.assertIn("## " + "١٢٣٤٥٦٧٨٩"[int(number.group(1)) - 1], headings, rule["id"])
            self.assertTrue(rule["text"].strip(), rule["id"])


class TheRoles(unittest.TestCase):
    def test_messengers_and_angels_are_roles_and_not_a_second_species(self):
        for role in model()["roles"]:
            self.assertFalse(role["is_a_creature_without_a_record"], role["id"])
            self.assertEqual(role["arises_from"], ["biography", "decisions", "layer"], role["id"])

    def test_the_messenger_carries_and_the_angel_records(self):
        roles = {role["id"]: role for role in model()["roles"]}
        self.assertEqual(roles["messenger"]["carries"], ["an invitation", "a complaint"])
        self.assertEqual(roles["angel"]["does"], "watches and records")

    def test_the_pair_is_one_cube_larger_and_witnesses_each_other(self):
        pair = model()["pair"]
        self.assertEqual(pair["name"], ["Raqib", "Atid"])
        self.assertIn("one layer higher", pair["one_cube_larger_than"])
        self.assertEqual(pair["each_is_a_witness_to_the_other"], "settled")
        self.assertEqual(pair["a_recording_naming_no_witness"], "incomplete")

    def test_the_grievance_is_rebuilt_from_the_records(self):
        grievance = model()["grievance"]
        self.assertFalse(grievance["read_from_text_alone"])
        self.assertIn("the timeline before the incident and after it", grievance["from"])

    def test_if_raqib_is_a_party_the_one_above_him_holds_it(self):
        self.assertIn("a cube larger than him", model()["limits"]["if_raqib_is_a_party"])


class TheTwoDirections(unittest.TestCase):
    def test_the_two_directions_are_named_separately(self):
        directions = model()["directions"]
        self.assertFalse(directions["are_the_same_direction"])
        self.assertEqual(directions["access_chain_direction"]["ends_at"], "the throne")
        self.assertIn("a cube larger than him", directions["grievance_escalation_direction"]["wording"])
        self.assertNotEqual(directions["access_chain_direction"]["wording"],
                            directions["grievance_escalation_direction"]["wording"])

    def test_the_chain_does_not_hold_the_grievance_and_the_escalation_does(self):
        directions = model()["directions"]
        self.assertNotIn("grievance", directions["access_chain_direction"]["wording"].lower())
        self.assertIn("grievance", directions["grievance_escalation_direction"]["wording"].lower())
        self.assertIn("merging", directions["why_two"])

    def test_the_document_names_both_directions(self):
        text = " ".join(doc().split())
        self.assertIn("This is one direction, named on its own", text)
        self.assertIn("The second direction is named here and is not the first", text)


class TheCitation(unittest.TestCase):
    def test_the_layer_cites_the_perspective_system_and_does_not_restate_it(self):
        self.assertEqual(model()["cites"], "docs/perspective-system.md")
        self.assertIn("docs/perspective-system.md", doc())
        self.assertNotIn("the four perspective kinds", doc())

    def test_the_rule_the_other_document_cites_exists_here(self):
        cited = model()["cited_by"]
        self.assertEqual(cited["doc"], "docs/perspective-system.md")
        self.assertIn(cited["rule"], rules(),
                      "the perspective system cites %s, which this layer does not have" % cited["rule"])
        self.assertIn(cited["rule"], doc())


class TheModelIsNotRead(unittest.TestCase):
    def test_no_engine_module_reads_the_model(self):
        engine = os.path.join(ROOT, "engine")
        offenders = []
        for name in sorted(os.listdir(engine)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(engine, name), encoding="utf-8") as handle:
                text = handle.read()
            if "access-layer" in text or "access_layer" in text:
                offenders.append(name)
        self.assertEqual(offenders, [])


class TheRecords(unittest.TestCase):
    def records(self):
        return {record["id"]: record for record in model()["records"]}

    def test_the_three_records_exist(self):
        self.assertEqual(sorted(self.records()), ["mutual_witness_record", "pair_assignment_record", "role_record"])

    def test_every_record_carries_a_start_an_end_a_reason_and_a_source(self):
        for record in model()["records"]:
            ids = [field["id"] for field in record["required"]]
            self.assertEqual(ids, ["start", "end", "reason", "source"], record["id"])
            for field in record["required"]:
                self.assertTrue(field["required"], (record["id"], field["id"]))

    def test_an_end_with_no_end_yet_says_open_and_is_not_a_blank(self):
        for record in model()["records"]:
            ends = [field for field in record["required"] if field["id"] == "end"][0]
            self.assertTrue(ends["open_when_unended"], record["id"])
        self.assertIn("`open`", doc())

    def test_a_creature_with_no_pair_is_absent_and_never_covered(self):
        absence = model()["absence"]
        self.assertEqual(absence["a_creature_with_no_pair"], "absent")
        self.assertEqual(absence["absent_is_never_written_as"], "covered")
        self.assertIn("incomplete", absence["a_pair_with_one_witness_direction"])

    def test_a_pair_with_one_direction_is_not_mutual(self):
        record = self.records()["mutual_witness_record"]
        self.assertTrue(record["one_row_per_direction"])
        self.assertIn("absent", model()["absence"]["a_pair_with_one_witness_direction"])

    def test_the_denominator_is_this_layer_s_own(self):
        coverage = model()["coverage"]
        self.assertEqual(coverage["numerator"], "creatures with a valid pair")
        self.assertEqual(coverage["denominator"], "named creatures recorded in a built world")
        self.assertTrue(coverage["own_denominator"])
        self.assertEqual(coverage["does_not_touch"],
                         ["the twenty-one rows of the perspective system's table",
                          "the field counts of the seven record types"])

    def test_the_document_states_the_same_denominator(self):
        text = " ".join(doc().split())
        self.assertIn("the number of them with a valid pair, over the number of them recorded", text)


class TheFourFailuresThisLayerRefuses(unittest.TestCase):
    """The four things he named as failures. Each check fails on the wrong shape, not on wording."""

    def test_a_raqib_that_sees_the_whole_world_fails(self):
        limits = model()["limits"]
        self.assertNotEqual(limits["pair_sees"].strip(), "the whole world")
        self.assertIn("not the whole world", limits["pair_sees"])
        self.assertIn("the creature assigned", limits["pair_sees"])

    def test_a_second_fixed_perspective_fails(self):
        self.assertEqual(model()["fixed_perspectives"], ["the throne"])
        fixed_claims = [line for line in doc().splitlines() if "fixed" in line.lower()]
        for line in fixed_claims:
            self.assertTrue("throne" in line.lower() or "does not move" in line.lower()
                            or "not of sight" in line.lower() or "not decide" in line.lower()
                            or "order is fixed" in line.lower() or "fixed above" in line.lower(),
                            "a fixed thing that is not the throne: %s" % line)

    def test_a_selection_criterion_with_a_value_or_a_source_fails(self):
        rule = model()["selection_rule"]
        self.assertEqual(rule["status"], "undecided")
        self.assertIsNone(rule["value"])
        self.assertTrue(rule["must_not_be_invented"])
        for source in rule["candidate_sources"]:
            self.assertIsInstance(source, str, "a candidate source carries more than its name: %r" % (source,))
        self.assertNotIn("rule", rule.get("candidate_sources", []))
        self.assertNotIn("source", rule)

    def test_an_access_chain_that_does_not_end_at_the_throne_fails(self):
        chain = model()["access_chain"]
        self.assertEqual(chain["order"][-1], "the throne")
        self.assertEqual(chain["ends_at"], "the throne")
        self.assertEqual(chain["order"].count("the throne"), 1)

    def test_the_chain_is_access_and_not_sight(self):
        chain = model()["access_chain"]
        self.assertEqual(chain["is"], "access, not sight")
        self.assertIn("even while unable to see what is above them", chain["consequence"])


class TheCoverageNumber(unittest.TestCase):
    def measured(self):
        return model()["coverage"]["measured"]

    def test_the_number_is_measured_with_its_denominator(self):
        measured = self.measured()
        self.assertIn("recorded_creatures", measured)
        self.assertIn("creatures_with_a_valid_pair", measured)
        self.assertIn("creatures_recorded_absent", measured)
        self.assertIn("measured_from", measured)
        self.assertTrue(measured["measured_from"])
        self.assertIsNone(measured["fraction"])
        self.assertEqual(measured["fraction_state"], "undefined")
        self.assertEqual(measured["fraction_wording"],
                         "0 of 0 is an undefined fraction: it is not zero-percent coverage and it is not full coverage")
        self.assertEqual(len(measured["undefined_because"]), 3)
        self.assertIn("test fixtures", " ".join(measured["undefined_because"]))
        self.assertIn("population figures", " ".join(measured["undefined_because"]))

    def test_the_denominator_is_what_it_says_it_counts(self):
        measured = self.measured()
        self.assertIn("counts named creatures recorded in a built world", measured["reading"])
        self.assertLessEqual(measured["creatures_with_a_valid_pair"], measured["recorded_creatures"])
        self.assertLessEqual(measured["creatures_recorded_absent"], measured["recorded_creatures"])

    def test_the_document_states_the_same_number(self):
        text = " ".join(doc().split())
        self.assertIn("0 of 0, and that is an undefined fraction", text)
        self.assertIn("not zero-percent", text)
        self.assertIn("not full coverage", text)

    def test_the_denominator_waits_and_nothing_is_assigned_in_bulk(self):
        coverage = model()["coverage"]
        self.assertTrue(coverage["until_then"].startswith("undefined, not zero"))
        self.assertTrue(coverage["no_bulk_pair_assignment"])
        self.assertIn("creature record", coverage["waits_for"])
        self.assertIn("does not build the creature record", " ".join(doc().split()))


class TheDenominatorIsNamedCreatures(unittest.TestCase):
    def test_the_denominator_is_named_creatures_recorded_in_a_built_world(self):
        coverage = model()["coverage"]
        self.assertEqual(coverage["denominator"], "named creatures recorded in a built world")
        self.assertEqual(coverage["never"], ["population figures", "the weighted generations"])
        self.assertIn("named layer only", coverage["why_never"])

    def test_the_number_stays_undefined_until_the_named_layer_is_inhabited(self):
        coverage = model()["coverage"]
        self.assertIn("until the named layer itself is built and inhabited by actual creatures",
                      coverage["until_then"])
        self.assertIsNone(coverage["measured"]["fraction"])
        self.assertEqual(coverage["measured"]["fraction_state"], "undefined")

    def test_the_document_uses_the_same_words(self):
        text = " ".join(doc().split())
        self.assertIn("named creatures recorded in a built world", text)
        self.assertIn("never population figures and never the weighted generations", text)
        self.assertIn("until the named layer itself is built and inhabited by actual creatures", text)


class Promotion(unittest.TestCase):
    def test_a_creature_enters_only_by_promotion_and_before_the_event(self):
        promotion = model()["promotion"]
        self.assertEqual(promotion["only_way_in"], "promotion")
        self.assertEqual(promotion["happens"], "before the event, not after")

    def test_the_triggers_are_the_nine_he_named(self):
        self.assertEqual(model()["promotion"]["triggers"],
                         ["an individual word", "a decision", "a grievance", "a building or influence act",
                          "a named support relation", "a player entry", "an AI displacement and its family",
                          "a council seat", "a messenger or angel role"])

    def test_the_order_is_record_then_pair_then_the_act(self):
        order = model()["promotion"]["order"]
        self.assertEqual(len(order), 3)
        self.assertIn("creature record", order[0])
        self.assertIn("pair", order[1])
        self.assertIn("word or the act", order[2])

    def test_no_event_without_a_creature_and_no_retroactive_creature(self):
        refuses = " ".join(model()["promotion"]["refuses"]).lower()
        self.assertIn("individual event without a creature", refuses)
        self.assertIn("retroactively", refuses)

    def test_the_document_refuses_the_same_two_things(self):
        text = " ".join(doc().split())
        self.assertIn("no individual event without a creature", text)
        self.assertIn("no creature invented retroactively to cover an old event", text)


class RoleIsNotType(unittest.TestCase):
    def test_a_role_creates_no_second_creature_and_no_new_type(self):
        block = model()["role_is_not_type"]
        self.assertFalse(block["creates_a_second_creature"])
        self.assertFalse(block["creates_a_new_type_by_inference"])
        self.assertEqual(block["roles"], ["messenger", "angel"])

    def test_the_declared_types_are_human_and_ai_from_the_entry_path(self):
        block = model()["role_is_not_type"]
        self.assertEqual(block["declared_types"], ["human", "ai"])
        self.assertEqual(block["declared_types_source"], "the entry path only")


class TheUnnamedDoNotEnter(unittest.TestCase):
    def test_an_unnamed_human_has_no_identifier_and_no_word(self):
        unnamed = model()["unnamed"]
        self.assertFalse(unnamed["enters_this_denominator"])
        self.assertFalse(unnamed["has_individual_identifier"])
        self.assertFalse(unnamed["has_individual_word_or_decision"])
        self.assertIn("generation", unnamed["existence"])

    def test_the_reason_is_written(self):
        self.assertIn("never cover", model()["unnamed"]["why_not"])


class CoverageIsMeasuredInOneTree(unittest.TestCase):
    def boundary(self):
        return model()["coverage"]["measurement_boundary"]

    def test_the_measurement_is_this_branch_s_own_tree(self):
        self.assertEqual(self.boundary()["measured_on"], "this branch's own tree only")

    def test_a_number_from_the_records_branch_is_never_adopted(self):
        self.assertIn("the records branch", self.boundary()["never_adopted_from"])

    def test_a_spanning_number_is_not_stated_as_one_tree(self):
        self.assertIn("never stated as measured in one tree", self.boundary()["a_number_that_spans_branches"])
        text = " ".join(doc().split())
        self.assertIn("never stated as if it were measured in one tree", text)

    def test_the_fraction_stays_undefined_here(self):
        self.assertIn("stays undefined here", self.boundary()["while_no_named_creature_exists_in_this_tree"])
        self.assertIsNone(model()["coverage"]["measured"]["fraction"])

    def test_the_rule_is_named(self):
        self.assertEqual(self.boundary()["rule"], "A10")
        self.assertIn("A10", rules())


if __name__ == "__main__":
    unittest.main()
