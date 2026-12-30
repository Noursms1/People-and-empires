"""The first real entry: the player, the displaced AI and its family, and nothing generated.

His rule of 30 December 2026: the first inhabiting of the named layer comes from a real entry, not from
generating a population to fill a denominator. These checks hold that: the creatures exist, they came
through the declared paths and the one factory, the family's support is recorded with each side's
household, no pair is assigned, no place is invented, and no identifier is reused.
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.first_entry import (  # noqa: E402
    PAIR_IS_NOT_ASSIGNED_HERE,
    first_entry,
    named_creature_coverage,
)
from engine.named_layer import NamedCreatures, NamedLayer, NamedLayerError  # noqa: E402

PLAYER = "the player"
AI = "the displaced ai"
FAMILY = ("the first dependent", "the second dependent")


def layer():
    return NamedLayer("named-1", "world-1", "the named layer record", 0)


def store():
    return os.path.join(tempfile.mkdtemp(), "store.json")


def enter(creatures, **overrides):
    fields = dict(entry_key="entry-1", player=PLAYER, displaced_ai=AI, family=FAMILY, tick=4,
                  reason="the player entered", displaced_reason="displaced by the entry",
                  family_reason="displaced with its household", household="household-1")
    fields.update(overrides)
    return first_entry(creatures, **fields)


class TheFirstEntryCreatesExactlyWhatHeNamed(unittest.TestCase):
    def test_it_creates_the_player_the_displaced_ai_and_its_family(self):
        creatures = NamedCreatures(layer(), store_path=store())
        made = enter(creatures)
        self.assertEqual(made["player"].type, "human")
        self.assertEqual(made["player"].creation_source, "entry")
        self.assertEqual(made["displaced_ai"].type, "ai")
        self.assertEqual(made["displaced_ai"].creation_source, "displacement")
        self.assertEqual([one.type for one in made["family"]], ["ai", "ai"])
        self.assertEqual(len(creatures.all()), 4, "the entry created more or fewer than it named")
        self.assertEqual(named_creature_coverage(creatures)["named_creatures"], 4)

    def test_every_creation_carries_its_tick_its_reason_and_its_type_basis(self):
        creatures = NamedCreatures(layer(), store_path=store())
        made = enter(creatures)
        for one in creatures.all():
            self.assertEqual(one.created_at, 4)
            self.assertTrue(one.reason.strip())
            self.assertTrue(one.type_basis.strip())
        self.assertEqual(made["player"].type_basis, "the entry path")
        self.assertEqual(made["displaced_ai"].type_basis, "the displacement path")

    def test_the_family_support_is_recorded_with_each_side_household(self):
        creatures = NamedCreatures(layer(), store_path=store())
        made = enter(creatures)
        self.assertEqual(len(made["supports"]), len(FAMILY))
        for relation in made["supports"]:
            self.assertEqual(relation.provider, made["displaced_ai"].id)
            self.assertEqual(relation.provider_household.reference, "household-1")
            self.assertEqual(relation.dependent_household.reference, "household-1")
            self.assertEqual(relation.provider_household.status, "recorded")
        self.assertEqual(creatures.household_dependents("household-1", 5)["dependents"],
                         tuple(sorted(one.id for one in made["family"])))

    def test_no_pair_is_assigned_here(self):
        creatures = NamedCreatures(layer(), store_path=store())
        made = enter(creatures)
        self.assertEqual(creatures.assignments(), (), "a role or pair step ran in the entry")
        self.assertIn("record, then pair", PAIR_IS_NOT_ASSIGNED_HERE)
        self.assertIn("access layer", PAIR_IS_NOT_ASSIGNED_HERE)

    def test_no_place_and_no_coordinate_is_invented(self):
        creatures = NamedCreatures(layer(), store_path=store())
        enter(creatures)
        for one in creatures.all():
            self.assertFalse(hasattr(one, "place"))
            self.assertFalse(hasattr(one, "latitude"))
            self.assertFalse(hasattr(one, "longitude"))

    def test_the_entry_refuses_a_missing_resume_key_too(self):
        creatures = NamedCreatures(layer(), store_path=store())
        with self.assertRaises(NamedLayerError):
            enter(creatures, entry_key="")
        self.assertEqual(creatures.all(), ())

    def test_the_entry_refuses_a_missing_household_a_missing_family_and_a_missing_name(self):
        creatures = NamedCreatures(layer(), store_path=store())
        with self.assertRaises(NamedLayerError):
            enter(creatures, household="")
        with self.assertRaises(NamedLayerError):
            enter(creatures, family=())
        with self.assertRaises(NamedLayerError):
            enter(creatures, player="")
        self.assertEqual(creatures.all(), (), "a refused entry created a creature anyway")


class TheEntryResumesInsteadOfRepeating(unittest.TestCase):
    """A failure part-way through leaves the parts recorded, and a retry resumes at the missing one."""

    def test_an_injected_failure_part_way_through_is_resumed_and_duplicates_nothing(self):
        path = store()
        creatures = NamedCreatures(layer(), store_path=path)
        real = creatures._write_store
        calls = {"n": 0}

        def fail_on_the_fifth(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] == 5:
                raise OSError("the process died part-way through the entry")
            return real(*args, **kwargs)

        creatures._write_store = fail_on_the_fifth
        with self.assertRaises(OSError):
            enter(creatures)
        creatures._write_store = real
        progress = creatures.entry_progress("entry-1")
        self.assertEqual(sorted(progress), ["displaced_ai", "player"])
        self.assertEqual(len(creatures.all()), 2)

        resumed = enter(creatures)
        self.assertEqual(resumed["parts_missing_before_this_attempt"],
                         ("family:0", "family:1"))
        self.assertTrue(resumed["resumed"])
        ids = [one.id for one in creatures.all()]
        self.assertEqual(len(ids), 4, "the retry created a second player or a second ai")
        self.assertEqual(len(set(ids)), 4)
        self.assertEqual(resumed["player"].id, "named:world-1:1")
        self.assertEqual(resumed["displaced_ai"].id, "named:world-1:2")

    def test_a_retry_after_a_complete_entry_creates_nothing_new(self):
        creatures = NamedCreatures(layer(), store_path=store())
        first = enter(creatures)
        again = enter(creatures)
        self.assertEqual(len(creatures.all()), 4)
        self.assertEqual(again["player"].id, first["player"].id)
        self.assertEqual(again["parts_missing_before_this_attempt"], ())

    def test_the_entry_journal_survives_a_restart(self):
        path = store()
        creatures = NamedCreatures(layer(), store_path=path)
        real = creatures._write_store
        calls = {"n": 0}

        def fail_on_the_fifth(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] == 5:
                raise OSError("the process died")
            return real(*args, **kwargs)

        creatures._write_store = fail_on_the_fifth
        with self.assertRaises(OSError):
            enter(creatures)
        reopened = NamedCreatures(layer(), store_path=path)
        self.assertEqual(sorted(reopened.entry_progress("entry-1")),
                         ["displaced_ai", "player"])
        resumed = enter(reopened)
        self.assertEqual(resumed["parts_missing_before_this_attempt"],
                         ("family:0", "family:1"))
        self.assertEqual(len(reopened.all()), 4)
        self.assertEqual(len({one.id for one in reopened.all()}), 4)


class TheIdentifiersComeFromThePersistentCounter(unittest.TestCase):
    def test_the_entry_takes_its_numbers_from_the_counter_and_persists_them(self):
        path = store()
        creatures = NamedCreatures(layer(), store_path=path)
        made = enter(creatures)
        ids = [made["player"].id, made["displaced_ai"].id] + [one.id for one in made["family"]]
        self.assertEqual(ids, ["named:world-1:1", "named:world-1:2",
                               "named:world-1:3", "named:world-1:4"])
        reopened = NamedCreatures(layer(), store_path=path)
        self.assertEqual(len(reopened.all()), 4, "the entry did not persist its creatures")
        self.assertEqual(reopened.next_id(), "named:world-1:5")

    def test_a_second_entry_continues_and_reuses_nothing(self):
        path = store()
        first = NamedCreatures(layer(), store_path=path)
        enter(first)
        second = NamedCreatures(layer(), store_path=path)
        again = enter(second, entry_key="entry-2", player="another player",
                      displaced_ai="another ai", family=("another dependent",))
        self.assertEqual(again["player"].id, "named:world-1:5")
        ids = [one.id for one in second.all()]
        self.assertEqual(len(ids), len(set(ids)), "an identifier was reused")


class TheCoverageIsSaidInItsOwnTree(unittest.TestCase):
    def test_the_named_creature_denominator_is_non_zero_and_the_pair_is_named_as_elsewhere(self):
        creatures = NamedCreatures(layer(), store_path=store())
        enter(creatures)
        coverage = named_creature_coverage(creatures)
        self.assertEqual(coverage["named_creatures"], 4)
        self.assertIn("access layer", coverage["pair_coverage"])
        self.assertIn("not quoted here", coverage["pair_coverage"])
        self.assertEqual(coverage["pair_coverage_in_this_tree"], "not measured")


if __name__ == "__main__":
    unittest.main()
