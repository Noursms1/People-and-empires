"""The acceptance record: the six parts, the binding, and the checks that can fail.

A pack that can only pass is not a gate. So these tests run a small real session through
the play server, then break it in the ways that matter — a stage that draws a country the
engine does not have, a stage at the wrong tick, an input the replay is given differently —
and assert that the record and the review notice.
"""
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import HTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from tests import engine_fixture  # noqa: E402
from session import record as record_mod, replay as replay_mod, review as review_mod, world as session_world  # noqa: E402


def post(base, path, payload):
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(base + path, data=data, method="POST",
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def get(base, path):
    with urllib.request.urlopen(base + path, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


class OneSession(unittest.TestCase):
    """A short real session, played over HTTP against the play server."""

    @classmethod
    def setUpClass(cls):
        for stale in (play_game.DB_PATH, play_game.SIDE_PATH):
            if os.path.exists(stale):
                os.remove(stale)
        # One request at a time: the play server keeps one SQLite connection in a module
        # global, and SQLite refuses a connection used from a thread other than its own.
        engine_fixture.fresh()          # a database of its own: never the player's save
        cls.server = HTTPServer(("127.0.0.1", 0), play_game.Handler)
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.dir = tempfile.mkdtemp(prefix="pe-session-test-")
        cls.started = post(cls.base, "/api/session/start",
                           {"label": "test session", "player": "EGY",
                            "viewport": {"width": 800, "height": 600, "device_pixel_ratio": 1},
                            "out": cls.dir})
        cls.dir = cls.started["dir"]
        post(cls.base, "/api/new", {"player": "EGY"})
        state = post(cls.base, "/api/tick", {"n": 1})
        cls.tick_one = state
        post(cls.base, "/api/policy", {"code": "EGY", "policy": {"tax": 30}})
        post(cls.base, "/api/session/view", {"kind": "inspect", "request": {"code": "EGY"}})
        cls.stage(cls.base, cls.dir, "open", 0, expected_tick=1)
        cls.stage(cls.base, cls.dir, "final", 1, expected_tick=1)
        post(cls.base, "/api/session/visual", {"recording": {"path": "recording.webm",
                                                            "sha256": "x", "frames": 1},
                                               "frames": {"open": [0, 0], "final": [0, 0]}})
        post(cls.base, "/api/session/stop", {})
        with open(os.path.join(cls.dir, "session.json"), "r", encoding="utf-8") as handle:
            cls.data = json.load(handle)

    @classmethod
    def stage(cls, base, directory, name, tick, expected_tick=None):
        payload = get(base, "/api/state")
        codes = sorted(row["code"] for row in payload["countries"] if row["code"] != "ISR")
        shot = os.path.join(directory, "shots", "%s.png" % name)
        with open(shot, "wb") as handle:
            handle.write(b"\x89PNG\r\n\x1a\n")
        return post(base, "/api/session/stage",
                    {"name": name,
                     "drawn": {"tick": tick, "tick_text": "تكة %d" % tick, "codes": codes,
                               "paths": len(codes)},
                     "screenshot": {"path": os.path.join("shots", "%s.png" % name),
                                    "sha256": record_mod.sha256_file(shot)},
                     "expected_tick": expected_tick})

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    # -- the six parts -------------------------------------------------------
    def test_the_record_carries_all_six_parts(self):
        self.assertEqual(self.data["format"], "pe-session/1")
        for part in record_mod.PARTS:
            self.assertIn(part, self.data)
        self.assertEqual(list(record_mod.PARTS),
                         ["identity", "inputs", "visual", "engine", "review", "replay"])

    def test_the_identity_carries_the_code_the_seed_the_scenario_and_the_screen(self):
        identity = self.data["identity"]
        self.assertTrue(identity["code"]["code_tree_sha256"])
        self.assertIn(identity["code"]["tree_state"], ("clean", "dirty"))
        self.assertEqual(identity["seed"], 20261227)
        self.assertTrue(identity["scenario_id"])
        self.assertEqual(identity["screen"]["width"], 800)
        self.assertEqual(identity["screen"]["height"], 600)

    def test_every_input_is_bound_to_its_position_and_to_a_tick(self):
        inputs = self.data["inputs"]
        self.assertEqual([e["seq"] for e in inputs], list(range(1, len(inputs) + 1)))
        self.assertEqual([e["kind"] for e in inputs], ["new", "tick", "policy", "inspect"])
        for entry in inputs:
            self.assertIsNotNone(entry["tick_before"])
            self.assertIsNotNone(entry["tick_after"])
            self.assertTrue(entry["position"].endswith("/%d" % len(inputs)))
        self.assertTrue(inputs[3]["affects_engine"] is False, "a view action changes no state")

    def test_the_engine_part_holds_the_log_the_snapshots_and_both_fingerprints(self):
        engine = self.data["engine"]
        self.assertEqual([row["tick_no"] for row in engine["tick_log"]], [1])
        self.assertEqual(engine["gaps"], [])
        self.assertTrue(engine["chain"]["ok"])
        for side in ("before", "after"):
            self.assertEqual(len(engine[side]["exact"]), 64)
            self.assertEqual(len(engine[side]["canonical"]), 64)
            self.assertTrue(os.path.exists(os.path.join(self.dir, engine[side]["snapshot"]["path"])))

    def test_the_boundary_is_inside_the_record(self):
        self.assertEqual(self.data["boundary"], record_mod.BOUNDARY)
        self.assertIn("قابلية اللعب وصدق العرض", self.data["boundary"])

    # -- the checks that can fail -------------------------------------------
    def _own_session(self):
        """A session of its own, so a stage can be posted after the shared one closed."""
        directory = tempfile.mkdtemp(prefix="pe-session-stage-")
        post(self.base, "/api/session/start",
             {"label": "stage test", "player": "EGY",
              "viewport": {"width": 800, "height": 600, "device_pixel_ratio": 1},
              "out": directory})
        return directory

    def test_a_stage_that_draws_a_country_the_engine_does_not_have_fails(self):
        self._own_session()
        codes = sorted(row["code"] for row in self.tick_one["countries"] if row["code"] != "ISR")
        stage = post(self.base, "/api/session/stage",
                     {"name": "invented", "drawn": {"tick": 1, "codes": codes + ["ZZZ"],
                                                    "paths": len(codes) + 1},
                      "expected_tick": 1})
        post(self.base, "/api/session/stop", {})
        self.assertFalse(stage["match"])
        self.assertIn("surface has", stage["why"])

    def test_a_stage_at_the_wrong_tick_fails(self):
        self._own_session()
        codes = sorted(row["code"] for row in self.tick_one["countries"] if row["code"] != "ISR")
        stage = post(self.base, "/api/session/stage",
                     {"name": "lagging", "drawn": {"tick": 0, "codes": codes, "paths": len(codes)},
                      "expected_tick": 1})
        post(self.base, "/api/session/stop", {})
        self.assertFalse(stage["match"])
        self.assertIn("the page drew tick 0 while the engine is at tick 1", stage["why"])

    def test_the_replay_reproduces_the_fingerprints(self):
        result = replay_mod.replay(self.dir, root=ROOT)
        self.assertEqual(result["verdict"], "same", result["why"])
        self.assertEqual(result["inputs_fed"], 3)
        self.assertEqual(len(result["inputs_skipped"]), 1)

    def test_an_input_the_replay_is_given_differently_moves_the_fingerprint(self):
        copy = os.path.join(tempfile.mkdtemp(prefix="pe-session-tampered-"), "s")
        shutil.copytree(self.dir, copy)
        path = os.path.join(copy, "session.json")
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        data["inputs"][1]["request"]["n"] = 2          # one tick becomes two
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False)
        result = replay_mod.replay(copy, root=ROOT)
        self.assertEqual(result["verdict"], "different")
        self.assertFalse(result["exact_all_match"])

    def test_a_tampered_input_is_rejected_by_the_review(self):
        copy = os.path.join(tempfile.mkdtemp(prefix="pe-session-rejected-"), "s")
        shutil.copytree(self.dir, copy)
        path = os.path.join(copy, "session.json")
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        data["inputs"][1]["request"]["n"] = 3
        data["visual"]["recording"]["sha256"] = "not-the-hash-of-the-file"
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False)
        replay_mod.replay(copy, root=ROOT)
        report = review_mod.review(copy, root=ROOT)
        self.assertEqual(report["verdict"], "rejected")
        failed = [r["n"] for r in report["results"] if r["state"] == "fail"]
        self.assertIn(10, failed, "the replay criterion has to fail when the fingerprints differ")
        self.assertIn(5, failed, "the recording criterion has to fail when the hash does not match")

    def test_the_policy_clamp_is_the_one_the_server_had(self):
        self.assertEqual(session_world.clamp_policy({"tax": 99, "mil_share": -4,
                                                     "service_pct": 3}), {
            "tax": 60.0, "mil_share": 0.0, "service_pct": 0.6})


class ThePageReportsWhatItDrew(unittest.TestCase):
    def test_the_capture_script_is_attached_and_draws_nothing(self):
        html, attached = play_game.attach_panel(b"<html><body>x</body></html>")
        self.assertTrue(attached)
        self.assertIn(play_game.SESSION_TAG, html)
        self.assertLess(html.index(play_game.SESSION_TAG), html.index(b"</body>"))
        with open(os.path.join(ROOT, "play", "session.js"), encoding="utf-8") as handle:
            source = handle.read()
        for forbidden in ("innerHTML", "appendChild", "setAttribute", "fetch("):
            self.assertNotIn(forbidden, source,
                             "the capture must read the page, not write to it: %s" % forbidden)


class ThePackSaysWhatItIs(unittest.TestCase):
    def test_the_pack_carries_the_six_parts_and_the_boundary(self):
        with open(os.path.join(ROOT, "docs", "acceptance", "PE-ACCEPT-1.md"), encoding="utf-8") as handle:
            text = handle.read()
        for part in ("هوية الجلسة", "المدخلات", "الدليل البصري", "دليل المحرك",
                     "المراجعة", "إعادة التشغيل"):
            self.assertIn(part, text)
        self.assertIn(record_mod.BOUNDARY, text)
        self.assertIn("مش بوابة صحة الأرقام أو القواعد", text)

    def test_the_criteria_file_names_a_check_for_every_criterion_but_the_eyeball_one(self):
        path = os.path.join(ROOT, "docs", "acceptance", "criteria", "pe-accept-1.json")
        with open(path, encoding="utf-8") as handle:
            criteria = json.load(handle)
        checks = [c.get("check") for c in criteria["criteria"]]
        self.assertEqual(len(criteria["criteria"]), 12)
        self.assertEqual(checks.count(None), 1, "one criterion is for a reviewer's eye")
        for name in checks:
            if name:
                self.assertIn(name, review_mod.CHECKS)
        self.assertTrue(criteria["required_stages"])


if __name__ == "__main__":
    unittest.main()
