"""Starting a new world must not destroy the old world's data.

The report, as it reached the tree on 2 Jan 2027: the panel's "لعبة جديدة" button
starts a new world and the old world's database goes with it, and its message log
too. This file is the report turned into a test, written against `15dcaac`.

What the code does on that commit. `play_game.new_game()` closes the store, then
removes `world/play.db` and `world/play.meta.json` (play_game.py:107-111). The one
file holds every world's row in `worlds`, its `tick_log` and its `snapshots`
(engine/store.py:16-41). The speech layer's `speech_ledger` lives in the same file
(agent/speech-layer-slice-1, engine/store.py:72), and each country's own log travels
inside the snapshots (`tick.state`, engine/tick.py:310). Removing the file takes all
of it. The sidecar holds the player and every country's three policy values.

So the cases below are what the fix has to keep, in the order the report names them:
the world's database (case 1), the message log (case 3), and the sidecar the old world
was played with (case 4). Case 2 is the difference between keeping the bytes and
keeping the world: two worlds in one file must be two worlds, with their own ids and
their own tick 1. Case 5 is what a restart has to open afterwards, case 6 is the save
written before this slice, which has to keep opening with its player and its policies,
and case 7 is an id the sidecar remembers and the file no longer holds: that id is not
free, and the entry stays as it is. On `15dcaac` cases 1, 2, 3 and 4 fail; 5, 6 and 7
pass there only because the old code never had two worlds to number.

The button reaches this code through `POST /api/new` (play_game.py:614-617,
play/panel.js:296); these cases call `new_game()` itself, which is the line the
route runs.

Run:  python3 -m unittest tests.test_new_world_keeps_old_world -v
"""
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402

# The speech ledger as agent/speech-layer-slice-1 declares it (engine/store.py:72).
# The point of the row is not its columns: it is a table the store does not own,
# living in the same file, which is what a new world must not take with it.
LEDGER = """
CREATE TABLE IF NOT EXISTS speech_ledger (
  world_id TEXT NOT NULL,
  seq INTEGER NOT NULL,
  speaker TEXT,
  text TEXT NOT NULL,
  PRIMARY KEY (world_id, seq)
);
"""


class NewWorldKeepsTheOldOne(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "play.db")
        self.side = os.path.join(self.dir, "play.meta.json")
        self._paths = (play_game.DB_PATH, play_game.SIDE_PATH)
        play_game.DB_PATH = self.db
        play_game.SIDE_PATH = self.side
        self.forget()

    def tearDown(self):
        self.forget()
        play_game.DB_PATH, play_game.SIDE_PATH = self._paths

    # --- the harness ---------------------------------------------------
    def forget(self):
        """A fresh process: no world in memory, the files on disk as they are."""
        store = play_game.GAME.get("store")
        if store is not None:
            try:
                store.close()
            except Exception:
                pass
        play_game.GAME.update({"runner": None, "store": None, "world": None,
                               "formulas": None, "player": None, "world_id": None})

    def start_world(self, player="EGY"):
        """The panel's "لعبة جديدة": POST /api/new with the player code."""
        return play_game.new_game(player)

    def run_ticks(self, n):
        """The panel's step buttons: POST /api/tick with a count."""
        return play_game.GAME["runner"].run(n)

    def rows(self, table, columns="*"):
        if not os.path.exists(self.db):
            return []
        db = sqlite3.connect(self.db)
        try:
            return db.execute("SELECT %s FROM %s" % (columns, table)).fetchall()
        except sqlite3.OperationalError:
            return []
        finally:
            db.close()

    def world_ids(self):
        return [r[0] for r in self.rows("worlds", "world_id")]

    def sidecar(self):
        with open(self.side, "r", encoding="utf-8") as f:
            return json.load(f)

    def recorded(self, side, world_id, code="EGY"):
        """What the sidecar records for one world's player, in either shape it has held.

        The file holds one entry per world now ({"worlds": {id: {player, policies}}});
        before this slice it held one world's entry flat. The case below is about the
        outcome, not the shape: the old world's player and its policy values are still
        recorded after a new world starts.
        """
        entry = (side.get("worlds") or {}).get(world_id)
        if entry is None and "policies" in side:
            entry = side
        entry = entry or {}
        return entry.get("player"), ((entry.get("policies") or {}).get(code) or {}).get("tax")

    # --- case 1: the world's database ----------------------------------
    def test_a_new_world_keeps_the_old_worlds_registry_tick_log_and_snapshots(self):
        self.start_world()
        old_id = self.world_ids()[0]
        self.assertEqual(self.run_ticks(3), 3)
        before = {t: self.rows(t) for t in ("worlds", "tick_log", "snapshots")}
        self.assertEqual(len(before["tick_log"]), 3, "the fixture did not record a log to lose")

        self.start_world()

        for table in ("worlds", "tick_log", "snapshots"):
            after = self.rows(table)
            lost = [row for row in before[table] if row not in after]
            self.assertEqual(
                lost, [],
                "starting a new world destroyed the old world's %s: %d of %d rows are gone "
                "(world %s). The first rows that went: %r"
                % (table, len(lost), len(before[table]), old_id, lost[:2]))

    # --- case 2: two worlds, not one world's bytes kept ------------------
    def test_the_two_worlds_are_two_worlds_with_their_own_ticks(self):
        self.start_world()
        old_id = self.world_ids()[0]
        self.assertEqual(self.run_ticks(2), 2)

        state = self.start_world()

        ids = self.world_ids()
        self.assertEqual(len(ids), 2,
                         "the old world's registry row is gone: the new world took its place "
                         "instead of standing beside it (ids now %r)" % (ids,))
        new_id = [i for i in ids if i != old_id][0]
        self.assertEqual(state.get("world_id"), new_id,
                         "the state does not say which world is open: the page cannot tell the "
                         "old world from the new one")

        self.assertEqual(self.run_ticks(2), 2,
                         "the new world could not run its own ticks: it is writing into the old "
                         "world's log (record_tick refuses a tick number that already exists)")
        log = self.rows("tick_log", "world_id, tick_no")
        self.assertEqual(sorted(r for r in log if r[0] == new_id), [(new_id, 1), (new_id, 2)])
        self.assertEqual(sorted(r for r in log if r[0] == old_id), [(old_id, 1), (old_id, 2)])

    # --- case 3: the message log ---------------------------------------
    def test_the_message_log_survives_a_new_world(self):
        self.start_world()
        self.assertEqual(self.run_ticks(1), 1)
        db = sqlite3.connect(self.db)
        try:
            db.executescript(LEDGER)
            db.execute("INSERT INTO speech_ledger VALUES (?,?,?,?)",
                       (self.world_ids()[0], 1, "EGY", "a line the ledger holds"))
            db.commit()
        finally:
            db.close()
        held = self.rows("speech_ledger")

        self.start_world()

        self.assertEqual(
            self.rows("speech_ledger"), held,
            "the message log went with the old world's database file: the speech ledger held "
            "%d row(s) and holds %d after a new world started"
            % (len(held), len(self.rows("speech_ledger"))))

    # --- case 4: the sidecar the old world was played with --------------
    def test_the_old_worlds_player_and_policies_survive_a_new_world(self):
        self.start_world("EGY")
        self.assertEqual(self.run_ticks(1), 1)
        play_game.set_policy("EGY", {"tax": 41.0})
        old_id = self.world_ids()[0]
        self.assertEqual(self.recorded(self.sidecar(), old_id), ("EGY", 41.0),
                         "the fixture did not record the policy it set")

        self.start_world()

        player, tax = self.recorded(self.sidecar(), old_id)
        self.assertEqual(
            (player, tax), ("EGY", 41.0),
            "the old world's player and policies were removed from %s when a new world "
            "started: world %s now records player=%r and tax=%r there"
            % (os.path.basename(self.side), old_id, player, tax))

    # --- case 5: what a restart opens ----------------------------------
    def test_a_restart_opens_the_world_the_player_is_in(self):
        self.start_world()
        self.assertEqual(self.run_ticks(2), 2)
        state = self.start_world()
        self.assertEqual(self.run_ticks(2), 2)
        new_id = state.get("world_id")

        self.forget()                      # the server restarts
        reopened = play_game.open_game()

        self.assertIsNotNone(reopened, "the server restarted into no world at all")
        self.assertEqual(reopened.get("world_id"), new_id,
                         "the restart opened the first world instead of the one the player is in")
        self.assertEqual(reopened["tick"], 2)

    # --- case 6: a save written before this slice -----------------------
    def test_a_one_world_sidecar_still_opens_with_its_player_and_policies(self):
        """The sidecar used to hold one world's entry flat. It must still be read."""
        self.start_world("EGY")
        self.assertEqual(self.run_ticks(1), 1)
        play_game.set_policy("EGY", {"tax": 41.0})
        old_id = self.world_ids()[0]
        side = self.sidecar()
        entry = side["worlds"][old_id] if "worlds" in side else {
            "player": side.get("player"), "policies": side.get("policies") or {}}
        with open(self.side, "w", encoding="utf-8") as f:      # the shape before this slice
            json.dump(entry, f, ensure_ascii=False, indent=2)

        self.forget()                                          # the server restarts
        reopened = play_game.open_game()

        self.assertIsNotNone(reopened, "an old save opened into no world at all")
        self.assertEqual(reopened["player"], "EGY",
                         "the old save's player was lost when the sidecar was read")
        self.assertEqual(reopened["player_country"]["tax"], 41.0,
                         "the old save's policy value was not applied when the world opened")


    # --- case 7: an id the sidecar remembers and the file does not hold
    def test_an_id_the_sidecar_remembers_is_not_given_to_a_new_world(self):
        """The sidecar can name a world whose rows are gone. Its id is not a free id.

        A new world that took that id would replace the saved player and its policies in
        silence: the same harm the report is about, one file over.
        """
        self.start_world("EGY")
        self.assertEqual(self.run_ticks(1), 1)
        meta = self.sidecar()
        meta["worlds"]["dummy-2"] = {"player": "FRA",
                                     "policies": {"FRA": {"tax": 12.0, "mil_share": 1.0,
                                                          "service_pct": 0.1}}}
        meta["current"] = "dummy-2"
        with open(self.side, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

        state = self.start_world()

        self.assertNotEqual(
            state.get("world_id"), "dummy-2",
            "a new world took the id the sidecar still remembers: dummy-2 holds FRA and "
            "its policies, and that entry belongs to a world the file lost, not to this one")
        self.assertEqual(
            self.world_ids(), ["dummy", state.get("world_id")],
            "the new world did not stand beside the one the file holds")
        entry = self.sidecar()["worlds"]["dummy-2"]
        self.assertEqual(
            (entry.get("player"), (entry.get("policies") or {}).get("FRA", {}).get("tax")),
            ("FRA", 12.0),
            "the sidecar's dummy-2 entry was replaced or changed by the new world")


if __name__ == "__main__":
    unittest.main()
