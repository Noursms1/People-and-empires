# -*- coding: utf-8 -*-
"""The settlements model: its counts, its border, and its names.

Every check carries its denominator: 194 countries, 388 cities, 1164 villages, 1746
settlements. A count without the thing it was counted out of says nothing, so each
assertion here names both.
"""
import csv
import json
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import lang, settlements  # noqa: E402

MODEL = os.path.join(ROOT, "data", "settlements.json")
BORDERS = os.path.join(ROOT, "play", "borders.json")
CATALOGUE = os.path.join(ROOT, "data", "catalogue.csv")
WORLD = os.path.join(ROOT, "world", "dummy-world.json")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class TheCounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load(MODEL)
        cls.borders = load(BORDERS)
        with open(CATALOGUE, encoding="utf-8") as f:
            cls.rows = list(csv.DictReader(f))

    def test_the_totals_are_the_ones_the_model_was_built_to(self):
        totals = self.doc["totals"]
        self.assertEqual(totals["states"], 194, "194 countries out of 194 catalogue states")
        self.assertEqual(totals["capitals"], 194, "194 capitals out of 194 countries")
        self.assertEqual(totals["cities"], 388, "388 cities out of 194 countries x 2")
        self.assertEqual(totals["villages"], 1164, "1164 villages out of 388 cities x 3")
        self.assertEqual(totals["settlements"], 1746,
                         "1746 settlements out of 194 + 388 + 1164")
        self.assertEqual(totals["countries_without_capital"], 0,
                         "0 countries without a capital out of 194")

    def test_every_country_is_a_surface_state_and_the_buried_entity_has_no_capital(self):
        states = [r["code"] for r in self.rows if r["entity"] == "state"]
        self.assertEqual([c["code"] for c in self.doc["countries"]], states,
                         "194 countries, in catalogue order, one row per surface state")
        buried = [r["code"] for r in self.rows if r["entity"] != "state"]
        self.assertEqual(self.doc["subsurface"]["code"], buried[0])
        self.assertIsNone(self.doc["subsurface"]["capital"],
                          "0 capitals for the 1 buried entity: it has no region name")

    def test_the_per_country_numbers_add_up_to_the_totals(self):
        capitals = sum(1 for c in self.doc["countries"] if c["capital"])
        cities = sum(len(c["cities"]) for c in self.doc["countries"])
        villages = sum(len(ct["villages"]) for c in self.doc["countries"] for ct in c["cities"])
        self.assertEqual((capitals, cities, villages), (194, 388, 1164))
        self.assertEqual(capitals + cities + villages, 1746)
        self.assertEqual(len(self.doc["missing_borders"]), 0,
                         "0 countries missing a border ring out of 194")


def boundary_distance(point, rings):
    """How far the point is from the country's own border line, in map units."""
    px, py = point
    best = float("inf")
    for ring in rings:
        for i in range(len(ring)):
            ax, ay = ring[i - 1]
            bx, by = ring[i]
            dx, dy = bx - ax, by - ay
            if dx == 0 and dy == 0:
                d = math.hypot(px - ax, py - ay)
            else:
                t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
                d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            best = min(best, d)
    return best


class EveryPointIsInsideItsOwnCountry(unittest.TestCase):
    """1746 settlements against the 1746 border rings they were drawn in.

    A coordinate is stored to a thousandth of a map unit, so a rounded point can still be
    strictly inside. Two countries in play/borders.json carry a ring with no area at all
    (AUS and VAT are a line of points, not a polygon), and no point can be inside a shape
    with no inside; those are named here instead of being counted as passes.
    """

    @classmethod
    def setUpClass(cls):
        cls.doc = load(MODEL)
        cls.borders = load(BORDERS)

    def test_1746_of_1746_settlements_sit_inside_their_country_or_on_a_ring_with_no_area(self):
        inside, on_edge, outside = 0, [], []
        for country in self.doc["countries"]:
            rings = settlements.rings_of(self.borders[country["code"]])
            for point in settlements.settlements_of(country):
                spot = (point["x"], point["y"])
                if settlements.inside(spot, rings):
                    inside += 1
                elif settlements.boundary_distance(spot, rings) <= settlements.MIN_STEP:
                    on_edge.append(country["code"])
                else:
                    outside.append((point["id"], round(settlements.boundary_distance(spot, rings), 4)))
        self.assertEqual(outside, [], "0 settlements outside their country's border line")
        self.assertEqual(inside + len(on_edge), 1746,
                         "1746 settlements: %d strictly inside + %d on a ring with no area"
                         % (inside, len(on_edge)))
        self.assertEqual(inside, 1728, "1728 strictly inside their country, of 1746")
        per_country = {}
        for country in self.doc["countries"]:
            rings = settlements.rings_of(self.borders[country["code"]])
            for point in settlements.settlements_of(country):
                spot = (point["x"], point["y"])
                if not settlements.inside(spot, rings) and \
                        settlements.boundary_distance(spot, rings) <= settlements.MIN_STEP:
                    per_country[country["code"]] = per_country.get(country["code"], 0) + 1
        self.assertEqual(per_country, {"AUS": 9, "VAT": 9},
                         "18 edge points: 9 in AUS and 9 in VAT, the 2 rings with no area")
        self.assertEqual(self.doc["degenerate_rings"], ["AUS", "VAT"])

    def test_the_check_would_notice_a_point_outside(self):
        # The numbers above are only worth something if the check can fail: a point in the
        # Gulf of Guinea is not inside Egypt, and Egypt's own capital is.
        egy = settlements.rings_of(self.borders["EGY"])
        self.assertFalse(settlements.inside((600.0, 600.0), egy))
        capital = next(c["capital"] for c in self.doc["countries"] if c["code"] == "EGY")
        self.assertTrue(settlements.inside((capital["x"], capital["y"]), egy))

    def test_a_city_keeps_its_distance_and_a_village_stays_near_its_city(self):
        counts = load(os.path.join(ROOT, "config", "values", "v0.7.proposal-settlements.json"))["settlements"]
        stacked, too_far, at_gap, closed = [], [], 0, 0
        for country in self.doc["countries"]:
            rings = settlements.rings_of(self.borders[country["code"]])
            x0, y0, x1, y1 = settlements.bbox(rings)
            span = min(x1 - x0, y1 - y0)
            gap = max(min(counts["min_gap"], settlements.GAP_SHARE * span), settlements.MIN_STEP)
            radius = max(min(counts["village_radius"], settlements.RADIUS_SHARE * span), settlements.MIN_STEP)
            capital = country["capital"]
            for city in country["cities"]:
                distance = math.hypot(city["x"] - capital["x"], city["y"] - capital["y"])
                if distance == 0.0:
                    stacked.append(city["id"])
                elif distance < gap:
                    closed += 1          # the ring closed in: the country is narrower than the gap
                else:
                    at_gap += 1
                if country["code"] in self.doc["degenerate_rings"]:
                    continue        # a ring with no area has no radius: its places sit on the line
                for village in city["villages"]:
                    away = math.hypot(village["x"] - city["x"], village["y"] - city["y"])
                    if away > radius + 2 * settlements.MIN_STEP:   # stored to a thousandth
                        too_far.append((village["id"], round(away, 2)))
        self.assertEqual(stacked, [], "0 cities of 388 sit on their capital")
        self.assertEqual(at_gap, 363, "363 cities of 388 stand at least the gap away from their capital")
        self.assertEqual(closed, 25, "25 cities of 388 are closer, in a country narrower than the gap")
        self.assertEqual(at_gap + closed + len(stacked), 388, "388 cities, each counted once")
        self.assertEqual(too_far, [], "0 places beyond their distance: 388 cities, 1152 villages checked")
        fallbacks = self.doc["counts_rule"]["placement_fallbacks"]
        self.assertEqual(fallbacks["stacked_cities"], 0, "0 cities of 388 sit on their capital")
        self.assertEqual(fallbacks["stacked_villages"], 0, "0 villages of 1164 sit on their city")
        self.assertEqual(fallbacks["cities"], 41,
                         "41 cities of 388 were placed by the closing ring, not by a draw")
        self.assertEqual(fallbacks["villages"], 90,
                         "90 villages of 1164 were placed by the closing ring, not by a draw")


class NoTwoSettlementsShareOnePoint(unittest.TestCase):
    """A place is a point. Two places at one point is one place counted twice."""

    @classmethod
    def setUpClass(cls):
        cls.doc = load(MODEL)

    def test_zero_coincidences_broken_down_by_kind(self):
        counts = self.doc["coincidences"]["counts"]
        for pair in ("capital_capital", "capital_city", "capital_village",
                     "city_city", "city_village", "village_village"):
            self.assertEqual(counts[pair], 0, "%s: %d of 1746" % (pair, counts[pair]))
        self.assertEqual(counts["total"], 0, "0 coincident pairs out of 1746 settlements")
        self.assertEqual(self.doc["coincidences"]["spots"], 1746,
                         "1746 distinct points for 1746 settlements")

    def test_the_two_zero_area_countries_spread_their_places_along_their_ring(self):
        # AUS and VAT cannot hold a point inside them, so their nine places sit on the line
        # their border is - distinct from each other, which is what keeps the count at zero.
        for code in self.doc["degenerate_rings"]:
            country = next(c for c in self.doc["countries"] if c["code"] == code)
            spots = {(s["x"], s["y"]) for s in settlements.settlements_of(country)}
            self.assertEqual(len(spots), 9, "%s: 9 places, 9 distinct points" % code)


class TheNamesAreGenerated(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load(MODEL)
        cls.seed = load(WORLD)["world"]["seed"]
        cls.reserved = {t["word"] for t in load(WORLD)["world"]["underground"]["terms"]}

    def every(self):
        return [s for c in self.doc["countries"] for s in settlements.settlements_of(c)]

    def test_every_name_is_the_generators_word_for_its_term(self):
        wrong = []
        for s in self.every():
            rule = s["name_rule"]
            if rule == "single":
                expected = lang.word(self.seed, s["term"])
            elif rule == "reserved_reroll":
                expected = lang.word(self.seed, s["name_term"])
            elif rule == "compound":
                tail = lang.word(self.seed, s["term"] + s["name_term"].split("+", 1)[1])
                expected = s["name_raw"] + "-" + tail
            else:
                wrong.append("%s: unknown rule %r" % (s["id"], rule))
                continue
            if expected != s["name"]:
                wrong.append("%s: %r != %r" % (s["id"], s["name"], expected))
        self.assertEqual(wrong, [], "1746 names, none typed by hand: %s" % wrong[:5])

    def test_no_country_carries_a_generated_name_and_no_settlement_carries_a_real_one(self):
        for country in self.doc["countries"]:
            self.assertEqual(country["name_source"], "data/catalogue.csv")
            for s in settlements.settlements_of(country):
                self.assertEqual(s["name_source"], settlements.NAME_SOURCE)
        # The whole point of generating them: a generated point never wears a real city's name.
        real = {r["name_en"].strip().lower() for r in csv.DictReader(open(CATALOGUE, encoding="utf-8"))}
        real.discard("")
        borrowed = [s["id"] for s in self.every() if s["name"].lower() in real]
        self.assertEqual(borrowed, [], "0 of 1746 settlement names is a real country name")

    def test_zero_duplicate_names_inside_a_country(self):
        offenders, countries = [], 0
        for country in self.doc["countries"]:
            countries += 1
            seen = {}
            for s in settlements.settlements_of(country):
                seen[s["name"]] = seen.get(s["name"], 0) + 1
            offenders.extend("%s: %s" % (country["code"], n) for n, v in seen.items() if v > 1)
        self.assertEqual(countries, 194, "194 countries checked")
        self.assertEqual(offenders, [], "0 duplicate names inside a country: %s" % offenders[:5])
        self.assertEqual(self.doc["names"]["after"]["within_country_duplicate_names"], 0)
        self.assertEqual(self.doc["names"]["after"]["within_country_extra_placements"], 0)

    def test_the_duplicate_denominators_are_kept_before_and_after(self):
        before = self.doc["names"]["before"]
        after = self.doc["names"]["after"]
        self.assertEqual(before["within_country_duplicate_names"], 13,
                         "13 duplicate names inside one country before the rule")
        self.assertEqual(before["within_country_extra_placements"], 13,
                         "13 extra placements inside one country before the rule")
        self.assertEqual(before["global_duplicate_names"], 305,
                         "305 duplicate names worldwide before the rule")
        self.assertEqual(before["global_extra_placements"], 933,
                         "933 extra placements worldwide before the rule")
        self.assertEqual(after["global_duplicate_names"], 306,
                         "306 duplicate names worldwide after the rule: cross-country stays")
        self.assertEqual(after["global_extra_placements"], 918,
                         "918 extra placements worldwide after the rule")
        self.assertEqual(self.doc["names"]["settlements"], 1746)
        self.assertEqual(self.doc["names"]["unique_names"],
                         1746 - after["global_extra_placements"])

    def test_zero_reserved_words_out_of_1746_names(self):
        hits = [s["id"] for s in self.every()
                if s["name"] in self.reserved or any(t in self.reserved for t in s["name"].split("-"))]
        self.assertEqual(hits, [], "0 of 1746 names carries a reserved word: %s" % hits[:5])
        self.assertEqual(self.doc["names"]["reserved_words"], sorted(self.reserved))
        self.assertEqual(self.doc["names"]["before"]["reserved_hits"], 14,
                         "14 reserved hits before the check, of 1746 names")
        self.assertEqual(self.doc["names"]["after"]["reserved_hits"], 0)

    def test_the_name_rules_are_counted_and_add_up(self):
        rules = self.doc["names"]["name_rules_count"]
        self.assertEqual(rules["single"] + rules["compound"] + rules["reserved_reroll"], 1746,
                         "1746 names, each with exactly one rule")
        self.assertEqual(rules["compound"], 13, "13 compound names, one per split duplicate")


if __name__ == "__main__":
    unittest.main()
