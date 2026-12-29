"""The capability sheet: what a seat may offer, computed from the engine's own fields.

A seat's ceiling is not a number it writes; it is read from the country the engine owns, on
the same rule the tick uses: a line whose inputs are missing says ``no_reading`` and cannot
be offered from, because a missing reading is not a zero.

Each line names the fields it was computed from (``basis``) and the last tick it is valid
for (``expires_tick``: the end of the current game year). ``committed`` is filled by the
verifier from the seat's active commitments, so the same quantity cannot be promised twice.

The lines the engine cannot support are here too, and they say so: transit is display
geometry in ``play/borders.json``, not ownership; the council seats are a number in the
values file that no code assigns; there is no stock of information in the engine at all
(the information line is computed from the ledger, by the verifier, not from here).
"""
from __future__ import annotations

# resource, unit, the engine fields the line is computed from
ENGINE_LINES = (
    ("money", "gdp_pct", ("tax", "service_pct", "mil_share")),
    ("food_kcal", "kcal_person_day", ("food_cap",)),
    ("energy", "self_sufficiency_pct", ("energy",)),
    ("personnel", "persons", ("personnel",)),
    ("equipment", "index_points", ("equip",)),
)

NO_ENGINE_LINE = {
    "transit_days": "play/borders.json is display geometry, not ownership: no seat holds a corridor",
    "council_vote": "config/values names 12 council seats and no code assigns one",
}

# The one line the engine cannot count and the verifier can: a seat holds the records it
# sent or received, so its stock of information is a count over the ledger, not a field.
LEDGER_LINE = "intel"
LEDGER_LINE_UNIT = "references"
LEDGER_LINE_RULE = "the engine holds no stock of information: the line is counted from the ledger"


def country(world, code):
    for c in world["countries"]:
        if c.code == code:
            return c
    return None


def expires_tick(tick, values):
    """The end of the current game year: the sheet is redrawn once a year."""
    per = int(values["terms"]["ticks_per_year"])
    return ((int(tick) - 1) // per) * per + per


def _line(resource, unit, available, basis, expires, rule=None):
    no_reading = available is None
    return {"resource": resource, "unit": unit, "available": available,
            "committed": 0.0, "expires_tick": expires,
            "basis": list(basis), "coverage": "missing" if no_reading else "known",
            "no_reading": no_reading, "rule": rule}


def engine_lines(world, code, tick, values, formulas):
    """The sheet's engine-backed lines, one per resource, with its basis named."""
    c = country(world, code)
    expires = expires_tick(tick, values)
    lines = {}
    if c is None:
        for resource, unit, _basis in ENGINE_LINES:
            lines[resource] = _line(resource, unit, None, (), expires,
                                    "the seat has no country in the world")
        for resource, why in NO_ENGINE_LINE.items():
            unit = {"transit_days": "days_per_year", "council_vote": "votes"}[resource]
            lines[resource] = _line(resource, unit, None, (), expires, why)
        lines[LEDGER_LINE] = _line(LEDGER_LINE, LEDGER_LINE_UNIT, None, (), expires,
                                   LEDGER_LINE_RULE)
        return lines

    for resource, unit, basis in ENGINE_LINES:
        known = all(getattr(c, name, None) is not None for name in basis)
        available = None
        rule = None
        if known:
            if resource == "money":
                # what the budget frees: revenue less the two spending shares, in GDP points
                available = max(0.0, c.tax - (c.service_pct * 100 + c.mil_share))
                rule = "tax - (service_pct x 100 + mil_share), in GDP points per year"
            elif resource == "food_kcal":
                available = c.food_cap - formulas["satisfaction.kcal_need"]
                rule = "food_supply_kcal - the daily kcal need, per person per day"
            elif resource == "energy":
                available = c.energy - 100
                rule = "energy self-sufficiency above the need, in points"
            elif resource == "personnel":
                available = c.personnel
                rule = "mil_personnel, persons"
            else:
                available = c.equip
                rule = "equipment_index, points"
        else:
            rule = "no reading for " + ", ".join(
                name for name in basis if getattr(c, name, None) is None)
        lines[resource] = _line(resource, unit, available, basis, expires, rule)

    for resource, why in NO_ENGINE_LINE.items():
        unit = {"transit_days": "days_per_year", "council_vote": "votes"}[resource]
        lines[resource] = _line(resource, unit, None, (), expires, why)
    lines[LEDGER_LINE] = _line(LEDGER_LINE, LEDGER_LINE_UNIT, None, (), expires,
                               LEDGER_LINE_RULE)
    return lines
