"""Construction, the technology catalogue, influence zones, colonies, and power.

Fixtures first. The contract is the owner's:

- building factories, airports and all the technology that exists is possible;
- a technology being in the world's catalogue does not mean every city or creature can build it now;
- building needs a site, resources, labour, expertise, build time and operation, and no cost,
  duration or resource quantity is invented before there is a plan, a source and a denominator;
- factories and airports are examples, not a closed list: the catalogue takes additions from a
  declared source, and it does not claim to hold "all the technology that exists" without a source
  and a declared time bound;
- every creature has a zone of influence;
- any creature that can own resources can build and have colonies;
- the right is general, but the actual execution belongs to whoever proves its power and can build,
  keep and operate what it built;
- the power measure follows the capabilities the creature actually has, and changes when they change;
  no single numeric weight for power is invented, and any unapproved numeric aggregation stays a gap;
- the zone is dynamic: it grows and shrinks with ownership, control, construction, colonies and the
  ability to keep them;
- it is not settled whether colonies stay inside the same layer and world or can cross into another
  layer, so that is not decided here and the layer-crossing rules are not broken.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.works import (  # noqa: E402
    BUILD_REFUSAL,
    COLONY_CROSS_LAYER,
    COMPLETENESS_REFUSAL,
    Capability,
    CapabilitySnapshot,
    Catalogue,
    Colony,
    ConstructionProject,
    InfluenceZone,
    Requirement,
    REQUIREMENTS,
    Technology,
    WorksError,
)

FIX = os.path.join(ROOT, "tests", "fixtures", "works")


def fx(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as handle:
        return json.load(handle)


def catalogue():
    entries = Catalogue()
    for row in fx("catalogue.json")["technologies"]:
        entries.add(Technology(**row))
    return entries


def project(name="project_complete.json"):
    data = fx(name)
    requirements = {key: Requirement(**row) for key, row in data["requirements"].items()}
    return ConstructionProject(id=data["id"], owner=data["owner"], technology=data["technology"],
                              requirements=requirements)


def zone():
    return InfluenceZone("creature-01")


class TechnologyCatalogue(unittest.TestCase):
    def test_a_catalogue_entry_is_read_with_its_source(self):
        entries = catalogue()
        self.assertEqual([tech.id for tech in entries.entries], ["tech-1", "tech-2"])
        self.assertEqual(entries.get("tech-1").name, "مصنع")
        self.assertEqual(entries.get("tech-1").source, "fixture:catalogue")

    def test_an_entry_without_a_declared_source_is_refused(self):
        entries = catalogue()
        with self.assertRaises(WorksError):
            entries.add(Technology(**fx("technology_without_source.json")))

    def test_the_catalogue_does_not_claim_to_hold_all_technology(self):
        entries = catalogue()
        completeness = entries.completeness()
        self.assertFalse(completeness["claims_complete"])
        self.assertIsNone(completeness["denominator"])
        self.assertEqual(completeness["status"], "no_source_no_time_bound")

    def test_completeness_is_refused_without_a_source_and_a_time_bound(self):
        entries = catalogue()
        with self.assertRaises(WorksError) as caught:
            entries.declare_complete(source="", time_bound="")
        self.assertEqual(str(caught.exception), COMPLETENESS_REFUSAL)
        with self.assertRaises(WorksError):
            entries.declare_complete(source="سجل التكنولوجيا", time_bound="")
        entries.declare_complete(source="سجل التكنولوجيا", time_bound="حتى 2026-12-30")
        self.assertTrue(entries.completeness()["claims_complete"])


class Construction(unittest.TestCase):
    def test_a_project_with_every_requirement_starts_and_completes(self):
        works = project()
        self.assertEqual(works.missing(), ())
        works.start()
        self.assertEqual(works.state, "building")
        works.complete()
        self.assertEqual(works.state, "complete")

    def test_a_missing_requirement_is_refused_by_name(self):
        works = project("project_missing_labour.json")
        self.assertEqual(works.missing(), ("labour",))
        with self.assertRaises(WorksError) as caught:
            works.start()
        self.assertIn("labour", str(caught.exception))
        self.assertTrue(str(caught.exception).startswith(BUILD_REFUSAL))
        self.assertEqual(works.state, "planned")

    def test_each_necessary_condition_refuses_on_its_own(self):
        for name in REQUIREMENTS:
            works = project()
            works.requirements[name] = Requirement(value=None, source=None, status="undecided")
            self.assertEqual(works.missing(), (name,), name)
            with self.assertRaises(WorksError):
                works.start()

    def test_a_value_without_a_source_does_not_count_as_provided(self):
        works = project()
        works.requirements["resources"] = Requirement(value=40, source=None, status="provided")
        self.assertEqual(works.missing(), ("resources",))

    def test_a_technology_outside_the_catalogue_does_not_start(self):
        works = project()
        works.technology = "tech-9"
        with self.assertRaises(WorksError):
            works.start(catalogue())
        works.technology = "tech-1"
        works.start(catalogue())
        self.assertEqual(works.state, "building")

    def test_no_cost_or_duration_is_invented_by_the_model(self):
        works = project()
        self.assertEqual(works.requirements["build_time"].value, 3)
        self.assertEqual(works.requirements["build_time"].source, "fixture:project-plan")
        bare = ConstructionProject(id="p", owner="c", technology="tech-1", requirements={})
        self.assertEqual(bare.missing(), REQUIREMENTS)
        with self.assertRaises(WorksError):
            bare.start()


class ColoniesAndZones(unittest.TestCase):
    def test_a_declaration_alone_does_not_grow_the_zone(self):
        data = fx("colony_same_layer.json")
        influence = zone()
        colony = Colony(id=data["id"], owner=data["owner"], layer=data["layer"],
                        owner_layer=data["owner_layer"], site=data["site"], zone=influence)
        colony.declare()
        self.assertEqual(colony.state, "declared")
        self.assertEqual(influence.size, 0)
        self.assertEqual(colony.scope(), {"crosses_layer": False, "status": "same_layer"})

    def test_a_colony_that_stands_grows_the_zone_and_records_its_cause(self):
        data = fx("colony_same_layer.json")
        influence = zone()
        colony = Colony(id=data["id"], owner=data["owner"], layer=data["layer"],
                        owner_layer=data["owner_layer"], site=data["site"], zone=influence)
        works = project()
        colony.declare()
        with self.assertRaises(WorksError):
            colony.stand(works)
        works.start()
        works.complete()
        colony.stand(works)
        self.assertEqual(colony.state, "standing")
        self.assertEqual(influence.size, 1)
        self.assertEqual(influence.history[-1]["cause"], "colony_standing")
        self.assertEqual(influence.history[-1]["cells"], (data["site"],))

    def test_a_zone_shrinks_with_a_recorded_cause(self):
        influence = zone()
        influence.extend(("cell-1", "cell-2"), cause="ownership")
        influence.shrink(("cell-2",), cause="lost_control")
        self.assertEqual(influence.size, 1)
        self.assertEqual(influence.history[-1]["cause"], "lost_control")

    def test_a_cross_layer_colony_stays_an_open_point_and_does_not_stand(self):
        data = fx("colony_cross_layer.json")
        influence = zone()
        colony = Colony(id=data["id"], owner=data["owner"], layer=data["layer"],
                        owner_layer=data["owner_layer"], site=data["site"], zone=influence)
        colony.declare()
        self.assertEqual(colony.scope(), {"crosses_layer": None, "status": "undecided"})
        works = project()
        works.start()
        works.complete()
        with self.assertRaises(WorksError) as caught:
            colony.stand(works)
        self.assertEqual(str(caught.exception), COLONY_CROSS_LAYER)
        self.assertEqual(colony.state, "declared")
        self.assertEqual(influence.size, 0)


class PowerFromCapabilities(unittest.TestCase):
    def test_power_follows_the_capability_snapshot_and_changes_with_it(self):
        snapshot = CapabilitySnapshot("creature-01")
        snapshot.acquire(Capability(id="cap-land", kind="أرض", source="سجل الملكية"))
        first = snapshot.power()
        snapshot.acquire(Capability(id="cap-trade", kind="تجارة", source="سجل السوق"))
        second = snapshot.power()
        self.assertEqual(first.capabilities, ("cap-land",))
        self.assertEqual(second.capabilities, ("cap-land", "cap-trade"))
        self.assertTrue(second.dominates(first))
        self.assertFalse(first.dominates(second))

    def test_losing_a_capability_returns_the_reading(self):
        snapshot = CapabilitySnapshot("creature-01")
        snapshot.acquire(Capability(id="cap-land", kind="أرض", source="سجل الملكية"))
        first = snapshot.power()
        snapshot.acquire(Capability(id="cap-trade", kind="تجارة", source="سجل السوق"))
        snapshot.lose("cap-trade")
        self.assertEqual(snapshot.power(), first)

    def test_no_single_numeric_weight_for_power_is_invented(self):
        snapshot = CapabilitySnapshot("creature-01")
        snapshot.acquire(Capability(id="cap-land", kind="أرض", source="سجل الملكية"))
        reading = snapshot.power()
        self.assertIsNone(reading.scalar)
        self.assertEqual(reading.scalar_status, "undecided_weights")

    def test_two_incomparable_snapshots_do_not_order_each_other(self):
        one = CapabilitySnapshot("creature-01")
        one.acquire(Capability(id="cap-land", kind="أرض", source="سجل الملكية"))
        one.acquire(Capability(id="cap-trade", kind="تجارة", source="سجل السوق"))
        two = CapabilitySnapshot("creature-02")
        two.acquire(Capability(id="cap-trade", kind="تجارة", source="سجل السوق"))
        two.acquire(Capability(id="cap-works", kind="مصنع", source="سجل المشاريع"))
        self.assertFalse(one.power().dominates(two.power()))
        self.assertFalse(two.power().dominates(one.power()))

    def test_a_capability_without_a_source_is_refused(self):
        snapshot = CapabilitySnapshot("creature-01")
        with self.assertRaises(WorksError):
            snapshot.acquire(Capability(id="cap-x", kind="شيء", source=""))


if __name__ == "__main__":
    unittest.main()
