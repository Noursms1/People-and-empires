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


def build(record, f):
    """One world: every country in the record, all at the full tier."""
    return tick.build_world(record, {c["code"] for c in record["countries"]}, f)


def text_of(value):
    """How a number is written on the screen. Nothing here decides a value."""
    if value is None:
        return "—"
    if isinstance(value, str):
        return value
    if isinstance(value, int):
        return format(value, ",d")
    return format(value, ",.%df" % RATIO_DECIMALS)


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
    """Thirteen points: month 0 as the baseline, then one per tick, held in memory only.

    Nothing is written and nothing is read back: a fresh world is built from the record
    on every call, so the path always starts at month 0.
    """
    world = build(record, f)
    points = [point(world, f)]
    for _ in range(ticks):
        tick.step(world, world["world"]["tick"] + 1)
        points.append(point(world, f))
    return {
        "dummy": record["world"]["dummy"],
        "label": record["world"].get("label"),
        "values_version": (record["world"].get("values") or {}).get("version"),
        "session_only": True,
        "columns": [{"key": key, "label": LABELS[key]} for key in INDICATORS],
        "points": points,
        "first_month": points[0]["month"],
        "last_month": points[-1]["month"],
    }


def advance(world, f, record):
    """One tick: the engine's own step, one month, and nothing else."""
    before = payload(world, f, record)
    tick.step(world, world["world"]["tick"] + 1)
    return before, payload(world, f, record)
