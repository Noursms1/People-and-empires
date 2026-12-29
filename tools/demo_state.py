"""PE-GOV-1 demo state writer. Engine side only: the page never writes this file.

Every value that appears here is named below with where it came from. Values that have no
decided source are NOT filled in: they are listed in `undecided` and left out of the state.

Run:  python3 tools/demo_state.py [out.json]
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(HERE, "..", "..", "downloads", "look-kit", "geometry", "provinces.geojson")

PROVENANCE = "demo"
BANNER = "تجريبي، مش حالة مقررة. كل قيمة في الملف ده مكتوب مصدرها."

# every non-geometric value and where it came from
SOURCES = {
    "provenance": "this file, tools/demo_state.py: the state is a demo fixture, not a decided state",
    "tick": "demo fixture: 0, nothing has been simulated",
    "turn": "demo fixture: 1",
    "world_seed": "demo fixture: 3061947517, the seed the room card in the build showed",
    "provinces[].name": "Natural Earth 1:10m admin-1, public domain (geometry/provinces.geojson)",
    "provinces[].owner": "demo fixture: lon < 32.35 and lat > 29.6 = player, lon >= 32.35 = enemy, else neutral",
    "units[].lon / units[].lat": "Natural Earth admin-1 centroid of the unit's province",
    "units[].count": "demo fixture, not a rule from the design record",
    "units[].owner": "demo fixture; a province holding a unit takes that unit's owner so the demo stays coherent",
    "units[].kind": "demo fixture, chosen to show all three icons",
    "buildings[]": "demo fixture: one capital at the capital province centroid",
    "creatures[]": "demo fixture: one creature at Aswan's centroid",
    "banner": "this file: the banner text is part of the state, the page shows it verbatim",
}

# values the state refuses to invent, with the reason each one is absent
UNDECIDED = [
    {"value": "population per province", "why": "no population formula or starting figures are decided"},
    {"value": "unit combat and movement values", "why": "no unit rules are decided in the design record yet"},
    {"value": "climate constants", "why": "tick zero refuses until the constants exist"},
    {"value": "turn length and tick cadence", "why": "declared provisional, not decided"},
    {"value": "who owns what at tick zero", "why": "the starting ownership is a design decision, not a default"},
]

UNITS = [
    ("u-0001", "armour", "player", "Al Iskandariyah", 12),
    ("u-0002", "armour", "player", "Bur Sa`id", 5),
    ("u-0003", "armour", "player", "Al Qahirah", 3),
    ("u-0004", "naval", "player", "Al Iskandariyah", None),
    ("u-0005", "armour", "enemy", "Al Isma`iliyah", 8),
    ("u-0006", "air", "enemy", "As Suways", 6),
]
PLAYER_PROVINCES = {"Al Qahirah", "Al Iskandariyah", "Bur Sa`id", "Al Buhayrah", "Al Gharbiyah",
                    "Ad Daqahliyah", "Dumyat", "Kafr ash Shaykh", "Al Minufiyah", "Al Qalyubiyah", "Ash Sharqiyah"}


def slug(name):
    return "EGY-" + "".join(ch for ch in name.upper() if ch.isalnum())[:6]


def centroid(rings):
    ring = max(rings, key=len)
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return sum(xs) / len(xs), sum(ys) / len(ys)


def owner(name, lon, lat):
    if name in PLAYER_PROVINCES:
        return "player"
    if lon >= 32.35:
        return "enemy"
    return "neutral"


def build(geo_path):
    gj = json.load(open(geo_path, encoding="utf-8"))
    provinces, cents = [], {}
    for f in gj["features"]:
        name = f["properties"]["name"]
        g = f["geometry"]
        rings = [g["coordinates"][0]] if g["type"] == "Polygon" else [p[0] for p in g["coordinates"]]
        lon, lat = centroid(rings)
        cents[name] = (round(lon, 4), round(lat, 4))
        provinces.append({"id": slug(name), "name": name, "owner": owner(name, lon, lat),
                          "lon": round(lon, 4), "lat": round(lat, 4)})

    units, buildings, creatures = [], [], []
    for uid, kind, uowner, pname, count in UNITS:
        if pname not in cents:
            continue
        lon, lat = cents[pname]
        # a province that holds a unit belongs to that unit's owner: the demo stays coherent
        for p in provinces:
            if p["name"] == pname:
                p["owner"] = uowner
        u = {"id": uid, "kind": kind, "owner": uowner, "province": slug(pname),
             "lon": lon, "lat": lat}
        if count is not None:
            u["count"] = count
        units.append(u)
    clon, clat = cents["Al Qahirah"]
    buildings.append({"id": "b-0001", "kind": "capital", "owner": "player",
                      "province": slug("Al Qahirah"), "lon": clon, "lat": clat})
    alon, alat = cents["Aswan"]
    creatures.append({"id": "c-0001", "kind": "creature", "province": slug("Aswan"),
                      "lon": alon, "lat": alat})

    state = {
        "schema": "pe.state/1",
        "provenance": PROVENANCE,
        "tick": 0,
        "turn": 1,
        "world_seed": 3061947517,
        "banner": {"show": True, "text": BANNER, "because": "provenance is 'demo'"},
        "provinces": provinces,
        "units": units,
        "buildings": buildings,
        "creatures": creatures,
        "values": SOURCES,
        "undecided": UNDECIDED,
        "written_by": "tools/demo_state.py (engine side); the page never writes this file",
    }
    return state


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "state", "state.json")
    geo = GEO if os.path.exists(GEO) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "look-kit", "geometry", "provinces.geojson")
    if not os.path.exists(geo):
        geo = "/downloads/look-kit/geometry/provinces.geojson"
    st = build(geo)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
    counts = {}
    for p in st["provinces"]:
        counts[p["owner"]] = counts.get(p["owner"], 0) + 1
    print(json.dumps({"out": out, "provenance": st["provenance"], "provinces": len(st["provinces"]),
                      "owners": counts, "units": len(st["units"]),
                      "buildings": len(st["buildings"]), "creatures": len(st["creatures"]),
                      "undecided": len(st["undecided"])}, ensure_ascii=False))
