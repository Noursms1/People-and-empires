"""The runner: a restart continues from the snapshot, not from tick zero."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas, importer, runner, store, tick, values  # noqa: E402

SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))

FORMULAS = formulas.coefficients(values.resolve()["values"])
CAT = [{"code": c, "name_ar": c, "name_en": c, "region": "test"} for c in ("AAA", "BBB", "CCC")]
READINGS = {c: {"pop_total": (50e6 + i * 1e6, 2025), "gdp_nominal": (5e11 + i * 1e10, 2025),
                "food_supply_kcal": (2400.0 + i * 20, 2025), "unemployment": (8.0 + i, 2025),
                "tax_burden": (22.0 + i, 2025), "institutions": (55.0 + i, 2025),
                "freedoms_index": (60.0 + i, 2025), "inflation_cpi": (5.0 + i, 2025),
                "mil_spend_gdp": (2.5, 2025), "gov_debt_gdp": (60.0 + i, 2025)}
           for i, c in enumerate(("AAA", "BBB", "CCC"))}


def build():
    countries = importer.import_world(CAT, SPEC, READINGS, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "v0.3", "sha256": "abc"}},
              "countries": countries}
    return tick.build_world(record, {"AAA"}, FORMULAS)


class RunnerLoop(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "world.db")

    def open(self):
        return store.Store(self.path, "w1", "v0.3", "abc", seed=7)

    def test_a_restart_continues_from_the_snapshot_and_matches_an_uninterrupted_run(self):
        straight = build()
        for t in range(1, 7):
            tick.step(straight, t)

        first = runner.Runner(self.open(), build())
        self.assertEqual(first.run(3), 3)
        first.store.close()

        resumed = runner.Runner(self.open(), build())     # a fresh world from the record
        self.assertEqual(resumed.tick_no, 3)              # continued, not restarted
        self.assertEqual(resumed.run(3), 3)
        self.assertEqual(tick.state_hash(resumed.world), tick.state_hash(straight))
        resumed.store.close()

    def test_each_tick_is_one_log_row_and_one_snapshot(self):
        r = runner.Runner(self.open(), build())
        self.assertEqual(r.run(4), 4)
        self.assertEqual(r.store.log_count(), 4)
        self.assertEqual(r.store.last_tick(), 4)
        self.assertEqual(r.store.log_rows()[-1][1], tick.state_hash(r.world))
        self.assertEqual(r.store.load_state()[0], 4)
        r.store.close()


if __name__ == "__main__":
    unittest.main()
