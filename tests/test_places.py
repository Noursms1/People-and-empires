"""Place units and a creature's current position.

The build order of 30 December 2026 puts these first, because the location press stands on them: a city
and a building are units with identifiers, and a creature's current position carries its layer, the
time it was last updated and its source.

The layer rule is read from engine/creature.py rather than copied, so a change to that module shows up
here as a failure instead of a silent second rule. An old place is not a current place: the place
written at entry stays in the history, and the press reads the last one recorded.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.creature import LAYER_ROW_REASON, LayerDefinition  # noqa: E402
from engine.places import (  # noqa: E402
    Building,
    City,
    FINDABILITY,
    FINDABILITY_IS_NOT_A_WORLD_RULE,
    FINDABILITY_MEANS,
    FINDABILITY_REPLACED_ONLY_BY,
    NO_LAYER_RECORDED,
    PlaceError,
    Places,
    Positions,
)

UNDECIDED = LayerDefinition("غير مقرر", "UNASSIGNED")
DECIDED = LayerDefinition("مقرر", "owner")


def scene():
    places = Places()
    places.add_city(City("cairo", "EGY", "القاهرة"))
    places.add_city(City("giza", "EGY"))
    places.add_building(Building("cairo/market", "cairo", "market", "source: the owner's example"))
    return places, Positions(places)


class APlaceIsAUnitWithAnIdentifier(unittest.TestCase):
    """A city and a building are units, and each is known by its identifier and what contains it."""

    def test_a_city_needs_an_identifier(self):
        with self.assertRaises(PlaceError):
            City("", "EGY")

    def test_a_city_needs_the_state_it_is_in(self):
        with self.assertRaises(PlaceError):
            City("cairo", "")

    def test_a_building_needs_a_kind(self):
        with self.assertRaises(PlaceError):
            Building("cairo/market", "cairo", "", "source: x")

    def test_a_building_kind_without_a_source_is_refused(self):
        with self.assertRaises(PlaceError):
            Building("cairo/market", "cairo", "market", "")

    def test_a_building_must_stand_in_a_registered_city(self):
        places, _ = scene()
        with self.assertRaises(PlaceError):
            places.add_building(Building("nowhere/b1", "nowhere", "market", "source: x"))

    def test_a_place_identifier_resolves_as_a_city_or_a_building(self):
        places, _ = scene()
        self.assertEqual(places.resolve("cairo"), ("city", "cairo"))
        self.assertEqual(places.resolve("cairo/market"), ("building", "cairo/market"))
        with self.assertRaises(PlaceError):
            places.resolve("cairo/harbour")

    def test_two_units_cannot_share_an_identifier(self):
        places, _ = scene()
        with self.assertRaises(PlaceError):
            places.add_city(City("cairo", "EGY"))


class TheCurrentPosition(unittest.TestCase):
    """What the press reads: the last place recorded, with its layer, its tick and its source."""

    def test_a_position_needs_a_source(self):
        _, positions = scene()
        with self.assertRaises(PlaceError):
            positions.move("creature-1", "cairo", None, UNDECIDED, 1, "")

    def test_a_time_is_a_tick_number(self):
        _, positions = scene()
        for wrong in (True, -1, "3", 2.5):
            with self.assertRaises(PlaceError):
                positions.move("creature-1", "cairo", None, UNDECIDED, wrong, "entry record")

    def test_the_building_must_be_in_the_city_named(self):
        places, positions = scene()
        places.add_building(Building("giza/b1", "giza", "market", "source: x"))
        with self.assertRaises(PlaceError):
            positions.move("creature-1", "cairo", "giza/b1", UNDECIDED, 1, "entry record")

    def test_the_current_position_is_the_last_and_the_history_keeps_the_earlier_one(self):
        _, positions = scene()
        positions.move("creature-1", "cairo", None, UNDECIDED, 1, "entry record")
        positions.move("creature-1", "cairo", "cairo/market", UNDECIDED, 4, "event record")
        self.assertEqual(positions.current("creature-1").place, "cairo/market")
        self.assertEqual([p.place for p in positions.history("creature-1")],
                         ["cairo", "cairo/market"])

    def test_a_move_that_changes_nothing_is_refused(self):
        _, positions = scene()
        positions.move("creature-1", "cairo", None, UNDECIDED, 1, "entry record")
        with self.assertRaises(PlaceError):
            positions.move("creature-1", "cairo", None, UNDECIDED, 2, "same place again")

    def test_a_creature_with_no_position_cannot_be_found(self):
        _, positions = scene()
        self.assertFalse(positions.placed("creature-9"))
        with self.assertRaises(PlaceError):
            positions.current("creature-9")

    def test_the_position_answers_at_building_granularity(self):
        _, positions = scene()
        positions.move("creature-1", "cairo", "cairo/market", UNDECIDED, 1, "entry record")
        current = positions.current("creature-1")
        self.assertEqual((current.city, current.building), ("cairo", "cairo/market"))
        self.assertEqual(current.place, "cairo/market")

    def test_the_layer_is_unknown_with_the_row_reason_while_it_is_undecided(self):
        _, positions = scene()
        current = positions.move("creature-1", "cairo", None, UNDECIDED, 1, "entry record")
        self.assertIsNone(current.layer)
        self.assertEqual(current.layer_status, "unknown")
        self.assertEqual(current.layer_reason, LAYER_ROW_REASON)

    def test_the_layer_is_recorded_when_the_row_is_decided(self):
        _, positions = scene()
        current = positions.move("creature-1", "cairo", None, DECIDED, 1, "entry record",
                                 layer="third")
        self.assertEqual((current.layer, current.layer_status), ("third", "recorded"))
        self.assertIsNone(current.layer_reason)

    def test_a_decided_row_without_a_layer_says_which_part_is_missing(self):
        _, positions = scene()
        current = positions.move("creature-1", "cairo", None, DECIDED, 1, "entry record")
        self.assertEqual(current.layer_status, "unknown")
        self.assertEqual(current.layer_reason, NO_LAYER_RECORDED)

    def test_findability_is_provisional_and_says_what_may_replace_it(self):
        self.assertTrue(FINDABILITY_IS_NOT_A_WORLD_RULE)
        self.assertEqual(FINDABILITY, "provisional_position_stand_in")
        self.assertEqual(FINDABILITY_REPLACED_ONLY_BY, "creature_registry")
        self.assertIn("cannot own a file", FINDABILITY_MEANS)

    def test_moved_since_reads_the_tick_the_position_was_recorded_at(self):
        _, positions = scene()
        positions.move("creature-1", "cairo", None, UNDECIDED, 1, "entry record")
        self.assertFalse(positions.moved_since("creature-1", 1))
        positions.move("creature-1", "cairo", "cairo/market", UNDECIDED, 4, "event record")
        self.assertTrue(positions.moved_since("creature-1", 1))


if __name__ == "__main__":
    unittest.main()
