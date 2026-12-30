"""The dummy world's 1746 places, generated so the queue has something to run on.

This is a fixture generator, like tools/make_dummy_data.py, and it says the same thing that
file says: every number here is DUMMY. It is not a reading of any real country, and the
ranges below are fixture ranges chosen to make the queue exercise every state, not design
decisions. No design number of the game lives here: the structure (one capital, two cities
and six villages per surface state) is the owner's text of 30 December 2026 and is read from
config/slice/queue.json, and the rest are fixture draws.

What it writes: world/dummy-places.json — 1746 places over the 194 surface states, and none
over the one subsurface entity, because a subsurface entity has no surface polygon.

Each place carries the inventory the AI measures its shortfall on:

  population, households, housing_units,
  hospital_beds, hospital_cases,
  police_posts, police_officers,
  army_units, commander_filled,
  school_pupils, school_seats,
  water_people, water_connected,
  workers

A country whose population reading is missing gets places with `inventory.status = unknown`
and the missing field named, never a zero: the queue then reports the measurement unknown
instead of raising a request on an invented number.

Positions are sampled inside the country's own polygons from play/borders.json (the same
equirectangular 1920x960 frame the page draws), so a place sits inside its country on the map.

Draws are SHA-256 over (seed, country, place id, field), the same rule as make_dummy_data.py:
adding a field cannot move another field's value.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

WIDTH, HEIGHT = 1920.0, 960.0          # the page frame, not a game constant

# fixture ranges, in the shape make_dummy_data.py uses: (low, high)
RANGES = {
    "population_share": (0.6, 1.4),     # weight multiplier before normalising to the country total
    "household_size": (2.5, 7.0),       # people per household
    "housing_ratio": (0.55, 1.15),      # housing units per household
    "hospital_beds_per_1000": (0.3, 3.0),
    "hospital_cases_per_1000": (0.8, 4.5),
    "police_posts_per_1000": (0.8, 5.0),
    "police_fill": (0.5, 1.02),         # officers per post
    "school_share": (0.12, 0.35),       # pupils as a share of the place population
    "school_seats_per_pupil": (0.6, 1.15),
    "water_connected_share": (0.0, 1.0),
}

KIND_WEIGHT = {"capital": 3.0, "city": 2.0, "village": 1.0}


def draw(seed, code, place_id, field):
    blob = json.dumps([seed, code, place_id, field], ensure_ascii=False, sort_keys=True)
    return int(hashlib.sha256(blob.encode()).hexdigest()[:16], 16) / 2 ** 64


def between(seed, code, place_id, field):
    lo, hi = RANGES[field]
    return lo + (hi - lo) * draw(seed, code, place_id, field)


def parse_polygons(path_d):
    """The border file holds M/L/Z paths only; each M starts a polygon."""
    polygons, current = [], []
    for match in re.finditer(r"([MLZ])([^MLZ]*)", path_d):
        command, args = match.group(1), match.group(2)
        if command == "M":
            if len(current) >= 3:
                polygons.append(current)
            numbers = [float(x) for x in re.findall(r"-?\d+\.?\d*", args)]
            current = [(numbers[0], numbers[1])] if len(numbers) >= 2 else []
        elif command == "L":
            numbers = [float(x) for x in re.findall(r"-?\d+\.?\d*", args)]
            for i in range(0, len(numbers) - 1, 2):
                current.append((numbers[i], numbers[i + 1]))
    if len(current) >= 3:
        polygons.append(current)
    return polygons


def shoelace(polygon):
    area = 0.0
    for i in range(len(polygon)):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % len(polygon)]
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0


def inside(point, polygon):
    x, y = point
    hit = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            hit = not hit
        j = i
    return hit


def sample_point(seed, code, place_id, polygons):
    """A point inside the country, drawn from the polygons weighted by area."""
    weights = [shoelace(p) for p in polygons]
    total = sum(weights) or 1.0
    pick = draw(seed, code, place_id, "polygon") * total
    chosen = polygons[-1]
    running = 0.0
    for polygon, weight in zip(polygons, weights):
        running += weight
        if pick <= running:
            chosen = polygon
            break
    xs = [p[0] for p in chosen]
    ys = [p[1] for p in chosen]
    for attempt in range(200):
        x = min(xs) + (max(xs) - min(xs)) * draw(seed, code, place_id, "x%d" % attempt)
        y = min(ys) + (max(ys) - min(ys)) * draw(seed, code, place_id, "y%d" % attempt)
        if inside((x, y), chosen):
            return x, y
    return sum(xs) / len(xs), sum(ys) / len(ys)


def to_lat_lon(x, y):
    return round(90.0 - (y / HEIGHT) * 180.0, 4), round((x / WIDTH) * 360.0 - 180.0, 4)


def inventory(seed, code, place_id, kind, population, unemployment):
    """The measured readings at one place. Dummy throughout, and unknown where population is."""
    if population is None:
        return {"status": "unknown", "missing": "pop_total",
                "reason": "القراءة السكانية للدولة مش موجودة، فالموضع مالوش قياس"}
    households = max(1, round(population / between(seed, code, place_id, "household_size")))
    row = {
        "status": "known",
        "population": int(population),
        "households": int(households),
        "housing_units": int(round(households * between(seed, code, place_id, "housing_ratio"))),
    }
    if kind in ("capital", "city"):
        row["hospital_beds"] = int(round(population / 1000.0 * between(seed, code, place_id, "hospital_beds_per_1000")))
        row["hospital_cases"] = int(round(population / 1000.0 * between(seed, code, place_id, "hospital_cases_per_1000")))
        row["police_posts"] = int(round(population / 1000.0 * between(seed, code, place_id, "police_posts_per_1000")))
        row["police_officers"] = int(round(row["police_posts"] * between(seed, code, place_id, "police_fill")))
    if kind == "capital":
        row["army_units"] = 1
        row["commander_filled"] = draw(seed, code, place_id, "commander") < 0.72
    pupils = int(round(population * between(seed, code, place_id, "school_share")))
    row["school_pupils"] = pupils
    row["school_seats"] = int(round(pupils * between(seed, code, place_id, "school_seats_per_pupil")))
    if kind == "village":
        share = 0.0 if draw(seed, code, place_id, "no_network") < 0.15 else between(seed, code, place_id, "water_connected_share")
        row["water_people"] = int(population)
        row["water_connected"] = int(round(population * share))
    if unemployment is not None:
        row["workers"] = int(round(population * (1.0 - unemployment / 100.0)))
    else:
        row["workers"] = None
        row["workers_missing"] = "unemployment"
    return row


def build(world, borders, structure, seed):
    """Every surface state's places, with their inventories and their map positions."""
    kinds = structure["kinds"]
    order = []
    for kind in ("capital", "city", "village"):
        order.extend([kind] * int(kinds[kind]))
    places = []
    for country in world["countries"]:
        if country["entity"] != structure["entity"]:
            continue
        code = country["code"]
        fields = country["fields"]
        population = (fields.get("pop_total") or {}).get("raw")
        unemployment = (fields.get("unemployment") or {}).get("raw")
        polygons = parse_polygons(borders.get(code, "")) or []
        if not polygons:
            continue
        weights = []
        for index, kind in enumerate(order):
            place_id = "%s-%s-%d" % (code, kind, index)
            weights.append(KIND_WEIGHT[kind] * between(seed, code, place_id, "population_share"))
        total_weight = sum(weights) or 1.0
        populations = []
        for weight in weights:
            populations.append(None if population is None else population * weight / total_weight)
        if population is not None and populations:
            # the parts add up to the country reading: the remainder lands on the capital
            populations[0] += population - sum(populations)
        for index, kind in enumerate(order):
            place_id = "%s-%s-%d" % (code, kind, index)
            x, y = sample_point(seed, code, place_id, polygons)
            lat, lon = to_lat_lon(x, y)
            places.append({
                "id": place_id,
                "country": code,
                "country_name": country["name_ar"],
                "entity": country["entity"],
                "kind": kind,
                "index": index,
                "name": "%s %s" % ({"capital": "عاصمة", "city": "مدينة", "village": "قرية"}[kind],
                                   country["name_ar"] if kind == "capital" else "%d %s" % (index, country["name_ar"])),
                "x": round(x, 2),
                "y": round(y, 2),
                "lat": lat,
                "lon": lon,
                "ai": "AI:%s" % place_id,
                "inventory": inventory(seed, code, place_id, kind,
                                       None if populations[index] is None else round(populations[index]),
                                       unemployment),
            })
    return places


def main():
    values = json.load(open(os.path.join(ROOT, "config", "values", "v0.4.1.json"), encoding="utf-8"))
    del values                                   # the place fixture reads no design constant
    world = json.load(open(os.path.join(ROOT, "world", "dummy-world.json"), encoding="utf-8"))
    borders = json.load(open(os.path.join(ROOT, "play", "borders.json"), encoding="utf-8"))
    structure = json.load(open(os.path.join(ROOT, "config", "slice", "queue.json"), encoding="utf-8"))["place_structure"]
    seed = world["world"]["seed"]
    places = build(world, borders, structure, seed)
    states = [c for c in world["countries"] if c["entity"] == "state"]
    per_state = {}
    for place in places:
        per_state[place["country"]] = per_state.get(place["country"], 0) + 1
    expected = sum(int(v) for v in structure["kinds"].values())
    missing_states = [c["code"] for c in states if per_state.get(c["code"], 0) != expected]
    record = {
        "dummy": True,
        "label": "DUMMY — مواضع مولّدة كـfixture، مش قراءة لعالم حقيقي",
        "source": "tools/make_places.py",
        "seed": seed,
        "structure": structure,
        "counts": {
            "places": len(places),
            "denominator_places": len(states) * expected,
            "surface_states": len(states),
            "subsurface_entities": len(world["countries"]) - len(states),
            "places_per_state": expected,
            "states_with_the_expected_places": len(states) - len(missing_states),
            "states_with_a_different_count": missing_states,
        },
        "places": places,
    }
    out = os.path.join(ROOT, "world", "dummy-places.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    print("places      ", len(places), "of", len(states) * expected)
    print("states      ", len(states) - len(missing_states), "of", len(states), "with", expected, "places")
    print("subsurface  ", len(world["countries"]) - len(states), "entities, 0 places")
    print("written     ", out)


if __name__ == "__main__":
    main()
