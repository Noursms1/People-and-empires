"""The control overlay is optional; the map is not.

A page that cannot carry the overlay is served anyway, with the panel's absence said
on the page and in the log. And the page the repository ships must stay able to carry
it: that is a test, so a future edit to play/index.html fails here rather than on a
phone at play time.
"""
import os
import unittest

import play_game

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP_PAGE = os.path.join(ROOT, "play", "index.html")


class ThePanelIsAttachedOrItsAbsenceIsVisible(unittest.TestCase):
    def test_the_shipped_map_page_can_carry_the_overlay(self):
        with open(MAP_PAGE, "rb") as handle:
            page = handle.read()
        self.assertIn(b"</body>", page, "play/index.html lost its </body>, so the overlay cannot attach")

    def test_a_page_with_a_body_gets_the_script_before_it(self):
        html, attached = play_game.attach_panel(b"<html><body>x</body></html>")
        self.assertTrue(attached)
        self.assertIn(play_game.PANEL_TAG, html)
        self.assertLess(html.index(play_game.PANEL_TAG), html.index(b"</body>"))

    def test_a_page_without_a_body_is_served_unchanged_with_a_visible_notice(self):
        original = b"<html><p>x</p></html>"
        html, attached = play_game.attach_panel(original)
        self.assertFalse(attached)
        self.assertNotIn(play_game.PANEL_TAG, html)
        self.assertIn(original[:-7], html)
        self.assertIn(play_game.PANEL_MISSING_NOTICE.encode("utf-8"), html)

    def test_a_page_with_neither_body_nor_html_still_gets_the_notice(self):
        html, attached = play_game.attach_panel(b"<p>x</p>")
        self.assertFalse(attached)
        self.assertNotIn(play_game.PANEL_TAG, html)
        self.assertIn(play_game.PANEL_MISSING_NOTICE.encode("utf-8"), html)

    def test_attaching_twice_does_not_duplicate_the_script(self):
        once, _ = play_game.attach_panel(b"<body>x</body>")
        twice, attached = play_game.attach_panel(once)
        self.assertTrue(attached)
        self.assertEqual(twice.count(play_game.PANEL_TAG), 1)

    def test_the_notice_does_not_carry_a_literal_closing_body_tag(self):
        self.assertNotIn("</body>", play_game.PANEL_MISSING_NOTICE)


if __name__ == "__main__":
    unittest.main()
