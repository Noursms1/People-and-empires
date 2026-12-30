"""The creature record, for the named layer only.

His answer of 30 December 2026: the creature record is for the named layer only, the rest of humanity
exists inside weighted generations with no individual records, and promotion happens before the event. The
checks below hold that answer to the record: one factory, a tick and a reason for every creation, two types
from the entry path, role separate from type, a declared set of creation sources, identity written unknown
rather than filled, a support relation for dependents, and no event naming an actor the layer does not hold.
"""
import dataclasses
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.creature import LayerDefinition  # noqa: E402
from engine.events import EventLog  # noqa: E402
from engine.named_layer import (  # noqa: E402
    CREATION_SOURCES,
    IDENTITY_FIELDS,
    ID_FORM,
    ID_FORM_IS_A_BUILD_DECISION,
    PROMOTION_ORDER,
    PROMOTION_ORDER_IS_A_RULE,
    RECONCILIATION,
    TYPES,
    Creature,
    IdentityField,
    NamedCreatures,
    NamedLayer,
    NamedLayerError,
    Support,
    factory_measurement,
)
from engine.places import City, Places, Positions  # noqa: E402

UNDECIDED = LayerDefinition("غير مقرر", "UNASSIGNED")


def identity(name="a name", sex="unknown"):
    """Every identity field written: recorded where there is a value, unknown with its reason."""
    return (
        IdentityField("name", value=name, status="recorded"),
        IdentityField("sex", value=(sex if sex != "unknown" else None),
                      status=("recorded" if sex != "unknown" else "unknown"),
                      reason=(None if sex != "unknown" else "the sex rule is undecided")),
        IdentityField("birth_tick", status="unknown", reason="the age rule is undecided"),
        IdentityField("world_of_birth", status="unknown", reason="the birth rule is undecided"),
        IdentityField("layer_of_birth", status="unknown", reason="the layer row is undecided"),
    )


def scene():
    layer = NamedLayer("named-1", "world-1", "the named layer record", 0)
    creatures = NamedCreatures(layer)
    return layer, creatures


def create(creatures, ident="named-1:1", **overrides):
    fields = dict(ident=ident, type="human", creation_source="entry", created_at=4,
                  reason="the player entered", identity=identity())
    fields.update(overrides)
    return creatures.create(**fields)


class TheReconciliation(unittest.TestCase):
    """No record per human, a record per named creature."""

    def test_it_is_stated_in_the_tree(self):
        self.assertIn("no record per human", RECONCILIATION)
        self.assertIn("a record per named creature", RECONCILIATION)

    def test_the_container_is_not_a_creature(self):
        _, creatures = scene()
        create(creatures)
        names = [f.name for f in dataclasses.fields(NamedLayer)]
        for not_a_creature in ("type", "identity", "creation_source"):
            self.assertNotIn(not_a_creature, names)
        self.assertEqual(len(creatures.all()), 1)


class TheTwoTypesAndTheRole(unittest.TestCase):
    """Human and AI from the entry path only, and a role that is not a type."""

    def test_the_declared_types_are_human_and_ai(self):
        self.assertEqual(TYPES, ("human", "ai"))
        _, creatures = scene()
        create(creatures, ident="named-1:1", type="human")
        create(creatures, ident="named-1:2", type="ai")
        for other in ("jinn", "angel", "messenger", "sky_creature"):
            with self.assertRaises(NamedLayerError):
                create(creatures, ident="named-1:x", type=other)

    def test_a_role_is_separate_from_the_type_and_makes_no_second_creature(self):
        _, creatures = scene()
        creature = create(creatures, role="messenger", role_source="the selection rule")
        self.assertEqual((creature.type, creature.role), ("human", "messenger"))
        self.assertEqual(len(creatures.all()), 1)

    def test_a_role_without_a_source_is_refused(self):
        _, creatures = scene()
        with self.assertRaises(NamedLayerError):
            create(creatures, role="angel", role_source="")


class TheCreationSources(unittest.TestCase):
    """A declared set, one factory, a tick and a reason."""

    def test_the_declared_sources_are_entry_displacement_and_promotion(self):
        self.assertEqual(CREATION_SOURCES, ("entry", "displacement", "promotion"))
        _, creatures = scene()
        for index, source in enumerate(CREATION_SOURCES):
            create(creatures, ident="named-1:%d" % index, creation_source=source)

    def test_a_birth_in_a_named_family_needs_explicit_declaration(self):
        _, creatures = scene()
        with self.assertRaises(NamedLayerError) as caught:
            create(creatures, creation_source="birth_in_named_family")
        self.assertIn("إعلان صريح", str(caught.exception))

    def test_an_undeclared_source_is_refused(self):
        _, creatures = scene()
        with self.assertRaises(NamedLayerError):
            create(creatures, creation_source="spontaneous")

    def test_a_creation_needs_a_tick_and_a_reason(self):
        _, creatures = scene()
        with self.assertRaises(NamedLayerError):
            create(creatures, created_at="4")
        with self.assertRaises(NamedLayerError):
            create(creatures, reason="")

    def test_one_identifier_holds_one_creature(self):
        _, creatures = scene()
        create(creatures)
        with self.assertRaises(NamedLayerError):
            create(creatures)


class PromotionBeforeTheEvent(unittest.TestCase):
    """The record first, then the pair, then the word or act, and no event without a named actor."""

    def test_the_order_is_a_rule_in_the_tree(self):
        self.assertTrue(PROMOTION_ORDER_IS_A_RULE)
        self.assertIn("light creature record", PROMOTION_ORDER[0])
        self.assertEqual(PROMOTION_ORDER[1], "its pair")
        self.assertIn("word", PROMOTION_ORDER[2])

    def test_an_event_naming_an_unnamed_actor_fails_the_check(self):
        layer, creatures = scene()
        places = Places()
        places.add_city(City("cairo", "EGY"))
        positions = Positions(places)
        positions.move("named-1:1", "cairo", None, UNDECIDED, 1, "entry record")
        events = EventLog(places, positions)
        events.record("ev-1", 2, "named-1:1", "spoke", (), "cairo", UNDECIDED, "a reason")
        self.assertFalse(creatures.every_event_actor_is_named(events))
        create(creatures)
        self.assertTrue(creatures.every_event_actor_is_named(events))


class TheIdentityIsWrittenUnknown(unittest.TestCase):
    """Five identity fields, each recorded or unknown with its reason, and no class."""

    def test_the_five_fields_are_declared(self):
        self.assertEqual(IDENTITY_FIELDS,
                         ("name", "sex", "birth_tick", "world_of_birth", "layer_of_birth"))

    def test_a_creature_must_write_every_identity_field(self):
        _, creatures = scene()
        with self.assertRaises(NamedLayerError):
            create(creatures, identity=identity()[:4])

    def test_a_recorded_field_needs_a_value_and_an_unknown_needs_its_reason(self):
        with self.assertRaises(NamedLayerError):
            IdentityField("name", status="recorded")
        with self.assertRaises(NamedLayerError):
            IdentityField("name", status="unknown")
        with self.assertRaises(NamedLayerError):
            IdentityField("mood", status="unknown", reason="no source")

    def test_class_is_not_an_identity_field(self):
        self.assertNotIn("class", IDENTITY_FIELDS)

    def test_the_identifier_form_is_a_named_build_decision(self):
        self.assertTrue(ID_FORM_IS_A_BUILD_DECISION)
        _, creatures = scene()
        first, second = creatures.next_id(), creatures.next_id()
        self.assertNotEqual(first, second)
        self.assertTrue(first.startswith("named:world-1:"))


class TheSupportRelation(unittest.TestCase):
    """Dependents move by a relation between two named creatures, and by nothing else."""

    def test_a_support_needs_two_named_creatures(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:9", "the household record", 5)
        create(creatures, ident="named-1:2")
        relation = creatures.support("named-1:1", "named-1:2", "the household record", 5)
        self.assertEqual(creatures.dependents("named-1:1"), ("named-1:2",))
        self.assertEqual((relation.provider, relation.dependent), ("named-1:1", "named-1:2"))

    def test_a_creature_cannot_support_itself(self):
        _, creatures = scene()
        create(creatures)
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:1", "the household record", 5)

    def test_a_support_needs_its_source_and_its_tick(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        create(creatures, ident="named-1:2")
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:2", "", 5)
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:2", "the household record", "5")



class TheThreeCreationPathsGoThroughTheOneFactory(unittest.TestCase):
    """Entry, displacement and promotion all reach the factory, and nothing constructs a creature past it."""

    def test_the_three_paths_are_declared_and_each_one_reaches_the_factory(self):
        measured = factory_measurement()
        self.assertEqual(measured["paths_declared"], 3)
        self.assertEqual(measured["paths_calling_factory"], 3,
                         "a declared creation path does not reach the factory")
        self.assertEqual(measured["paths_named"], ("displace", "enter", "promote"))

    def test_no_creature_is_constructed_outside_the_factory(self):
        measured = factory_measurement()
        self.assertEqual(measured["constructions_outside_factory"], 0,
                         "a creature is constructed outside the one factory")
        self.assertEqual(measured["constructions_inside_factory"],
                         measured["creature_constructions"],
                         "a construction sits neither inside nor outside the factory")

    def test_each_path_produces_its_own_source_and_its_own_type(self):
        _, creatures = scene()
        entered = creatures.enter("named-1:1", 4, "the player entered", identity())
        displaced = creatures.displace("named-1:2", 4, "displaced by the entry", identity())
        promoted = creatures.promote("named-1:3", "human", 6, "the family was named", identity())
        self.assertEqual((entered.creation_source, entered.type), ("entry", "human"))
        self.assertEqual((displaced.creation_source, displaced.type), ("displacement", "ai"))
        self.assertEqual((promoted.creation_source, promoted.type), ("promotion", "human"))
        for one in (entered, displaced, promoted):
            self.assertTrue(creatures.named(one.id), one.id)

    def test_a_path_cannot_be_skipped_by_writing_the_source_by_hand(self):
        """The source is not free text on the record: a source with no path is refused."""
        _, creatures = scene()
        with self.assertRaises(NamedLayerError):
            creatures.create("named-1:1", "human", "birth_in_named_family", 4,
                             "a birth nobody declared", identity())

    def test_the_document_reports_the_same_measurement(self):
        text = open(os.path.join(ROOT, "docs", "throne-perspective.md"), encoding="utf-8").read()
        measured = factory_measurement()
        self.assertIn("%d of %d" % (measured["paths_calling_factory"], measured["paths_declared"]),
                      text)
        self.assertIn("%d of %d" % (measured["constructions_outside_factory"],
                                    measured["creature_constructions"]), text)


if __name__ == "__main__":
    unittest.main()
