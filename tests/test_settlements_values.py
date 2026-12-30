# -*- coding: utf-8 -*-
"""The counts are a proposal in config/values, and the game still plays v0.4.1.

A number that lives in the code is a number nobody signed. The counts live in a values
file marked `proposal`, the builder refuses to read anything else, and the game's own
values resolution does not see this file at all.
"""
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import values  # noqa: E402

PROPOSAL = os.path.join(ROOT, "config", "values", "v0.7.proposal-settlements.json")
CURRENT = os.path.join(ROOT, "config", "values", "CURRENT")


class TheProposalIsAProposal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(PROPOSAL, encoding="utf-8") as f:
            cls.doc = json.load(f)

    def test_the_file_says_proposal_and_is_not_read_by_play(self):
        self.assertEqual(self.doc["status"], "proposal")
        self.assertFalse(self.doc["read_by_play"])
        self.assertEqual(self.doc["current_version"], "v0.4.1")
        self.assertIsNone(self.doc["signed"])

    def test_the_counts_are_the_ones_the_model_was_built_with(self):
        settlements = self.doc["settlements"]
        self.assertEqual(settlements["capital_per_state"], 1)
        self.assertEqual(settlements["cities_per_state"], 2, "2 cities per country: a proposal")
        self.assertEqual(settlements["villages_per_city"], 3, "3 villages per city: a proposal")
        self.assertEqual(settlements["villages_per_state"], 6)
        self.assertEqual(settlements["measured_counts"],
                         {"states": 194, "capitals": 194, "cities": 388, "villages": 1164,
                          "settlements": 1746, "countries_without_capital": 0})

    def test_the_builder_refuses_a_file_that_is_not_a_proposal(self):
        with open(PROPOSAL, encoding="utf-8") as f:
            original = f.read()
        try:
            with open(PROPOSAL, "w", encoding="utf-8") as f:
                f.write(original.replace('"status": "proposal"', '"status": "current"'))
            with self.assertRaises(SystemExit):
                import importlib
                import build_settlements
                importlib.reload(build_settlements)
                build_settlements.proposal()
        finally:
            with open(PROPOSAL, "w", encoding="utf-8") as f:
                f.write(original)
            import importlib
            import build_settlements
            importlib.reload(build_settlements)

    def test_the_game_still_resolves_v0_4_1_and_never_sees_the_proposal(self):
        resolved = values.resolve()
        self.assertEqual(resolved["values"]["version"], "v0.4.1")
        with open(CURRENT, encoding="utf-8") as f:
            self.assertEqual(f.read().strip(), "v0.4.1")
        self.assertNotIn("v0.7.proposal-settlements", json.dumps(resolved, ensure_ascii=False))

    def test_the_proposal_is_tracked_and_not_current(self):
        try:
            out = subprocess.run(["git", "-C", ROOT, "ls-files", "--error-unmatch",
                                  "config/values/v0.7.proposal-settlements.json"],
                                 capture_output=True, text=True)
        except FileNotFoundError:                      # pragma: no cover - no git here
            raise unittest.SkipTest("no git on this machine")
        self.assertEqual(out.returncode, 0, "the proposal file is not tracked by git")
        with open(CURRENT, encoding="utf-8") as f:
            self.assertEqual(f.read().strip(), "v0.4.1",
                             "the proposal must not become the current values by being present")


if __name__ == "__main__":
    unittest.main()
