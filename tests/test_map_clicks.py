"""A click on a country selects that country, at both widths.

The SVG keeps a 1920x960 viewBox under the default "meet" fit, and the map area is now
sized from the bars around it, so the drawn map is letterboxed at most widths. The click
handler has to pass through that letterbox and through the current zoom: without it a
click near an edge selects a country the player is not pointing at.
"""
import os
import shutil
import threading
import unittest
from http.server import ThreadingHTTPServer

import play_game
from tests import engine_fixture
from tests import cdp

CLICK = """
(() => {
  const svg = document.querySelector('#svgmap');
  if (!svg) return 'no svg';
  const r = svg.getBoundingClientRect();
  const base = Math.min(r.width / 1920, r.height / 960);
  const ox = (r.width - base * 1920) / 2, oy = (r.height - base * 960) / 2;
  const Z = window.__Z || {scale: 1, x: 0, y: 0};
  const [lat, lon] = CENTROIDS['%s'];
  const x = (lon + 180) / 360 * 1920, y = (90 - lat) / 180 * 960;
  const cx = r.left + ox + (Z.x + x * Z.scale) * base;
  const cy = r.top + oy + (Z.y + y * Z.scale) * base;
  for (const type of ['mousedown', 'mouseup']) {
    svg.dispatchEvent(new MouseEvent(type, {clientX: cx, clientY: cy, bubbles: true}));
  }
  const head = document.querySelector('#pe-body .pe-h');
  return {letterbox: Math.round(ox) + ',' + Math.round(oy), head: head ? head.textContent.trim() : ''};
})()
"""


class AClickSelectsWhatWasClicked(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not cdp.chrome_binary():
            raise unittest.SkipTest("no headless Chrome on this machine")
        engine_fixture.fresh()          # a database of its own: never the player's save
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def click(self, code, width, height):
        with cdp.Chrome(width=width, height=height) as browser:
            browser.open("http://127.0.0.1:%d/" % self.port, wait=2.0)
            browser.wait_for("!!document.querySelector('#svgmap')", timeout=30)
            return browser.eval(CLICK % code)

    def check(self, code, width, height):
        out = self.click(code, width, height)
        self.assertIsInstance(out, dict, out)
        # The card opens on the player's country by default, so a country other than the
        # player proves the click decided the selection rather than the default.
        self.assertNotEqual(code, play_game.GAME["player"])
        self.assertIn(code, out["head"], "%s click landed on: %s" % (code, out))

    def test_a_click_selects_what_was_clicked_at_900(self):
        self.check("SAU", 900, 900)
        self.check("DZA", 900, 900)

    def test_a_click_selects_what_was_clicked_at_390(self):
        self.check("SAU", 390, 844)
        self.check("DZA", 390, 844)


if __name__ == "__main__":
    unittest.main()
