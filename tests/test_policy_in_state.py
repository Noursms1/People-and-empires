"""The policy keys are inside the state, so a lever that moves the world is in the record.

Before this slice the three levers a seat can pull (tax, mil_share, service_pct) were
written to world/play.meta.json, a side file beside the world: the world moved and the
state hash did not see it move, so a restart, a replay and a fingerprint could all agree
on a world that had been changed. These tests hold the fix: the keys are in the state, a
change moves both fingerprints, a restart puts them back, and every change is a row in the
append-only ledger.
"""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import capability, store, tick  # noqa: E402

try:
    from tests import speech_fixture as fx
except ImportError:                     # pragma: no cover - depends on how tests are run
    import speech_fixture as fx

import play_game  # noqa: E402

KEYS = ("tax", "mil_share", "service_pct")


class TheKeysAreInTheState(unittest.TestCase):
    def test_the_state_carries_all_three_keys_for_every_country(self):
        state = tick.state(fx.world())
        for key in KEYS:
            self.assertIn(key, tick.STATE_KEYS)
            self.assertIn(key, state["countries"]["AAA"])

    def test_a_policy_change_moves_both_fingerprints(self):
        world = fx.world()
        exact, canonical = tick.state_hash(world), store.canonical_state_digest(tick.state(world))
        capability.country(world, "AAA").tax = capability.country(world, "AAA").tax + 1.0
        self.assertNotEqual(tick.state_hash(world), exact)
        self.assertNotEqual(store.canonical_state_digest(tick.state(world)), canonical)

    def test_a_restart_puts_the_keys_back_from_the_snapshot(self):
        env = fx.layer()
        self.assertTrue(env.dip.apply_policy("AAA", {"tax": 31.5})["ok"])
        tick.step(env.world, 1, lambda w, t: env.dip.boundary(t))
        env.store.record_tick(1, tick.state(env.world))
        digest = tick.state_hash(env.world)
        again = fx.world()                                  # rebuilt from the same record
        tick.restore(again, env.store.load_state()[1])
        self.assertEqual(tick.state_hash(again), digest)
        self.assertEqual(capability.country(again, "AAA").tax, 31.5)

    def test_a_policy_written_after_the_last_snapshot_is_in_the_ledger_not_lost(self):
        """The snapshot owns the values up to its tick; the ledger owns the ones after it."""
        env = fx.layer()
        tick.step(env.world, 1, lambda w, t: env.dip.boundary(t))
        env.dip.apply_policy("AAA", {"mil_share": 3.5})
        rows = [r for r in env.store.ledger_rows("policy") if int(r["tick"]) >= env.store.last_tick()]
        self.assertEqual([(r["record"]["code"], r["record"]["field"], r["record"]["value"])
                          for r in rows], [("AAA", "mil_share", 3.5)])


class EveryWriteIsARecord(unittest.TestCase):
    def test_a_policy_write_is_a_ledger_row_and_the_chain_holds(self):
        env = fx.layer()
        self.assertTrue(env.dip.apply_policy("AAA", {"tax": 25.0})["ok"])
        rows = env.store.ledger_rows("policy")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["record"]["code"], "AAA")
        self.assertEqual(rows[0]["record"]["field"], "tax")
        self.assertEqual(rows[0]["record"]["value"], 25.0)
        self.assertTrue(env.store.ledger_chain_ok())

    def test_the_bounds_come_from_the_config_file_not_from_the_route(self):
        env = fx.layer()
        low, high = env.limits["policy_bounds"]["tax"]
        env.dip.apply_policy("AAA", {"tax": high + 500.0})
        self.assertEqual(capability.country(env.world, "AAA").tax, high)
        env.dip.apply_policy("AAA", {"tax": low - 500.0})
        self.assertEqual(capability.country(env.world, "AAA").tax, low)

    def test_a_field_that_is_not_a_lever_is_refused_with_a_closed_code(self):
        env = fx.layer()
        verdict = env.dip.apply_policy("AAA", {"gdp": 9e12})
        self.assertFalse(verdict["ok"])
        self.assertEqual(verdict["code"], "SCHEMA_INVALID")
        self.assertEqual(env.store.ledger_rows("policy"), [])

    def test_the_side_file_carries_the_player_and_no_world_number(self):
        saved = play_game.SIDE_PATH
        play_game.SIDE_PATH = os.path.join(tempfile.mkdtemp(), "play.meta.json")
        try:
            play_game.GAME["player"] = "EGY"
            play_game.GAME["world"] = fx.world()
            play_game.save_meta()
            with open(play_game.SIDE_PATH, encoding="utf-8") as handle:
                meta = json.load(handle)
        finally:
            play_game.SIDE_PATH = saved
        self.assertEqual(set(meta), {"player", "player_id"})
        self.assertEqual(meta["player"], "EGY")
        # and no world number: no policy key, no country figure
        self.assertFalse(any(k in meta for k in ("tax", "mil_share", "service_pct",
                                                 "policies", "gdp", "pop")))


if __name__ == "__main__":
    unittest.main()
