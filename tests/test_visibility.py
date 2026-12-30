"""Visibility: every field of every record carries an undecided place for who may see it.

His expansion of 30 December 2026: a field answers three questions, not two, and a field existing in the
engine does not mean every player or AI may see it. The visibility model is being specified separately,
so what the records must carry today is the place and nothing in it.

These checks hold three things: every record the build order names carries the place for every one of
its fields, every place is undecided with its rule owner UNASSIGNED, and a place that answers a question
without the source of the rule that answered it is refused. The last checks read the document and the
coverage table, so neither can describe the place as a policy.
"""
import dataclasses
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.complaints import ThroneInbox  # noqa: E402
from engine.creature import LayerDefinition  # noqa: E402
from engine.events import Change, EventLog  # noqa: E402
from engine.places import Building, City, Places, Positions  # noqa: E402
from engine.resources import Holdings, ResourceKind  # noqa: E402
from engine.visibility import (  # noqa: E402
    DECIDED,
    QUESTIONS,
    RULE_OWNER_UNASSIGNED,
    UNDECIDED,
    Visibility,
    VisibilityError,
    undecided,
)

TABLE = os.path.join(ROOT, "config", "throne-coverage.json")
DOC = os.path.join(ROOT, "docs", "throne-perspective.md")
UNDECIDED_LAYER = LayerDefinition("غير مقرر", "UNASSIGNED")


def records():
    """One of every record the build order names, built the way the engine builds them."""
    places = Places()
    city = places.add_city(City("cairo", "EGY"))
    building = places.add_building(Building("cairo/market", "cairo", "market", "source: example"))
    positions = Positions(places)
    position = positions.move("creature-1", "cairo", "cairo/market", UNDECIDED_LAYER, 1,
                              "entry record")
    events = EventLog(places, positions)
    change = Change("country:EGY", "pop", 10, 9)
    event = events.record("ev-1", 2, "creature-1", "act", (), "cairo", UNDECIDED_LAYER,
                          "a reason", (change,))
    holdings = Holdings(places, positions)
    holdings.declare(ResourceKind("grain", "source: the field catalogue"))
    holding = holdings.hold("h-1", "creature-1", "grain", "cairo/market", 2, "ledger", amount=5)
    inbox = ThroneInbox(places, positions, events)
    complaint = inbox.file("c-1", "grievance", "creature-1", ("creature-1",), "cairo", 3,
                           "a reason", ("h-1",), "ev-1")
    return {"city": city, "building": building, "position": position, "change": change,
            "event": event, "holding": holding, "complaint": complaint}


class EveryRecordCarriesThePlace(unittest.TestCase):
    """The seven record types the build order names, each with a place for each of its fields."""

    def test_every_record_carries_a_visibility_for_every_field(self):
        for name, record in records().items():
            fields = {f.name for f in dataclasses.fields(record)} - {"visibility"}
            self.assertEqual(set(record.visibility), fields, "%s misses a field" % name)

    def test_the_place_does_not_cover_itself(self):
        for name, record in records().items():
            self.assertNotIn("visibility", record.visibility, name)

    def test_every_place_is_undecided(self):
        for name, record in records().items():
            for field_name, place in record.visibility.items():
                self.assertEqual(place.status, UNDECIDED, "%s.%s" % (name, field_name))
                self.assertIsNone(place.rule_source)
                self.assertEqual(place.rule_owner, RULE_OWNER_UNASSIGNED)
                self.assertTrue(place.undecided)

    def test_no_record_ships_a_policy(self):
        for name, record in records().items():
            for field_name, place in record.visibility.items():
                for question in QUESTIONS:
                    self.assertIsNone(getattr(place, question),
                                      "%s.%s answers %s" % (name, field_name, question))

    def test_the_place_cannot_be_attached_after_the_record_is_built(self):
        city = records()["city"]
        with self.assertRaises(TypeError):
            city.visibility["id"] = undecided()


class APlaceAnswersNothingWithoutItsRule(unittest.TestCase):
    """The place takes an answer only with the source of the rule that gave it."""

    def test_an_answer_without_a_rule_source_is_refused(self):
        for question in QUESTIONS:
            with self.assertRaises(VisibilityError):
                Visibility(**{question: "somebody"})

    def test_a_decided_status_without_a_rule_source_is_refused(self):
        with self.assertRaises(VisibilityError):
            Visibility(status=DECIDED)

    def test_a_status_outside_the_two_is_refused(self):
        with self.assertRaises(VisibilityError):
            Visibility(status="public")

    def test_an_answer_with_its_rule_source_is_accepted(self):
        place = Visibility(who="the holder", status=DECIDED, rule_source="source: a rule that exists")
        self.assertFalse(place.undecided)

    def test_the_empty_place_answers_nothing(self):
        place = undecided()
        self.assertTrue(place.undecided)
        self.assertEqual(place.status, UNDECIDED)
        self.assertEqual(place.rule_owner, RULE_OWNER_UNASSIGNED)


class TheDocumentAndTheTableSayItIsUndecided(unittest.TestCase):
    """Neither the document nor the coverage table may describe the place as a policy."""

    def test_the_table_carries_the_place_as_undecided(self):
        with open(TABLE, encoding="utf-8") as handle:
            table = json.load(handle)
        self.assertEqual(table["visibility"]["status"], UNDECIDED)
        self.assertEqual(table["visibility"]["rule_owner"], RULE_OWNER_UNASSIGNED)
        self.assertIn("no default", table["visibility"]["rule"])

    def test_the_document_says_the_place_is_undecided(self):
        text = " ".join(open(DOC, encoding="utf-8").read().split())
        self.assertIn("visibility", text.lower())
        self.assertIn("undecided", text)
        self.assertIn("no default", text)


class TheOpenDependenciesAreNamedAndNotBuilt(unittest.TestCase):
    """The two record obligations that come later are named in the document and have no field yet."""

    def test_the_document_names_them(self):
        text = " ".join(open(DOC, encoding="utf-8").read().split())
        self.assertIn("Every effective speech is recorded as an event or a decision", text)
        self.assertIn("Raqib and Atid", text)
        self.assertIn("witness", text)
        self.assertIn("witnesses to each other", text)

    def test_the_speech_record_exists_and_the_event_and_decision_still_carry_no_witness(self):
        import dataclasses
        from engine.decisions import Decision
        from engine.events import Event
        from engine.speech import SpeechState
        self.assertIn("witness", [f.name for f in dataclasses.fields(SpeechState)])
        for record in (Event, Decision):
            names = [f.name for f in dataclasses.fields(record)]
            self.assertNotIn("witness", names, "%s carries a witness field" % record.__name__)


if __name__ == "__main__":
    unittest.main()
