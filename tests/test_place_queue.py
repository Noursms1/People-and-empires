"""The request queue over the 1746 places: his execution model of 30 December 2026.

The hard rules the tests hold, because they are the ones he checks first:

- an AI request passes the same build condition a human one passes: no building without
  resources, labour, expertise, build time and operation, and no request without evidence of
  the shortfall;
- a cost or a duration that is not decided stays unknown and is never invented to let a
  project move;
- unknown country resources stop the request and name what is missing, and they never become
  zero;
- the five place states are his five, and nothing else;
- every count carries its denominator: 194 states × 9 places = 1746, over a dummy world of
  195 entities (194 surface and one subsurface).
"""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import labels as label_mod, queue as queue_mod, works  # noqa: E402

CONFIG = os.path.join(ROOT, "config", "slice", "queue.json")
WORLD = os.path.join(ROOT, "world", "dummy-world.json")
PLACES = os.path.join(ROOT, "world", "dummy-places.json")
SCENARIO = os.path.join(ROOT, "tests", "fixtures", "queue", "scenario.json")
DESIGN = os.path.join(ROOT, "docs", "life-plan-design.md")

LABELS = {key.replace("queue.", ""): value for key, value in label_mod.LABELS.items()
          if key.startswith("queue.")}


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def build(fixture=None):
    return queue_mod.build_queue(load(WORLD), load(PLACES), load(CONFIG), LABELS, fixture=fixture)


class Places(unittest.TestCase):
    def setUp(self):
        self.record = load(PLACES)

    def test_194_states_times_9_is_1746(self):
        counts = self.record["counts"]
        self.assertEqual(counts["places"], 1746)
        self.assertEqual(counts["denominator_places"], 1746)
        self.assertEqual(counts["surface_states"], 194)
        self.assertEqual(counts["places_per_state"], 9)
        self.assertEqual(counts["states_with_a_different_count"], [])

    def test_the_subsurface_entity_has_no_surface_places(self):
        world = load(WORLD)
        subsurface = {c["code"] for c in world["countries"] if c["entity"] == "subsurface"}
        self.assertEqual(len(world["countries"]), 195)
        self.assertEqual(len(subsurface), 1)
        self.assertEqual([p for p in self.record["places"] if p["country"] in subsurface], [])

    def test_every_place_has_an_ai_and_a_position_inside_its_country(self):
        for place in self.record["places"]:
            self.assertTrue(place["ai"].startswith("AI:"))
            self.assertTrue(0 <= place["x"] <= 1920)
            self.assertTrue(0 <= place["y"] <= 960)


class Measurement(unittest.TestCase):
    def setUp(self):
        self.config = load(CONFIG)
        self.places = {p["id"]: p for p in load(PLACES)["places"]}

    def test_every_shortfall_carries_its_evidence_and_its_denominator(self):
        place = self.places["MAR-capital-0"]
        shortfalls = queue_mod.measure(place, self.config["needs"], "test")
        self.assertTrue(shortfalls)
        for shortfall in shortfalls:
            self.assertIn(shortfall["status"], ("known", "none"))
            self.assertTrue(shortfall["source"])
            self.assertTrue(shortfall["denominator_label"])
            self.assertIsNotNone(shortfall["denominator"])

    def test_a_place_with_no_population_reading_measures_unknown_never_zero(self):
        place = next(p for p in self.places.values() if p["inventory"]["status"] == "unknown")
        shortfalls = queue_mod.measure(place, self.config["needs"], "test")
        self.assertTrue(shortfalls)
        for shortfall in shortfalls:
            self.assertEqual(shortfall["status"], "unknown")
            self.assertIsNone(shortfall["value"])
            self.assertEqual(shortfall["missing"], "pop_total")

    def test_unknown_country_resources_stop_the_request_and_name_the_field(self):
        q = build()
        stopped = [r for r in q.state["requests"] if r["state"] == "stopped"]
        self.assertTrue(stopped)
        for request in stopped:
            self.assertEqual(request["funding"]["status"], "unknown")
            self.assertTrue(request["funding"]["reason"].startswith("قراءة ناقصة: "))
            self.assertIsNone(request["funding"]["value"])
            self.assertFalse(queue_mod.is_known(request["funding"]))


class TheBuildCondition(unittest.TestCase):
    def setUp(self):
        self.q = build()
        self.request = self.q.request("REQ:MAR-capital-0:housing")

    def test_an_approved_request_does_not_start_while_the_constants_are_undecided(self):
        self.q.decide(self.request, "approve", "اختبار")
        result = self.q.start(self.request)
        self.assertFalse(result["passed"])
        self.assertEqual(self.request["state"], "approved")
        self.assertIn("resources", result["missing"])
        self.assertIn("build_time", result["missing"])
        self.assertIsNone(self.request["project"])

    def test_the_refusal_names_every_missing_condition_and_keeps_the_site(self):
        self.q.decide(self.request, "approve", "اختبار")
        result = self.q.start(self.request)
        self.assertNotIn("site", result["missing"])
        self.assertEqual(sorted(result["missing"]),
                         ["build_time", "expertise", "labour", "operation", "resources"])
        for name in result["missing"]:
            self.assertIn(name, result["reasons"])

    def test_the_ai_request_and_a_human_request_get_the_same_refusal(self):
        """The same six fields, the same engine call, the same answer: no separate AI path."""
        human = json.loads(json.dumps(self.request))
        human["id"] = "HUMAN:MAR-capital-0:housing"
        ai_gate = queue_mod.gate(self.request, self.q.config, None)
        human_gate = queue_mod.gate(human, self.q.config, None)
        self.assertEqual(ai_gate, human_gate)

    def test_a_request_without_evidence_is_refused_before_anything_else(self):
        request = json.loads(json.dumps(self.request))
        request["evidence"]["source"] = ""
        result = queue_mod.gate(request, self.q.config, None)
        self.assertFalse(result["passed"])
        self.assertEqual(result["missing"], ["evidence"])
        self.assertEqual(result["message"], queue_mod.NO_EVIDENCE)

    def test_an_undecided_cost_stays_none_and_never_becomes_zero(self):
        self.assertIsNone(self.request["resources"]["value"])
        self.assertEqual(self.request["resources"]["status"], "undecided")
        self.assertTrue(self.request["resources"]["register_row"])

    def test_every_undecided_constant_that_names_a_register_row_names_an_undecided_row(self):
        with open(DESIGN, encoding="utf-8") as handle:
            design = handle.read()
        rows = {}
        for line in design.splitlines():
            if line.startswith("|") and line.count("|") >= 4:
                cells = [c.strip() for c in line.strip("|").split("|")]
                rows[cells[0]] = cells
        for name, row in load(CONFIG)["constants"].items():
            register_row = row.get("register_row")
            if not register_row:
                self.assertIsNone(row.get("register_phase"), name)
                continue
            self.assertIn(register_row, rows, name)
            self.assertIn("غير مقرر", rows[register_row][2], name)


class TheFixtureScenario(unittest.TestCase):
    def setUp(self):
        self.scenario = load(SCENARIO)
        self.q = build(fixture=self.scenario)
        self.request = self.q.request("REQ:MAR-capital-0:housing")

    def test_with_the_constants_supplied_the_gate_opens_and_the_project_runs_over_ticks(self):
        self.q.decide(self.request, "approve", "اختبار")
        result = self.q.start(self.request)
        self.assertTrue(result["passed"], result["message"])
        self.assertEqual(self.request["state"], "started")
        self.assertEqual(self.request["project"]["remaining"], 3)
        self.q.advance(1)
        self.assertEqual(self.request["state"], "started")
        self.q.advance(2)
        self.assertEqual(self.request["state"], "complete")

    def test_a_completed_project_becomes_working_capacity_and_the_place_completes(self):
        place = self.q.places[self.scenario["place"]]
        for request in list(self.q.requests_of(place["id"])):
            if request["state"] == "raised":
                self.q.decide(request, "approve", "اختبار")
                self.q.start(request)
        self.q.advance(3)
        self.q.derive_states()
        self.assertEqual(place["state"], "complete")
        self.assertTrue(place["facilities"])
        self.assertTrue(all(f["operating"] for f in place["facilities"]))
        before = place["inventory"]["housing_units"]
        self.assertGreater(before, 0)

    def test_a_facility_whose_operation_stops_is_broken(self):
        place = self.q.places[self.scenario["place"]]
        for request in list(self.q.requests_of(place["id"])):
            if request["state"] == "raised":
                self.q.decide(request, "approve", "اختبار")
                self.q.start(request)
        self.q.advance(3)
        facility = place["facilities"][0]
        self.q.stop_operation(place["id"], facility["id"], "الصيانة اتوقفت")
        self.q.derive_states()
        self.assertEqual(place["state"], "broken")

    def test_the_fixture_is_labelled_and_never_written_as_a_decision(self):
        self.assertEqual(self.q.fixture["source"][:8], "fixture:")
        request = self.q.request("REQ:MAR-capital-0:housing")
        for name in ("resources", "build_time", "expertise", "operation"):
            self.assertEqual(request[name]["status"], "known")
            self.assertTrue(request[name]["source"].startswith("fixture:"), name)
        labour = queue_mod.constant(self.q.config, "labour_demand", "MAR", self.scenario)
        self.assertEqual(labour["status"], "known")
        self.assertTrue(labour["source"].startswith("fixture:"))


class TheFiveStates(unittest.TestCase):
    def test_only_his_five_states_exist(self):
        self.assertEqual(queue_mod.PLACE_STATES,
                         ("needs", "awaiting_execution", "being_built", "complete", "broken"))

    def test_a_place_state_is_derived_from_its_requests_and_facilities(self):
        q = build()
        for place in q.state["places"]:
            self.assertIn(place["state"], queue_mod.PLACE_STATES)
        counts = q.summary()["place_states"]
        self.assertEqual(sum(row["value"] for row in counts.values()), 1746)
        for row in counts.values():
            self.assertEqual(row["denominator"], 1746)

    def test_a_rejected_request_leaves_the_place_needing(self):
        q = build()
        request = q.request("REQ:MAR-capital-0:school")
        q.decide(request, "reject", "مش أولوية")
        self.assertEqual(request["state"], "rejected")
        q.derive_states()
        place = q.places["MAR-capital-0"]
        self.assertNotEqual(place["state"], "complete")
        school = [s for s in place["shortfalls"] if s["need"] == "school"][0]
        self.assertGreater(school["value"], 0)

    def test_the_decision_is_recorded_with_its_tick(self):
        q = build()
        request = q.request("REQ:MAR-capital-0:police")
        q.decide(request, "defer", "بعدين")
        self.assertEqual(q.state["ledger"][-1]["request"], request["id"])
        self.assertEqual(q.state["ledger"][-1]["decision"], "defer")
        self.assertEqual(q.state["ledger"][-1]["tick"], 0)


class Counts(unittest.TestCase):
    def test_every_count_carries_its_denominator_and_its_status(self):
        q = build()
        summary = q.summary()
        for name in ("places", "requests", "measurements", "facilities"):
            self.assertIn("denominator", summary[name], name)
            self.assertIn("status", summary[name], name)
        self.assertEqual(summary["places"]["denominator"], 1746)
        self.assertEqual(summary["requests"]["value"], 4422)
        self.assertEqual(summary["measurements"]["value"], 6014)
        self.assertEqual(summary["measurements"]["known"] + summary["measurements"]["unknown"]
                         + summary["measurements"]["none"], 6014)

    def test_the_five_place_counts_add_up_to_the_places(self):
        q = build()
        summary = q.summary()
        self.assertEqual(sum(row["value"] for row in summary["place_states"].values()), 1746)


if __name__ == "__main__":
    unittest.main()
