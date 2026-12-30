# -*- coding: utf-8 -*-
"""The recorded performance numbers: on what machine, in what browser, how many times.

A number without its machine is a claim. The file records the platform, the browser, the
repetitions and the note that this is a local measurement, and every scenario's three
counts add up to the model's total at that zoom.
"""
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERF = os.path.join(ROOT, "data", "settlements-perf.json")


class TheNumbersCarryTheirMachine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PERF, encoding="utf-8") as f:
            cls.doc = json.load(f)

    def test_the_machine_the_browser_and_the_repetitions_are_recorded(self):
        device = self.doc["device"]
        self.assertTrue(device["platform"], "no platform recorded")
        self.assertTrue(device["machine"], "no machine recorded")
        self.assertTrue(device["python"], "no interpreter recorded")
        browser = self.doc["browser"]
        self.assertTrue(browser and browser.get("product"), "no browser recorded")
        self.assertTrue(browser.get("user_agent"), "no browser user agent recorded")
        self.assertGreaterEqual(self.doc["reps_per_scenario"], 3,
                                "fewer than 3 repetitions is not a measurement")
        self.assertEqual(len(self.doc["scenarios"]),
                         6, "6 scenarios: 2 viewports x 3 zooms")
        for row in self.doc["scenarios"]:
            self.assertEqual(len(row["ms"]), self.doc["reps_per_scenario"])

    def test_it_says_what_the_numbers_are_and_what_they_are_not(self):
        note = self.doc["note"]
        self.assertIn("قياس محلي", self.doc["what"])
        self.assertIn("مش وعد أداء عام", self.doc["what"])
        self.assertIn("مش زمن الطلاء", note)
        self.assertIn("عبر /api/settlements", note)
        self.assertIn("مش رقم هارنس", note)
        self.assertIn("ms_borders", note)
        self.assertIn("ms_settlements", note)

    def test_every_scenario_counts_all_1746_settlements_once(self):
        for row in self.doc["scenarios"]:
            elements = row["elements"]
            self.assertEqual(elements["sum"], 1746,
                             "%dpx at zoom %s: %s" % (row["width"], row["zoom"], elements))
            self.assertEqual(elements["drawn"] + elements["hidden_by_zoom"]
                             + elements["outside_viewport"], 1746)
            self.assertEqual(row["dom_markers"], elements["drawn"],
                             "%dpx at zoom %s: the DOM disagrees with the count"
                             % (row["width"], row["zoom"]))
            self.assertLessEqual(row["ms_min"], row["ms_median"])
            self.assertLessEqual(row["ms_median"], row["ms_max"])
            self.assertIn("max", row["ms_borders"])
            self.assertIn("max", row["ms_settlements"])
            self.assertGreater(row["ms_borders"]["max"], 0, "the borders have a measured time")
            self.assertGreater(row["ms_settlements"]["max"], 0, "the layer has its own measured time")
            self.assertIn("drawn", row["labels"])
            self.assertIn("hidden_by_collision", row["labels"])

    def test_the_screenshots_are_from_the_page_and_they_exist(self):
        shots = self.doc["screenshots"]
        self.assertEqual(len(shots), 6, "6 screenshots: 2 viewports x 3 zooms")
        for shot in shots:
            path = os.path.join(ROOT, shot["path"])
            self.assertTrue(os.path.exists(path), "%s is missing" % shot["path"])
            self.assertEqual(os.path.getsize(path), shot["bytes"])
            self.assertGreater(shot["bytes"], 10000)

    def test_the_numbers_belong_to_the_model_in_the_repo(self):
        import hashlib
        with open(os.path.join(ROOT, "data", "settlements.json"), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), self.doc["model_sha256"],
                             "the perf numbers were measured on a different model")


if __name__ == "__main__":
    unittest.main()
