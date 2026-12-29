"""The six languages in the browser: direction, names, numbers, and a choice that stays.

The catalog tests in test_i18n.py lock the dictionary. These lock what the page does with
it: Arabic opens right to left, English left to right, a country's name is the browser's
own in the reader's language, a number is formatted in that language, no key is ever left
showing on the page, and the language chosen is the language the next visit opens in.

Skipped where there is no headless Chrome, like the other browser tests here.
"""
import json
import os
import shutil
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from engine import labels  # noqa: E402

try:                                    # the DevTools channel lives beside these tests
    from cdp import Chrome
except ImportError:                     # pragma: no cover - depends on how tests are run
    from tests.cdp import Chrome

# The direction each language is written in, from the catalog's own list.
RTL = set(labels.RTL_LANGUAGES)


class ThePageSpeaksTheLanguage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (shutil.which("google-chrome") or shutil.which("chromium")
                or shutil.which("chromium-browser")):
            raise unittest.SkipTest("no headless Chrome on this machine")
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = "http://127.0.0.1:%d/" % cls.port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def opened(self):
        browser = Chrome(900, 900)
        self.addCleanup(browser.close)
        browser.open(self.url)
        browser.wait_for("!!window.PE_I18N && window.PE_I18N.ready() && !!window.PE_LAYERS")
        return browser

    def test_the_page_opens_in_arabic_and_right_to_left(self):
        browser = self.opened()
        self.assertEqual(browser.eval("document.documentElement.lang"), "ar")
        self.assertEqual(browser.eval("document.documentElement.dir"), "rtl")
        self.assertEqual(browser.eval("document.title"), labels.text("ui.title", "ar"))
        self.assertEqual(browser.eval("window.PE_I18N.regionName('EGY')"), "مصر")
        self.assertIn(labels.text("panel.step_one", "ar"),
                      browser.eval("document.querySelector('#pe-top').innerText"))

    def test_every_language_sets_its_own_direction_and_leaves_no_key_on_the_page(self):
        browser = self.opened()
        keys = sorted(labels.TEXT)
        for language in labels.LANGUAGES:
            browser.eval("window.PE_I18N.setLang(%s)" % json.dumps(language))
            browser.wait_for("document.documentElement.lang === %s" % json.dumps(language))
            expected = "rtl" if language in RTL else "ltr"
            self.assertEqual(browser.eval("document.documentElement.dir"), expected,
                             "%s should be %s" % (language, expected))
            self.assertEqual(browser.eval("document.title"),
                             labels.text("ui.title", language), language)
            text = browser.eval("document.body.innerText")
            shown = [key for key in keys if key in text]
            self.assertEqual(shown, [], "%s shows raw keys: %s" % (language, shown[:5]))
            for selector in ("#pe-step1", "#pe-step12", "#pe-new", "#pe-toggle",
                             "#pe-tabs button[data-tab=\"player\"]"):
                self.assertTrue(browser.eval("document.querySelector(%s).textContent.trim()"
                                             % json.dumps(selector)),
                                "%s is empty in %s" % (selector, language))
            self.assertEqual(browser.eval("document.querySelector('#pe-lang').value"), language)

    def test_a_country_name_and_a_number_follow_the_language(self):
        browser = self.opened()
        self.assertEqual(browser.eval("window.PE_I18N.num(1234.5, 1)"), "1,234.5")
        browser.eval("window.PE_I18N.setLang('en')")
        browser.wait_for("document.documentElement.lang === 'en'")
        self.assertEqual(browser.eval("window.PE_I18N.regionName('EGY')"), "Egypt")
        self.assertEqual(browser.eval("window.PE_I18N.regionName('DEU')"), "Germany")
        self.assertEqual(browser.eval("window.PE_I18N.num(1234.5, 1)"), "1,234.5")
        browser.eval("window.PE_I18N.setLang('fr')")
        browser.wait_for("document.documentElement.lang === 'fr'")
        self.assertEqual(browser.eval("window.PE_I18N.regionName('EGY')"), "Égypte")
        french = browser.eval("window.PE_I18N.num(1234.5, 1)")
        self.assertTrue(french.endswith("234,5"), french)
        self.assertNotEqual(french, "1,234.5", "French grouped the number the English way")

    def test_the_subsurface_entity_keeps_its_code_and_its_label_in_every_language(self):
        browser = self.opened()
        for language in labels.LANGUAGES:
            browser.eval("window.PE_I18N.setLang(%s)" % json.dumps(language))
            browser.wait_for("document.documentElement.lang === %s" % json.dumps(language))
            browser.eval("window.peInspect('ISR')")
            text = browser.eval("document.querySelector('#pe-body').innerText")
            self.assertIn("ISR", text)
            self.assertIn(labels.text("underground.entity", language), text)
            self.assertNotIn("إسرائيل", text, "a surface name reached the buried entity in %s" % language)

    def test_an_unknown_key_comes_back_as_the_key_and_never_blank(self):
        browser = self.opened()
        self.assertEqual(browser.eval("window.PE_I18N.t('no.such.key')"), "no.such.key")
        self.assertEqual(browser.eval("window.PE_I18N.t('ui.title', {})"), labels.text("ui.title", "ar"))

    def test_the_language_chosen_is_the_one_the_next_visit_opens_in(self):
        browser = self.opened()
        browser.eval("window.PE_I18N.setLang('ru')")
        browser.wait_for("document.documentElement.lang === 'ru'")
        self.assertEqual(browser.eval("localStorage.getItem('pe.lang')"), "ru")
        browser.open(self.url)                       # a reload, same profile
        browser.wait_for("!!window.PE_I18N && window.PE_I18N.ready()")
        self.assertEqual(browser.eval("document.documentElement.lang"), "ru")
        self.assertEqual(browser.eval("document.documentElement.dir"), "ltr")
        self.assertEqual(browser.eval("window.PE_I18N.regionName('EGY')"), "Египет")
        self.assertEqual(browser.eval("document.querySelector('#pe-lang').value"), "ru")


if __name__ == "__main__":
    unittest.main()
