"""The decision record: a record of its own, with the list it was taken on stored beside it.

His ruling of 30 December 2026: a decision is a record of its own. The checks below hold its shape one
field at a time: the state inputs name the record they were read from and the source that says so, an
unknown input is written unknown rather than zero, the choice list is stored as a snapshot with its rule
named as a gap, what was left is computed from the snapshot rather than passed in, and a decision with no
effect event can be written, because a hesitation and an internal refusal produce no event.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.creature import LayerDefinition  # noqa: E402
from engine.decisions import (  # noqa: E402
    RULE_NOT_WRITTEN,
    RULE_RECORDED,
    STATE_INPUT_KINDS,
    UNKNOWN,
    Choice,
    DecisionError,
    Decisions,
    StateInput,
)
from engine.events import EventLog  # noqa: E402
from engine.places import City, Places, Positions  # noqa: E402

UNDECIDED = LayerDefinition("غير مقرر", "UNASSIGNED")


def scene():
    places = Places()
    places.add_city(City("cairo", "EGY"))
    positions = Positions(places)
    positions.move("creature-1", "cairo", None, UNDECIDED, 1, "entry record")
    events = EventLog(places, positions)
    events.record("ev-1", 3, "creature-1", "moved", (), "cairo", UNDECIDED, "a reason")
    return positions, events, Decisions(positions, events)


def inputs():
    return (StateInput("layer", "position:creature-1", "the recorded position", value="third"),
            StateInput("resources", "holding:h-1", "the holding record", value=None,
                       value_status=UNKNOWN))


def snapshot():
    return (Choice("move", True),
            Choice("build", False, condition="a site with a source",
                   reason="no site is recorded for this creature"),
            Choice("speak", True))


def record_one(decisions, **overrides):
    fields = dict(ident="d-1", actor="creature-1", tick=4, state_inputs=inputs(),
                  choice_snapshot=snapshot(), chosen="move", reason="the road was open")
    fields.update(overrides)
    return decisions.record(**fields)


class TheRecordHasItsFields(unittest.TestCase):
    """An id, an actor, a tick, the state inputs, the snapshot, the choice, the left, the reason."""

    def test_an_id_an_actor_a_tick_and_a_reason_are_required(self):
        positions, events, decisions = scene()
        for broken in (dict(ident=""), dict(actor=""), dict(tick="4"), dict(reason="")):
            with self.assertRaises(DecisionError):
                record_one(decisions, **broken)

    def test_the_actor_must_be_findable(self):
        positions, events, decisions = scene()
        with self.assertRaises(DecisionError):
            record_one(decisions, actor="creature-9")

    def test_two_decisions_cannot_share_an_identifier(self):
        positions, events, decisions = scene()
        record_one(decisions)
        with self.assertRaises(DecisionError):
            record_one(decisions)

    def test_a_decision_needs_at_least_one_state_input(self):
        positions, events, decisions = scene()
        with self.assertRaises(DecisionError):
            record_one(decisions, state_inputs=())

    def test_a_state_input_is_one_of_the_declared_kinds(self):
        self.assertIn("layer", STATE_INPUT_KINDS)
        self.assertIn("past_decisions", STATE_INPUT_KINDS)
        with self.assertRaises(DecisionError):
            StateInput("mood", "creature:1", "somewhere")

    def test_a_state_input_names_its_record_and_its_source(self):
        with self.assertRaises(DecisionError):
            StateInput("layer", "", "the position")
        with self.assertRaises(DecisionError):
            StateInput("layer", "position:creature-1", "")

    def test_an_unknown_input_is_written_unknown_and_never_zero(self):
        with self.assertRaises(DecisionError):
            StateInput("resources", "holding:h-1", "the holding", value=None,
                       value_status="recorded")
        with self.assertRaises(DecisionError):
            StateInput("resources", "holding:h-1", "the holding", value=0,
                       value_status=UNKNOWN)
        unknown = StateInput("resources", "holding:h-1", "the holding", value_status=UNKNOWN)
        self.assertEqual((unknown.value, unknown.value_status), (None, UNKNOWN))


class TheChoiceListIsStored(unittest.TestCase):
    """The snapshot is part of the decision, and its rule is a named gap until one is written."""

    def test_the_snapshot_is_stored_with_the_decision(self):
        positions, events, decisions = scene()
        decision = record_one(decisions)
        self.assertEqual([c.key for c in decision.choice_snapshot], ["move", "build", "speak"])
        self.assertTrue(decision.choice_snapshot[0].available)

    def test_the_rule_that_would_derive_the_current_list_is_a_named_gap(self):
        positions, events, decisions = scene()
        decision = record_one(decisions)
        self.assertIsNone(decision.snapshot_rule)
        self.assertEqual(decision.snapshot_rule_status, RULE_NOT_WRITTEN)
        with_rule = record_one(decisions, ident="d-2", snapshot_rule="source: the choice rule")
        self.assertEqual(with_rule.snapshot_rule_status, RULE_RECORDED)

    def test_an_unavailable_choice_says_its_condition_and_its_reason(self):
        with self.assertRaises(DecisionError):
            Choice("build", False, condition="a site", reason="")
        with self.assertRaises(DecisionError):
            Choice("build", False, condition="", reason="no site")
        self.assertTrue(Choice("build", False, condition="a site", reason="no site").available is False)

    def test_a_choice_needs_a_key(self):
        with self.assertRaises(DecisionError):
            Choice("", True)


class WhatWasChosenAndWhatWasLeft(unittest.TestCase):
    """The chosen one is from the available list, and the left is computed from it."""

    def test_the_chosen_choice_must_be_available(self):
        positions, events, decisions = scene()
        with self.assertRaises(DecisionError):
            record_one(decisions, chosen="build")
        with self.assertRaises(DecisionError):
            record_one(decisions, chosen="something nobody listed")

    def test_the_left_is_the_available_list_minus_the_chosen(self):
        positions, events, decisions = scene()
        decision = record_one(decisions)
        self.assertEqual(decision.chosen, "move")
        self.assertEqual(decision.left, ("speak",))

    def test_a_decision_that_chose_nothing_has_everything_left(self):
        positions, events, decisions = scene()
        decision = record_one(decisions, chosen=None, reason="hesitated")
        self.assertIsNone(decision.chosen)
        self.assertEqual(decision.left, ("move", "speak"))


class TheEffectEvent(unittest.TestCase):
    """A decision with no event can be written, and one that names an event must name a real one."""

    def test_a_decision_with_no_effect_event_is_writable(self):
        positions, events, decisions = scene()
        decision = record_one(decisions, chosen=None, reason="refused inside")
        self.assertIsNone(decision.effect_event)

    def test_a_named_effect_event_must_exist(self):
        positions, events, decisions = scene()
        with self.assertRaises(DecisionError):
            record_one(decisions, effect_event="ev-9")
        self.assertEqual(record_one(decisions, effect_event="ev-1").effect_event, "ev-1")

    def test_an_empty_reference_is_not_the_same_as_none(self):
        positions, events, decisions = scene()
        with self.assertRaises(DecisionError):
            record_one(decisions, effect_event="")


class TheDecisionsRead(unittest.TestCase):
    """A creature's decisions in tick order, and a range walked both ways."""

    def test_a_creatures_decisions_are_in_tick_order(self):
        positions, events, decisions = scene()
        record_one(decisions, ident="d-2", tick=7, chosen="speak")
        record_one(decisions, ident="d-1", tick=4)
        self.assertEqual([d.id for d in decisions.of("creature-1")], ["d-1", "d-2"])

    def test_a_range_is_walked_both_ways(self):
        positions, events, decisions = scene()
        for tick in (2, 5, 9):
            record_one(decisions, ident="d-%d" % tick, tick=tick)
        self.assertEqual([d.tick for d in decisions.between(2, 9)], [2, 5, 9])
        with self.assertRaises(DecisionError):
            decisions.between(9, 2)

    def test_an_unrecorded_decision_cannot_be_read(self):
        positions, events, decisions = scene()
        with self.assertRaises(DecisionError):
            decisions.get("d-9")


if __name__ == "__main__":
    unittest.main()
