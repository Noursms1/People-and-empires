"""The visibility table: its own denominator, its three states, and the records it measures.

His ruling of 30 December 2026: a second table, separate from the 21-row table, with its own
denominator, every field of the seven record types times three dimensions, each cell decided with a rule
source, undecided, or missing and invalid, and a field decided only when all three cells are.

These checks hold the table to the records rather than to itself: the field list is compared with the
dataclasses in both directions, so a record type that grows a field without a cell fails here, and one
built record of each type is compared with the cells the table gives it, so the table cannot claim a
state a record does not have.
"""
import dataclasses
import json
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.complaints import Complaint, ThroneInbox  # noqa: E402
from engine.creature import LayerDefinition  # noqa: E402
from engine.decisions import Choice, Decision, Decisions, StateInput  # noqa: E402
from engine.events import Change, Event, EventLog  # noqa: E402
from engine.places import Building, City, Places, Position, Positions  # noqa: E402
from engine.events import Speech  # noqa: E402
from engine.resources import Holding, Holdings, ResourceKind  # noqa: E402
from engine.named_layer import (Creature, HouseholdRef, IdentityField, NamedCreatures,  # noqa: E402
                                NamedLayer, ROLE_CRITERIA, RoleAssignment, Support,
                                declare_role_criteria)
from engine.speech import PAIR, SpeechState, SpeechStates  # noqa: E402

TABLE = os.path.join(ROOT, "config", "throne-visibility.json")
DOC = os.path.join(ROOT, "docs", "throne-perspective.md")
DIMENSIONS = ("who", "layer", "when")
STATES = ("decided", "undecided", "missing_and_invalid")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
UNDECIDED_LAYER = LayerDefinition("غير مقرر", "UNASSIGNED")
RECORDS = (City, Building, Position, Change, Event, Holding, Complaint,
           StateInput, Choice, Decision, SpeechState,
           IdentityField, Creature, Support, RoleAssignment, NamedLayer)


def table():
    with open(TABLE, encoding="utf-8") as handle:
        return json.load(handle)


def fields_of(record):
    return [f.name for f in dataclasses.fields(record) if f.name != "visibility"]


def built_records():
    """One of every record type, built the way the engine builds them."""
    places = Places()
    city = places.add_city(City("cairo", "EGY"))
    building = places.add_building(Building("cairo/market", "cairo", "market", "source: example"))
    positions = Positions(places)
    position = positions.move("creature-1", "cairo", "cairo/market", UNDECIDED_LAYER, 1, "entry")
    events = EventLog(places, positions)
    change = Change("country:EGY", "pop", 10, 9)
    event = events.record("ev-1", 2, "creature-1", "act", (), "cairo", UNDECIDED_LAYER, "reason",
                          (change,),
                          speech=Speech("a word", language="ar-EG", addressee="creature-1",
                                        addressee_status="recorded"))
    speech_state = SpeechStates(events).note("s-1", "ev-1", "issuance", "creature-1", 2, PAIR,
                                             "the pair at the word")
    holdings = Holdings(places, positions)
    holdings.declare(ResourceKind("grain", "source: the field catalogue"))
    holding = holdings.hold("h-1", "creature-1", "grain", "cairo/market", 2, "ledger", amount=5)
    decisions = Decisions(positions, events)
    one_input = StateInput("layer", "position:creature-1", "the recorded position", value="third")
    choice = Choice("move", True)
    decision = decisions.record("d-1", "creature-1", 3, (one_input,), (choice,), "move",
                                "the road was open", effect_event="ev-1")
    layer = NamedLayer("named-1", "world-1", "the named layer record", 0)
    named = NamedCreatures(layer, counter_path=os.path.join(tempfile.mkdtemp(), "counter.json"))
    identity_field = IdentityField("name", value="a name", status="recorded")
    named.create("named-1:1", "human", "entry", 4, "the player entered",
                 household="household-1", identity=
                 (identity_field,
                  IdentityField("sex", status="unknown", reason="undecided"),
                  IdentityField("birth_tick", status="unknown", reason="undecided"),
                  IdentityField("world_of_birth", status="unknown", reason="undecided"),
                  IdentityField("layer_of_birth", status="unknown", reason="undecided")))
    named.create("named-1:2", "ai", "displacement", 4, "displaced by the entry",
                 household="household-1", identity=
                 (IdentityField("name", value="an ai", status="recorded"),
                  IdentityField("sex", status="unknown", reason="undecided"),
                  IdentityField("birth_tick", status="unknown", reason="undecided"),
                  IdentityField("world_of_birth", status="unknown", reason="undecided"),
                  IdentityField("layer_of_birth", status="unknown", reason="undecided")))
    if "council" not in ROLE_CRITERIA:
        declare_role_criteria("council", "the council selection rule")
    assignment = named.assign_role("named-1:1", "council", "the throne's letter", 5)
    support = named.support("named-1:1", "named-1:2", "the household record", 5,
                            HouseholdRef("household-1", "recorded"),
                            HouseholdRef("household-1", "recorded"))
    inbox = ThroneInbox(places, positions, events)
    complaint = inbox.file("c-1", "grievance", "creature-1", ("creature-1",), "cairo", 3,
                           "reason", ("h-1",), "ev-1")
    return {"City": city, "Building": building, "Position": position, "Change": change,
            "Event": event, "Holding": holding, "Complaint": complaint,
            "StateInput": one_input, "Choice": choice, "Decision": decision,
            "SpeechState": speech_state, "IdentityField": identity_field,
            "Creature": named.creature("named-1:1"), "Support": support, "NamedLayer": layer,
            "RoleAssignment": assignment}


class TheDenominator(unittest.TestCase):
    """Fields times three, and both numbers stated rather than one."""

    def test_the_field_list_is_the_records_themselves(self):
        written = {entry["record"]: entry["fields"] for entry in table()["record_types"]}
        self.assertEqual(sorted(written), sorted(record.__name__ for record in RECORDS))
        for record in RECORDS:
            self.assertEqual(written[record.__name__], fields_of(record),
                             "%s does not match the table" % record.__name__)

    def test_a_field_with_no_cell_would_fail_here(self):
        listed = {(entry["record"], entry["field"]) for entry in table()["fields"]}
        for record in RECORDS:
            for name in fields_of(record):
                self.assertIn((record.__name__, name), listed,
                              "%s.%s has no visibility cell" % (record.__name__, name))

    def test_no_cell_names_a_field_the_record_does_not_have(self):
        for entry in table()["fields"]:
            record = next(r for r in RECORDS if r.__name__ == entry["record"])
            self.assertIn(entry["field"], fields_of(record))

    def test_the_cell_count_is_the_field_count_times_three(self):
        denominator = table()["denominator"]
        self.assertEqual(denominator["cells"], denominator["fields"] * len(DIMENSIONS))
        self.assertEqual(denominator["fields"], len(table()["fields"]))
        self.assertEqual(denominator["fields"],
                         sum(len(entry["fields"]) for entry in table()["record_types"]))

    def test_the_three_counts_sit_on_the_cell_denominator(self):
        totals = table()["counts"]
        self.assertEqual(sum(totals.values()), table()["denominator"]["cells"])
        seen = {"decided": 0, "undecided": 0, "missing_and_invalid": 0}
        for entry in table()["fields"]:
            for dimension in DIMENSIONS:
                self.assertIn(entry["cells"][dimension]["state"], STATES)
                seen[entry["cells"][dimension]["state"]] += 1
        self.assertEqual(totals, seen)


class TheThreeStates(unittest.TestCase):
    """Decided only with a rule source, undecided only with nothing, and a field only when all three."""

    def test_a_decided_cell_carries_the_rule_source(self):
        for entry in table()["fields"]:
            for dimension in DIMENSIONS:
                cell = entry["cells"][dimension]
                if cell["state"] == "decided":
                    self.assertTrue(str(cell["rule_source"] or "").strip(),
                                    "%s.%s is decided with no source"
                                    % (entry["record"], entry["field"]))

    def test_an_undecided_cell_answers_nothing(self):
        for entry in table()["fields"]:
            for dimension in DIMENSIONS:
                cell = entry["cells"][dimension]
                if cell["state"] == "undecided":
                    self.assertIsNone(cell["rule_source"])

    def test_a_field_is_decided_only_when_all_three_cells_are(self):
        decided_fields = 0
        for entry in table()["fields"]:
            all_three = all(entry["cells"][d]["state"] == "decided" for d in DIMENSIONS)
            self.assertEqual(entry["decided"], all_three,
                             "%s.%s says decided %r" % (entry["record"], entry["field"],
                                                        entry["decided"]))
            decided_fields += 1 if all_three else 0
        self.assertEqual(table()["fields_decided"], decided_fields)

    def test_no_record_type_is_missing_a_dimension(self):
        for entry in table()["fields"]:
            self.assertEqual(sorted(entry["cells"]), sorted(DIMENSIONS))


class TheTableAndTheRecords(unittest.TestCase):
    """What the table says about a field is what the built record carries for it."""

    def test_every_built_record_agrees_with_the_table(self):
        """A cell the record answers is decided by the record; a cell the pair's rule answers is not."""
        written = {(entry["record"], entry["field"]): entry for entry in table()["fields"]}
        for name, record in built_records().items():
            for field_name, place in record.visibility.items():
                entry = written[(name, field_name)]
                for dimension in DIMENSIONS:
                    cell = entry["cells"][dimension]
                    if "scope" in cell:
                        self.assertEqual(cell["state"], "decided")
                        self.assertIsNone(getattr(place, dimension),
                                          "%s.%s %s answers what only a rule may answer"
                                          % (name, field_name, dimension))
                        continue
                    answered = getattr(place, dimension) is not None
                    self.assertEqual(cell["state"] == "decided", answered,
                                     "%s.%s %s disagrees" % (name, field_name, dimension))

    def test_the_head_is_named_and_the_document_points_at_this_table(self):
        self.assertRegex(table()["measured_at"]["head"], HEX40)
        text = " ".join(open(DOC, encoding="utf-8").read().split())
        self.assertIn("config/throne-visibility.json", text)
        self.assertIn(table()["measured_at"]["head"], text)

    def test_the_coverage_table_is_named_as_no_comparator(self):
        self.assertIn("config/throne-coverage.json", table()["not_its_comparator"])
        self.assertIn("NOT this table's comparator", table()["not_its_comparator"])

    def test_settled_visibility_is_not_a_recorded_value(self):
        self.assertIn("does not mean its value is recorded", table()["not_the_same_as_recorded"])
        self.assertIn("dependents", table()["not_the_same_as_recorded"])

    def test_the_settled_cells_are_the_ones_the_pair_rule_names(self):
        scope = table()["settled_scope"]
        written = {(entry["record"], entry["field"]): entry for entry in table()["fields"]}
        for name in scope["fields"]:
            record, field = name.split(".")
            for dimension in DIMENSIONS:
                cell = written[(record, field)]["cells"][dimension]
                self.assertEqual(cell["state"], "decided", name)
                self.assertEqual(cell["rule_source"], scope["rule_source"])
                self.assertIn("for the pair", cell["scope"])
                self.assertIn("not for all readers", cell["scope"])

    def test_no_other_cell_is_decided(self):
        scope = set(table()["settled_scope"]["fields"])
        for entry in table()["fields"]:
            name = "%s.%s" % (entry["record"], entry["field"])
            if name in scope:
                continue
            for dimension in DIMENSIONS:
                self.assertEqual(entry["cells"][dimension]["state"], "undecided", name)

    def test_the_markers_of_an_absence_follow_their_field(self):
        scope = table()["settled_scope"]
        written = {(entry["record"], entry["field"]): entry for entry in table()["fields"]}
        markers = scope["markers_follow_their_field"]["markers"]
        self.assertEqual(len(markers), 5)
        for marker in markers:
            for dimension in DIMENSIONS:
                cell = written[("Event", marker)]["cells"][dimension]
                self.assertEqual(cell["state"], "decided", marker)
                self.assertEqual(cell["rule_source"], scope["rule_source"])
                self.assertIn("for the pair", cell["scope"])

    def test_each_state_of_a_word_has_its_own_read_scope(self):
        scope = table()["settled_scope"]["speech_read_scope"]
        self.assertEqual(sorted(scope["states"]), ["acceptance", "effect", "hearing", "issuance",
                                                   "understanding"])
        self.assertEqual(scope["fields"], ["id", "event", "state", "creature", "tick", "witness",
                                           "status", "source"])
        self.assertEqual(scope["states"]["issuance"]["witness"], "the speaker's pair")
        for state in ("hearing", "understanding", "acceptance", "effect"):
            self.assertIsNone(scope["states"][state]["witness"], state)
            self.assertIn("the speaker's pair", scope["states"][state]["not_a_reader"])

    def test_witness_is_not_reader(self):
        rule = table()["settled_scope"]["witness_is_not_reader"]
        self.assertEqual(rule["state"], "decided")
        self.assertIn("not a witness to hearing", rule["rule"])
        self.assertIn("established by its source", rule["rule"])

    def test_the_speech_state_cells_are_decided_from_that_scope(self):
        written = {(entry["record"], entry["field"]): entry for entry in table()["fields"]}
        fields = table()["settled_scope"]["speech_read_scope"]["fields"]
        for field in fields:
            for dimension in DIMENSIONS:
                cell = written[("SpeechState", field)]["cells"][dimension]
                self.assertEqual(cell["state"], "decided", field)
                self.assertIn("for the pair", cell["scope"])

    def test_the_rule_source_is_an_anchor_the_document_carries(self):
        scope = table()["settled_scope"]
        text = open(DOC, encoding="utf-8").read()
        anchor = scope["rule_source"].split("#")[1]
        self.assertIn(anchor, text)

    def test_the_rule_says_a_new_field_enters_the_denominator(self):
        rule = " ".join(table()["rule"].split())
        self.assertIn("enters the denominator", rule)
        self.assertIn("fails a check", rule)


class TheConditionalScope(unittest.TestCase):
    """A per-state record is settled by a written condition per field, never by a field list."""

    def generator(self):
        import importlib.util
        path = os.path.join(ROOT, "tools", "make_visibility_table.py")
        spec = importlib.util.spec_from_file_location("make_visibility_table", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def scope(self):
        with open(os.path.join(ROOT, "config", "pair-scope.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def written(self):
        return {(entry["record"], entry["field"]): entry for entry in table()["fields"]}

    def test_the_speech_state_is_settled_field_by_field_and_not_as_a_list(self):
        settled = self.scope()["settled_cells"]["SpeechState"]
        self.assertIsInstance(settled, dict, "the speech state is settled as a field list")
        self.assertEqual(sorted(settled), ["creature", "event", "id", "source", "state", "status",
                                           "tick", "witness"])
        for field, spec in settled.items():
            self.assertTrue(str(spec.get("condition", "")).strip(), field)

    def test_every_decided_speech_state_cell_carries_its_condition(self):
        settled = self.scope()["settled_cells"]["SpeechState"]
        for field, spec in settled.items():
            for dimension in DIMENSIONS:
                cell = self.written()[("SpeechState", field)]["cells"][dimension]
                self.assertEqual(cell["state"], "decided", field)
                self.assertEqual(cell["condition"], spec["condition"], field)

    def test_the_witness_is_conditioned_per_state(self):
        cell = self.written()[("SpeechState", "witness")]["cells"]["who"]
        by_state = cell["by_state"]
        self.assertEqual(sorted(by_state), ["acceptance", "effect", "hearing", "issuance",
                                            "understanding"])
        self.assertIn("the speaker's pair", by_state["issuance"])
        for state in ("hearing", "understanding", "acceptance", "effect"):
            self.assertIn("no witness", by_state[state], state)
        self.assertIn("NOT settled", by_state["acceptance"])

    def test_a_flat_field_list_is_refused_for_a_per_state_record(self):
        generator = self.generator()
        with self.assertRaises(ValueError):
            generator.conditions_for("SpeechState", ["id", "witness"])
        with self.assertRaises(ValueError):
            generator.conditions_for("SpeechState", {"id": {}})
        self.assertEqual(generator.conditions_for("SpeechState", {"id": {"condition": "x"}}),
                         {"id": {"condition": "x"}})

    def test_the_two_open_questions_are_not_closed_by_the_pair_scope(self):
        scope = self.scope()
        items = {item["question"]: item for item in scope["not_closed_by_implication"]}
        self.assertEqual(sorted(items), ["the addressee reading what reached it",
                                         "the speaker reading acceptance"])
        for question, item in items.items():
            self.assertEqual(item["status"], "undecided", question)
            self.assertIn("general visibility table", item["where"], question)
        for state, spec in scope["speech_read_scope"]["states"].items():
            self.assertNotIn("the speaker", spec["not_a_reader"], state)
        self.assertIn("the addressee", scope["speech_read_scope"]["states"]["issuance"]["not_a_reader"])
        for entry in table()["fields"]:
            for dimension in DIMENSIONS:
                cell = entry["cells"][dimension]
                text = json.dumps(cell, ensure_ascii=False)
                self.assertNotIn("may not read", text, entry["field"])

    def test_the_document_records_both_open_questions(self):
        text = open(DOC, encoding="utf-8").read()
        self.assertIn("the addressee reading what reached it", text)
        self.assertIn("the speaker reading acceptance", text)
        self.assertIn("not general prohibitions", text)


class TheNamedLayerFieldsAreNamed(unittest.TestCase):
    """The twenty-one fields are listed with their record, and the list and the table agree both ways."""

    RECORDS = ("IdentityField", "Creature", "RoleAssignment", "Support", "NamedLayer")

    def listed(self):
        text = open(DOC, encoding="utf-8").read()
        start = text.index("<!-- named-layer-fields -->")
        end = text.index("<!-- /named-layer-fields -->")
        rows = re.findall(r"^\| `(\w+)` \| `(\w+)` \|$", text[start:end], re.M)
        return rows

    def test_the_list_is_the_five_records_and_thirty_two_fields(self):
        rows = self.listed()
        self.assertEqual(len(rows), 32)
        self.assertEqual([record for record, _ in rows], sorted(
            [record for record, _ in rows],
            key=self.RECORDS.index))

    def test_the_list_and_the_table_agree_in_both_directions(self):
        listed = set(self.listed())
        generated = {(entry["record"], entry["field"]) for entry in table()["fields"]
                     if entry["record"] in self.RECORDS}
        self.assertEqual(listed, generated)


if __name__ == "__main__":
    unittest.main()
