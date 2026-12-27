"""Persistence, measured by the four cases rather than asserted in prose."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas, importer, store, tick, values  # noqa: E402

SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))

FORMULAS = formulas.coefficients(values.resolve()["values"])
CAT = [{"code": "TST", "name_ar": "اختبار", "name_en": "Test", "region": "test"}]
READINGS = {"TST": {"pop_total": (50e6, 2025), "gdp_nominal": (5e11, 2025),
                    "food_supply_kcal": (2400.0, 2025), "unemployment": (8.0, 2025),
                    "tax_burden": (22.0, 2025), "institutions": (55.0, 2025),
                    "freedoms_index": (60.0, 2025), "inflation_cpi": (5.0, 2025),
                    "mil_spend_gdp": (2.5, 2025), "gov_debt_gdp": (60.0, 2025)}}


def world():
    countries = importer.import_world(CAT, SPEC, READINGS, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "v0.3", "sha256": "abc"}},
              "countries": countries}
    return tick.build_world(record, {"TST"}, FORMULAS)


class Persistence(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "world.db")

    def open(self, **kw):
        return store.Store(self.path, "w1", "v0.3", "abc", seed=7, **kw)

    def test_running_the_same_tick_number_again_changes_nothing(self):
        w = world()
        tick.step(w, 1)
        s = self.open()
        self.assertTrue(s.record_tick(1, tick.state(w)))
        digest, count = tick.state_hash(w), s.log_count()
        self.assertFalse(s.record_tick(1, tick.state(w)))
        self.assertEqual(s.log_count(), count)
        self.assertEqual(s.log_rows()[-1][1], digest)
        self.assertEqual(s.last_tick(), 1)
        s.close()

    def test_a_crash_after_the_log_write_and_before_the_snapshot_returns_to_the_same_state(self):
        w = world()
        tick.step(w, 1)
        crashing = self.open(crash_after_log=True)
        with self.assertRaises(RuntimeError):
            crashing.record_tick(1, tick.state(w))
        crashing.close()
        after = self.open()
        self.assertEqual(after.log_count(), 0)      # the log row went with the snapshot
        self.assertEqual(after.last_tick(), 0)
        self.assertIsNone(after.load_state()[1])
        self.assertTrue(after.record_tick(1, tick.state(w)))   # the tick can be redone
        after.close()

    def test_a_restart_from_snapshot_and_log_produces_the_same_digest(self):
        w = world()
        s = self.open()
        for t in (1, 2, 3):
            tick.step(w, t)
            s.record_tick(t, tick.state(w))
        in_memory = tick.state_hash(w)
        s.close()
        restarted = self.open()
        tick_no, state = restarted.load_state()
        self.assertEqual(tick_no, 3)
        self.assertEqual(store.state_digest(state), in_memory)
        self.assertEqual([r[1] for r in restarted.log_rows()][-1], in_memory)
        restarted.close()

    def test_a_different_values_version_or_hash_refuses_to_open(self):
        self.open().close()
        with self.assertRaises(store.WorldMismatch):
            store.Store(self.path, "w1", "v0.4", "abc", seed=7)
        with self.assertRaises(store.WorldMismatch):
            store.Store(self.path, "w1", "v0.3", "def", seed=7)


if __name__ == "__main__":
    unittest.main()
