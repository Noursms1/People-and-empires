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
import tempfile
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
    HouseholdRef,
    IdentityField,
    NamedCreatures,
    NamedLayer,
    NamedLayerError,
    Support,
    TYPE_BASIS_SOURCES,
    TYPE_BY_SOURCE,
    TYPE_BY_SOURCE_IS_A_BUILD_READING,
    ROLE_CRITERIA,
    ROLE_CRITERIA_NOT_WRITTEN,
    declare_role_criteria,
    declare_type_basis,
    static_factory_measurement,
)
from engine.places import City, Places, Positions  # noqa: E402

from tests.test_visibility_table import table  # noqa: E402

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


def ensure_criteria(role, source="the selection rule for this role"):
    """Write a role's criteria once; the module holds them, so a second declaration is a real refusal."""
    if role not in ROLE_CRITERIA:
        declare_role_criteria(role, source)


HOUSE = HouseholdRef("household-1", "recorded")
OTHER_HOUSE = HouseholdRef("household-2", "recorded")


def scene(counter_path=None):
    """A layer and its index, with a counter store so the counter persists as it does in the world."""
    layer = NamedLayer("named-1", "world-1", "the named layer record", 0)
    if counter_path is None:
        counter_path = os.path.join(tempfile.mkdtemp(), "counter.json")
    creatures = NamedCreatures(layer, counter_path=counter_path)
    return layer, creatures


def create(creatures, ident="named-1:1", **overrides):
    fields = dict(ident=ident, type="human", creation_source="entry", created_at=4,
                  reason="the player entered", identity=identity(), household="household-1")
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
        creatures.displace("named-1:2", 4, "displaced by the entry", identity(),
                           household="household-1")
        for other in ("jinn", "angel", "messenger", "sky_creature"):
            with self.assertRaises(NamedLayerError):
                create(creatures, ident="named-1:x", type=other)

    def test_the_creature_record_no_longer_carries_a_role(self):
        """A role is an assignment, so the record has no role field to be overwritten in silence."""
        fields = {one.name for one in dataclasses.fields(Creature)}
        self.assertNotIn("role", fields)
        self.assertNotIn("role_source", fields)


class TheCreationSources(unittest.TestCase):
    """A declared set, one factory, a tick and a reason."""

    def test_the_declared_sources_are_entry_displacement_and_promotion(self):
        self.assertEqual(CREATION_SOURCES, ("entry", "displacement", "promotion"))
        _, creatures = scene()
        creatures.enter("named-1:1", 4, "the player entered", identity(),
                        household="household-1")
        creatures.displace("named-1:2", 4, "displaced by the entry", identity(),
                           household="household-1")
        creatures.promote("named-1:3", "ai", 6, "the family was named", identity(),
                          type_basis="ai_sample", household="household-1")
        self.assertEqual(sorted(one.creation_source for one in creatures.all()),
                         sorted(CREATION_SOURCES))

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
            creatures.support("named-1:1", "named-1:9", "the household record", 5,
                              HOUSE, HOUSE)
        create(creatures, ident="named-1:2")
        relation = creatures.support("named-1:1", "named-1:2", "the household record", 5,
                                     HOUSE, HOUSE)
        self.assertEqual(creatures.dependents("named-1:1"), ("named-1:2",))
        self.assertEqual((relation.provider, relation.dependent), ("named-1:1", "named-1:2"))

    def test_a_creature_cannot_support_itself(self):
        _, creatures = scene()
        create(creatures)
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:1", "the household record", 5,
                              HOUSE, HOUSE)

    def test_a_support_needs_its_source_and_its_tick(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        create(creatures, ident="named-1:2")
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:2", "", 5, HOUSE, HOUSE)
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:2", "the household record", "5",
                              HOUSE, HOUSE)



class TheThreeCreationPathsGoThroughTheOneFactory(unittest.TestCase):
    """Entry, displacement and promotion all reach the factory, and nothing constructs a creature past it."""

    def test_the_three_paths_are_declared_and_each_one_reaches_the_factory(self):
        measured = static_factory_measurement()
        self.assertEqual(measured["paths_declared"], 3)
        self.assertEqual(measured["paths_calling_factory"], 3,
                         "a declared creation path does not reach the factory")
        self.assertEqual(measured["paths_named"], ("displace", "enter", "promote"))

    def test_the_measurement_declares_itself_static(self):
        """It is an ast reading of the source, not proof of runtime for each path."""
        measured = static_factory_measurement()
        self.assertEqual(measured["measurement"], "static")
        self.assertIn("ast reading", measured["measurement_kind"])
        text = open(os.path.join(ROOT, "docs", "throne-perspective.md"), encoding="utf-8").read()
        self.assertIn("STATIC measurement", text)
        self.assertIn("proves nothing about which\npath ran", text)

    def test_no_creature_is_constructed_outside_the_factory(self):
        measured = static_factory_measurement()
        self.assertEqual(measured["constructions_outside_factory"], 0,
                         "a creature is constructed outside the one factory")
        self.assertEqual(measured["constructions_outside_factory"]
                         + measured["constructions_inside_factory"]
                         + measured["constructions_in_store_read"],
                         measured["creature_constructions"],
                         "a construction sits in none of the three places")
        self.assertEqual(measured["constructions_in_store_read"], 1,
                         "the store read is the one construction that is not a creation")

    def test_each_path_produces_its_own_source_and_its_own_type(self):
        _, creatures = scene()
        entered = creatures.enter("named-1:1", 4, "the player entered", identity())
        displaced = creatures.displace("named-1:2", 4, "displaced by the entry", identity())
        promoted = creatures.promote("named-1:3", "human", 6, "the family was named", identity(),
                                     type_basis="weighted_human_generation")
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
        measured = static_factory_measurement()
        self.assertIn("%d of %d" % (measured["paths_calling_factory"], measured["paths_declared"]),
                      text)
        self.assertIn("%d of %d" % (measured["constructions_outside_factory"],
                                    measured["creature_constructions"]), text)



class TheTypeSourceIsClosedPerCreationSource(unittest.TestCase):
    """Each creation source carries the type it can produce, and no other."""

    def test_the_rule_is_written_and_reversible(self):
        self.assertTrue(TYPE_BY_SOURCE_IS_A_BUILD_READING)
        self.assertEqual(TYPE_BY_SOURCE["entry"], ("human",))
        self.assertEqual(TYPE_BY_SOURCE["displacement"], ("ai",))
        self.assertEqual(TYPE_BY_SOURCE["promotion"], TYPES)

    def test_entry_cannot_produce_an_ai_and_displacement_cannot_produce_a_human(self):
        _, creatures = scene()
        with self.assertRaises(NamedLayerError) as caught:
            creatures.create("named-1:1", "ai", "entry", 4, "a reason", identity())
        self.assertIn("المصدر بيحدد النوع", str(caught.exception))
        with self.assertRaises(NamedLayerError):
            creatures.create("named-1:2", "human", "displacement", 4, "a reason", identity())

    def test_promotion_can_produce_either_type(self):
        _, creatures = scene()
        creatures.promote("named-1:1", "human", 6, "the family was named", identity(),
                          type_basis="weighted_human_generation")
        creatures.promote("named-1:2", "ai", 6, "the family was named", identity(),
                          type_basis="ai_sample")
        self.assertEqual([one.type for one in creatures.all()], ["human", "ai"])



class TheNumberTheRecordAndTheCounterAreOneTransaction(unittest.TestCase):
    """A crash leaves either none of them or all of them: gaps are accepted, reuse is not."""

    def layer(self):
        return NamedLayer("named-1", "world-1", "the named layer record", 0)

    def test_a_failed_write_leaves_no_creature_and_no_consumed_number(self):
        path = os.path.join(tempfile.mkdtemp(), "store.json")
        creatures = NamedCreatures(self.layer(), store_path=path)
        creatures.enter("named:world-1:1", 4, "the player entered", identity())
        before = open(path, encoding="utf-8").read()

        def fail(*args, **kwargs):
            raise OSError("the disk went away")

        creatures._write_store = fail
        with self.assertRaises(OSError):
            creatures.enter("named:world-1:2", 4, "a second creature", identity())
        self.assertFalse(creatures.named("named:world-1:2"))
        self.assertEqual(open(path, encoding="utf-8").read(), before,
                         "a failed transaction changed the store")
        reopened = NamedCreatures(self.layer(), store_path=path)
        self.assertFalse(reopened.named("named:world-1:2"))
        retried = reopened.enter("named:world-1:2", 4, "a second creature", identity())
        self.assertEqual(retried.id, "named:world-1:2")

    def test_a_write_that_lands_leaves_the_record_and_the_counter_together(self):
        path = os.path.join(tempfile.mkdtemp(), "store.json")
        creatures = NamedCreatures(self.layer(), store_path=path)
        creatures.enter("named:world-1:1", 4, "the player entered", identity())
        creatures.displace("named:world-1:2", 4, "displaced by the entry", identity())
        reopened = NamedCreatures(self.layer(), store_path=path)
        self.assertEqual(sorted(one.id for one in reopened.all()),
                         ["named:world-1:1", "named:world-1:2"])
        self.assertEqual(reopened.next_id(), "named:world-1:3")

    def test_no_identifier_is_reused_across_restarts(self):
        path = os.path.join(tempfile.mkdtemp(), "store.json")
        seen = []
        for index in range(5):
            creatures = NamedCreatures(self.layer(), store_path=path)
            made = creatures.enter("named:world-1:%d" % (index + 1), 4, "a creature",
                                   identity())
            seen.append(made.id)
        self.assertEqual(len(seen), len(set(seen)), "an identifier was reused")
        self.assertEqual(NamedCreatures(self.layer(), store_path=path).next_id(),
                         "named:world-1:6")

    def test_the_store_is_replaced_and_leaves_no_half_file_behind(self):
        directory = tempfile.mkdtemp()
        path = os.path.join(directory, "store.json")
        creatures = NamedCreatures(self.layer(), store_path=path)
        for index in range(3):
            creatures.enter("named:world-1:%d" % (index + 1), 4, "a creature", identity())
        leftovers = [name for name in os.listdir(directory) if name.startswith(".named-")]
        self.assertEqual(leftovers, [], "a temporary store file was left behind")
        self.assertTrue(os.path.isfile(path))


class ThePromotionTypeNeedsARecordedBasis(unittest.TestCase):
    """Before promotion there is no creature record, so the type's source is named and never assumed."""

    def test_a_promotion_with_no_basis_stops_instead_of_producing_a_type(self):
        _, creatures = scene()
        with self.assertRaises(NamedLayerError) as caught:
            creatures.promote("named-1:1", "human", 6, "the family was named", identity())
        self.assertIn("بيتوقف", str(caught.exception))
        self.assertEqual(creatures.all(), (), "a stopped promotion left a creature behind")
        with self.assertRaises(NamedLayerError):
            creatures.promote("named-1:1", "ai", 6, "the family was named", identity())

    def test_a_basis_outside_the_declared_set_is_refused(self):
        _, creatures = scene()
        with self.assertRaises(NamedLayerError) as caught:
            creatures.promote("named-1:1", "human", 6, "the family was named", identity(),
                              type_basis="a guess")
        self.assertIn("محتاج إعلان صريح", str(caught.exception))
        self.assertEqual(creatures.all(), ())

    def test_each_declared_basis_is_recorded_with_the_creation(self):
        _, creatures = scene()
        one = creatures.promote("named-1:1", "human", 6, "the family was named", identity(),
                                type_basis="weighted_human_generation")
        two = creatures.promote("named-1:2", "ai", 6, "the family was named", identity(),
                                type_basis="ai_sample")
        self.assertEqual(one.type_basis, "weighted_human_generation")
        self.assertEqual(two.type_basis, "ai_sample")
        self.assertIn("weighted_human_generation", TYPE_BASIS_SOURCES)
        self.assertIn("ai_sample", TYPE_BASIS_SOURCES)

    def test_the_entry_and_displacement_paths_record_their_own_basis(self):
        _, creatures = scene()
        entered = creatures.enter("named-1:1", 4, "the player entered", identity())
        displaced = creatures.displace("named-1:2", 4, "displaced by the entry", identity())
        self.assertEqual(entered.type_basis, "the entry path")
        self.assertEqual(displaced.type_basis, "the displacement path")

    def test_another_declared_source_is_added_by_name_with_its_source(self):
        _, creatures = scene()
        declare_type_basis("a_third_source", "the migration record")
        promoted = creatures.promote("named-1:1", "human", 6, "the family was named", identity(),
                                     type_basis="a_third_source")
        self.assertEqual(promoted.type_basis, "a_third_source")
        with self.assertRaises(NamedLayerError):
            declare_type_basis("", "a source")
        with self.assertRaises(NamedLayerError):
            declare_type_basis("another", "")
        with self.assertRaises(NamedLayerError):
            declare_type_basis("ai_sample", "a second source for the same basis")

    def test_the_field_is_in_the_visibility_denominator(self):
        written = {entry["field"] for entry in table()["fields"] if entry["record"] == "Creature"}
        self.assertIn("type_basis", written)


class TheSupportClosesAndBelongsToAHousehold(unittest.TestCase):
    """Support carries its household and when it ended, and it stays a part of the dependents row."""

    def test_a_support_inside_one_household_is_allowed_and_written_as_both_sides(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1", household="household-1")
        create(creatures, ident="named-1:2", household="household-1")
        same = creatures.support("named-1:1", "named-1:2", "the household record", 5, HOUSE, HOUSE)
        self.assertEqual((same.provider_household.status, same.dependent_household.status),
                         ("recorded", "recorded"))
        self.assertEqual(same.provider_household.reference, same.dependent_household.reference)

    def test_the_two_households_are_attribution_and_never_eligibility(self):
        """A dependent may be in another household, and either side may have none or an unknown."""
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        create(creatures, ident="named-1:2", household="household-2")
        cross = creatures.support("named-1:1", "named-1:2", "the household record", 5,
                                  HOUSE, OTHER_HOUSE)
        self.assertEqual((cross.provider_household.reference, cross.dependent_household.reference),
                         ("household-1", "household-2"))
        self.assertEqual(creatures.creature("named-1:2").household, "household-2",
                         "a cross-household support moved the dependent")

    def test_a_side_with_no_household_or_an_unknown_one_is_written_explicitly(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1", household=None)
        create(creatures, ident="named-1:2", household=None)
        relation = creatures.support("named-1:1", "named-1:2", "the household record", 5,
                                     HouseholdRef(None, "none"),
                                     HouseholdRef(None, "unknown", "the household rule is undecided"))
        self.assertEqual(relation.provider_household.status, "none")
        self.assertEqual(relation.dependent_household.status, "unknown")
        self.assertIsNone(relation.provider_household.reference)

    def test_a_household_reference_cannot_be_ambiguous(self):
        with self.assertRaises(NamedLayerError):
            HouseholdRef(None, "recorded")
        with self.assertRaises(NamedLayerError):
            HouseholdRef("household-1", "none")
        with self.assertRaises(NamedLayerError):
            HouseholdRef(None, "unknown")
        with self.assertRaises(NamedLayerError):
            HouseholdRef("household-1", "recorded", "a reason on a recorded house")

    def test_current_support_needs_a_start_by_the_tick_and_no_end_before_it(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        create(creatures, ident="named-1:2")
        open_relation = creatures.support("named-1:1", "named-1:2", "the household record", 5,
                                          HOUSE, HOUSE)
        self.assertFalse(open_relation.is_current(4))
        self.assertTrue(open_relation.is_current(5))
        self.assertTrue(open_relation.is_current(50))
        closed = creatures.support("named-1:1", "named-1:2", "the household record", 5,
                                   HOUSE, HOUSE, ended_tick=9, ended_status="closed")
        self.assertTrue(closed.is_current(9))
        self.assertFalse(closed.is_current(10))
        unknown_end = creatures.support("named-1:1", "named-1:2", "the household record", 5,
                                        HOUSE, HOUSE, ended_status="unknown")
        self.assertFalse(unknown_end.is_current(6),
                         "an unknown end counted as confirmed current support")

    def test_the_two_queries_are_not_the_same_question(self):
        """The household's dependents, and whom the household supports, answer differently."""
        _, creatures = scene()
        create(creatures, ident="named-1:1", household="household-1")
        create(creatures, ident="named-1:2", household="household-2")
        create(creatures, ident="named-1:3", household="household-1")
        creatures.support("named-1:1", "named-1:2", "the household record", 5, HOUSE, OTHER_HOUSE)
        creatures.support("named-1:3", "named-1:1", "the household record", 5, HOUSE, HOUSE)
        dependents = creatures.household_dependents("household-1", 6)
        supports = creatures.household_supports("household-1", 6)
        self.assertEqual(dependents["dependents"], ("named-1:1",))
        self.assertEqual(supports["supported"], ("named-1:1", "named-1:2"))
        self.assertEqual(dependents["membership_history"], "unknown")
        self.assertEqual(supports["membership_history"], "unknown")
        self.assertEqual(dependents["membership_basis"], "current_membership_only")

    def test_a_support_that_has_not_started_or_has_ended_is_not_in_either_query(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1", household="household-1")
        create(creatures, ident="named-1:2", household="household-1")
        creatures.support("named-1:1", "named-1:2", "the household record", 5, HOUSE, HOUSE,
                          ended_tick=9, ended_status="closed")
        self.assertEqual(creatures.household_dependents("household-1", 10)["dependents"], ())
        self.assertEqual(creatures.household_supports("household-1", 4)["supported"], ())

    def test_an_ended_support_carries_when_it_ended(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        create(creatures, ident="named-1:2")
        closed = creatures.support("named-1:1", "named-1:2", "the household record", 5,
                                   HOUSE, HOUSE, ended_tick=9, ended_status="closed")
        self.assertEqual((closed.ended_status, closed.ended_tick), ("closed", 9))
        self.assertEqual(closed.provider_household.reference, "household-1")

    def test_a_closed_support_needs_its_tick_and_cannot_end_before_it_began(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        create(creatures, ident="named-1:2")
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:2", "the household record", 5,
                              HOUSE, HOUSE, ended_status="closed")
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:2", "the household record", 5,
                              HOUSE, HOUSE, ended_tick=4, ended_status="closed")

    def test_an_open_support_cannot_carry_an_end(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        create(creatures, ident="named-1:2")
        with self.assertRaises(NamedLayerError):
            creatures.support("named-1:1", "named-1:2", "the household record", 5,
                              HOUSE, HOUSE, ended_tick=9)

    def test_it_is_still_a_part_and_not_the_dependents_source(self):
        """Current state is not on the relation, so the row stays absent even with closure and a house."""
        fields = {one.name for one in dataclasses.fields(Support)}
        self.assertIn("provider_household", fields)
        self.assertIn("dependent_household", fields)
        self.assertIn("ended_tick", fields)
        self.assertNotIn("current_state", fields)
        self.assertNotIn("household", fields, "the single household field is still there")


class TheRoleAssignmentRecord(unittest.TestCase):
    """A role is an assignment with a start, an end and a source; several at once, never the same twice."""

    def test_several_roles_are_held_at_once(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        ensure_criteria("council")
        ensure_criteria("building")
        one = creatures.assign_role("named-1:1", "council", "the throne's letter", 5)
        two = creatures.assign_role("named-1:1", "building", "the works record", 6)
        self.assertEqual((one.role, two.role), ("council", "building"))
        self.assertEqual(creatures.roles_of("named-1:1", 7), ("council", "building"))

    def test_a_repeat_of_the_same_active_role_is_refused(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        ensure_criteria("council")
        creatures.assign_role("named-1:1", "council", "the throne's letter", 5)
        with self.assertRaises(NamedLayerError) as caught:
            creatures.assign_role("named-1:1", "council", "a second letter", 6)
        self.assertIn("التكرار مرفوض", str(caught.exception))

    def test_the_same_role_can_be_held_again_after_the_first_ends(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        ensure_criteria("council")
        first = creatures.assign_role("named-1:1", "council", "the throne's letter", 5)
        creatures.end_role(first.id, 9)
        second = creatures.assign_role("named-1:1", "council", "a later letter", 10)
        self.assertEqual(second.start_tick, 10)
        held = creatures.assignments("named-1:1")
        self.assertEqual(len(held), 2, "the ended assignment is not deleted, it is closed")
        self.assertEqual(creatures.roles_of("named-1:1", 6), ("council",),
                         "the first assignment was active at tick 6")
        self.assertEqual(creatures.roles_of("named-1:1", 11), ("council",),
                         "only the second assignment is active at tick 11")
        self.assertEqual([one.is_active(11) for one in held], [False, True])

    def test_an_assignment_needs_its_source_its_start_and_its_end(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        ensure_criteria("council")
        with self.assertRaises(NamedLayerError):
            creatures.assign_role("named-1:1", "council", "", 5)
        with self.assertRaises(NamedLayerError):
            creatures.assign_role("named-1:1", "council", "a source", "5")
        with self.assertRaises(NamedLayerError):
            creatures.assign_role("named-1:1", "council", "a source", 5, ended_tick=4,
                                  ended_status="closed")
        with self.assertRaises(NamedLayerError):
            creatures.assign_role("named-1:1", "council", "a source", 5, ended_status="closed")

    def test_a_messenger_or_an_angel_does_not_pass_on_a_general_source(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        for role in ROLE_CRITERIA_NOT_WRITTEN:
            with self.assertRaises(NamedLayerError) as caught:
                creatures.assign_role("named-1:1", role, "a general source", 5)
            self.assertIn("مش مكتوبة", str(caught.exception))
        self.assertEqual(creatures.assignments(), ())

    def test_a_role_that_is_a_type_is_refused(self):
        _, creatures = scene()
        create(creatures, ident="named-1:1")
        ensure_criteria("human", "a rule that should never be written")
        with self.assertRaises(NamedLayerError):
            creatures.assign_role("named-1:1", "human", "a source", 5)

    def test_an_assignment_needs_a_creature_the_layer_holds(self):
        _, creatures = scene()
        ensure_criteria("council")
        with self.assertRaises(NamedLayerError):
            creatures.assign_role("named-1:9", "council", "a source", 5)

    def test_criteria_are_declared_by_name_with_a_source(self):
        with self.assertRaises(NamedLayerError):
            declare_role_criteria("", "a source")
        with self.assertRaises(NamedLayerError):
            declare_role_criteria("a_role", "")
        declare_role_criteria("a_role", "a source")
        with self.assertRaises(NamedLayerError):
            declare_role_criteria("a_role", "another source")


class TheCounterPersistsAndNeverGoesBack(unittest.TestCase):
    """The identifier counter is stored, it continues after a restart, and it never repeats an id."""

    def test_the_counter_continues_across_instances(self):
        layer = NamedLayer("named-1", "world-1", "the named layer record", 0)
        path = os.path.join(tempfile.mkdtemp(), "counter.json")
        first = NamedCreatures(layer, counter_path=path)
        one = first.enter(first.next_id(), 4, "the player entered", identity())
        two = first.displace(first.next_id(), 4, "displaced by the entry", identity())
        self.assertEqual((one.id, two.id), ("named:world-1:1", "named:world-1:2"))
        second = NamedCreatures(layer, counter_path=path)
        self.assertEqual(second.next_id(), "named:world-1:3")
        third = second.enter(second.next_id(), 4, "a third creature", identity())
        self.assertEqual(third.id, "named:world-1:4")

    def test_an_identifier_at_or_below_the_counter_is_refused(self):
        _, creatures = scene()
        creatures.enter("named:world-1:5", 4, "the player entered", identity())
        with self.assertRaises(NamedLayerError) as caught:
            creatures.enter("named:world-1:5", 4, "a second creature", identity())
        self.assertIn("مسجل بالفعل", str(caught.exception))
        with self.assertRaises(NamedLayerError) as caught:
            creatures.enter("named:world-1:3", 4, "a third creature", identity())
        self.assertIn("مش بيرجع لورا", str(caught.exception))

    def test_an_identifier_above_the_counter_raises_it_and_the_raise_persists(self):
        layer = NamedLayer("named-1", "world-1", "the named layer record", 0)
        path = os.path.join(tempfile.mkdtemp(), "counter.json")
        creatures = NamedCreatures(layer, counter_path=path)
        creatures.enter("named:world-1:7", 4, "the player entered", identity())
        self.assertEqual(creatures.next_id(), "named:world-1:8")
        reopened = NamedCreatures(layer, counter_path=path)
        self.assertEqual(reopened.next_id(), "named:world-1:8",
                         "the raise to 7 persisted, so the next number is 8 again")

    def test_a_counter_store_for_another_world_is_refused(self):
        path = os.path.join(tempfile.mkdtemp(), "counter.json")
        first = NamedCreatures(NamedLayer("named-1", "world-1", "a source", 0), counter_path=path)
        first.enter(first.next_id(), 4, "the player entered", identity())
        with self.assertRaises(NamedLayerError):
            NamedCreatures(NamedLayer("named-2", "world-2", "a source", 0), counter_path=path)


if __name__ == "__main__":
    unittest.main()
