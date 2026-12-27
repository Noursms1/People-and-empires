"""The slice shows the engine's output, and one press is exactly one month.

Both claims are held by comparison, not by assertion:
  every line on the screen carries the value tick.summary() or tick.state_hash() returns
  for the same world, and the text written beside it is that value formatted once;
  one tick advances the world by exactly one, and a second world stepped once gives
  the same lines, so the screen is the engine and not a story about it.
"""
import copy
import json
import os
import re
import sys
import threading
import unittest
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import tick  # noqa: E402
from preview import slice as slice_mod  # noqa: E402
from preview import slice_server  # noqa: E402

F = slice_mod.coefficients()
PAGE = os.path.join(ROOT, "preview", "slice.html")


def fresh(record):
    return slice_mod.build(record, F)


def expected_values(world):
    """The same numbers, read straight from the engine by the test."""
    s = tick.summary(world, F)
    cov = s["satisfaction_coverage"]
    return {
        "month": world["world"]["tick"],
        "states": len(world["countries"]),
        "digest": tick.state_hash(world),
        "pop_bn": s["pop_bn"],
        "gdp_tn": s["gdp_tn"],
        "sat_mean": s["sat_mean"],
        "crisis": s["crisis"],
        "unknown_sat": s["unknown_sat"],
        "known_mean": cov["known_mean"],
        "assumed_mean": cov["assumed_mean"],
        "missing_mean": cov["missing_mean"],
        "resting_on_an_assumption": cov["resting_on_an_assumption"],
        "partial_known": cov["partial_known"],
        "full_known": cov["full_known"],
    }


class TheScreenIsTheEngine(unittest.TestCase):
    def setUp(self):
        self.record = slice_mod.load_record()
        self.world = fresh(self.record)

    def test_every_line_carries_an_engine_value_and_its_own_text(self):
        payload = slice_mod.payload(self.world, F, self.record)
        expected = expected_values(self.world)
        self.assertEqual([line["key"] for line in payload["lines"]], list(expected))
        for line in payload["lines"]:
            self.assertEqual(line["value"], expected[line["key"]], line["key"])
            self.assertEqual(line["text"], slice_mod.text_of(expected[line["key"]]), line["key"])
        self.assertEqual(payload["month"], expected["month"])
        self.assertEqual(payload["states"], expected["states"])
        self.assertEqual(payload["digest"], expected["digest"])

    def test_one_tick_advances_exactly_one_month(self):
        before, after = slice_mod.advance(self.world, F, self.record)
        self.assertEqual(after["month"], before["month"] + 1)
        self.assertEqual(self.world["world"]["tick"], before["month"] + 1)
        self.assertEqual(after["states"], before["states"])
        self.assertNotEqual(after["digest"], before["digest"])

    def test_a_second_world_stepped_once_shows_the_same_lines(self):
        slice_mod.advance(self.world, F, self.record)
        other = fresh(slice_mod.load_record())
        tick.step(other, 1)
        self.assertEqual(slice_mod.payload(self.world, F, self.record)["lines"],
                         slice_mod.payload(other, F, self.record)["lines"])

    def test_the_world_is_the_records_and_the_record_says_dummy(self):
        payload = slice_mod.payload(self.world, F, self.record)
        self.assertTrue(payload["dummy"])
        self.assertEqual(payload["label"], self.record["world"]["label"])
        self.assertIn("DUMMY", payload["label"])
        self.assertEqual(payload["values_version"], self.record["world"]["values"]["version"])

    def test_the_page_holds_no_number_of_its_own(self):
        with open(PAGE, encoding="utf-8") as handle:
            html = handle.read()
        body = re.sub(r"<style.*?</style>", "", html, flags=re.S)
        body = re.sub(r"<[^>]*>", " ", body)          # tag names such as h1 are markup, not values
        self.assertEqual(re.findall(r"[0-9\u0660-\u0669]", body), [],
                         "the page carries a digit of its own, so a value could be typed rather than read")


class ThePathIsTheEnginesMonths(unittest.TestCase):
    """Thirteen points: month 0 as the baseline, then one per tick, each the summary of that month."""

    def setUp(self):
        self.record = slice_mod.load_record()
        self.result = slice_mod.run(self.record, F)
        self.path = self.result["path"]

    def test_the_months_run_from_zero_to_twelve_in_order(self):
        self.assertEqual([point["month"] for point in self.path["points"]], list(range(13)))
        self.assertEqual(self.path["first_month"], 0)
        self.assertEqual(self.path["last_month"], 12)
        self.assertTrue(self.result["session_only"])
        self.assertEqual([column["key"] for column in self.path["columns"]], list(slice_mod.INDICATORS))

    def test_every_point_is_what_summary_returns_at_that_month(self):
        world = fresh(self.record)                      # stepped here, by the test, month by month
        for point in self.path["points"]:
            self.assertEqual(world["world"]["tick"], point["month"])
            summary = tick.summary(world, F)
            self.assertEqual([cell["key"] for cell in point["cells"]], list(slice_mod.INDICATORS))
            for cell in point["cells"]:
                self.assertEqual(cell["value"], summary[cell["key"]], (point["month"], cell["key"]))
                self.assertEqual(cell["text"], slice_mod.text_of(summary[cell["key"]]),
                                 (point["month"], cell["key"]))
            if point["month"] != 12:
                tick.step(world, world["world"]["tick"] + 1)

    def test_a_second_call_starts_from_month_zero_again(self):
        again = slice_mod.run(self.record, F)["path"]
        self.assertEqual(self.path["points"], again["points"])
        self.assertEqual(again["points"][0]["month"], 0)


class TheTwoCountries(unittest.TestCase):
    """Egypt, and the first light-tier country in catalogue order, at months 0, 1 and 12."""

    def setUp(self):
        self.record = slice_mod.load_record()
        self.result = slice_mod.run(self.record, F)
        self.codes = [c["code"] for c in self.record["countries"]]

    def test_the_primary_is_egypt_and_the_other_is_the_first_light_code(self):
        self.assertEqual([country["code"] for country in self.result["countries"]],
                         [slice_mod.PRIMARY, self.codes[slice_mod.full_seat_count()]])
        primary, comparison = self.result["countries"]
        self.assertEqual(primary["tier"], "full")
        self.assertEqual(comparison["tier"], "light")
        self.assertIsNone(primary["tier_note"])
        self.assertIn("tick.py:165-168", comparison["tier_note"])
        self.assertEqual(primary["months"], [0, 1, 12])

    def test_every_key_is_one_of_the_fifteen_and_carries_the_engines_value(self):
        world = fresh(self.record)                       # the test steps its own world
        states = {}
        for month in (0, 1, 12):
            while world["world"]["tick"] < month:
                tick.step(world, world["world"]["tick"] + 1)
            states[month] = copy.deepcopy(tick.state(world)["countries"])
        for country in self.result["countries"]:
            code = country["code"]
            self.assertEqual([row["key"] for row in country["rows"]], list(tick.STATE_KEYS))
            self.assertEqual(len(country["rows"]), 15)
            for row in country["rows"]:
                key = row["key"]
                first = states[0][code][key]
                second = states[1][code][key]
                last = states[12][code][key]
                self.assertEqual(row["texts"], [slice_mod.display_text(key, first),
                                                slice_mod.display_text(key, second),
                                                slice_mod.display_text(key, last)], (code, key))
                self.assertEqual(row["moved_first_step"], second != first, (code, key))
                self.assertEqual(row["moved_to_last"], last != first, (code, key))

    def test_the_light_country_holds_income_per_head_while_egypt_moves(self):
        primary, comparison = self.result["countries"]
        light_gdppc = next(row for row in comparison["rows"] if row["key"] == "gdppc")
        self.assertEqual(len(set(light_gdppc["texts"])), 1)
        self.assertFalse(light_gdppc["moved_to_last"])
        egypt_gdppc = next(row for row in primary["rows"] if row["key"] == "gdppc")
        self.assertTrue(egypt_gdppc["moved_to_last"])

    def test_a_key_that_cannot_move_carries_its_reason(self):
        for country in self.result["countries"]:
            held = country["held"]
            for key in ("legit", "stab", "opp"):
                self.assertIn(key, held, (country["code"], key))
                self.assertIn("tick.py:", held[key])
        self.assertIn("صفر قراءات", self.result["world_note"])
        self.assertIn(str(len(self.codes)), self.result["world_note"])


class TheEndpointsRunTheEngine(unittest.TestCase):
    def setUp(self):
        self.httpd = slice_server.make_server(0, slice_mod.load_record())
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def get(self, path):
        with urllib.request.urlopen("http://127.0.0.1:%d%s" % (self.port, path)) as response:
            return response.read().decode("utf-8")

    def test_one_press_moves_the_world_one_month(self):
        first = json.loads(self.get("/state"))
        request = urllib.request.Request("http://127.0.0.1:%d/tick" % self.port, method="POST")
        with urllib.request.urlopen(request) as response:
            result = json.loads(response.read().decode("utf-8"))
        self.assertEqual(result["before"]["month"], first["month"])
        self.assertEqual(result["after"]["month"], first["month"] + 1)
        now = json.loads(self.get("/state"))
        self.assertEqual(now["month"], first["month"] + 1)
        self.assertEqual(now["digest"], result["after"]["digest"])
        self.assertEqual([line["key"] for line in now["lines"]],
                         [line["key"] for line in result["after"]["lines"]])

    def test_the_page_is_served_and_the_button_is_there(self):
        html = self.get("/")
        self.assertIn("شغّل الاتناشر شهر", html)
        self.assertIn("/path", html)
        self.assertIn("في الذاكرة بس", html)
        self.assertIn("بيرجع لصفر", html)

    def test_the_path_endpoint_returns_the_same_thirteen_points_every_time(self):
        request = urllib.request.Request("http://127.0.0.1:%d/path" % self.port, method="POST")
        with urllib.request.urlopen(request) as response:
            first = json.loads(response.read().decode("utf-8"))
        with urllib.request.urlopen(request) as response:
            second = json.loads(response.read().decode("utf-8"))
        self.assertEqual([point["month"] for point in first["path"]["points"]], list(range(13)))
        self.assertEqual(first["path"]["points"], second["path"]["points"])
        self.assertTrue(first["session_only"])
        self.assertEqual([country["code"] for country in first["countries"]],
                         [country["code"] for country in second["countries"]])
        self.assertEqual(first["countries"], second["countries"])


if __name__ == "__main__":
    unittest.main()
