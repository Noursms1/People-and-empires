"""The rule he audits: unknown stays unknown, and it never becomes a number.

A count of unknowns may only move when an input moves. These tests hold the
dummy inputs still and prove the count does not.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import derive, formulas, importer, tick, values  # noqa: E402
from tools import make_dummy_data  # noqa: E402

SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))
CAT = importer.load_catalogue(os.path.join(ROOT, "data", "catalogue.csv"), 195)

FORMULAS = formulas.coefficients(values.resolve()["values"])


ONE = [{"code": "TST", "name_ar": "اختبار", "name_en": "Test", "region": "test"}]
BASE = {"pop_total": 50e6, "gdp_nominal": 5e11, "food_supply_kcal": 2400.0,
        "unemployment": 8.0, "tax_burden": 22.0, "institutions": 55.0,
        "freedoms_index": 60.0, "inflation_cpi": 5.0, "mil_spend_gdp": 2.5,
        "gov_debt_gdp": 60.0}


def one_country(**over):
    """One country imported through the real importer, with named inputs blanked."""
    readings = {name: (None if over.get(name, 0) is None else value, 2025)
                for name, value in BASE.items()}
    for name, value in over.items():
        readings[name] = (value, 2025) if value is not None else (None, None)
    countries = importer.import_world(ONE, SPEC, {"TST": readings}, 2025, FORMULAS)
    record = countries[0]
    # an initial state by hand: legitimacy, opposition and stability have no source in
    # the field map yet, so a test that needs them states them as a test assumption.
    for name, value in (("legitimacy", 55.0), ("opposition", 40.0), ("stability", 60.0)):
        record["fields"][name] = {"derived": True, "computed": value, "note": "test initial value"}
    world = tick.build_world({"world": {"dummy": True, "values": {"version": "t", "sha256": "x"}},
                              "countries": [record]}, {"TST"}, FORMULAS)
    return world, world["countries"][0]


def build():
    readings = make_dummy_data.build([r["code"] for r in CAT], list(SPEC))
    countries = importer.import_world(CAT, SPEC, readings, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "t", "sha256": "x"}},
              "countries": countries}
    return countries, tick.build_world(record, set(c["code"] for c in countries[:100]), FORMULAS)


class UnknownStaysUnknown(unittest.TestCase):
    def test_a_derived_field_is_never_imported_as_a_reading(self):
        countries, _ = build()
        for c in countries:
            sat = c["fields"]["satisfaction"]
            self.assertNotIn("raw", sat)
            self.assertTrue(sat.get("derived"))

    def test_satisfaction_unknown_count_is_the_same_at_tick_0_and_tick_60(self):
        countries, world = build()
        before = importer.missing_report(countries, SPEC)["satisfaction"]
        for t in range(1, 61):
            tick.step(world, t)
        after = sum(1 for c in world["countries"] if c.sat is None)
        self.assertEqual(before, after)

    def test_every_raw_field_unknown_count_is_stable_over_60_ticks(self):
        countries, world = build()
        before = importer.missing_report(countries, SPEC)
        for t in range(1, 61):
            tick.step(world, t)
        after = {}
        for name, spec in SPEC.items():
            if spec["kind"] == "raw":
                after[name] = sum(1 for c in world["countries"]
                                  if c.unknown and name in c.unknown)
        for name in after:
            self.assertEqual(before[name], after[name], f"{name} moved")

    def test_a_country_with_no_satisfaction_inputs_keeps_it_unknown(self):
        # built by hand: every satisfaction input marked unknown, nothing to compute from
        fields = {name: {"unknown": True, "reason": "test"}
                  for name, spec in SPEC.items() if spec["kind"] != "derived"}
        fields["satisfaction"] = {"derived": True, "unknown": True,
                                  "reason": "no satisfaction input available"}
        record = {"world": {"dummy": True, "values": {"version": "t", "sha256": "x"}},
                  "countries": [{"code": "TST", "name_ar": "اختبار", "name_en": "Test",
                                 "region": "test", "fields": fields}]}
        world = tick.build_world(record, {"TST"}, FORMULAS)
        victim = world["countries"][0]
        self.assertIsNone(victim.sat)
        for t in range(1, 4):
            tick.step(world, t)
        self.assertIsNone(victim.sat)
        self.assertEqual(victim.derived_unknown, ["satisfaction"])

    def test_satisfaction_carries_its_coverage_in_two_parts(self):
        countries, _ = build()
        sat = countries[0]["fields"]["satisfaction"]
        w = derive.weights(FORMULAS)
        expected_known = round(100 * sum(value for name, value in w.items()
                                         if name not in sat["missing"]
                                         and name not in sat["assumed_inputs"]), 1)
        expected_assumed = round(100 * sum(w[name] for name in sat["assumed_inputs"]), 1)
        self.assertEqual(sat["coverage"], expected_known)
        self.assertEqual(sat["assumed"], expected_assumed)
        self.assertLessEqual(sat["coverage"] + sat["assumed"], 100.0)

    def test_coverage_reaches_the_log_and_the_report(self):
        _, world = build()
        tick.step(world, 1)
        line = world["countries"][0].log[-1]
        self.assertIn("known", line)
        self.assertIn("assumed", line)
        cov = tick.summary(world, FORMULAS)["satisfaction_coverage"]
        known = [c for c in world["countries"] if c.sat is not None]
        self.assertEqual(cov["full_known"] + cov["partial_known"], len(known))
        self.assertTrue(cov["missing_components"])
        self.assertGreater(cov["assumed_mean"], 0.0)

    def test_a_missing_input_holds_its_output_instead_of_a_fallback(self):
        # tax burden unknown: the debt must not move on an invented 15%
        world, c = one_country(tax_burden=None)
        debt0 = c.debt
        for t in range(1, 4):
            tick.step(world, t)
        self.assertEqual(c.debt, debt0)
        self.assertTrue(any("debt held" in line for line in c.log))

    def test_service_spend_needs_all_four_cofog_lines(self):
        lines = dict(cofog_707_health=4.0, cofog_709_education=5.0,
                     cofog_7045_transport=2.0, cofog_7046_communication=1.0)
        world, c = one_country(**lines)
        self.assertIsNotNone(c.service_spend_pc)          # all four: computed from readings
        self.assertNotIn("services", c.sat_assumed_inputs)

        partial = dict(lines)
        del partial["cofog_7045_transport"]
        world, c = one_country(**partial)
        self.assertIsNone(c.service_spend_pc)             # one line missing: unknown
        self.assertIn("services", c.sat_assumed_inputs)   # and the score says it assumed it

    def test_cleanliness_reads_straight_into_the_score_with_no_inversion(self):
        world, c = one_country(cleanliness_index=90.0)
        self.assertEqual(c.scores()[0]["corruption"], 90.0)
        world, c = one_country(cleanliness_index=20.0)
        self.assertEqual(c.scores()[0]["corruption"], 20.0)

    def test_missing_freedoms_holds_legitimacy_instead_of_a_fallback(self):
        world, c = one_country(freedoms_index=None)
        for t in range(1, 4):
            tick.step(world, t)
        self.assertEqual(c.legit, 55.0)
        self.assertTrue(any("legitimacy held" in line for line in c.log))


if __name__ == "__main__":
    unittest.main()
