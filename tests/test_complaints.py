"""The complaint and invocation file, the inbox, and the read the location press stands on.

His dependency is the shape of these checks: the file is not built before it can find a creature, a
place and an event to point at, so filing refuses without all three. The file is part of the item, so
every field is required and a missing one is refused by name.

Observation changes nothing, so the last checks hold that: the press returns where the complainant is
now and where the incident was, it writes nothing, and the file carries no field that would record a
look.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.complaints import ComplaintError, ThroneInbox, press  # noqa: E402
from engine.creature import LAYER_ROW_REASON, LayerDefinition  # noqa: E402
from engine.events import EventLog  # noqa: E402
from engine.places import Building, City, Places, Positions  # noqa: E402

UNDECIDED = LayerDefinition("غير مقرر", "UNASSIGNED")
DECIDED = LayerDefinition("مقرر", "owner")


def scene():
    places = Places()
    places.add_city(City("cairo", "EGY"))
    places.add_building(Building("cairo/market", "cairo", "market", "source: the owner's example"))
    positions = Positions(places)
    positions.move("creature-1", "cairo", None, UNDECIDED, 1, "entry record")
    positions.move("creature-2", "cairo", None, UNDECIDED, 1, "entry record")
    events = EventLog(places, positions)
    events.record("ev-1", 3, "creature-2", "assault", ("creature-1",), "cairo", UNDECIDED,
                  "a reason on the record")
    events.record("ev-2", 3, "creature-2", "unrelated", (), "cairo", UNDECIDED, "a reason")
    inbox = ThroneInbox(places, positions, events)
    return places, positions, events, inbox


def file_one(inbox, **overrides):
    fields = dict(ident="c-1", kind="grievance", owner="creature-1",
                  parties=("creature-2",), place="cairo", tick=4, reason="took the stall",
                  evidence=("ev-1",), event="ev-1")
    fields.update(overrides)
    return inbox.file(**fields)


class TheFileIsPartOfTheItem(unittest.TestCase):
    """Every field the owner named, and a refusal by name when one is missing or broken."""

    def test_the_two_kinds_are_a_grievance_and_an_invocation(self):
        _, _, _, inbox = scene()
        self.assertEqual(file_one(inbox, ident="c-1", kind="grievance").kind, "grievance")
        self.assertEqual(file_one(inbox, ident="c-2", kind="invocation").kind, "invocation")
        with self.assertRaises(ComplaintError):
            file_one(inbox, ident="c-3", kind="petition")

    def test_a_missing_identifier_is_refused(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, ident="")

    def test_the_owner_must_be_a_creature_that_can_be_found(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, owner="creature-9")

    def test_the_parties_must_be_findable_and_not_empty(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, parties=())
        with self.assertRaises(ComplaintError):
            file_one(inbox, parties=("creature-9",))

    def test_the_place_must_resolve(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, place="cairo/harbour")

    def test_the_time_must_be_a_tick(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, tick="4")

    def test_the_reason_is_required(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, reason="")

    def test_the_evidence_is_required_and_no_item_is_empty(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, evidence=())
        with self.assertRaises(ComplaintError):
            file_one(inbox, evidence=("ev-1", ""))

    def test_the_event_must_exist(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, event="ev-9")

    def test_the_event_must_involve_the_owner_or_a_party(self):
        _, _, _, inbox = scene()
        with self.assertRaises(ComplaintError):
            file_one(inbox, owner="creature-1", parties=("creature-1",), event="ev-2")

    def test_two_complaints_cannot_share_an_identifier(self):
        _, _, _, inbox = scene()
        file_one(inbox, ident="c-1")
        with self.assertRaises(ComplaintError):
            file_one(inbox, ident="c-1")

    def test_the_files_layer_is_the_owners_current_layer(self):
        _, positions, _, inbox = scene()
        filed = file_one(inbox)
        self.assertEqual(filed.file_layer_status, "unknown")
        self.assertEqual(filed.file_layer_reason, LAYER_ROW_REASON)
        positions.move("creature-1", "cairo", "cairo/market", DECIDED, 6, "event record",
                       layer="fourth")
        filed = file_one(inbox, ident="c-2")
        self.assertEqual((filed.file_layer, filed.file_layer_status), ("fourth", "recorded"))

    def test_the_incidents_layer_is_the_events_and_does_not_follow_the_owner(self):
        _, positions, events, inbox = scene()
        events.record("ev-3", 3, "creature-2", "assault", ("creature-1",), "cairo", DECIDED,
                      "a reason", layer="third")
        positions.move("creature-1", "cairo", "cairo/market", DECIDED, 6, "event record",
                       layer="fourth")
        filed = file_one(inbox, ident="c-2", event="ev-3")
        self.assertEqual((filed.file_layer, filed.incident_layer), ("fourth", "third"))
        self.assertEqual(filed.incident_layer_status, "recorded")

    def test_an_unknown_incident_layer_says_so_with_its_reason(self):
        _, _, _, inbox = scene()
        filed = file_one(inbox)
        self.assertIsNone(filed.incident_layer)
        self.assertEqual(filed.incident_layer_status, "unknown")
        self.assertEqual(filed.incident_layer_reason, LAYER_ROW_REASON)

    def test_a_filed_complaint_is_in_the_inbox(self):
        _, _, _, inbox = scene()
        filed = file_one(inbox)
        self.assertEqual(inbox.get("c-1"), filed)
        self.assertEqual([c.id for c in inbox.of_owner("creature-1")], ["c-1"])
        with self.assertRaises(ComplaintError):
            inbox.get("c-9")


class ThePressReadsAndWritesNothing(unittest.TestCase):
    """Where the complainant is now, where the incident was, and the marker only if they moved."""

    def test_the_press_answers_with_the_current_place_and_the_incident_place(self):
        _, positions, events, inbox = scene()
        file_one(inbox)
        answer = press(inbox, "c-1", positions, events)
        self.assertEqual(answer["current"]["place"], "cairo")
        self.assertEqual(answer["incident"]["place"], "cairo")
        self.assertEqual(answer["incident"]["tick"], 3)
        self.assertFalse(answer["moved_since"])
        self.assertIsNone(answer["marker"])

    def test_a_creature_that_moved_since_keeps_a_marker_on_the_incident(self):
        _, positions, events, inbox = scene()
        file_one(inbox)
        positions.move("creature-1", "cairo", "cairo/market", UNDECIDED, 5, "event record")
        answer = press(inbox, "c-1", positions, events)
        self.assertEqual(answer["current"]["place"], "cairo/market")
        self.assertEqual(answer["current"]["building"], "cairo/market")
        self.assertTrue(answer["moved_since"])
        self.assertEqual(answer["marker"], "cairo")

    def test_the_press_writes_nothing(self):
        _, positions, events, inbox = scene()
        filed = file_one(inbox)
        before = (len(inbox.all()), len(events.all()), positions.history("creature-1"), filed)
        press(inbox, "c-1", positions, events)
        after = (len(inbox.all()), len(events.all()), positions.history("creature-1"),
                 inbox.get("c-1"))
        self.assertEqual(before, after)
        self.assertFalse(press(inbox, "c-1", positions, events)["wrote"])

    def test_the_file_carries_no_field_that_records_a_look(self):
        _, _, _, inbox = scene()
        filed = file_one(inbox)
        names = tuple(filed.__dataclass_fields__)
        self.assertEqual([n for n in names if "seen" in n or "look" in n], [])

    def test_a_complaint_that_is_not_in_the_inbox_cannot_be_pressed(self):
        _, positions, events, inbox = scene()
        with self.assertRaises(ComplaintError):
            press(inbox, "c-9", positions, events)


if __name__ == "__main__":
    unittest.main()
