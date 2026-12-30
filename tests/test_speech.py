"""The five states of a word, and what the pair's presence proves.

His rule of 30 December 2026: the pair's presence proves issuance only. Issuance, hearing, understanding,
acceptance and effect are separate states, each with its own record, and the pair does not witness that the
addressee heard, understood or accepted. Another creature's word has its speaker's pair, and the hearer's
pair records its own creature's hearing and the word's effect on it, so a state always names the creature
whose state it is.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.creature import LayerDefinition  # noqa: E402
from engine.events import EventLog, Speech  # noqa: E402
from engine.places import City, Places, Positions  # noqa: E402
from engine.speech import (  # noqa: E402
    LATER_READING,
    NOT_PROVED_BY_THE_PAIR,
    ORIGINAL_WITNESS,
    ORIGINAL_WITNESS_IS_A_BUILD_READING,
    PAIR,
    PROVED_BY_THE_PAIR,
    STATES,
    SpeechError,
    SpeechStates,
)

UNDECIDED = LayerDefinition("غير مقرر", "UNASSIGNED")


def scene():
    places = Places()
    places.add_city(City("cairo", "EGY"))
    positions = Positions(places)
    for creature in ("creature-1", "creature-2"):
        positions.move(creature, "cairo", None, UNDECIDED, 1, "entry record")
    events = EventLog(places, positions)
    events.record("word-1", 3, "creature-1", "spoke", ("creature-2",), "cairo", UNDECIDED,
                  "a reason", speech=Speech("خذ الأرض", language="ar-EG",
                                            addressee="creature-2", addressee_status="recorded"))
    events.record("moved-1", 3, "creature-1", "moved", (), "cairo", UNDECIDED, "a reason")
    return positions, events, SpeechStates(events)


def note(states, **overrides):
    fields = dict(ident="s-1", event="word-1", state="issuance", creature="creature-1", tick=3,
                  witness=PAIR, source="the pair at the word")
    fields.update(overrides)
    return states.note(**fields)


class TheFiveStatesAreSeparate(unittest.TestCase):
    """Issuance, hearing, understanding, acceptance and effect, each its own record."""

    def test_the_five_states_are_declared(self):
        self.assertEqual(STATES, ("issuance", "hearing", "understanding", "acceptance", "effect"))

    def test_only_issuance_is_proved_by_the_pair(self):
        self.assertEqual(PROVED_BY_THE_PAIR, ("issuance",))
        self.assertEqual(NOT_PROVED_BY_THE_PAIR,
                         ("hearing", "understanding", "acceptance", "effect"))
        _, _, states = scene()
        for state in NOT_PROVED_BY_THE_PAIR:
            with self.assertRaises(SpeechError):
                note(states, ident="s-" + state, state=state)

    def test_a_hearing_is_recorded_by_the_hearer_and_names_its_creature(self):
        _, _, states = scene()
        hearing = note(states, ident="s-hearing", state="hearing", creature="creature-2",
                       witness="the hearer's pair")
        self.assertEqual((hearing.state, hearing.creature), ("hearing", "creature-2"))
        self.assertEqual([s.creature for s in states.of_creature("creature-2")], ["creature-2"])

    def test_a_state_needs_its_source_and_its_witness(self):
        _, _, states = scene()
        with self.assertRaises(SpeechError):
            note(states, source="")
        with self.assertRaises(SpeechError):
            note(states, witness="")

    def test_a_state_needs_a_creature(self):
        _, _, states = scene()
        with self.assertRaises(SpeechError):
            note(states, creature="")

    def test_a_state_cannot_be_recorded_against_an_event_that_issued_no_word(self):
        _, _, states = scene()
        with self.assertRaises(SpeechError):
            note(states, event="moved-1")

    def test_one_state_of_one_word_for_one_creature_is_recorded_once(self):
        _, _, states = scene()
        note(states)
        with self.assertRaises(SpeechError):
            note(states, ident="s-2")

    def test_the_five_states_of_a_word_read_as_recorded_or_not(self):
        _, _, states = scene()
        note(states)
        reading = states.states_of("word-1")
        self.assertEqual(reading["issuance"], "recorded")
        for state in NOT_PROVED_BY_THE_PAIR:
            self.assertEqual(reading[state], "not_recorded")

    def test_the_pair_proves_only_the_issuance_it_witnessed(self):
        _, _, states = scene()
        note(states)
        note(states, ident="s-hearing", state="hearing", creature="creature-2",
             witness="the hearer's pair")
        self.assertEqual(states.proved_by_the_pair("word-1"), ("issuance",))


class TheOriginalWitness(unittest.TestCase):
    """The pair present at the word is the original witness, and that reading is reversible."""

    def test_the_reading_is_named_and_reversible(self):
        self.assertIn("at the tick of the word", ORIGINAL_WITNESS)
        self.assertIn("does not inherit the original testimony", LATER_READING)
        self.assertTrue(ORIGINAL_WITNESS_IS_A_BUILD_READING)


if __name__ == "__main__":
    unittest.main()
