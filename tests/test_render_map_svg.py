"""PE-GOV-1, rule 10: the engine renders, the page displays.

These tests run with the repo's own runner (`python3 -m unittest discover -s tests`) and fail by
name. They do not assert that the SVG "looks right"; they check what it contains against the state.
"""
import json
import os
import pathlib
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from tools.render_map_svg import render, load_geometry, TOKEN_PX, BORDER_PX, TOKEN_FONT_PX  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
KIT = ROOT / "look-kit"
if not KIT.exists():
    KIT = ROOT.parent / "look-kit"
if not KIT.exists():
    KIT = pathlib.Path("/downloads/look-kit")
GEOMETRY = load_geometry(str(KIT / "geometry" / "provinces.geojson"))
NS = {"svg": "http://www.w3.org/2000/svg"}


def demo_state():
    """The repo's own state if it has one, otherwise the demo state that ships with the kit."""
    for path in (ROOT / "state" / "state.json", pathlib.Path("/downloads/demo-state/state.json")):
        if path.exists():
            return json.load(open(path, encoding="utf-8"))
    raise unittest.SkipTest("no state/state.json and no demo state to read")


class RenderMapSvg(unittest.TestCase):
    def test_svg_contains_exactly_the_state_provinces(self):
        state = demo_state()
        root = ET.fromstring(render(state, GEOMETRY, None))
        drawn = [p.get("data-province") for p in root.iter("{http://www.w3.org/2000/svg}path")
                 if p.get("data-province")]
        want = [p["id"] for p in state["provinces"]]
        self.assertEqual(sorted(drawn), sorted(want),
                         f"drawn {len(drawn)} province paths for {len(want)} provinces in the state")

    def test_no_province_is_drawn_that_the_state_does_not_contain(self):
        state = demo_state()
        state["provinces"] = state["provinces"][:3]
        root = ET.fromstring(render(state, GEOMETRY, None))
        drawn = {p.get("data-province") for p in root.iter("{http://www.w3.org/2000/svg}path")
                 if p.get("data-province")}
        self.assertEqual(drawn, {p["id"] for p in state["provinces"]})

    def test_one_province_state_produces_one_path(self):
        state = demo_state()
        state["provinces"] = state["provinces"][:1]
        state["units"] = []
        state["buildings"] = []
        state["creatures"] = []
        root = ET.fromstring(render(state, GEOMETRY, None))
        paths = [p for p in root.iter("{http://www.w3.org/2000/svg}path") if p.get("data-province")]
        self.assertEqual(len(paths), 1, "a one-province state must draw exactly one province path")

    def test_tokens_and_border_use_the_fixed_sizes(self):
        state = demo_state()
        svg = render(state, GEOMETRY, None)
        self.assertIn(f"stroke-width:{BORDER_PX}px", svg)
        self.assertIn(f"bold {TOKEN_FONT_PX}px", svg)
        root = ET.fromstring(svg)
        circles = list(root.iter("{http://www.w3.org/2000/svg}circle"))
        self.assertEqual(len(circles), len(state["units"]), "one token per unit, no more")
        for c in circles:
            self.assertEqual(float(c.get("r")), TOKEN_PX / 2, "a token is 28 px across, not scaled")

    def test_the_banner_is_drawn_only_when_the_state_carries_it(self):
        state = demo_state()
        root = ET.fromstring(render(state, GEOMETRY, None))
        banners = [g for g in root.iter("{http://www.w3.org/2000/svg}g") if g.get("id") == "banner"]
        self.assertEqual(len(banners), 1)
        state["banner"] = {"show": False, "text": "x"}
        root = ET.fromstring(render(state, GEOMETRY, None))
        banners = [g for g in root.iter("{http://www.w3.org/2000/svg}g") if g.get("id") == "banner"]
        self.assertEqual(len(banners), 0)


if __name__ == "__main__":
    unittest.main()
