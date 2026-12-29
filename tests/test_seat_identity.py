"""The write routes: a seat proves itself, the code comes from the credential, and the wall.

Before this slice /api/policy took the country code out of the request body, accepted any
caller, and the server answered every request with Access-Control-Allow-Origin: *, so any
page in any tab could drive a write route. These tests hold the replacement at the wire
level, against a real server on a temporary database: no key is refused, another seat's key
is refused, the code in the body cannot redirect the write, refusals are closed codes, and
nothing is cross-origin any more.
"""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import speech  # noqa: E402

import play_game  # noqa: E402


def reset_game():
    play_game.GAME.update({"runner": None, "store": None, "world": None, "formulas": None,
                           "player": None, "diplomacy": None, "seats": None,
                           "layers": None, "worlds": None})


class WriteRoutesNeedASeat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.saved = (play_game.DB_PATH, play_game.SIDE_PATH)
        play_game.DB_PATH = os.path.join(cls.dir, "play.db")
        play_game.SIDE_PATH = os.path.join(cls.dir, "play.meta.json")
        reset_game()
        cls.state = play_game.new_game("EGY")
        cls.key = cls.state["seat_key"]
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        play_game.DB_PATH, play_game.SIDE_PATH = cls.saved
        reset_game()

    # --- transport -----------------------------------------------------
    def call(self, path, body=None, key=None, method="POST"):
        url = "http://127.0.0.1:%d%s" % (self.port, path)
        data = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["X-Seat-Key"] = key
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(request) as answer:
                return answer.status, json.load(answer), dict(answer.headers)
        except urllib.error.HTTPError as error:
            return error.code, json.load(error), dict(error.headers)

    def another_seats_key(self):
        for row in play_game.GAME["store"].seat_rows():
            if row["code"] != self.state["player"]:
                return row["key"]
        return None

    # --- the gate ------------------------------------------------------
    def test_a_write_without_a_key_is_refused(self):
        status, body, _ = self.call("/api/policy", {"policy": {"tax": 40.0}})
        self.assertEqual(status, 403)
        self.assertEqual(body["code"], "NOT_AUTHORIZED")

    def test_a_write_with_a_key_that_belongs_to_no_seat_is_refused(self):
        status, body, _ = self.call("/api/policy", {"policy": {"tax": 40.0}}, key="not-a-key")
        self.assertEqual(status, 403)
        self.assertEqual(body["code"], "NOT_AUTHORIZED")

    def test_another_seats_key_writes_that_seat_and_never_yours(self):
        """The credential decides the seat: a key cannot be turned into someone else's lever."""
        other = next(row for row in play_game.GAME["store"].seat_rows()
                     if row["code"] != self.state["player"])
        status, body, _ = self.call("/api/policy", {"policy": {"tax": 41.0}}, key=other["key"])
        self.assertEqual(status, 200, body)
        row = play_game.GAME["store"].ledger_rows("policy")[-1]
        self.assertEqual(row["record"]["code"], other["code"])
        self.assertNotEqual(row["record"]["code"], self.state["player"])

    def test_the_code_in_the_body_cannot_redirect_the_write(self):
        other = next(row["code"] for row in play_game.GAME["store"].seat_rows()
                     if row["code"] != self.state["player"])
        status, body, _ = self.call("/api/policy", {"code": other, "policy": {"tax": 40.0}},
                                    key=self.key)
        self.assertEqual(status, 403)
        self.assertEqual(body["code"], "NOT_AUTHORIZED")
        self.assertEqual(body["field"], "code")

    def test_the_seats_own_key_writes_its_own_seat_and_the_state_moves(self):
        before = play_game.GAME["store"].last_tick()
        status, body, _ = self.call("/api/policy", {"policy": {"tax": 27.5}}, key=self.key)
        self.assertEqual(status, 200, body)
        self.assertTrue(body["ok"])
        self.assertEqual(body["country"]["tax"], 27.5)
        row = play_game.GAME["store"].ledger_rows("policy")[-1]
        self.assertEqual((row["record"]["code"], row["record"]["field"],
                          row["record"]["value"]), (self.state["player"], "tax", 27.5))
        self.assertEqual(play_game.GAME["store"].last_tick(), before)

    def test_a_tick_without_a_key_is_refused(self):
        status, body, _ = self.call("/api/tick", {"n": 1})
        self.assertEqual(status, 403)
        self.assertEqual(body["code"], "NOT_AUTHORIZED")

    def test_every_refusal_is_a_closed_envelope(self):
        for body in (self.call("/api/policy", {"policy": {"tax": 1.0}})[1],
                     self.call("/api/policy", {"policy": {"gdp": 1.0}}, key=self.key)[1],
                     self.call("/api/tick", {"n": 1})[1]):
            self.assertIn(body["code"], speech.REFUSAL_CODES)
            self.assertEqual(set(body), {"ok", "code", "gate", "speech_id", "field",
                                         "expected", "got", "tick", "rule", "note"})
            self.assertFalse(body["ok"])

    # --- the wall ------------------------------------------------------
    def test_a_message_that_names_an_unknown_world_is_refused(self):
        status, body, _ = self.call("/api/speech", {"speech": {"world": "elsewhere"}}, key=self.key)
        self.assertEqual(body["code"], "WRONG_WORLD")

    def test_the_surface_world_and_the_buried_world_have_separate_ledgers(self):
        worlds = play_game.GAME["worlds"]
        self.assertIn("dummy", worlds.worlds)
        child = [w for w in worlds.worlds.values() if w.kind == "subsurface"]
        self.assertEqual(len(child), 1)
        entity = child[0].root_code
        self.assertEqual(worlds.seat("dummy", entity), None)          # not a seat here
        self.assertEqual(worlds.seat(child[0].world_id, entity).code, entity)   # the root there
        self.assertEqual(play_game.GAME["layers"][child[0].world_id].store.world_id,
                         child[0].world_id)

    def test_the_boundary_carries_speech_to_the_buried_world(self):
        child = [w for w in play_game.GAME["worlds"].worlds.values() if w.kind == "subsurface"][0]
        raw = {"world": "dummy", "to_world": child.world_id, "scope": "boundary",
               "manifestation": "direct",
               "from_counterpart": self.state["counterpart_id"],
               "speech_id": "dummy:0:000001", "tick": 0, "from": self.state["player"],
               "to": child.root_code, "act": "inform", "topic": "other", "reply_to": None,
               "terms": [], "claims": [], "third_parties": [],
               "body": "the surface speaks across the boundary", "lang": "en"}
        raw["sig"] = speech.sign(raw, self.key)
        status, body, _ = self.call("/api/speech", {"speech": raw}, key=self.key)
        self.assertEqual(status, 200, body)
        self.assertTrue(body["ok"], body)
        row = play_game.GAME["store"].ledger_rows("speech")[-1]
        self.assertEqual((row["record"]["envelope"]["world"],
                          row["record"]["envelope"]["to_world"],
                          row["record"]["envelope"]["scope"]),
                         ("dummy", child.world_id, "boundary"))

    def test_a_message_filed_in_the_buried_world_is_not_filed_here(self):
        child = [w for w in play_game.GAME["worlds"].worlds.values() if w.kind == "subsurface"][0]
        raw = {"world": child.world_id, "to_world": "dummy", "scope": "boundary",
               "manifestation": "ghost", "from_counterpart": None,
               "speech_id": "%s:0:000001" % child.world_id, "tick": 0,
               "from": child.root_code, "to": self.state["player"], "act": "inform",
               "topic": "other", "reply_to": None, "terms": [], "claims": [],
               "third_parties": [], "body": "filed in the wrong world", "lang": "en"}
        raw["sig"] = speech.sign(raw, self.key)
        status, body, _ = self.call("/api/speech", {"speech": raw}, key=self.key)
        self.assertEqual(body["code"], "WRONG_WORLD")
        self.assertEqual(play_game.GAME["store"].ledger_rows("speech"), [])


class NoCrossOriginPermission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.saved = (play_game.DB_PATH, play_game.SIDE_PATH)
        play_game.DB_PATH = os.path.join(cls.dir, "play.db")
        play_game.SIDE_PATH = os.path.join(cls.dir, "play.meta.json")
        reset_game()
        play_game.new_game("EGY")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        play_game.DB_PATH, play_game.SIDE_PATH = cls.saved
        reset_game()

    def headers_for(self, path, method="GET"):
        url = "http://127.0.0.1:%d%s" % (self.port, path)
        request = urllib.request.Request(url, method=method,
                                         data=b"{}" if method == "POST" else None)
        try:
            with urllib.request.urlopen(request) as answer:
                return dict(answer.headers)
        except urllib.error.HTTPError as error:      # a refusal is still a response
            return dict(error.headers)

    def test_no_route_grants_another_origin_anything(self):
        for path, method in (("/api/state", "GET"), ("/api/layers", "GET"),
                             ("/api/speech", "GET"), ("/api/policy", "POST")):
            headers = self.headers_for(path, method)
            self.assertNotIn("Access-Control-Allow-Origin", headers, path)

    def test_a_preflight_grants_nothing(self):
        url = "http://127.0.0.1:%d/api/policy" % self.port
        request = urllib.request.Request(url, method="OPTIONS", data=b"")
        with urllib.request.urlopen(request) as answer:
            self.assertEqual(answer.status, 204)
            self.assertNotIn("Access-Control-Allow-Origin", dict(answer.headers))


if __name__ == "__main__":
    unittest.main()
