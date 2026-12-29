"""The filled map overlay and its seven life layers.

The shipped map page stays untouched; the server attaches both overlay scripts
at serve time. The seven layers come from the equations the engine runs, and an
unmeasured component stays None so the UI can say "not measured" instead of 0.
"""
import unittest

import play_game
from engine import derive


class AttachedScripts(unittest.TestCase):
    def test_map_script_follows_the_panel_script_before_body_close(self):
        html, attached = play_game.attach_panel(b"<html><body>x</body></html>")
        self.assertTrue(attached)
        self.assertIn(play_game.PANEL_TAG, html)
        self.assertIn(play_game.MAP_TAG, html)
        self.assertLess(html.index(play_game.PANEL_TAG), html.index(play_game.MAP_TAG))
        self.assertLess(html.index(play_game.MAP_TAG), html.index(b"</body>"))

    def test_attaching_twice_does_not_duplicate_either_script(self):
        once, _ = play_game.attach_panel(b"<body>x</body>")
        twice, attached = play_game.attach_panel(once)
        self.assertTrue(attached)
        self.assertEqual(twice.count(play_game.PANEL_TAG), 1)
        self.assertEqual(twice.count(play_game.MAP_TAG), 1)

    def test_a_page_without_body_keeps_only_the_visible_notice(self):
        html, attached = play_game.attach_panel(b"<html><p>x</p></html>")
        self.assertFalse(attached)
        self.assertNotIn(play_game.PANEL_TAG, html)
        self.assertNotIn(play_game.MAP_TAG, html)
        self.assertIn(play_game.PANEL_MISSING_NOTICE.encode("utf-8"), html)


class SevenLifeLayers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = play_game.layers_state()

    def test_seven_components_carry_the_values_file_weights(self):
        comps = self.data["components"]
        self.assertEqual([c["key"] for c in comps], list(derive.COMPONENTS))
        self.assertTrue(all(c["label"] for c in comps))
        self.assertAlmostEqual(sum(c["weight"] for c in comps), 1.0, places=9)
        f = play_game.GAME["formulas"]
        for c in comps:
            self.assertEqual(c["weight"], derive.weights(f)[c["key"]])

    def test_parts_come_from_the_engine_and_missing_stays_none(self):
        countries = self.data["countries"]
        self.assertEqual(len(countries), 195)
        egy = countries["EGY"]
        parts, score, _ = next(
            c.scores() for c in play_game.GAME["world"]["countries"] if c.code == "EGY"
        )
        self.assertEqual(egy["parts"], parts)
        self.assertEqual(egy["sat"], score)
        self.assertIsNone(egy["parts"]["security"])
        self.assertIsNone(egy["parts"]["tax"])
        self.assertIsNone(egy["parts"]["freedoms"])
        self.assertIn("services", egy["assumed"])
        self.assertTrue(any(v is None for row in countries.values() for v in row["parts"].values()))


if __name__ == "__main__":
    unittest.main()
