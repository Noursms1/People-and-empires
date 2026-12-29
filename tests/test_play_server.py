"""The play server: a lost race is answered, and a broken policy file still has a player.

Both are end-to-end through the real Handler on a real socket, because the failure the
first one fixes lives in the handler, not in the store: the store raises, and what the
handler does with the raise is the whole question.
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from engine import store as store_mod, values  # noqa: E402


class ServerCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="play-server-")
        self._paths = (play_game.DB_PATH, play_game.SIDE_PATH)
        play_game.DB_PATH = os.path.join(self.dir, "play.db")
        play_game.SIDE_PATH = os.path.join(self.dir, "play.meta.json")
        play_game.META_ERROR.update({"message": None, "quarantined": None})
        play_game.GAME.update({"world": None, "runner": None, "store": None,
                               "formulas": None, "player": None})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        if play_game.GAME.get("store"):
            try:
                play_game.GAME["store"].close()
            except Exception:
                pass
        play_game.GAME.update({"world": None, "runner": None, "store": None,
                               "formulas": None, "player": None})
        play_game.DB_PATH, play_game.SIDE_PATH = self._paths
        shutil.rmtree(self.dir, ignore_errors=True)

    def post(self, path, body=None):
        data = json.dumps(body or {}).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=30) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))

    def codes(self):
        return [c["code"] for c in play_game.load_record()["countries"]]

    def other_writer_takes_the_tick(self, tick_no):
        """A second writer records a different state at that tick number, on the same file."""
        resolved = values.resolve()
        second = store_mod.Store(play_game.DB_PATH, "dummy", resolved["version"],
                                 resolved["sha256"], seed=play_game.GAME["world"]["world"]["seed"])
        state = play_game.tick.state(play_game.GAME["world"])
        state["countries"]["EGY"]["pop"] = (state["countries"]["EGY"]["pop"] or 0) + 1
        self.assertTrue(second.record_tick(tick_no, state))
        second.close()
        return state


class TickConflictReachesThePlayer(ServerCase):
    def test_a_lost_race_is_answered_and_the_next_tick_advances(self):
        status, state = self.post("/api/new", {"player": "EGY"})
        self.assertEqual(status, 200)
        status, state = self.post("/api/tick", {"n": 1})
        self.assertEqual((status, state["advanced"]), (200, 1))

        # another writer records a different state at the tick this runner will try next
        self.other_writer_takes_the_tick(2)

        status, state = self.post("/api/tick", {"n": 1})
        self.assertEqual(status, 409, "a lost race must be answered, not raised out of the handler")
        self.assertEqual(state["advanced"], 0)
        self.assertIn("conflict", state)
        self.assertIn("2", state["conflict"])

        # the world was reloaded from the store, so the next tick is the one after the
        # state that actually owns the store, and it advances
        status, state = self.post("/api/tick", {"n": 1})
        self.assertEqual(status, 200)
        self.assertEqual(state["advanced"], 1)
        self.assertEqual(state["tick"], 3)


class ABrokenPolicyFileStillHasAPlayer(ServerCase):
    def test_open_game_chooses_a_player_from_the_world_it_recovered(self):
        status, _ = self.post("/api/new", {"player": "EGY"})
        self.assertEqual(status, 200)
        with open(play_game.SIDE_PATH, "w", encoding="utf-8") as f:
            f.write('{"player": "EGY", "policies": {"EGY": {"tax": 2')

        play_game.GAME.update({"world": None, "runner": None, "store": None,
                               "formulas": None, "player": None})
        state = play_game.open_game()

        self.assertIsNotNone(state)
        self.assertIn(play_game.GAME["player"], self.codes())
        self.assertEqual(state["player"], play_game.GAME["player"])
        self.assertIsNotNone(state["policy_error"], "the corruption warning must survive the recovery")

    def test_a_country_read_without_a_code_does_not_crash(self):
        self.post("/api/new", {"player": "EGY"})
        with open(play_game.SIDE_PATH, "w", encoding="utf-8") as f:
            f.write("not json")
        play_game.GAME.update({"world": None, "runner": None, "store": None,
                               "formulas": None, "player": None})

        status, row = self.get("/api/country")
        self.assertEqual(status, 200)
        self.assertIn(row["code"], self.codes())


if __name__ == "__main__":
    unittest.main()
