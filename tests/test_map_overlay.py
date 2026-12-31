"""The filled map overlay and its seven life layers.

The shipped map page stays untouched; the server attaches both overlay scripts
at serve time. The seven layers come from the equations the engine runs, and an
unmeasured component stays None so the UI can say "not measured" instead of 0.
"""
import csv
import json
import os
import shutil
import subprocess
import threading
import unittest
from http.server import ThreadingHTTPServer

import play_game
from engine import derive, importer, labels, values
from tests import engine_fixture

try:                                    # the DevTools channel lives beside these tests
    from cdp import Chrome
except ImportError:                     # pragma: no cover - depends on how tests are run
    from tests.cdp import Chrome

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOGUE = os.path.join(ROOT, "data", "catalogue.csv")
BORDERS = os.path.join(ROOT, "play", "borders.json")
MAP_JS = os.path.join(ROOT, "play", "map.js")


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


def play_game_source():
    return open(os.path.join(os.path.dirname(play_game.__file__), "play_game.py"), encoding="utf-8").read()


class SevenLifeLayers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = engine_fixture.fresh()
        cls.data = engine_fixture.served(play_game.layers_state)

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

    def test_pse_has_all_seven_layers_and_missing_stays_none(self):
        pse = self.data["countries"]["PSE"]
        self.assertEqual(set(pse["parts"]), set(derive.COMPONENTS))
        self.assertIn("freedoms", pse["missing"])
        self.assertIsNone(pse["parts"]["freedoms"])
        self.assertEqual(pse["coverage"], 60.0)

    def test_dummy_world_is_declared_in_state_and_overlay(self):
        state = engine_fixture.served(play_game.game_state)
        self.assertTrue(state["dummy"])
        self.assertIn("DUMMY", state["world_label"])
        panel = open(os.path.join(play_game.PLAY_DIR, "panel.js"), encoding="utf-8").read()
        mapjs = open(os.path.join(play_game.PLAY_DIR, "map.js"), encoding="utf-8").read()
        self.assertIn("pe-dummy", panel)
        self.assertIn("STATE.dummy", panel)
        self.assertIn("STATE?.dummy", mapjs)
        self.assertIn("url(#pe-unknown)", mapjs)

    def test_the_dummy_banner_is_fail_closed(self):
        # Doubt must read as dummy, never as measured: the banner is visible in
        # the markup and only a state that says dummy === false hides it.
        panel = open(os.path.join(play_game.PLAY_DIR, "panel.js"), encoding="utf-8").read()
        mapjs = open(os.path.join(play_game.PLAY_DIR, "map.js"), encoding="utf-8").read()
        self.assertIn('class="pe-dummy" id="pe-dummy">', panel)
        self.assertNotIn('id="pe-dummy" hidden', panel)
        self.assertIn("dummyEl.hidden = STATE.dummy === false", panel)
        self.assertNotIn("dummyEl.hidden = !STATE.dummy", panel)
        self.assertIn("(STATE?.dummy !== false)", mapjs)
        self.assertIn('"DUMMY - not a real world, no real readings"', play_game_source())


class SurfaceAndSubsurface(unittest.TestCase):
    """The owner's decision of 29 Dec 2026: 194 surface states + 1 subsurface entity.

    ISR is a subsurface entity. It has no surface polygon and no country colour, it is
    not one of the seven satisfaction components, and it appears only in the underground
    layer, which is off until it is toggled on.
    """

    @classmethod
    def setUpClass(cls):
        cls.directory = engine_fixture.fresh()
        cls.data = engine_fixture.served(play_game.layers_state)
        with open(CATALOGUE, encoding="utf-8") as f:
            cls.rows = list(csv.DictReader(f))
        cls.declared = values.resolve()["values"]["world"]
        cls.codes = {r["code"] for r in cls.rows}

    def test_the_declaration_is_the_file_counted_row_by_row(self):
        counted = importer.entity_counts(self.rows)
        self.assertEqual(len(self.rows), self.declared["catalogue"])
        self.assertEqual(counted["state"], self.declared["catalogue_surface"])
        self.assertEqual(counted["subsurface"], self.declared["catalogue_subsurface"])
        self.assertEqual(counted, {"state": 194, "subsurface": 1})

    def test_the_world_and_the_api_carry_the_same_split(self):
        self.assertEqual(self.data["entity_counts"], {"state": 194, "subsurface": 1, "total": 195})
        self.assertEqual((self.data["surface_count"], self.data["subsurface_count"]), (194, 1))
        self.assertEqual(self.data["subsurface_codes"], ["ISR"])
        self.assertEqual(len(self.data["countries"]), 195)
        self.assertEqual(self.data["countries"]["ISR"]["entity"], "subsurface")

    def test_the_surface_path_is_239_and_it_decomposes(self):
        with open(BORDERS, encoding="utf-8") as f:
            rings = json.load(f)
        codes = self.data["surface_border_codes"]
        self.assertEqual(len(rings), 240)
        self.assertEqual(len(codes), 239)
        states = [c for c in codes if c in self.codes]
        outside = [c for c in codes if c not in self.codes]
        self.assertEqual(len(states), 194)     # surface states
        self.assertEqual(len(outside), 45)     # regions outside the catalogue
        self.assertEqual(len(states) + len(outside), 239)

    def test_isr_is_not_on_any_surface_path(self):
        self.assertNotIn("ISR", self.data["surface_border_codes"])
        self.assertNotIn("ISR", self.data["surface_codes"])
        self.assertIn("PSE", self.data["surface_codes"])
        self.assertIn("PSE", self.data["surface_border_codes"])
        # the surface layer is drawn from the server's list, not from every ring in the file
        script = open(MAP_JS, encoding="utf-8").read()
        self.assertIn("function surfaceBorderCodes()", script)
        self.assertIn("for (const code of surfaceBorderCodes())", script)

    def test_the_stack_sits_at_the_footprints_area_centre_and_not_under_a_neighbour(self):
        """The anchor is the centre of the shape, measured on the ring the map draws.

        The owner asked for the centre that lands inside the entity's footprint and away
        from the neighbouring label. The ring is two lobes with a corridor between them, so
        no point on that corridor's line is inside it; of the two candidates the area centre
        is the one farther from the surface counterpart's label, and the box centre is not a
        centre of the shape at all.
        """
        entity = self.data["underground"]["entities"]["ISR"]
        anchor = entity["anchor"]
        footprint = entity["footprint"]
        ring = play_game.ring_points(play_game.borders()["ISR"])
        a2 = cx = cy = 0.0
        for i in range(len(ring)):
            x0, y0 = ring[i]
            x1, y1 = ring[(i + 1) % len(ring)]
            cross = x0 * y1 - x1 * y0
            a2 += cross
            cx += (x0 + x1) * cross
            cy += (y0 + y1) * cross
        self.assertEqual((anchor["x"], anchor["y"]),
                         (round(cx / (3 * a2), 2), round(cy / (3 * a2), 2)))
        box_centre = (round((footprint["x0"] + footprint["x1"]) / 2, 2),
                      round((footprint["y0"] + footprint["y1"]) / 2, 2))
        self.assertNotEqual((anchor["x"], anchor["y"]), box_centre,
                            "the centre of the box is not the centre of the footprint")
        self.assertLess(anchor["y"], footprint["y1"], "the stack is still anchored at the bottom edge")
        self.assertIn("area-weighted centroid", anchor["kind"])
        self.assertIn("not a geographic measurement", anchor["kind"])
        # the centre of this footprint falls outside the region's own outline, so the
        # payload says so and the view has a line to draw back to the region
        self.assertFalse(anchor["inside_ring"])
        self.assertTrue(anchor["connector"])
        self.assertIsNotNone(anchor["polygon_centre"])
        script = open(MAP_JS, encoding="utf-8").read()
        self.assertIn("pe-under-connector", script)

    def test_isr_is_in_the_underground_layer_at_negative_depth(self):
        u = self.data["underground"]
        self.assertEqual(u["key"], "underground")
        self.assertFalse(u["visible_by_default"])
        self.assertFalse(u["is_satisfaction_layer"])
        self.assertIn("not a measurement", u["depth_unit"])
        isr = u["entities"]["ISR"]
        self.assertTrue(isr["cubes"])
        self.assertTrue(all(c["depth"] < 0 for c in isr["cubes"]))
        self.assertEqual(len(isr["cubes"]), isr["grid"]["cols"] * isr["grid"]["depth_levels"])
        self.assertIn("display only", isr["grid"]["why"])
        self.assertIn("borders.json", isr["footprint"]["kind"])
        self.assertLess(isr["footprint"]["x0"], isr["footprint"]["x1"])
        self.assertLess(isr["footprint"]["y0"], isr["footprint"]["y1"])

    def test_the_underground_layer_is_not_one_of_the_seven(self):
        comps = self.data["components"]
        self.assertEqual([c["key"] for c in comps], list(derive.COMPONENTS))
        self.assertEqual(len(comps), 7)
        self.assertAlmostEqual(sum(c["weight"] for c in comps), 1.0, places=9)
        self.assertNotIn(self.data["underground"]["key"], [c["key"] for c in comps])

    def test_services_is_missing_for_the_subsurface_entity(self):
        isr = self.data["countries"]["ISR"]
        self.assertIn("services", isr["missing"])
        self.assertIsNone(isr["parts"]["services"])
        self.assertNotIn("services", isr["assumed"])

    def test_isr_coverage_stays_42_on_readings_and_the_arithmetic_adds_up(self):
        isr = self.data["countries"]["ISR"]
        w = derive.weights(play_game.GAME["formulas"])
        self.assertEqual(isr["coverage"], 42.0)
        self.assertEqual(round(100 * (w["food"] + w["corruption"] + w["tax"]), 1), 42.0)
        self.assertEqual(isr["assumed_weight"], 0.0)
        self.assertEqual(isr["missing_weight"], 58.0)
        self.assertEqual(
            round(100 * (w["jobs"] + w["security"] + w["services"] + w["freedoms"]), 1), 58.0)

    def test_the_surface_states_keep_their_numbers(self):
        pse = self.data["countries"]["PSE"]
        self.assertEqual(pse["entity"], "state")
        self.assertEqual(pse["coverage"], 60.0)
        self.assertEqual(pse["missing"], ["freedoms", "security", "services"])
        self.assertEqual(self.data["countries"]["EGY"]["coverage"], 50.0)


def isr_catalogue_name_ar():
    """The Arabic name the catalogue carries for ISR, which the map must not draw."""
    import csv
    path = os.path.join(os.path.dirname(play_game.__file__), "data", "catalogue.csv")
    with open(path, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["code"] == "ISR":
                return row["name_ar"]
    raise AssertionError("ISR is not in the catalogue")


class TheLayoutUnder560px(unittest.TestCase):
    """The legend folds to one line under 560px, and the zoom column is anchored from the bottom."""

    @classmethod
    def setUpClass(cls):
        cls.script = open(MAP_JS, encoding="utf-8").read()

    def test_the_legend_starts_folded_under_560px(self):
        self.assertIn("@media (max-width:560px)", self.script)
        self.assertIn("#pe-map-legend .pe-legend-toggle{display:inline-block}", self.script)
        self.assertIn("#pe-map-legend:not(.pe-open) .pe-legend-body{display:none}", self.script)
        # above 560 the toggle is hidden and the body always shows
        self.assertIn("#pe-map-legend .pe-legend-toggle{display:none;", self.script)
        self.assertIn("pe-legend-head", self.script)
        self.assertIn("pe-legend-body", self.script)

    def test_the_zoom_column_is_held_inside_the_map_area(self):
        """Both edges, so the column cannot leave the map at either end, and it stacks upwards."""
        zoom_rule = next(line for line in self.script.splitlines()
                         if line.strip().startswith("#pe-map-zoom{position:fixed"))
        self.assertIn("top:calc(var(--pe-top-h,46px) + var(--pe-layers-h,46px) + 8px)", zoom_rule)
        self.assertIn("bottom:calc(var(--pe-sheet-h,40px) + 8px)", zoom_rule)
        self.assertIn("justify-content:flex-end", zoom_rule)
        # under 560 the buttons shrink so four of them fit in the space between the bars
        self.assertIn("#pe-map-zoom button{width:30px;height:30px", self.script)
        self.assertIn("#pe-map-zoom{gap:4px}", self.script)

    def test_the_zoom_column_carries_four_buttons(self):
        self.assertEqual(self.script.count('data-zoom="'), 4)


class SurfacePathsInTheDOM(unittest.TestCase):
    """What the browser actually builds: 239 surface paths, and the underground layer closed.

    Skipped where there is no headless Chrome; the same numbers are locked without a
    browser in SurfaceAndSubsurface above.
    """

    @classmethod
    def setUpClass(cls):
        cls.chrome = (shutil.which("google-chrome") or shutil.which("chromium")
                      or shutil.which("chromium-browser"))
        if not cls.chrome:
            raise unittest.SkipTest("no headless Chrome on this machine")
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

    def dom(self, fragment="", width=900, height=900):
        url = "http://127.0.0.1:%d/%s" % (self.port, fragment)
        proc = subprocess.run(
            [self.chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
             "--window-size=%d,%d" % (width, height), "--virtual-time-budget=20000",
             "--user-data-dir=/tmp/pe-dom-%d" % os.getpid(), "--dump-dom", url],
            capture_output=True, text=True, timeout=120)
        return proc.stdout

    def test_the_dom_carries_239_surface_paths_and_no_surface_isr(self):
        dom = self.dom()
        self.assertEqual(dom.count('class="pe-country"'), 239)
        self.assertNotIn('class="pe-country" data-code="ISR"', dom)
        self.assertIn('class="pe-country" data-code="PSE"', dom)
        self.assertIn('id="pe-underground" style="display:none"', dom)
        self.assertIn('data-underground="1"', dom)

    def test_the_underground_layer_is_drawn_when_it_is_toggled_on(self):
        dom = self.dom("#underground")
        self.assertNotIn('id="pe-underground" style="display:none"', dom)
        self.assertIn('aria-pressed="true"', dom)
        self.assertIn('class="pe-under-entity" data-code="ISR"', dom)
        self.assertIn('class="pe-under-footprint" data-code="ISR"', dom)
        self.assertGreater(dom.count("pe-depth"), 0)
        # The subsurface entity gets its code and the layer label, never a region name:
        # a surface name would be a borrowed label for something undeciphered.
        self.assertIn('class="pe-ut"', dom)
        isr_name = isr_catalogue_name_ar()
        self.assertTrue(isr_name)
        self.assertNotIn(isr_name, dom, "a surface name was drawn for the subsurface entity")

    def test_under_560_the_legend_is_folded_and_the_zoom_still_shows_every_button(self):
        dom = self.dom("#underground", width=390, height=844)
        self.assertIn('class="pe-legend-head"', dom)
        self.assertIn("pe-legend-toggle", dom)
        self.assertNotIn('class="pe-map-legend pe-open"', dom)
        self.assertEqual(dom.count('data-zoom="'), 4)

    def test_the_drawn_symbols_stand_in_for_names_and_the_words_stay_out(self):
        dom = self.dom("#underground")
        terms = engine_fixture.served(play_game.layers_state)["underground"]["dictionary"]["terms"]
        self.assertEqual(dom.count('class="pe-symbol"'), len(terms))
        stored_words = [t["word"] for t in play_game.world_record()["world"]["underground"]["terms"]]
        for term in terms:
            self.assertIn(term["symbol"], dom, "the term's symbol is not drawn")
        for word in stored_words:
            self.assertNotIn(word, dom, "an undeciphered word reached the page")
        cov = engine_fixture.served(play_game.layers_state)["underground"]["dictionary"]["coverage"]
        self.assertIn("0.0 من 100 معروف (0 من %d)" % cov["terms"], dom)


class TheSubsurfaceRowInThePanel(unittest.TestCase):
    """The panel names the buried entity by its code and what it is, never by a region name.

    The card and the lists read the same label map the map reads, and the dictionary line
    carries the coverage the payload measures: 0.0 of 100 known, 0 of 3 terms.
    """

    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = "http://127.0.0.1:%d/" % cls.port
        cls.coverage = engine_fixture.served(play_game.layers_state)["underground"]["dictionary"]["coverage"]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def opened(self):
        browser = Chrome(900, 900)
        self.addCleanup(browser.close)
        browser.open(self.url)
        browser.wait_for("!!window.PE_LAYERS && !!window.peInspect")
        return browser

    def test_the_card_names_the_entity_by_its_code_and_its_dictionary(self):
        browser = self.opened()
        browser.eval("window.peInspect('ISR')")
        text = browser.eval("document.querySelector('#pe-body').innerText")
        self.assertIn(labels.LABELS["underground.entity"], text)
        self.assertIn("ISR", text)
        self.assertIn("قاموس %s: 0.0 من 100 معروف (%d من %d)" % (
            labels.LABELS["underground.layer"], self.coverage["deciphered"],
            self.coverage["terms"]), text)
        self.assertNotIn(isr_catalogue_name_ar(), text, "a surface name reached the entity's card")

    def test_the_country_list_shows_the_same_name_and_not_the_catalogue_one(self):
        browser = self.opened()
        browser.eval("document.querySelector('#pe-tabs button[data-tab=\"country\"]').click()")
        browser.eval("(() => { const s = document.querySelector('#pe-search');"
                     " s.value = 'ISR'; s.dispatchEvent(new Event('input', { bubbles: true })); })()")
        rows = browser.eval("document.querySelector('.pe-list').innerText")
        self.assertIn(labels.LABELS["underground.entity"], rows)
        self.assertIn("ISR", rows)
        self.assertNotIn(isr_catalogue_name_ar(), rows, "a surface name reached the list")



if __name__ == "__main__":
    unittest.main()
