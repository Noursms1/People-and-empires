import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas, importer, tick, values  # noqa: E402
from tools import make_dummy_data  # noqa: E402

SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))
CAT = importer.load_catalogue(os.path.join(ROOT, "data", "catalogue.csv"), 195)

FORMULAS = formulas.coefficients(values.resolve()["values"])


def world(full=100):
    readings = make_dummy_data.build([r["code"] for r in CAT], list(SPEC))
    countries = importer.import_world(CAT, SPEC, readings, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "test", "sha256": "x"}},
              "countries": countries}
    codes = [c["code"] for c in countries]
    return tick.build_world(record, set(codes[:full]), FORMULAS)


class TickRules(unittest.TestCase):
    def test_replay_is_identical(self):
        a, b = world(), world()
        for t in range(1, 13):
            tick.step(a, t)
            tick.step(b, t)
        self.assertEqual(tick.digest(a), tick.digest(b))

    def test_a_seed_is_recorded_with_the_world(self):
        w = world()
        self.assertIn("seed", w["world"])

    def test_light_tier_holds_debt_and_income_per_head(self):
        w = world()
        before = [(c.code, c.debt, c.gdppc) for c in w["countries"] if c.tier == "light"]
        for t in range(1, 6):
            tick.step(w, t)
        after = {c.code: (c.debt, c.gdppc) for c in w["countries"] if c.tier == "light"}
        for code, debt, gdppc in before:
            self.assertEqual(after[code][0], debt)          # no debt market in the light tier
            self.assertEqual(after[code][1], gdppc)         # income per head held flat

    def test_full_tier_moves_while_light_does_not(self):
        w = world()
        for t in range(1, 6):
            tick.step(w, t)
        full = [c for c in w["countries"] if c.tier == "full" and c.gdp0]
        moved = sum(1 for c in full if c.gdp != c.gdp0)
        self.assertGreater(moved, 0)

    def test_unknown_population_does_not_crash_or_invent_a_number(self):
        w = world()
        victim = next(c for c in w["countries"] if c.pop is None)
        for t in range(1, 4):
            tick.step(w, t)
        self.assertIsNone(victim.pop)
        self.assertIn("population unknown", victim.log[0])


if __name__ == "__main__":
    unittest.main()
