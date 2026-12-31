"""The underground dictionary, its symbols, and the language it is written in.

The dictionary starts empty: every term is `missing`, every meaning is `None`, no term
carries a name in any written language, and the coverage is the known share of the terms
with its denominator beside it. A term's name is shown as a drawn symbol, not as letters.

The words are drawn from the world seed by a fixed generator and stored with the world.
The view reads them; it never generates one. The tests here lock the determinism of the
generator, the emptiness of the dictionary, and the fact that no surface name reaches the
underground layer.
"""
import json
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from tests import engine_fixture  # noqa: E402
from engine import labels, lang, underground  # noqa: E402

WORLD = os.path.join(ROOT, "world", "dummy-world.json")
MAP_JS = os.path.join(ROOT, "play", "map.js")
SEED = 20261227
# What a term looks like in a payload. The form and the salt stay on the server: a term
# that has not been deciphered must reach a view as a state and a symbol, never as letters.
TERM_KEYS = {"id", "entity", "level", "depth", "state", "meaning", "symbol"}
STORED_KEYS = TERM_KEYS | {"word", "symbol_salt"}


def stored():
    with open(WORLD, encoding="utf-8") as f:
        return json.load(f)["world"]


class TheDictionaryIsEmpty(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layer = engine_fixture.served(play_game.layers_state)["underground"]
        cls.dictionary = cls.layer["dictionary"]
        cls.terms = cls.dictionary["terms"]

    def test_every_term_is_undeciphered_and_says_so(self):
        self.assertEqual(self.dictionary["state"], "empty")
        self.assertTrue(self.terms)
        for term in self.terms:
            self.assertEqual(term["state"], underground.STATE_MISSING)
            self.assertIsNone(term["meaning"])

    def test_coverage_is_zero_with_its_denominator(self):
        cov = self.dictionary["coverage"]
        self.assertEqual(cov["known"], 0.0)
        self.assertEqual(cov["assumed"], 0.0)
        self.assertEqual(cov["missing"], 100.0)
        self.assertEqual(cov["terms"], len(self.terms))
        self.assertEqual(cov["deciphered"], 0)
        self.assertEqual(cov["denominator"], "%d terms" % len(self.terms))

    def test_coverage_moves_only_when_a_term_is_deciphered(self):
        terms = [dict(t) for t in self.terms]
        self.assertEqual(underground.coverage(terms)["known"], 0.0)
        terms[0]["state"] = underground.STATE_KNOWN
        cov = underground.coverage(terms)
        self.assertEqual(cov["known"], round(100.0 / len(terms), 1))
        self.assertEqual(cov["deciphered"], 1)

    def test_no_term_carries_a_name_in_any_written_language(self):
        for term in self.terms:
            self.assertEqual(set(term), TERM_KEYS, "a term grew a field that could be a name")
        # no Arabic anywhere in the terms, and no surface layer name either
        self.assertNotRegex(json.dumps(self.terms, ensure_ascii=False), r"[\u0600-\u06FF]")
        dumped = json.dumps(self.layer, ensure_ascii=False)
        for label in play_game.LAYER_LABELS.values():
            self.assertNotIn(label, dumped, "a surface layer name reached the underground layer")

    def test_the_form_and_the_salt_stay_on_the_server(self):
        stored = play_game.world_record()["world"]["underground"]["terms"]
        self.assertTrue(stored)
        for term in stored:
            self.assertEqual(set(term), STORED_KEYS)
            self.assertTrue(term["word"])
        dumped = json.dumps(self.layer, ensure_ascii=False)
        for term in stored:
            self.assertNotIn(term["word"], dumped, "a term's form reached the payload")
        self.assertNotIn("symbol_salt", dumped)

    def test_the_answer_key_file_is_not_served(self):
        # The declaration holds the words; the static route must not hand it out.
        import threading
        import urllib.error
        import urllib.request
        from http.server import ThreadingHTTPServer
        server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for path in ("/config/entities.json", "/world/dummy-world.json"):
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=5)
                self.assertEqual(caught.exception.code, 404, path)
        finally:
            server.shutdown()
            server.server_close()

    def test_every_cube_points_at_a_stored_term(self):
        ids = {t["id"] for t in self.terms}
        for entity in self.layer["entities"].values():
            self.assertTrue(entity["cubes"])
            for cube in entity["cubes"]:
                self.assertIn(cube["term"], ids)


class TheSymbolsAreDrawn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.terms = engine_fixture.served(play_game.layers_state)["underground"]["dictionary"]["terms"]

    def test_each_symbol_is_path_data_and_not_a_letter(self):
        for term in self.terms:
            self.assertRegex(term["symbol"], r"^M")
            self.assertRegex(term["symbol"], r"^[MLAHVZmlahvz0-9.,\-\s]+$",
                             "a symbol carries something that is not path data")

    def test_the_symbols_are_distinct(self):
        symbols = [t["symbol"] for t in self.terms]
        self.assertEqual(len(set(symbols)), len(symbols))

    def test_the_view_draws_the_symbol_and_never_the_word(self):
        script = open(MAP_JS, encoding="utf-8").read()
        self.assertIn("term.symbol", script)
        self.assertNotIn("term.word", script)
        self.assertNotIn("SYLLABLES", script, "the view has no business generating the language")


class TheSymbolsAreDistinctByConstruction(unittest.TestCase):
    """Distinctness for the group, stability for a term unless it collides with an earlier one."""

    def test_a_collision_is_resolved_by_a_salt_derived_from_the_term(self):
        # T001 and T009 draw the same symbol with the empty salt: measured, not assumed
        self.assertEqual(underground.symbol(SEED, "T001"), underground.symbol(SEED, "T009"))
        terms = [{"id": "T001"}, {"id": "T009"}]
        underground.assign_symbols(SEED, terms)
        first, second = terms
        self.assertEqual(first["symbol_salt"], "")
        self.assertEqual(second["symbol_salt"], "retry:1")
        self.assertNotEqual(first["symbol"], second["symbol"])

    def test_no_two_terms_in_a_group_share_a_symbol(self):
        terms = [{"id": "T%03d" % i} for i in range(120)]
        underground.assign_symbols(SEED, terms)
        symbols = [t["symbol"] for t in terms]
        self.assertEqual(len(set(symbols)), len(symbols))

    def test_adding_a_term_that_sorts_last_moves_no_existing_symbol(self):
        before = underground.build(SEED, ["ISR"])
        after = underground.build(SEED, ["ISR", "ZZZ"])
        kept = [t for t in after if t["entity"] == "ISR"]
        self.assertEqual([t["symbol"] for t in kept], [t["symbol"] for t in before])
        self.assertEqual([t["symbol_salt"] for t in kept], [t["symbol_salt"] for t in before])

    def test_the_order_the_terms_arrive_in_does_not_matter(self):
        one = underground.build(SEED, ["ISR", "ZZZ"])
        other = underground.build(SEED, ["ZZZ", "ISR"])
        self.assertEqual(sorted(one, key=lambda t: t["id"]), sorted(other, key=lambda t: t["id"]))


class TheLanguageIsDeterministic(unittest.TestCase):
    def test_the_same_seed_and_term_give_the_same_word(self):
        for term in ("ISR:depth:1", "ISR:depth:2", "ISR:depth:3"):
            self.assertEqual(lang.word(SEED, term), lang.word(SEED, term))
            self.assertTrue(lang.word(SEED, term))

    def test_a_different_seed_moves_the_words(self):
        terms = ["ISR:depth:%d" % i for i in range(1, 21)]
        base = [lang.word(SEED, t) for t in terms]
        other = [lang.word(SEED + 1, t) for t in terms]
        differing = sum(1 for a, b in zip(base, other) if a != b)
        # measured, not assumed: on these two seeds every one of the twenty terms moves
        self.assertEqual(differing, 20, "every one of the 20 terms moved with the seed")

    def test_the_word_does_not_depend_on_the_process(self):
        code = ("import sys; sys.path.insert(0, %r); from engine import lang; "
                "print(lang.word(%d, 'ISR:depth:1'))" % (ROOT, SEED))
        seen = set()
        for hash_seed in ("0", "1", "12345"):
            env = dict(os.environ, PYTHONHASHSEED=hash_seed)
            proc = subprocess.run([sys.executable, "-c", code], capture_output=True,
                                  text=True, env=env, cwd=ROOT, timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            seen.add(proc.stdout.strip())
        self.assertEqual(seen, {lang.word(SEED, "ISR:depth:1")})

    def test_the_stored_words_are_the_generators_output(self):
        world = stored()
        for term in world["underground"]["terms"]:
            self.assertEqual(term["word"], lang.word(world["seed"], term["id"]))
            self.assertEqual(term["symbol"], underground.symbol(world["seed"], term["id"]))

    def test_rebuilding_from_the_same_seed_reproduces_the_stored_terms(self):
        world = stored()
        again = underground.build(world["seed"], ["ISR"])
        self.assertEqual(again, world["underground"]["terms"])


class TheLabelsLiveInOnePlace(unittest.TestCase):
    """New text labels live in engine/labels.py, and the view formats them instead of copying them."""

    def test_the_payload_serves_the_one_map(self):
        data = engine_fixture.served(play_game.layers_state)
        self.assertEqual(data["labels"], labels.LABELS)
        self.assertEqual(data["underground"]["label"], labels.LABELS["underground.layer"])
        self.assertEqual(data["underground"]["not_deciphered"],
                         labels.LABELS["underground.not_deciphered"])
        self.assertEqual(data["underground"]["depth_unit_label"],
                         labels.LABELS["underground.depth_unit"])

    def test_the_view_holds_no_copy_of_the_new_labels(self):
        """A distinctive piece of a label must not be spelled out in the view.

        Short words ("طبقة", "قاموس") already appear in the page's older text, so the check
        is on the long fragments: those are what a copy would carry.
        """
        script = open(MAP_JS, encoding="utf-8").read()
        for key, text in labels.LABELS.items():
            for fragment in re.split(r"\{\w+\}", text):
                fragment = fragment.strip(" ·—.:()")
                if len(fragment) < 8:
                    continue
                self.assertNotIn(fragment, script,
                                 "%s is copied into play/map.js instead of read from labels" % key)

    def test_the_view_formats_from_the_payload(self):
        script = open(MAP_JS, encoding="utf-8").read()
        self.assertIn("LAYERS.labels", script)
        for key in ("underground.legend", "underground.dictionary", "underground.term_tip",
                    "underground.term_title", "underground.layer"):
            self.assertIn("label('%s'" % key, script)


if __name__ == "__main__":
    unittest.main()
