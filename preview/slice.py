"""An exploratory playable slice: one dummy world, one button, one month per tick.

Not phase 1, and not a design decision. It adds no mechanic, no layer, no person
and no number of its own: every value the screen shows is returned by the engine
for the world in world/dummy-world.json, a record that labels itself dummy.

What the screen takes, and from where:
  month    world["world"]["tick"]   - engine/tick.py opens by naming one tick as one month of the world
  states   len(world["countries"])  - the countries the engine built from the record
  digest   tick.state_hash(world)   - the world's identity, as a snapshot and a restart must agree on it
  numbers  tick.summary(world, f)   - pop_bn, gdp_tn, sat_mean, crisis, unknown_sat, and the satisfaction coverage
The tick itself is tick.step(world, month + 1): one call, one month, nothing else.
Satisfaction and its coverage are derive.satisfaction_scores(), which the tick and the importer share.
"""
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import formulas, tick, values  # noqa: E402

WORLD = os.path.join(ROOT, "world", "dummy-world.json")

# Presentation only: the label each engine value is shown under, and the decimals a
# ratio is written with. No game number is chosen here; the values come from the engine.
LABELS = {
    "month": "الشهر",
    "states": "عدد الدول",
    "digest": "بصمة العالم",
    "pop_bn": "السكان (مليار)",
    "gdp_tn": "الناتج (تريليون)",
    "sat_mean": "متوسط الرضا",
    "crisis": "دول في أزمة",
    "unknown_sat": "دول بلا رضا معروف",
    "known_mean": "رضا مبني على قراءات (٪)",
    "assumed_mean": "رضا مبني على افتراض (٪)",
    "missing_mean": "وزن ناقص (٪)",
    "resting_on_an_assumption": "دول فيها افتراض",
    "partial_known": "دول بتغطية جزئية",
    "full_known": "دول بتغطية كاملة",
}
RATIO_DECIMALS = 3

# The five world indicators the slice shows, and the path shows per month.
INDICATORS = ("pop_bn", "gdp_tn", "sat_mean", "crisis", "unknown_sat")
PATH_TICKS = 12


def coefficients():
    """The coefficients the engine resolves for itself, from config/values."""
    return formulas.coefficients(values.resolve()["values"])


def load_record(path=WORLD):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


PRIMARY = "EGY"                 # the country he named
SNAPSHOT_MONTHS = (0, 1, 12)    # the months the country view shows


def full_seat_count():
    """The engine's own split: the first full_seats countries in catalogue order are full tier."""
    return values.resolve()["values"]["world"]["full_seats"]


def build(record, f):
    """One world, split the way the engine's own dummy runner splits it.

    tools/tick_dummy.py:23 takes the first values.world.full_seats codes as the full tier and
    leaves the rest light, so a light country exists to compare against.
    """
    codes = [c["code"] for c in record["countries"]]
    return tick.build_world(record, set(codes[:full_seat_count()]), f)


def comparison_code(record):
    """The first light-tier country in catalogue order."""
    codes = [c["code"] for c in record["countries"]]
    return codes[full_seat_count()]


def country_of(world, code):
    return next(c for c in world["countries"] if c.code == code)


def state_of(world, code):
    """The fifteen state keys for one country, read off the engine's own object."""
    country = country_of(world, code)
    # deepcopy: the log and the two name lists are live objects, and a snapshot must be a moment
    return {key: copy.deepcopy(getattr(country, key)) for key in tick.STATE_KEYS}


def held_reason(country):
    """Why a state key cannot move, as the engine's own guards say it."""
    out = {}
    if country.legit is None:
        out["legit"] = ("الشرعية: مفيش قراءة ليها في السجل، والمحرك مابيخترعش قيمة — "
                        "الكتلة كلها مشغّلة بس لو الشرعية موجودة (tick.py:191)")
    elif country.freedoms is None:
        out["legit"] = ("الشرعية: مؤشر الحريات مجهول، فالمحرك بيثبّتها مكانها (tick.py:192-193)")
    if country.opp is None:
        out["opp"] = "المعارضة: مفيش قراءة ليها في السجل (tick.py:200)"
    elif country.legit is None:
        out["opp"] = "المعارضة: محتاجة شرعية، والشرعية مجهولة (tick.py:200)"
    if country.stab is None:
        out["stab"] = ("الاستقرار: مفيش قراءة ليه، والمحرك بيحسبه من الشرعية والمؤسسات والمعارضة "
                       "(tick.py:214-221)")
    elif country.legit is None or country.inst is None or country.opp is None:
        out["stab"] = "الاستقرار: محتاج شرعية ومؤسسات ومعارضة، وواحد منهم مجهول (tick.py:214-221)"
    return out


def text_of(value):
    """How a value is written on the screen. Nothing here decides a value."""
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "أيوه" if value else "لأ"
    if isinstance(value, int):
        return format(value, ",d")
    if isinstance(value, float):
        return format(value, ",.%df" % RATIO_DECIMALS)
    if isinstance(value, (list, tuple)):
        return " · ".join(text_of(item) for item in value) if value else "—"
    if isinstance(value, dict):
        return " · ".join("%s=%s" % (key, text_of(value[key])) for key in sorted(value)) if value else "—"
    return str(value)


def display_text(key, value):
    """How one state key is written on the screen.

    Every key is written as its value, except the engine's own log, which is a list that grows
    with every tick: it is written as its last note with the number of notes before it.
    """
    if key == "log" and isinstance(value, list):
        if not value:
            return "—"
        return "%d ملاحظة · آخرها: %s" % (len(value), value[-1])
    return text_of(value)


def _line(key, value, label=None):
    return {"key": key, "label": label or LABELS[key], "text": text_of(value), "value": value}


def payload(world, f, record):
    """What the screen shows: the engine's numbers, plus the record's own dummy label."""
    s = tick.summary(world, f)
    cov = s["satisfaction_coverage"]
    lines = [
        _line("month", world["world"]["tick"]),
        _line("states", len(world["countries"])),
        _line("digest", tick.state_hash(world)),
    ]
    for key in ("pop_bn", "gdp_tn", "sat_mean", "crisis", "unknown_sat"):
        lines.append(_line(key, s[key]))
    for key in ("known_mean", "assumed_mean", "missing_mean",
                "resting_on_an_assumption", "partial_known", "full_known"):
        lines.append(_line(key, cov[key]))
    return {
        "dummy": record["world"]["dummy"],
        "label": record["world"].get("label"),
        "values_version": (record["world"].get("values") or {}).get("version"),
        "month": world["world"]["tick"],
        "states": len(world["countries"]),
        "digest": tick.state_hash(world),
        "lines": lines,
    }


def point(world, f):
    """One point on the path: the month, and the same five indicators, from summary()."""
    s = tick.summary(world, f)
    return {"month": world["world"]["tick"],
            "cells": [_line(key, s[key]) for key in INDICATORS]}


def path(record, f, ticks=PATH_TICKS):
    """The thirteen points on their own, for a caller that wants only the path."""
    return run(record, f, ticks)["path"]


def run(record, f, ticks=PATH_TICKS):
    """One world, one run: the thirteen path points and two countries at months 0, 1 and 12.

    Held in memory only. Nothing is written and nothing is read back: a fresh world is built
    from the record on every call, so the run always starts at month 0.
    """
    world = build(record, f)
    codes = [PRIMARY, comparison_code(record)]
    names = {c["code"]: c for c in record["countries"]}
    held = {code: held_reason(country_of(world, code)) for code in codes}
    snapshots = {code: {0: state_of(world, code)} for code in codes}
    points = [point(world, f)]
    for _ in range(ticks):
        tick.step(world, world["world"]["tick"] + 1)
        month = world["world"]["tick"]
        points.append(point(world, f))
        if month in SNAPSHOT_MONTHS:
            for code in codes:
                snapshots[code][month] = state_of(world, code)

    countries = []
    for code in codes:
        country = country_of(world, code)
        rows = []
        for key in tick.STATE_KEYS:
            first = snapshots[code][0][key]
            second = snapshots[code][1][key]
            last = snapshots[code][SNAPSHOT_MONTHS[-1]][key]
            rows.append({
                "key": key,
                "texts": [display_text(key, first), display_text(key, second), display_text(key, last)],
                "moved_first_step": second != first,
                "moved_to_last": last != first,
            })
        entry = names[code]
        countries.append({
            "code": code,
            "name_ar": entry.get("name_ar"),
            "name_en": entry.get("name_en"),
            "tier": country.tier,
            "tier_note": ("دولة خفيفة: دخل الفرد مثبّت بالتصميم، فالناتج بيمشي مع السكان "
                          "(tick.py:165-168)" if country.tier == "light" else None),
            "months": list(SNAPSHOT_MONTHS),
            "rows": rows,
            "held": held[code],
        })

    return {
        "dummy": record["world"]["dummy"],
        "label": record["world"].get("label"),
        "values_version": (record["world"].get("values") or {}).get("version"),
        "session_only": True,
        "path": {
            "columns": [{"key": key, "label": LABELS[key]} for key in INDICATORS],
            "points": points,
            "first_month": points[0]["month"],
            "last_month": points[-1]["month"],
        },
        "countries": countries,
        "world_note": ("مؤشر الحريات والمعارضة والشرعية والاستقرار والمؤسسات: صفر قراءات في "
                       "السجل ده لكل ال%d دولة، فالمحرك مابيخترعش أرقام بدالها."
                       % len(record["countries"])),
    }


def advance(world, f, record):
    """One tick: the engine's own step, one month, and nothing else."""
    before = payload(world, f, record)
    tick.step(world, world["world"]["tick"] + 1)
    return before, payload(world, f, record)
