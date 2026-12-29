"""PE-GOV-1, rules 6 and 7: this test runs with the repo's own runner and fails by name.

The repo runs `python3 -m unittest discover -s tests`, so the check is a unittest TestCase:
a plain function would be invisible to that runner and would never run.

It is expected to be red until the engine writes state/state.json. That redness is the
governance signal, not a broken test: there is no writer for the state yet.
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from check_render_against_state import check  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]


class RenderMatchesState(unittest.TestCase):
    def test_render_matches_state(self):
        failures = check(str(ROOT / "state" / "state.json"), str(ROOT / "render.json"))
        self.assertEqual(failures, [], "PE-GOV-1 violations:\n" + "\n".join("  - " + f for f in failures))


if __name__ == "__main__":
    unittest.main()
