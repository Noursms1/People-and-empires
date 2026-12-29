"""The interface in six languages: one catalog, every key in every language, and a denominator.

The catalog is `engine/labels.py`: one row per key, six languages per row. This file holds
the dictionary to its promise. A key that is missing from a language is counted and named,
against a denominator of keys x languages, so a gap is a number in a report rather than a
sentence that quietly reads English. The fallback to English is tested too, but as a
runtime guard: the page must never show an empty string, and the log must say which key it
covered for.

What the view may not do is also here: no text of its own, no country name written down
anywhere (the browser's Intl.DisplayNames supplies them from a code), and no number
formatted in a language other than the reader's.
"""
import contextlib
import io
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from engine import derive, labels  # noqa: E402

PLAY = os.path.join(ROOT, "play")
SCRIPTS = ("i18n.js", "panel.js", "map.js")
CATALOGUE = os.path.join(ROOT, "data", "catalogue.csv")
CODE_TABLE = os.path.join(PLAY, "country-codes.json")


def script(name):
    with open(os.path.join(PLAY, name), encoding="utf-8") as f:
        return f.read()


def keys_used_in_view():
    """Every key the view asks for by name: label('x'), label("x") and data-i18n="x"."""
    found = set()
    for name in SCRIPTS:
        text = script(name)
        found |= set(re.findall(r"""label\(\s*['"]([\w.]+)['"]""", text))
        found |= set(re.findall(r"""data-i18n="([\w.]+)\"""", text))
    # a literal ending in a dot is a prefix the view completes at run time ("language." +
    # code); those are checked against their real keys in ThePayload and below.
    return {key for key in found if not key.endswith(".")}


class TheSixLanguages(unittest.TestCase):
    def test_the_first_batch_is_the_six_official_un_languages(self):
        self.assertEqual(tuple(labels.LANGUAGES), ("ar", "en", "fr", "es", "ru", "zh"))

    def test_arabic_is_what_the_interface_speaks_and_english_is_the_safety_net(self):
        self.assertEqual(labels.DEFAULT_LANGUAGE, "ar")
        self.assertEqual(labels.FALLBACK_LANGUAGE, "en")
        self.assertIn(labels.DEFAULT_LANGUAGE, labels.LANGUAGES)
        self.assertIn(labels.FALLBACK_LANGUAGE, labels.LANGUAGES)

    def test_arabic_is_the_only_right_to_left_language_in_the_batch(self):
        self.assertEqual(tuple(labels.RTL_LANGUAGES), ("ar",))
        self.assertTrue(labels.rtl("ar"))
        for language in ("en", "fr", "es", "ru", "zh"):
            self.assertFalse(labels.rtl(language), language)

    def test_no_row_carries_a_language_outside_the_batch(self):
        for key, row in labels.TEXT.items():
            self.assertEqual(set(row) - set(labels.LANGUAGES), set(), "%s has a stray language" % key)


class EveryKeyInEveryLanguage(unittest.TestCase):
    """The denominator is the number of keys times the number of languages."""

    def test_every_key_exists_in_every_language(self):
        keys = sorted(labels.TEXT)
        denominator = len(keys) * len(labels.LANGUAGES)
        missing = [(key, language) for key in keys for language in labels.LANGUAGES
                   if not labels.TEXT[key].get(language)]
        named = ", ".join("%s@%s" % pair for pair in missing[:20])
        self.assertEqual(
            missing, [],
            "%d of %d cells are empty (keys %d x languages %d): %s"
            % (len(missing), denominator, len(keys), len(labels.LANGUAGES), named),
        )

    def test_the_denominator_is_keys_times_languages_and_every_cell_is_filled(self):
        keys = len(labels.TEXT)
        languages = len(labels.LANGUAGES)
        denominator = keys * languages
        filled = sum(1 for row in labels.TEXT.values() for language in labels.LANGUAGES
                     if row.get(language))
        # printed, so the number is in the run's own output and not only in a failure
        print("\ni18n denominator: %d keys x %d languages = %d cells, %d filled"
              % (keys, languages, denominator, filled))
        self.assertEqual(filled, denominator,
                         "the denominator is %d keys x %d languages = %d, and %d are filled"
                         % (keys, languages, denominator, filled))

    def test_no_value_is_empty_and_none_is_only_spaces(self):
        for key, row in labels.TEXT.items():
            for language, value in row.items():
                self.assertTrue(value and value.strip(), "%s@%s is blank" % (key, language))

    def test_every_language_keeps_the_placeholders_of_the_default(self):
        pattern = re.compile(r"\{(\w+)\}")
        for key, row in labels.TEXT.items():
            default = set(pattern.findall(row[labels.DEFAULT_LANGUAGE]))
            for language, value in row.items():
                self.assertEqual(set(pattern.findall(value)), default,
                                 "%s@%s fills a different set of placeholders" % (key, language))

    def test_every_key_is_unique_by_construction_and_named_the_same_way(self):
        for key in labels.TEXT:
            self.assertRegex(key, r"^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$", "key %r" % key)

    def test_the_arabic_map_is_the_default_language_of_the_catalog(self):
        self.assertEqual(labels.LABELS, {key: row["ar"] for key, row in labels.TEXT.items()})


class TheFallbackIsAGuardNotACrutch(unittest.TestCase):
    """A missing key falls to English and is logged; it never renders as nothing."""

    def setUp(self):
        labels._MISSING_SEEN.clear()
        self.addCleanup(labels._MISSING_SEEN.clear)

    def test_a_key_missing_from_a_language_falls_back_to_english_and_is_logged(self):
        row = labels.TEXT["common.assumed"]
        saved = dict(row)
        try:
            del row["fr"]
            log = io.StringIO()
            with contextlib.redirect_stderr(log):
                text = labels.text("common.assumed", "fr")
            self.assertEqual(text, saved["en"])
            self.assertIn("common.assumed", log.getvalue())
            self.assertIn("fr", log.getvalue())
        finally:
            row.update(saved)

    def test_the_log_names_the_gap_once_per_key_and_language(self):
        row = labels.TEXT["stat.infl"]
        saved = dict(row)
        try:
            del row["es"]
            log = io.StringIO()
            with contextlib.redirect_stderr(log):
                for _ in range(5):
                    labels.text("stat.infl", "es")
            self.assertEqual(log.getvalue().count("stat.infl"), 1, log.getvalue())
        finally:
            row.update(saved)

    def test_a_key_missing_everywhere_comes_back_as_the_key_and_never_empty(self):
        row = {"ar": "x", "fr": "z", "es": "w", "ru": "v"}
        labels.TEXT["test.row_only_in_the_default"] = row
        try:
            log = io.StringIO()
            with contextlib.redirect_stderr(log):
                text = labels.text("test.row_only_in_the_default", "zh")
            self.assertEqual(text, "test.row_only_in_the_default")
            self.assertTrue(text, "a missing key must never be an empty string")
            self.assertIn("test.row_only_in_the_default", log.getvalue())
        finally:
            labels.TEXT.pop("test.row_only_in_the_default", None)

    def test_an_unknown_key_is_logged_and_comes_back_as_the_key(self):
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            text = labels.text("no.such.key", "en")
        self.assertEqual(text, "no.such.key")
        self.assertIn("no.such.key", log.getvalue())


class NoTextOutsideTheCatalog(unittest.TestCase):
    """Nothing in the view holds a sentence: the words come from the payload by key."""

    def test_no_script_carries_text_of_its_own(self):
        for name in SCRIPTS:
            text = script(name)
            found = re.findall(r"[\u0600-\u06FF]+", text)
            self.assertEqual(found, [], "%s holds text outside the catalog: %s" % (name, found[:5]))

    def test_every_key_the_view_asks_for_exists(self):
        used = keys_used_in_view()
        self.assertTrue(used, "the view asks for no keys at all")
        unknown = sorted(used - set(labels.TEXT))
        self.assertEqual(unknown, [], "the view asks for keys the catalog does not hold: %s" % unknown)

    def test_the_keys_the_view_completes_at_run_time_exist(self):
        for language in labels.LANGUAGES:
            self.assertIn("language.%s" % language, labels.TEXT)
        for component in derive.COMPONENTS:
            self.assertIn("layer.%s" % component, labels.TEXT)
        self.assertIn("label('language.'", script("panel.js"))

    def test_the_view_never_writes_a_country_name_down(self):
        for name in ("panel.js", "map.js"):
            text = script(name)
            self.assertNotIn("name_ar", text, "%s reads the catalogue's Arabic name" % name)
            self.assertNotIn("name_en", text, "%s reads the catalogue's English name" % name)
            self.assertIn("regionName(", text, "%s does not ask the browser for a country name" % name)
        self.assertIn("Intl.DisplayNames", script("i18n.js"))

    def test_the_code_table_is_codes_and_no_names(self):
        with open(CODE_TABLE, encoding="utf-8") as f:
            table = json.load(f)
        for alpha3, alpha2 in table.items():
            self.assertRegex(alpha3, r"^[A-Z]{3}$")
            self.assertRegex(alpha2, r"^[A-Z]{2}$")
        with open(CATALOGUE, encoding="utf-8") as f:
            import csv
            codes = {row["code"] for row in csv.DictReader(f)}
        self.assertEqual(set(table), codes, "the code table and the catalogue name different countries")
        self.assertEqual(len(set(table.values())), len(table), "two countries share one alpha-2 code")

    def test_the_view_formats_numbers_in_the_readers_language(self):
        text = script("i18n.js")
        self.assertIn("Intl.NumberFormat", text)
        self.assertNotIn("toLocaleString('en-US'", text)
        for name in ("panel.js", "map.js"):
            self.assertNotIn("toLocaleString(", script(name), "%s formats a number by hand" % name)

    def test_switching_the_language_switches_the_direction(self):
        text = script("i18n.js")
        self.assertIn("document.documentElement", text)
        self.assertIn("'dir'", text)
        self.assertIn("'rtl'", text)
        self.assertIn("'ltr'", text)

    def test_the_choice_is_remembered_between_reloads(self):
        text = script("i18n.js")
        self.assertIn("localStorage", text)
        self.assertIn("setItem", text)
        self.assertIn("getItem", text)

    def test_the_notice_on_a_broken_page_comes_from_the_catalog(self):
        expected = labels.text("page.panel_missing", labels.DEFAULT_LANGUAGE).format(tag="&lt;/body&gt;")
        self.assertIn(expected, play_game.PANEL_MISSING_NOTICE)


class ThePayload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = play_game.layers_state()["i18n"]

    def test_the_payload_carries_all_six_and_says_which_are_rtl(self):
        self.assertEqual(self.data["languages"], list(labels.LANGUAGES))
        self.assertEqual(self.data["default"], "ar")
        self.assertEqual(self.data["fallback"], "en")
        self.assertEqual(self.data["rtl"], ["ar"])

    def test_every_language_in_the_payload_holds_every_key(self):
        for language in labels.LANGUAGES:
            self.assertEqual(sorted(self.data["catalog"][language]), sorted(labels.TEXT), language)
            for key, value in self.data["catalog"][language].items():
                self.assertTrue(value, "%s@%s reached the view empty" % (key, language))

    def test_the_route_serves_the_same_payload_as_the_layers_route(self):
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer
        server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/api/i18n" % port, timeout=10) as r:
                served = json.loads(r.read().decode("utf-8"))
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(served, self.data)

    def test_the_seven_layers_carry_a_key_that_exists(self):
        for component in play_game.layers_state()["components"]:
            self.assertIn(component["label_key"], labels.TEXT, component["key"])
            self.assertEqual(component["label_key"], "layer.%s" % component["key"])
        self.assertEqual([c["key"] for c in play_game.layers_state()["components"]],
                         list(derive.COMPONENTS))

    def test_the_payload_still_carries_no_underground_word(self):
        """The translation payload is not a way round the answer key."""
        stored = play_game.world_record()["world"]["underground"]["terms"]
        dumped = json.dumps(self.data, ensure_ascii=False)
        for term in stored:
            self.assertNotIn(term["word"], dumped, "a term's form reached the catalog payload")
        self.assertNotIn("symbol_salt", dumped)


if __name__ == "__main__":
    unittest.main()
