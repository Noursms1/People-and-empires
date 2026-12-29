"""The policy banner: shown while the state carries an error, and not dismissible.

These are source checks, not browser checks: the repo's runner is Python and the page
is one static file, so there is no DOM here to drive. What they hold is the shape of
the code that would run: the message reaches the page as text and never as markup, the
banner's visibility is decided by the state alone, and nothing on the page can hide it
while the error is still there. What they cannot hold is that a browser paints it;
that needs a browser.
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

PAGE = os.path.join(ROOT, "play", "index.html")
SERVER = os.path.join(ROOT, "play_game.py")


def page():
    with open(PAGE, encoding="utf-8-sig") as f:
        return f.read()


def function_body(text, name):
    """The body of `function name(...) { ... }`, matched by braces."""
    start = text.index("function %s(" % name)
    open_brace = text.index("{", start)
    depth = 0
    for i in range(open_brace, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace:i + 1]
    raise AssertionError("function %s is not closed" % name)


class PolicyBanner(unittest.TestCase):
    def test_the_page_reads_the_field_the_server_writes(self):
        """The name the page reads and the name the server sends are one name."""
        with open(SERVER, encoding="utf-8-sig") as f:
            server = f.read()
        self.assertIn('"policy_error": META_ERROR["message"]', server)
        self.assertIn("STATE.policy_error", page())

    def test_the_message_arrives_as_text_not_markup(self):
        body = function_body(page(), "showPolicyError")
        self.assertIn("banner.textContent = message", body)
        self.assertNotIn("innerHTML", body, "the error text must not be parsed as markup")
        self.assertNotIn("insertAdjacentHTML", body)

    def test_the_banner_stays_up_while_the_state_carries_the_error(self):
        text = page()
        body = function_body(text, "showPolicyError")
        # visibility follows the message and nothing else
        self.assertIn("banner.hidden = false", body)
        self.assertIn("banner.hidden = true", body)
        self.assertIn("if(!message)", body)
        # and every render asks the state again, so the banner cannot go stale
        render = function_body(text, "render")
        self.assertIn("showPolicyError(STATE.policy_error)", render)

    def test_there_is_no_way_to_dismiss_the_error(self):
        text = page()
        body = function_body(text, "showPolicyError")
        self.assertNotIn("addEventListener", body)
        self.assertNotIn("onclick", body)
        self.assertNotIn("remove()", body)
        self.assertNotIn("hidden = true", body.replace("if(!message){ banner.hidden = true", ""),
                         "the banner is hidden only when the state stops carrying the error")
        # the banner element holds text only: no control to click
        banner = re.search(r'<p id="policy-banner"[^>]*>(.*?)</p>', text, re.S)
        self.assertIsNotNone(banner, "the banner element is missing")
        self.assertNotIn("<button", banner.group(1))
        self.assertNotIn("role=\"button\"", banner.group(1))
        self.assertNotIn("<button", text)

    def test_the_banner_is_a_visible_alert(self):
        text = page()
        self.assertIn('role="alert"', text)
        self.assertIn("#policy-banner{", text)
        self.assertIn("#policy-banner[hidden]{display:none}", text)


if __name__ == "__main__":
    unittest.main()
