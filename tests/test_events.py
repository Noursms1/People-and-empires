"""The event record: what happened, when, to whom, where, why, and what changed.

The timeline stands on this record, so the checks below hold its fields one at a time: a reason is
required, the actor and the parties must be findable in the world, the place must resolve as a city or
a building, and a change names the record and field it points at with the value before and after.

No action name is from a closed list: the checks record two different action names to prove it. A
change from a value to the same value is not a change, and an event that changed nothing says so
instead of reading like a change.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.creature import LAYER_ROW_REASON, LayerDefinition  # noqa: E402
from engine.events import Change, EventError, EventLog, Speech  # noqa: E402
from engine.places import Building, City, Places, Positions  # noqa: E402

UNDECIDED = LayerDefinition("غير مقرر", "UNASSIGNED")
DECIDED = LayerDefinition("مقرر", "owner")


def scene():
    places = Places()
    places.add_city(City("cairo", "EGY"))
    places.add_building(Building("cairo/market", "cairo", "market", "source: the owner's example"))
    positions = Positions(places)
    for creature, place in (("creature-1", "cairo/market"), ("creature-2", "cairo")):
        positions.move(creature, "cairo", place if place != "cairo" else None, UNDECIDED, 1,
                       "entry record")
    return places, positions, EventLog(places, positions)


class AnEventCarriesItsFields(unittest.TestCase):
    """Every field the owner named, and a refusal by name when one is missing."""

    def test_an_event_needs_an_identifier(self):
        _, _, events = scene()
        with self.assertRaises(EventError):
            events.record("", 2, "creature-1", "assault", (), "cairo", UNDECIDED, "reason")

    def test_a_missing_reason_is_written_unknown_rather_than_left_blank(self):
        _, _, events = scene()
        event = events.record("ev-1", 2, "creature-1", "assault", (), "cairo", UNDECIDED)
        self.assertIsNone(event.reason)
        self.assertEqual(event.reason_status, "unknown")
        with self.assertRaises(EventError):
            events.record("ev-2", 2, "creature-1", "assault", (), "cairo", UNDECIDED, "",
                          reason_status="recorded")

    def test_an_event_needs_a_time_that_is_a_tick(self):
        _, _, events = scene()
        with self.assertRaises(EventError):
            events.record("ev-1", "2", "creature-1", "assault", (), "cairo", UNDECIDED, "reason")

    def test_an_actor_that_cannot_be_found_is_refused(self):
        _, _, events = scene()
        with self.assertRaises(EventError):
            events.record("ev-1", 2, "creature-9", "assault", (), "cairo", UNDECIDED, "reason")

    def test_a_party_that_cannot_be_found_is_refused(self):
        _, _, events = scene()
        with self.assertRaises(EventError):
            events.record("ev-1", 2, "creature-1", "assault", ("creature-9",), "cairo",
                          UNDECIDED, "reason")

    def test_the_place_must_resolve_as_a_city_or_a_building(self):
        _, _, events = scene()
        with self.assertRaises(EventError):
            events.record("ev-1", 2, "creature-1", "assault", (), "cairo/harbour", UNDECIDED,
                          "reason")

    def test_two_events_cannot_share_an_identifier(self):
        _, _, events = scene()
        events.record("ev-1", 2, "creature-1", "assault", (), "cairo", UNDECIDED, "reason")
        with self.assertRaises(EventError):
            events.record("ev-1", 3, "creature-1", "assault", (), "cairo", UNDECIDED, "reason")

    def test_an_action_name_is_not_from_a_closed_list(self):
        _, _, events = scene()
        first = events.record("ev-1", 2, "creature-1", "assault", (), "cairo", UNDECIDED, "r")
        second = events.record("ev-2", 3, "creature-1", "a name nobody declared", (), "cairo",
                               UNDECIDED, "r")
        self.assertEqual((first.action, second.action), ("assault", "a name nobody declared"))

    def test_the_layer_follows_the_same_rule_as_a_position(self):
        _, _, events = scene()
        undecided = events.record("ev-1", 2, "creature-1", "assault", (), "cairo", UNDECIDED, "r")
        self.assertEqual(undecided.layer_status, "unknown")
        self.assertEqual(undecided.layer_reason, LAYER_ROW_REASON)
        decided = events.record("ev-2", 3, "creature-1", "assault", (), "cairo", DECIDED, "r",
                                layer="third")
        self.assertEqual((decided.layer, decided.layer_status), ("third", "recorded"))


class TheWordItself(unittest.TestCase):
    """Every word a creature issues enters, and every absence is written explicitly."""

    def test_a_word_enters_with_its_language_and_its_addressee(self):
        _, _, events = scene()
        event = events.record("ev-1", 2, "creature-1", "spoke", ("creature-2",), "cairo",
                              UNDECIDED, "a reason",
                              speech=Speech("خذ الأرض", language="ar-EG",
                                            addressee="creature-2", addressee_status="recorded"))
        self.assertEqual((event.word, event.word_status), ("خذ الأرض", "issued"))
        self.assertEqual((event.language, event.language_status), ("ar-EG", "recorded"))
        self.assertEqual((event.addressee, event.addressee_status),
                         ("creature-2", "recorded"))

    def test_an_empty_word_is_not_a_word(self):
        with self.assertRaises(EventError):
            Speech("")

    def test_no_addressee_is_written_none_and_a_blank_is_refused(self):
        speech = Speech("كلمة", language="ar-EG")
        self.assertEqual((speech.addressee, speech.addressee_status), (None, "none"))
        with self.assertRaises(EventError):
            Speech("كلمة", language="ar-EG", addressee="", addressee_status="recorded")

    def test_an_unknown_language_is_written_unknown_and_never_guessed(self):
        speech = Speech("كلمة", language_status="unknown")
        self.assertEqual((speech.language, speech.language_status), (None, "unknown"))
        with self.assertRaises(EventError):
            Speech("كلمة", language="ar-EG", language_status="unknown")

    def test_a_word_without_a_language_reading_says_so(self):
        with self.assertRaises(EventError):
            Speech("كلمة", language=None, language_status="recorded")

    def test_an_event_that_is_not_a_speech_says_not_a_speech(self):
        _, _, events = scene()
        event = events.record("ev-1", 2, "creature-1", "moved", (), "cairo", UNDECIDED, "a reason")
        self.assertEqual((event.word, event.word_status), (None, "not_a_speech"))
        self.assertEqual(event.language_status, "not_a_speech")
        self.assertEqual(event.addressee_status, "not_a_speech")

    def test_a_change_status_can_say_unknown_rather_than_no_change(self):
        _, _, events = scene()
        event = events.record("ev-1", 2, "creature-1", "spoke", (), "cairo", UNDECIDED, "a reason",
                              speech=Speech("كلمة", language="ar-EG"),
                              changes_status="unknown")
        self.assertEqual(event.changes_status, "unknown")
        with self.assertRaises(EventError):
            events.record("ev-2", 2, "creature-1", "spoke", (), "cairo", UNDECIDED, "a reason",
                          speech=Speech("كلمة", language="ar-EG"), changes_status="recorded")


class WhatChanged(unittest.TestCase):
    """A change points at a record and a field and carries the value before and after."""

    def test_a_change_names_the_record_and_the_field(self):
        _, _, events = scene()
        with self.assertRaises(EventError):
            Change("", "pop", 10, 9)
        with self.assertRaises(EventError):
            Change("country:EGY", "", 10, 9)

    def test_a_change_from_a_value_to_the_same_value_is_not_a_change(self):
        _, _, events = scene()
        with self.assertRaises(EventError):
            Change("country:EGY", "pop", 10, 10)
        with self.assertRaises(EventError):
            events.record("ev-1", 2, "creature-1", "assault", (), "cairo", UNDECIDED, "r",
                          (Change("country:EGY", "pop", 10, 10),))

    def test_a_change_that_is_not_a_recorded_change_is_refused(self):
        _, _, events = scene()
        with self.assertRaises(EventError):
            events.record("ev-1", 2, "creature-1", "assault", (), "cairo", UNDECIDED, "r",
                          ({"record": "country:EGY"},))

    def test_an_event_with_changes_records_them_with_both_values(self):
        _, _, events = scene()
        event = events.record("ev-1", 2, "creature-1", "assault", (), "cairo", UNDECIDED, "r",
                              (Change("country:EGY", "pop", 10, 9),))
        self.assertEqual(event.changes_status, "recorded")
        self.assertEqual((event.changes[0].before, event.changes[0].after), (10, 9))

    def test_an_event_that_changed_nothing_says_so(self):
        _, _, events = scene()
        event = events.record("ev-1", 2, "creature-1", "filed a complaint", (), "cairo",
                              UNDECIDED, "r")
        self.assertEqual(event.changes, ())
        self.assertEqual(event.changes_status, "no_change_recorded")


class TheTimeline(unittest.TestCase):
    """The events of a creature, in tick order, and a range walked both ways."""

    def test_the_timeline_of_a_creature_is_its_events_in_tick_order(self):
        _, _, events = scene()
        events.record("ev-2", 7, "creature-1", "later", (), "cairo", UNDECIDED, "r")
        events.record("ev-1", 2, "creature-2", "earlier", ("creature-1",), "cairo", UNDECIDED, "r")
        events.record("ev-3", 3, "creature-2", "not this one", (), "cairo", UNDECIDED, "r")
        self.assertEqual([e.id for e in events.events_of("creature-1")], ["ev-1", "ev-2"])

    def test_a_range_is_walked_back_and_forward(self):
        _, _, events = scene()
        for tick in (2, 5, 9):
            events.record("ev-%d" % tick, tick, "creature-1", "act", (), "cairo", UNDECIDED, "r")
        self.assertEqual([e.tick for e in events.between(2, 9)], [2, 5, 9])
        self.assertEqual([e.tick for e in events.between(5, 9)], [5, 9])
        with self.assertRaises(EventError):
            events.between(9, 2)


if __name__ == "__main__":
    unittest.main()
