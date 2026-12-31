"""The buried entity's answers live on the server, and no payload carries one.

The three words («فاكرين» / «مش لوحدنا» / «طالعين») are an answer key: they are what a term
resolves to once the game deciphers it. At the start nothing is deciphered, so every term
stays `missing` with no meaning, and the key itself never travels: not in /api/state, not in
/api/layers, not in /api/underground, and not in either script the page runs.

The check is on the bytes a client would receive, in both encodings: a word that reached a
payload as a `\\u0641` escape is still a word that reached the client.
"""
import json
import os
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from tests import engine_fixture  # noqa: E402
from engine import underground, values  # noqa: E402

ENTITIES = os.path.join(ROOT, "config", "entities.json")
SCRIPTS = (os.path.join(ROOT, "play", "map.js"), os.path.join(ROOT, "play", "panel.js"))
WORDS = ("فاكرين", "مش لوحدنا", "طالعين")


def declaration():
    with open(ENTITIES, encoding="utf-8") as f:
        return json.load(f)


class TheAnswerKeyIsOnTheServer(unittest.TestCase):
    def test_the_declaration_holds_one_word_per_display_depth(self):
        data = declaration()
        self.assertEqual(data["display_depths"], [-1, -2, -3])
        self.assertEqual(sorted(data["terms_by_depth"], key=int, reverse=True), ["-1", "-2", "-3"])
        self.assertEqual([data["terms_by_depth"][str(d)] for d in data["display_depths"]],
                         list(WORDS))
        self.assertEqual(data["dictionary_initial_known"], 0.0)

    def test_the_server_holds_the_key_keyed_by_term(self):
        self.assertEqual(play_game.ANSWER_KEY,
                         {"ISR:depth:1": "فاكرين", "ISR:depth:2": "مش لوحدنا",
                          "ISR:depth:3": "طالعين"})
        self.assertEqual(play_game.DECLARATION["terms_by_depth"],
                         declaration()["terms_by_depth"])

    def test_the_declaration_agrees_with_the_values_file(self):
        world = values.resolve()["values"]["world"]
        data = declaration()
        self.assertEqual(data["surface_states"], world["catalogue_surface"])
        self.assertEqual(data["subsurface_entities"], world["catalogue_subsurface"])
        self.assertEqual(data["surface_states"] + data["subsurface_entities"], world["catalogue"])
        self.assertEqual(data["subsurface_codes"], ["ISR"])
        self.assertEqual(data["counterpart_on_surface"]["ISR"], "PSE")
        served = engine_fixture.served(play_game.layers_state)
        self.assertEqual(served["subsurface_codes"], data["subsurface_codes"])
        self.assertIn(data["counterpart_on_surface"]["ISR"], served["surface_codes"])
        self.assertEqual(sorted((t["depth"] for t in served["underground"]["dictionary"]["terms"]),
                                reverse=True),
                         data["display_depths"])

    def test_the_key_resolves_a_term_only_when_the_game_asks(self):
        record = play_game.load_record()["world"]
        terms = record["underground"]["terms"]
        self.assertTrue(all(t["state"] == underground.STATE_MISSING for t in terms))
        resolved = underground.decipher(terms, play_game.ANSWER_KEY)
        self.assertEqual([t["meaning"] for t in resolved], list(WORDS))
        self.assertTrue(all(t["state"] == underground.STATE_KNOWN for t in resolved))
        self.assertEqual(underground.coverage(resolved)["known"], 100.0)
        # deciphering a copy moved nothing: the world record still holds an empty dictionary
        self.assertTrue(all(t["state"] == underground.STATE_MISSING
                            for t in play_game.load_record()["world"]["underground"]["terms"]))
        served = engine_fixture.served(play_game.layers_state)["underground"]["dictionary"]
        self.assertEqual(served["coverage"]["known"], 0.0)
        self.assertTrue(all(t["meaning"] is None for t in served["terms"]))


class NoPayloadCarriesAWord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine_fixture.fresh()          # a database of its own: never the player's save
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def body(self, path):
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path), timeout=60) as r:
            return r.read()

    def test_no_route_carries_a_word_or_the_key(self):
        for path in ("/api/state", "/api/layers", "/api/underground"):
            raw = self.body(path)
            payload = json.loads(raw)
            for encoding in (False, True):
                text = json.dumps(payload, ensure_ascii=encoding)
                for word in WORDS:
                    self.assertNotIn(word, text, "%s carries a word from the answer key" % path)
            self.assertNotIn(b"terms_by_depth", raw, "%s carries the key's own field" % path)
            self.assertNotIn(b"answer_key", raw, "%s carries the key's own field" % path)

    def test_every_served_term_stays_missing_with_no_meaning(self):
        for path in ("/api/layers", "/api/underground"):
            payload = json.loads(self.body(path))
            layer = payload["underground"] if path == "/api/layers" else payload
            terms = layer["dictionary"]["terms"]
            self.assertEqual(len(terms), 3)
            for term in terms:
                self.assertEqual(term["state"], underground.STATE_MISSING)
                self.assertIsNone(term["meaning"])
            self.assertEqual(layer["dictionary"]["coverage"]["known"], 0.0)
            self.assertEqual(layer["dictionary"]["coverage"]["deciphered"], 0)

    def test_the_two_routes_serve_one_layer(self):
        self.assertEqual(json.loads(self.body("/api/underground")),
                         json.loads(self.body("/api/layers"))["underground"])

    def test_the_page_scripts_carry_no_word_from_the_key(self):
        for path in SCRIPTS:
            with open(path, encoding="utf-8") as f:
                script = f.read()
            for word in WORDS:
                self.assertNotIn(word, script, "%s carries a word from the answer key" % path)


if __name__ == "__main__":
    unittest.main()
