"""Formula coefficients, read from the values file.

Every design number the engine uses lives in config/values/<version>.json under
`formulas`, divided by system. This module reads that block and flattens it to
`system.name` keys. Nothing here has a default: a missing or unnamed coefficient
is an error, not a fallback.
"""

SYSTEMS = ("satisfaction", "population", "economy", "debt",
           "legitimacy", "stability", "military", "research")


class FormulasError(Exception):
    pass


def coefficients(values):
    block = (values or {}).get("formulas")
    if not block:
        raise FormulasError("the values file has no formulas block")
    out = {}
    for system in SYSTEMS:
        if system not in block:
            raise FormulasError("formulas.%s is missing" % system)
        for name, spec in block[system].items():
            if name.startswith("_"):
                continue
            for key in ("value", "unit", "meaning"):
                if key not in spec or spec[key] in (None, ""):
                    raise FormulasError("formulas.%s.%s has no %s" % (system, name, key))
            if isinstance(spec["value"], bool) or not isinstance(spec["value"], (int, float)):
                raise FormulasError("formulas.%s.%s is not a number" % (system, name))
            out["%s.%s" % (system, name)] = spec["value"]
    return out


def listing(values):
    """Every coefficient as rows, for the generated document."""
    rows = []
    for system in SYSTEMS:
        for name, entry in (values.get("formulas") or {}).get(system, {}).items():
            if name.startswith("_"):
                rows.append((system, "-", "-", "-", entry))
                continue
            rows.append((system, name, entry["value"], entry["unit"], entry["meaning"]))
    return rows
