# -*- coding: utf-8 -*-
"""Capitals, cities and villages on the map, built from the repo's own data.

A country's name is real and comes from data/catalogue.csv. Everything under it is
generated: a name is the language's word for a term id (engine/lang.py), and a point is
drawn inside the country's own border ring (play/borders.json). A generated point never
carries a real place name, so it cannot claim to be the real city with its location.

No `random` and no `hash()`: every draw is SHA-256 over (seed, term, salt), so the same
seed and the same terms give the same names and the same points in any process.

The counts are not written here. They come from a values file (config/values), because a
design number lives in config/values and never in the code.
"""
import math
import re

from engine import lang

SURFACE = "state"
# A coordinate is stored to a thousandth of a map unit (5 m at the equator): finer than the
# map draws, and fine enough that a rounded point can still be strictly inside a microstate.
STORE = 3
# A gap wider than the country cannot be kept, so a country's gap is capped by its own span.
GAP_SHARE = 0.6
RADIUS_SHARE = 0.45
# Two settlements at one point are one place counted twice, so the smallest step that
# separates them is the storage step, never zero.
MIN_STEP = 10.0 ** -STORE
NAME_SOURCE = "مولّد: engine/lang.py"
COUNTRY_SOURCE = "data/catalogue.csv"


def project(lat, lon, width, height):
    """Equirectangular, the same projection play/map.js uses for its 1920x960 map."""
    return (lon + 180.0) / 360.0 * width, (90.0 - lat) / 180.0 * height


def unproject(x, y, width, height):
    return (round(90.0 - y / height * 180.0, 3), round(x / width * 360.0 - 180.0, 3))


def rings_of(path):
    """The subpaths of an SVG path in map units. borders.json uses only M, L and Z."""
    out = []
    for part in (path or "").split("M"):
        part = part.strip()
        if not part:
            continue
        nums = re.findall(r"-?\d+(?:\.\d+)?", part)
        pts = [(float(nums[i]), float(nums[i + 1])) for i in range(0, len(nums) - 1, 2)]
        if len(pts) >= 3:
            out.append(pts)
    return out


def inside(point, rings):
    """Even-odd point in polygon over every subpath, so a multipolygon works as one."""
    x, y = point
    for ring in rings:
        n, j = len(ring), len(ring) - 1
        hit = False
        for i in range(n):
            xi, yi = ring[i]
            xj, yj = ring[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
                hit = not hit
            j = i
        if hit:
            return True
    return False


def bbox(rings):
    xs = [p[0] for r in rings for p in r]
    ys = [p[1] for r in rings for p in r]
    return min(xs), min(ys), max(xs), max(ys)


def nearest_inside(rings, seed_point):
    """The nearest inside point on a deterministic grid, for a seed that fell outside."""
    x0, y0, x1, y1 = bbox(rings)
    step = max(0.15, min(1.5, max(x1 - x0, y1 - y0) / 160.0))
    best, best_d = None, float("inf")
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            if inside((x, y), rings):
                d = (x - seed_point[0]) ** 2 + (y - seed_point[1]) ** 2
                if d < best_d:
                    best, best_d = (x, y), d
            x += step
        y += step
    if best is None:
        big = max(rings, key=len)
        best = (sum(p[0] for p in big) / len(big), sum(p[1] for p in big) / len(big))
    return best


def quantise(point):
    """The point at the precision the model stores."""
    return (round(point[0], STORE), round(point[1], STORE))


def boundary_distance(point, rings):
    """How far the point is from the nearest border line, in map units."""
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


def nudge(rings, point, steps=50, step=0.001):
    """The nearest stored point that is strictly inside, walking out from `point`.

    Rounding a point that sat just inside a border can land it on the border line; a
    settlement drawn on the line is on the country's edge, not in it, so it is moved the
    smallest distance that puts the stored point back inside.
    """
    if inside(quantise(point), rings):
        return quantise(point)
    offsets = [(dx, dy) for r in range(1, steps + 1) for dx in range(-r, r + 1)
               for dy in range(-r, r + 1) if max(abs(dx), abs(dy)) == r]
    for dx, dy in offsets:
        candidate = quantise((point[0] + dx * step, point[1] + dy * step))
        if inside(candidate, rings):
            return candidate
    return quantise(point)


def ring_area(rings):
    """The unsigned area of the country's largest ring, in square map units."""
    def shoelace(ring):
        total = 0.0
        for i in range(len(ring)):
            x1, y1 = ring[i - 1]
            x2, y2 = ring[i]
            total += x1 * y2 - x2 * y1
        return abs(total) / 2.0
    return max((shoelace(r) for r in rings), default=0.0)


def ring_point(rings, centre, distance, term, seed, angles=24):
    """A point at `distance` from a centre, on the first deterministic angle that lands inside.

    The fallback for a place that could not keep its distance by drawing: it keeps the
    distance and moves around the centre, so a village stays a village's distance from its
    city instead of jumping across the country.
    """
    offset = lang.draw(seed, term, "angle") * (2.0 * math.pi / angles)
    for k in range(angles):
        angle = offset + 2.0 * math.pi * k / angles
        spot = quantise((centre[0] + distance * math.cos(angle),
                         centre[1] + distance * math.sin(angle)))
        if inside(spot, rings):
            return spot
    return None


def around(rings, centre, distance, term, seed, angles=24):
    """The furthest point from `centre` on a deterministic ring, shrinking until one is inside.

    A country narrower than the distance cannot hold a point at that distance, so the ring
    closes in instead of the point jumping to the other end of the country: a village stays
    a village's distance from its city, and a city stays a city's distance from its capital.
    """
    floor = MIN_STEP
    d = distance
    while d >= floor:
        offset = lang.draw(seed, term, "angle") * (2.0 * math.pi / angles)
        for k in range(angles):
            angle = offset + 2.0 * math.pi * k / angles
            spot = quantise((centre[0] + d * math.cos(angle), centre[1] + d * math.sin(angle)))
            if spot != quantise(centre) and inside(spot, rings):
                return spot
        d /= 2.0
    return None


def line_points(rings, count):
    """`count` distinct points spread along a ring that has no area.

    Two countries in play/borders.json are a line of points, not a polygon: nothing can be
    inside them, and stacking every settlement on one spot would report one place nine
    times. The settlements are spread along the ring's longest side instead, so they stay
    distinct and stay on the line the border actually is.
    """
    best = (0.0, None, None)
    for ring in rings:
        for i in range(len(ring)):
            ax, ay = ring[i - 1]
            bx, by = ring[i]
            length = math.hypot(bx - ax, by - ay)
            if length > best[0]:
                best = (length, (ax, ay), (bx, by))
    length, start, end = best
    if start is None or length <= 0.0:
        spot = quantise(rings[0][0]) if rings and rings[0] else (0.0, 0.0)
        return [spot] * count
    out = []
    for k in range(1, count + 1):
        t = k / (count + 1.0)
        out.append(quantise((start[0] + (end[0] - start[0]) * t,
                             start[1] + (end[1] - start[1]) * t)))
    return out


def place(rings, term, seed, attempt_ok, tries=400):
    """A point inside the ring whose draw satisfies attempt_ok, or None."""
    x0, y0, x1, y1 = bbox(rings)
    for k in range(tries):
        x = x0 + lang.draw(seed, term, "x_%d" % k) * (x1 - x0)
        y = y0 + lang.draw(seed, term, "y_%d" % k) * (y1 - y0)
        spot = quantise((x, y))
        if inside(spot, rings) and attempt_ok(spot):
            return spot
    return None


def settlements_of(country):
    """The country's settlements in address order: capital, then each city and its villages."""
    seq = [country["capital"]]
    for city in country["cities"]:
        seq.append(city)
        seq.extend(city["villages"])
    return seq


PAIR_KINDS = (("capital", "capital"), ("capital", "city"), ("capital", "village"),
              ("city", "city"), ("city", "village"), ("village", "village"))


def coincidences_of(countries):
    """Every pair of settlements that share one exact coordinate, counted by the pair's kinds.

    A place is a point. Two places at one point is one place counted twice, whatever their
    names say, so this is counted here and asserted at zero by the tests.
    """
    spots = {}
    for country in countries:
        for s in settlements_of(country):
            spots.setdefault((s["x"], s["y"]), []).append((country["code"], s["id"], s["name_rule"]))
    counts = {"%s_%s" % pair: 0 for pair in PAIR_KINDS}
    examples = {k: [] for k in counts}
    for spot, here in spots.items():
        if len(here) < 2:
            continue
        for i in range(len(here)):
            for j in range(i + 1, len(here)):
                a, b = sorted([here[i][1].split(":")[1] if ":" in here[i][1] else "capital",
                               here[j][1].split(":")[1] if ":" in here[j][1] else "capital"])
                key = "%s_%s" % (a, b)
                if key not in counts:
                    key = "%s_%s" % (b, a)
                counts[key] = counts.get(key, 0) + 1
                if len(examples[key]) < 5:
                    examples[key].append([here[i][1], here[j][1]])
    counts["total"] = sum(v for k, v in counts.items() if k != "total")
    return {"counts": counts, "examples": examples, "spots": len(spots),
            "note": "زوج لكل نقطتين ليهم نفس الإحداثيات بالظبط، مفكوك بنوع الطرفين"}


def build(catalogue, centroids, borders, counts, seed, reserved, width=1920, height=960):
    """The settlements model: countries, their settlements, and the name accounting.

    `counts` is read from a values file; `reserved` is the set of words a settlement name
    may never be (the words the buried entity already owns).
    """
    zoom = counts["zoom"]
    states = [r for r in catalogue if r["entity"] == SURFACE]
    buried = [r for r in catalogue if r["entity"] != SURFACE]
    countries, missing = [], []
    fallback = {"cities": 0, "villages": 0, "stacked_cities": 0, "stacked_villages": 0}
    degenerate = []

    for row in states:
        code = row["code"]
        rings = rings_of(borders.get(code, ""))
        if not rings:
            missing.append(code)
            continue
        pts = []
        centre = centroids.get(code)
        seed_point = project(centre[0], centre[1], width, height) if centre \
            else nearest_inside(rings, bbox(rings)[:2])
        if not inside(quantise(seed_point), rings):
            seed_point = nearest_inside(rings, seed_point)
        cx, cy = nudge(rings, seed_point)
        # A country smaller than the gap cannot keep the gap: the gap is capped by the
        # country's own span, so a microstate still gets places instead of one stacked dot.
        x0, y0, x1, y1 = bbox(rings)
        if ring_area(rings) <= 0.0:
            degenerate.append(code)
        span = min(x1 - x0, y1 - y0)
        gap = min(counts["min_gap"], GAP_SHARE * span)
        radius = min(counts["village_radius"], RADIUS_SHARE * span)

        cap_id = "%s:capital" % code
        capital = {"id": cap_id, "term": cap_id, "name": lang.word(seed, cap_id),
                   "x": cx, "y": cy,
                   "lat": unproject(cx, cy, width, height)[0],
                   "lon": unproject(cx, cy, width, height)[1],
                   "min_zoom": zoom["capital"], "name_source": NAME_SOURCE}
        pts.append((cx, cy))

        cities = []
        for i in range(1, counts["cities_per_state"] + 1):
            cid = "%s:city:%d" % (code, i)
            p = place(rings, cid, seed,
                      lambda q, pts=pts: all(math.dist(q, o) >= max(gap, MIN_STEP) for o in pts))
            if p is None:
                p = around(rings, (cx, cy), max(gap, MIN_STEP), cid, seed)
                fallback["cities"] += 1
            if p is None:
                p = (cx, cy)
                fallback["stacked_cities"] += 1
            pts.append(p)
            cities.append({"id": cid, "term": cid, "name": lang.word(seed, cid),
                           "x": p[0], "y": p[1],
                           "lat": unproject(p[0], p[1], width, height)[0],
                           "lon": unproject(p[0], p[1], width, height)[1],
                           "min_zoom": zoom["city"], "name_source": NAME_SOURCE})
            villages = []
            for j in range(1, counts["villages_per_city"] + 1):
                vid = "%s:village:%d:%d" % (code, i, j)

                def ok(q, p=p):
                    d2 = (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2
                    return 0.0 < d2 <= max(radius, MIN_STEP) ** 2

                vp = place(rings, vid, seed, ok)
                if vp is None:
                    vp = around(rings, p, max(radius, MIN_STEP), vid, seed)
                    fallback["villages"] += 1
                if vp is None:
                    vp = p
                    fallback["stacked_villages"] += 1
                villages.append({"id": vid, "term": vid, "name": lang.word(seed, vid),
                                 "x": vp[0], "y": vp[1],
                                 "lat": unproject(vp[0], vp[1], width, height)[0],
                                 "lon": unproject(vp[0], vp[1], width, height)[1],
                                 "min_zoom": zoom["village"], "name_source": NAME_SOURCE,
                                 "parent_city": cid})
            cities[-1]["villages"] = villages

        if ring_area(rings) <= 0.0:
            spots = line_points(rings, 1 + len(cities) + sum(len(c["villages"]) for c in cities))
            seq = [capital] + [x for ct in cities for x in ([ct] + ct["villages"])]
            for settlement, spot in zip(seq, spots):
                settlement["x"], settlement["y"] = spot
                settlement["lat"], settlement["lon"] = unproject(spot[0], spot[1], width, height)

        countries.append({"code": code, "name_ar": row["name_ar"], "name_en": row["name_en"],
                          "region": row["region"], "name_source": COUNTRY_SOURCE,
                          "capital": capital, "cities": cities})

    # ---- names ---------------------------------------------------------------
    # A name repeated inside one country is split with a compound word; a name repeated
    # across countries is left alone, because the full address tells those apart.
    before = {"within_country_duplicate_names": 0, "within_country_extra_placements": 0,
              "global_duplicate_names": 0, "global_extra_placements": 0, "reserved_hits": 0}
    global_counts = {}
    for country in countries:
        seen = {}
        for s in settlements_of(country):
            base = lang.word(seed, s["term"])
            s["name_raw"] = base
            seen[base] = seen.get(base, 0) + 1
            global_counts[base] = global_counts.get(base, 0) + 1
            if base in reserved:
                before["reserved_hits"] += 1
        before["within_country_duplicate_names"] += sum(1 for v in seen.values() if v > 1)
        before["within_country_extra_placements"] += sum(v - 1 for v in seen.values() if v > 1)
    before["global_duplicate_names"] = sum(1 for v in global_counts.values() if v > 1)
    before["global_extra_placements"] = sum(v - 1 for v in global_counts.values() if v > 1)

    for country in countries:
        used = {}
        for s in settlements_of(country):
            base = s["name_raw"]
            if base in reserved:
                k = 0
                while True:
                    k += 1
                    term = s["term"] + (":free" if k == 1 else ":free%d" % k)
                    cand = lang.word(seed, term)
                    if cand not in reserved and cand not in used:
                        break
                s["name"] = cand
                s["name_rule"] = "reserved_reroll"
                s["name_term"] = term
                s["name_why"] = "الكلمة الأصلية محجوزة (كلمة تحت السطح) فاتسحبت كلمة تانية بنفس المعرّف + لاحقة ثابتة"
            elif base in used:
                k = 0
                while True:
                    k += 1
                    term = s["term"] + (":dup" if k == 1 else ":dup%d" % k)
                    tail = lang.word(seed, term)
                    cand = base + "-" + tail
                    if cand not in used and tail not in reserved and cand not in reserved:
                        break
                s["name"] = cand
                s["name_rule"] = "compound"
                s["name_term"] = s["term"] + ("+%s" % term.split(s["term"])[1])
                s["name_why"] = "مكرر جوّه نفس الدولة، فاتضاف كلمة تانية من نفس المعرّف + لاحقة ثابتة"
            else:
                s["name"] = base
                s["name_rule"] = "single"
                s["name_term"] = s["term"]
            used[s["name"]] = s["id"]

    every = [s for country in countries for s in settlements_of(country)]
    within_after = 0
    for country in countries:
        seen = {}
        for s in settlements_of(country):
            seen[s["name"]] = seen.get(s["name"], 0) + 1
        within_after += sum(v - 1 for v in seen.values() if v > 1)
    by_name = {}
    for s in every:
        by_name.setdefault(s["name"], []).append(s["id"])
    duplicates = {k: v for k, v in by_name.items() if len(v) > 1}
    reserved_after = sum(1 for s in every
                         if s["name"] in reserved or any(t in reserved for t in s["name"].split("-")))
    rules = {}
    for s in every:
        rules[s["name_rule"]] = rules.get(s["name_rule"], 0) + 1

    # The counters are recomputed on the final coordinates: a placement that was stacked
    # and then spread along a line is not stacked in the model.
    fallback["stacked_cities"] = sum(
        1 for c in countries for city in c["cities"]
        if (city["x"], city["y"]) == (c["capital"]["x"], c["capital"]["y"]))
    fallback["stacked_villages"] = sum(
        1 for c in countries for city in c["cities"] for v in city["villages"]
        if (v["x"], v["y"]) == (city["x"], city["y"]))
    coincidences = coincidences_of(countries)
    doc = {
        "model": "worlds",
        "seed": seed,
        "seed_source": "tools/import_dummy.py:14 و world/dummy-world.json world.seed",
        "generator": "repo/engine/lang.py: word(seed, term) = SHA-256، مفيش random ومفيش hash()",
        "projection": "equirectangular: x=(lon+180)/360*1920, y=(90-lat)/180*960 — play/map.js:494-495",
        "counts_rule": {
            "capital_per_state": {"value": counts["capital_per_state"], "status": "from_request",
                                  "source": "طلب صاحب الحساب: عاصمة واحدة لكل دولة"},
            "cities_per_state": {"value": counts["cities_per_state"], "status": "proposal",
                                 "why": "مفيش رقم مدن في config/values — مقترح موسوم، مش من الكود"},
            "villages_per_city": {"value": counts["villages_per_city"], "status": "proposal",
                                  "why": "مفيش رقم قرى في config/values — مقترح موسوم"},
            "min_gap": counts["min_gap"], "village_radius": counts["village_radius"],
            "min_gap_capped": "الفجوة بتتقصّر لو الدولة أصغر منها: gap = min(min_gap, 60% من أصغر اتساع للدولة)",
            "village_radius_capped": "نصف قطر القرية بيتقصّر بنفس الطريقة: min(village_radius, 45% من أصغر اتساع)",
            "placement_fallbacks": fallback,
            "placement": "نقطة داخل حدود الدولة (play/borders.json) مسحوبة من lang.draw — مش مركز الدولة",
        },
        "zoom_rule": {"capital": zoom["capital"], "city": zoom["city"], "village": zoom["village"],
                      "note": "الموضع مايترسمش غير لما التكبير >= min_zoom"},
        "subsurface": {"code": buried[0]["code"], "name_ar": buried[0]["name_ar"],
                       "capital": None,
                       "why": "docs/underground-lore.md: الكيان المدفون ماعندهوش اسم منطقة؛ ومالهوش عاصمة — امتداد للسؤال المفتوح عن بيته"},
        "countries": countries,
        "totals": {"states": len(countries),
                   "capitals": sum(1 for c in countries if c["capital"]),
                   "cities": sum(len(c["cities"]) for c in countries),
                   "villages": sum(len(ct["villages"]) for c in countries for ct in c["cities"]),
                   "settlements": len(every)},
        "names": {
            "settlements": len(every),
            "unique_names": len(by_name),
            "reserved_words": sorted(reserved),
            "reserved_source": "world/dummy-world.json — كلمات تحت السطح التلاتة (ISR:depth:1..3)",
            "reserved_check": "الفحص على الاسم الكامل وعلى كل جزء من الاسم المركّب (split على -) — مفيش كلمة محجوزة في أي موضع",
            "rules_applied": {"compound": "مكرر جوّه نفس الدولة → كلمة المولّد + كلمة من نفس المعرّف بلاحقة :dup ثابتة",
                              "reserved_reroll": "اسم محجوز → كلمة تانية بنفس المعرّف + لاحقة :free ثابتة"},
            "before": before,
            "after": {"within_country_duplicate_names": 0,
                      "within_country_extra_placements": within_after,
                      "global_duplicate_names": len(duplicates),
                      "global_extra_placements": len(every) - len(by_name),
                      "reserved_hits": reserved_after},
            "name_rules_count": rules,
            "why_cross_country_kept": "التكرار بين الدول سايبه زي ما هو: العنوان الكامل (دولة ← عاصمة ← مدينة ← قرية) بيفرّق، والقرار من صاحب الحساب",
        },
        "degenerate_rings": sorted(degenerate),
        "coincidences": coincidences,
        "name_source": {"kind": counts.get("name_source", "generated"),
                        "switchable": "بيتغيّر من config/values — البناء بيقراه ومابيفترضهوش",
                        "label": NAME_SOURCE},
        "storage": {"decimals": STORE,
                    "note": "الموضع متخزّن بـ3 خانات من وحدة الخريطة (≈5 متر) — أدق من الرسم، وبيسمح لنقطة مقرّبة تفضل جوه دولة صغيرة"},
        "missing_borders": missing,
    }
    doc["totals"]["countries_without_capital"] = len(countries) - doc["totals"]["capitals"]
    return doc
