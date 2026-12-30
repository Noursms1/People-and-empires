# -*- coding: utf-8 -*-
"""The real page, the real API, and what the settlements layer actually draws.

The page is the game's own page, served by the game's own handler, drawing the points it
gets from /api/settlements. At every zoom the three counts the layer reports — drawn,
hidden by zoom, outside the viewport — add up to the model's total, and the number of
markers in the DOM is the number it says it drew.
"""
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import play_game  # noqa: E402

try:                                    # the DevTools channel lives beside these tests
    from cdp import Chrome
except ImportError:                     # pragma: no cover - depends on how tests are run
    from tests.cdp import Chrome

MODEL = os.path.join(ROOT, "data", "settlements.json")
VIEWPORTS = ((390, 844), (900, 1000))
ZOOMS = (1.0, 2.5, 8.0)


def model():
    with open(MODEL, encoding="utf-8") as f:
        return json.load(f)


class TheApiCarriesTheModel(unittest.TestCase):
    def test_the_payload_is_one_point_per_settlement_with_its_zoom(self):
        payload = play_game.settlements_state()
        doc = model()
        self.assertEqual(len(payload["points"]), 1746, "1746 points, one per settlement")
        self.assertEqual(payload["counts"], doc["totals"])
        self.assertEqual(payload["zoom_rule"]["capital"], 1.0)
        self.assertEqual(payload["zoom_rule"]["city"], 2.5)
        self.assertEqual(payload["zoom_rule"]["village"], 8.0)
        self.assertEqual(payload["names"]["within_country_duplicates"], 0)
        self.assertTrue(payload["names"]["generated"])
        self.assertIsNone(payload["subsurface"]["capital"])
        levels = {}
        for point in payload["points"]:
            levels[point["level"]] = levels.get(point["level"], 0) + 1
        self.assertEqual(levels, {"capital": 194, "city": 388, "village": 1164},
                         "194 capitals, 388 cities, 1164 villages")

    def test_the_page_carries_the_layer_and_the_model_is_not_in_the_page(self):
        html, attached = play_game.attach_panel(b"<html><body>x</body></html>")
        self.assertTrue(attached)
        self.assertIn(play_game.SETTLEMENTS_TAG, html)
        self.assertLess(html.index(play_game.MAP_TAG), html.index(play_game.SETTLEMENTS_TAG))
        self.assertLess(html.index(play_game.SETTLEMENTS_TAG), html.index(b"</body>"))
        script = open(os.path.join(play_game.PLAY_DIR, "settlements.js"), encoding="utf-8").read()
        self.assertIn("/api/settlements", script)
        self.assertNotIn("lang.word", script, "the page must not generate a name")


class TheLayerOnTheRealPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        server = getattr(cls, "server", None)
        if server is not None:
            server.shutdown()
            server.server_close()

    def open_page(self, width, height):
        browser = Chrome(width, height)
        browser.open("http://127.0.0.1:%d/" % self.port, wait=3)
        browser.wait_for("window.PE_SETTLEMENTS_META ? 1 : 0", timeout=30)
        browser.eval("(function(){var s=document.getElementById('pe-sheet');"
                     "if(s&&!s.classList.contains('pe-collapsed'))s.classList.add('pe-collapsed');"
                     "if(window.render)window.render();return 1;})()")
        return browser

    def test_every_zoom_counts_all_1746_settlements_once(self):
        shots = tempfile.mkdtemp(prefix="pe-settlements-")
        for width, height in VIEWPORTS:
            with self.open_page(width, height) as browser:
                for zoom in ZOOMS:
                    counts = browser.eval("window.peSetZoom(%s)" % zoom)
                    total = (counts["drawn"] + counts["hidden_by_zoom"]
                             + counts["outside_viewport"])
                    self.assertEqual(total, 1746,
                                     "%dx%d at zoom %s: drawn + hidden + outside = %d"
                                     % (width, height, zoom, total))
                    self.assertEqual(counts["total"], 1746)
                    markers = browser.eval("document.querySelectorAll('#pe-settlements circle').length")
                    self.assertEqual(markers, counts["drawn"],
                                     "%dx%d at zoom %s: %d markers drawn, %d reported"
                                     % (width, height, zoom, markers, counts["drawn"]))
                    path = os.path.join(shots, "page-%d-z%s.png" % (width, zoom))
                    browser.screenshot(path)
                    self.assertGreater(os.path.getsize(path), 10000,
                                       "the screenshot of the real page is empty")

    def test_the_world_zoom_draws_the_194_capitals_and_nothing_else(self):
        with self.open_page(900, 1000) as browser:
            counts = browser.eval("window.peSetZoom(1)")
            self.assertEqual(counts["drawn"], 194, "194 capitals drawn at zoom 1")
            self.assertEqual(counts["hidden_by_zoom"], 1552, "1552 city and village points hidden")
            self.assertEqual(counts["outside_viewport"], 0, "0 points outside the fitted world")
            self.assertEqual(counts["by_level"], {"capital": 194, "city": 0, "village": 0})

    def test_a_hidden_layer_stays_hidden_until_its_zoom(self):
        with self.open_page(900, 1000) as browser:
            at_world = browser.eval("window.peSetZoom(1)")
            at_city = browser.eval("window.peSetZoom(2.5)")
            at_village = browser.eval("window.peSetZoom(8)")
            self.assertEqual(at_world["by_level"]["village"], 0)
            self.assertEqual(at_city["by_level"]["village"], 0, "villages wait for zoom 8")
            self.assertGreater(at_city["by_level"]["city"], 0)
            self.assertGreater(at_village["by_level"]["village"], 0, "villages drawn at zoom 8")
            self.assertEqual(at_village["hidden_by_zoom"], 0, "nothing is hidden by zoom at 8")


if __name__ == "__main__":
    unittest.main()
