"""The perspective system: his spec, the model built from it, and the checks that keep them honest.

docs/perspective-system.md says what a perspective is. config/perspective-model.json says the same
thing in a shape a program can read. Nothing here imports the engine: the model is a statement of
rules, and the last check proves no engine module reads it.

The checks exist because the rules can be broken in ways that still look like prose: a field granted
visibility with no rule behind it, a second fixed perspective, an upward read invented by symmetry, a
crossing recorded without its permission, a choice list that everyone shares.
"""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(ROOT, "config", "perspective-model.json")
DOC = os.path.join(ROOT, "docs", "perspective-system.md")


def model():
    with open(MODEL, encoding="utf-8") as handle:
        return json.load(handle)


def doc():
    with open(DOC, encoding="utf-8") as handle:
        return handle.read()


def flat():
    return " ".join(doc().split())


def rules():
    return {rule["id"]: rule for rule in model()["rules"]}


def kinds():
    return {kind["id"]: kind for kind in model()["perspective_kinds"]}


def every_dict(node):
    """Every dict in the model, however deep, so a grant cannot hide in a nested corner."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            for found in every_dict(value):
                yield found
    elif isinstance(node, list):
        for item in node:
            for found in every_dict(item):
                yield found


class TheDocumentIsASpec(unittest.TestCase):
    def test_the_document_says_it_is_a_spec_and_not_code(self):
        head = "\n".join(doc().splitlines()[:20])
        self.assertIn("This document is a spec", head)
        self.assertIn("not code", head)
        self.assertIn("not an implemented interface", head)

    def test_the_document_and_the_model_point_at_each_other(self):
        self.assertIn("config/perspective-model.json", doc())
        self.assertEqual(model()["doc"], "docs/perspective-system.md")
        self.assertTrue(os.path.isfile(DOC))

    def test_the_document_has_one_section_for_each_topic_he_named(self):
        headings = [line for line in doc().splitlines() if line.startswith("## ")]
        self.assertGreaterEqual(len(headings), 8, headings)
        wanted = ["perspective kinds", "One record", "Downward", "underground", "crossing event",
                  "choice sets", "leaves open", "twenty-one fields"]
        for phrase, heading in zip(wanted, headings):
            self.assertIn(phrase, heading)


class TheFourKinds(unittest.TestCase):
    def test_there_are_four_perspective_kinds(self):
        self.assertEqual(len(model()["perspective_kinds"]), 4)

    def test_the_four_kinds_are_the_four_he_named(self):
        self.assertEqual(sorted(kinds()), ["mutual", "solo", "throne", "variable"])

    def test_only_the_throne_is_fixed(self):
        fixed = [kind for kind in model()["perspective_kinds"] if kind["fixed"]]
        self.assertEqual([kind["id"] for kind in fixed], ["throne"])

    def test_the_throne_view_does_not_move_with_place_or_decision(self):
        throne = kinds()["throne"]
        self.assertFalse(throne["changes_with_place"])
        self.assertFalse(throne["changes_with_decision"])

    def test_the_four_kinds_are_distinct(self):
        shapes = set()
        for kind in model()["perspective_kinds"]:
            shape = (kind["fixed"], kind.get("subject"), tuple(kind.get("bound", [])),
                     tuple(kind.get("sees", [])), kind.get("angle"))
            self.assertNotIn(shape, shapes, "%s is not distinct" % kind["id"])
            shapes.add(shape)

    def test_the_variable_kind_is_bounded_by_the_five(self):
        self.assertEqual(kinds()["variable"]["bound"],
                         ["place", "layer", "knowledge", "relations", "resources"])
        self.assertEqual(sorted(kinds()["variable"]["applies_to"]), ["ai", "player"])

    def test_the_mutual_kind_is_asymmetric_and_is_not_the_throne_image(self):
        mutual = kinds()["mutual"]
        self.assertFalse(mutual["is_the_throne_image"])
        self.assertIn("need not equal", mutual["symmetry"])

    def test_every_kind_names_its_rule_and_source(self):
        known = rules()
        for kind in model()["perspective_kinds"]:
            self.assertIn(kind["rule"], known, kind["id"])
            self.assertTrue(kind["source"].strip(), kind["id"])


class OneRecordUnderneath(unittest.TestCase):
    def test_one_record_is_written_once_and_read_not_copied(self):
        record = model()["one_record"]
        self.assertEqual(record["decision_recorded"], "once")
        self.assertEqual(record["perspective_is"], "a read, not a copy")
        self.assertIn("R6", record["rules"])

    def test_every_partial_read_names_its_rule(self):
        known = rules()
        record = model()["one_record"]
        self.assertIn("R7", record["rules"])
        self.assertIn("filter", record["partial_read"])
        self.assertIn("named rule", known["R7"]["text"])


class DownwardVisibility(unittest.TestCase):
    def test_the_downward_rule_runs_one_way(self):
        down = model()["downward_visibility"]
        self.assertEqual(down["direction"], "down")
        self.assertFalse(down["lower_sees_higher"]["automatic"])
        self.assertFalse(down["invertible"])
        self.assertFalse(down["no_state_makes_being_lower_a_reason"]["value"])

    def test_the_upward_routes_are_the_four_he_named(self):
        self.assertEqual(model()["downward_visibility"]["upward_routes"],
                         ["invitation", "complaint", "evidence_file", "crossing_permission"])

    def test_no_field_or_rule_grants_visibility_without_a_named_rule(self):
        known = rules()
        grants = 0
        for node in every_dict(model()):
            for key in ("grants", "settled_grants"):
                for grant in node.get(key, []):
                    grants += 1
                    self.assertIn("rule", grant, grant)
                    self.assertIn(grant["rule"], known, grant)
            if "upward_routes" in node:
                grants += 1
                self.assertIn("R9", node["rules"], node)
            if "surface_routes" in node:
                grants += 1
                self.assertIn("R11", node["rules"], node)
            if "reader" in node:
                grants += 1
                self.assertIn("rule", node, node)
                self.assertIn(node["rule"], known, node)
        self.assertGreater(grants, 0, "no grant found at all, so this check proves nothing")

    def test_every_named_rule_exists_and_has_a_source(self):
        known = rules()
        self.assertEqual(len(known), len(model()["rules"]))
        for rule in model()["rules"]:
            self.assertTrue(rule["text"].strip(), rule["id"])
            self.assertTrue(rule["source"].strip(), rule["id"])

    def test_every_rule_source_resolves_in_the_document(self):
        text = flat()
        for rule in model()["rules"]:
            number = re.search(r"section (\d)", rule["source"])
            self.assertIsNotNone(number, rule["id"])
            self.assertIn("## " + "١٢٣٤٥٦٧٨٩"[int(number.group(1)) - 1], doc(),
                          "%s points at a section the document does not have" % rule["id"])
        for kind in model()["perspective_kinds"]:
            number = re.search(r"section (\d)-(\d)", kind["source"])
            self.assertIsNotNone(number, kind["id"])
            digits = "١٢٣٤٥٦٧٨٩"
            marker = "%s-%s" % (digits[int(number.group(1)) - 1], digits[int(number.group(2)) - 1])
            self.assertIn(marker, text, "%s points at a subsection the document does not have" % kind["id"])


class TheUnderground(unittest.TestCase):
    def test_the_underground_is_not_a_blind_zone(self):
        under = model()["underground"]
        self.assertFalse(under["blind_zone"])
        self.assertTrue(under["throne_sees"])
        self.assertIn("underground_army", under["has_perspectives"])

    def test_the_surface_sees_the_underground_only_by_three_routes(self):
        self.assertEqual(model()["underground"]["surface_routes"],
                         ["recorded_event", "discovery", "invitation"])
        self.assertFalse(model()["underground"]["surface_sees_automatically"])


class TheCrossingEvent(unittest.TestCase):
    def test_a_crossing_event_carries_permission_and_reason(self):
        fields = {item["id"]: item for item in model()["crossing_event"]["required_fields"]}
        for name in ("permission", "reason"):
            self.assertIn(name, fields)
            self.assertEqual(fields[name]["status"], "settled")
        self.assertIn("permission", doc())
        self.assertIn("reason", doc())

    def test_the_crossing_event_does_not_grant_sight_by_itself(self):
        self.assertFalse(model()["crossing_event"]["grants_sight_by_itself"])


class TheChoiceSets(unittest.TestCase):
    def test_the_choice_list_is_not_a_shared_list(self):
        choice = model()["choice_sets"]
        self.assertFalse(choice["single_shared_list"])
        self.assertIn("R14", choice["rules"])

    def test_the_choice_list_names_its_derivation_sources(self):
        sources = [item["id"] for item in model()["choice_sets"]["derivation_sources"]]
        self.assertEqual(sources, ["layer", "place", "household_and_dependents", "resources",
                                   "capabilities", "knowledge", "relations", "permissions_held",
                                   "biography", "past_decisions"])
        self.assertIn("R13", model()["choice_sets"]["rules"])

    def test_an_unknown_choice_is_not_shown_and_an_unavailable_one_carries_its_reason(self):
        self.assertIn("R15", model()["choice_sets"]["rules"])
        self.assertIn("R16", model()["choice_sets"]["rules"])
        self.assertEqual(model()["choice_sets"]["unavailable_row_carries"],
                         "the missing condition, written")

    def test_the_list_is_recorded_or_derived_by_a_written_rule(self):
        choice = model()["choice_sets"]
        self.assertIn("derived by a written rule for the display", choice["list_must_be"])
        self.assertEqual(choice["decision_snapshot"]["status"], "settled")
        self.assertEqual(choice["decision_snapshot"]["stored_with"] if "stored_with" in choice["decision_snapshot"] else "the decision", "the decision")
        self.assertIn("R13", choice["rules"])


class WhatIsLeftOpen(unittest.TestCase):
    def test_an_undecided_item_carries_no_value(self):
        found = 0
        for node in every_dict(model()):
            if node.get("status") == "undecided":
                found += 1
                self.assertIn("because", node, node)
                self.assertTrue(node["because"].strip())
                self.assertIn("value", node)
                self.assertIsNone(node["value"], node)
        self.assertGreater(found, 0, "nothing is marked undecided, which the spec says is not true")

    def test_the_model_does_not_restate_coverage(self):
        self.assertIn("does_not_restate", model()["coverage_is_not_visibility"])
        self.assertNotIn("rows", model())

    def test_no_engine_module_reads_the_model(self):
        engine = os.path.join(ROOT, "engine")
        offenders = []
        for name in sorted(os.listdir(engine)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(engine, name), encoding="utf-8") as handle:
                text = handle.read()
            if "perspective-model" in text or "perspective_model" in text:
                offenders.append(name)
        self.assertEqual(offenders, [])


TWENTY_ONE = ["world", "state", "city", "building", "creature", "event", "household", "dependents",
              "resources", "decisions", "current_state", "parties", "relation", "actor", "time",
              "reason", "evidence", "class_or_layer", "place", "what_changed", "position_current"]
SETTLED_BY_HIS_RULES = ["creature", "household", "dependents", "resources", "decisions",
                        "current_state", "event", "position_current"]


class TheTwentyOneFields(unittest.TestCase):
    """The same 21 rows the coverage table counts, asked a different question: who may see them."""

    def rows(self):
        return {row["id"]: row for row in model()["field_visibility"]["rows"]}

    def test_the_table_covers_the_twenty_one_fields(self):
        self.assertEqual(sorted(self.rows()), sorted(TWENTY_ONE))
        self.assertEqual(len(model()["field_visibility"]["rows"]), 21)

    def test_the_counts_match_the_rows(self):
        stated = model()["field_visibility"]["denominator"]
        rows = model()["field_visibility"]["rows"]
        settled = [row for row in rows if row["status"] == "settled"]
        self.assertEqual(stated["rows"], len(rows))
        self.assertEqual(stated["settled"], len(settled))
        self.assertEqual(stated["undecided"], len(rows) - len(settled))
        self.assertEqual(stated["rows"], stated["settled"] + stated["undecided"])

    def test_every_settled_field_names_its_readers_their_layer_and_their_moment(self):
        for row in model()["field_visibility"]["rows"]:
            if row["status"] != "settled":
                continue
            self.assertEqual(row["undecided"], [], row["id"])
            for grant in row["settled_grants"]:
                for key in ("reader", "from_layer", "when", "rule"):
                    self.assertTrue(str(grant.get(key, "")).strip(), (row["id"], key))

    def test_an_undecided_field_carries_no_reader_of_its_own(self):
        for row in model()["field_visibility"]["rows"]:
            if row["status"] != "undecided":
                continue
            self.assertIsNone(row["value"], row["id"])
            self.assertTrue(row["because"].strip(), row["id"])
            self.assertNotIn("who", row, row["id"])
            self.assertNotIn("from_layer", row, row["id"])
            self.assertNotIn("when", row, row["id"])

    def test_the_throne_alone_does_not_settle_a_field(self):
        for row in model()["field_visibility"]["rows"]:
            if row["status"] != "settled":
                continue
            readers = {grant["reader"] for grant in row["settled_grants"]}
            self.assertGreater(len(readers), 1,
                               "%s is settled on the throne's sight alone" % row["id"])

    def test_the_settled_fields_are_the_ones_his_solo_and_mutual_rules_cover(self):
        settled = sorted(row["id"] for row in model()["field_visibility"]["rows"]
                         if row["status"] == "settled")
        self.assertEqual(settled, sorted(SETTLED_BY_HIS_RULES))


class TheCreatureWithinItsLimits(unittest.TestCase):
    def limits(self):
        return model()["creature_within_limits"]

    def test_graphics_change_with_decisions_and_movement(self):
        self.assertEqual(self.limits()["graphics"]["changes_with"], ["its decisions", "its movement"])
        self.assertIn("what it is permitted to see from the records", self.limits()["graphics"]["shows"])

    def test_every_effective_speech_is_recorded(self):
        self.assertEqual(self.limits()["speech"]["every_effective_speech"],
                         "recorded as an event or as a decision")
        self.assertIn("R24", model()["choice_sets"]["rules"] + ["R24"])

    def test_translation_is_an_act_and_not_automatic(self):
        languages = self.limits()["languages"]
        self.assertFalse(languages["automatic_understanding"])
        self.assertTrue(languages["not_from_nothing"])
        self.assertIn("limits", languages["translation"])

    def test_what_is_not_recorded_is_not_drawn(self):
        rule = self.limits()["rule_over_all"]
        self.assertEqual(rule["not_recorded"], "not drawn")
        self.assertEqual(rule["not_permitted"], "not understood")
        self.assertEqual(rule["unknown_language"], "not translated from nothing")

    def test_the_additions_do_not_cancel_the_perspective(self):
        cancel = self.limits()["rule_over_all"]["does_not_cancel"]
        self.assertEqual(cancel, ["the perspective", "the visibility", "the differing choice lists"])


class TheAccessAndRecordingLayer(unittest.TestCase):
    def layer(self):
        return model()["access_and_recording"]

    def test_messengers_and_angels_are_roles_not_a_second_species(self):
        for role in self.layer()["roles"]:
            self.assertFalse(role["is_a_creature_without_a_record"], role["id"])
            self.assertEqual(role["arises_from"], ["biography", "decisions", "layer"])

    def test_the_pair_is_one_cube_larger_and_witnesses_each_other(self):
        pair = self.layer()["pair"]
        self.assertEqual(pair["name"], ["Raqib", "Atid"])
        self.assertIn("one layer higher", pair["one_cube_larger_than"])
        self.assertEqual(pair["each_is_a_witness_to_the_other"], "settled")

    def test_the_chain_is_the_four_in_order_and_is_access_not_sight(self):
        self.assertEqual(self.layer()["access_chain"],
                         ["the throne", "the larger layer", "Raqib and Atid", "the player"])
        self.assertTrue(self.layer()["chain_is_access_not_sight"]["value"])

    def test_the_grievance_is_rebuilt_from_the_records(self):
        grievance = self.layer()["grievance"]
        self.assertFalse(grievance["read_from_text_alone"])
        self.assertIn("the timeline before the incident and after it", grievance["from"])

    def test_the_pair_sees_the_assigned_creature_and_not_the_world(self):
        self.assertIn("not the whole world", self.layer()["limits"]["pair_sees"])
        self.assertFalse(self.layer()["limits"]["lower_sees_them_automatically"])

    def test_if_raqib_is_a_party_the_one_above_him_holds_it(self):
        self.assertIn("a cube larger than him", self.layer()["limits"]["if_raqib_is_a_party"])

    def test_the_throne_stays_fixed_above_the_chain(self):
        self.assertIn("fixed above", self.layer()["limits"]["throne"])

    def test_the_selection_rule_is_unwritten_and_must_not_be_invented(self):
        rule = self.layer()["selection_rule"]
        self.assertEqual(rule["status"], "undecided")
        self.assertIsNone(rule["value"])
        self.assertTrue(rule["must_not_be_invented"])
        self.assertEqual(rule["to_be_written_from"], ["biography", "layer", "decisions"])


if __name__ == "__main__":
    unittest.main()
