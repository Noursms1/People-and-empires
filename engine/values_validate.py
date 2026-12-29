"""One owner per fact in the values payload, and one kind of constant in the formulas block.

The formulas block holds coefficients. A policy, an initial state or a rule that lives there is a
number with a decision behind it wearing a formula's clothes, and the loader refuses it. A constant
whose type nobody declared is refused too: an unknown type is not a coefficient.

The three freedom weights are a set, not three numbers: present together, each greater than zero and
at most one, and adding up to one. Equality is the declared rule for v0.5, but it is a values change,
not something this check freezes: a later version may move them, and the check still holds the sum.
"""

CATEGORY_PREFIX = "named_category_"
ADVISERS = {"advisers_full": ("full", "named_category_government"),
            "advisers_light": ("light", "named_category_government_light")}


def _life(payload, block):
    return payload.get(block, {}).get("life", {})


def category_totals(payload):
    samples = _life(payload, "samples")
    full = sum(v["value"] for k, v in samples.items() if k.startswith(CATEGORY_PREFIX) and not k.endswith("_light"))
    light = sum(v["value"] for k, v in samples.items() if k.startswith(CATEGORY_PREFIX) and k.endswith("_light"))
    return {"full": full, "light": light}


def violations(payload, declared_types=None):
    """Every way the payload can hold the same fact twice, spend more than the cap, or put a
    constant that is not a coefficient in the formulas block. The type check runs only when the
    declared types are supplied: without them there is nothing to check against."""
    out = []
    samples = _life(payload, "samples")
    derived = payload.get("derived", {})
    totals = category_totals(payload)

    if "named_cap_full" in samples or "named_cap_light" in samples:
        out.append("the cap total is signed next to the detail: one owner only")
    if derived.get("named_cap_full", {}).get("expect") not in (None, totals["full"]):
        out.append("detail does not add up to the declared full cap: %s != %s" % (totals["full"], derived["named_cap_full"]["expect"]))
    if derived.get("named_cap_light", {}).get("expect") not in (None, totals["light"]):
        out.append("detail does not add up to the declared light cap: %s != %s" % (totals["light"], derived["named_cap_light"]["expect"]))

    for key, (tier, category) in ADVISERS.items():
        if key in samples:
            cap = samples.get(category, {}).get("value")
            if cap is not None and samples[key]["value"] > cap:
                out.append("%s (%s) exceeds %s (%s)" % (key, samples[key]["value"], category, cap))

    for path in ("formulas", "samples", "schema", "performance"):
        for k, v in _life(payload, path).items():
            if v.get("value") in (None, "", "غير مقرر", "undecided"):
                out.append("undecided constant inside the payload: %s.%s" % (path, k))
    if declared_types is not None:
        for v in formula_type_violations(payload, declared_types):
            out.append("%s: %s" % (v["code"], v["name"]))
    return out


FORMULAS_ALLOWED_TYPES = ("معامل كوني",)
FORMULA_TYPE_CODES = {
    "حد سياسة": "formula_type_policy",
    "حالة أولية": "formula_type_initial_state",
    "قاعدة قانونية أو مخطط": "formula_type_rule",
}
FREEDOM_WEIGHTS = ("vdem_v2x_freexp_altinf", "vdem_v2x_frassoc_thick", "vdem_v2x_suffr")


def formula_type_violations(payload, declared_types):
    """Every constant in `formulas` must declare a type, and only a coefficient may live there.

    `declared_types` maps a constant's path (`satisfaction.weight_food`) or its bare name to the type
    the record gives it. An entry may also carry its own `type`. Nothing is assumed from the block a
    constant sits in: the block is what is being checked.
    """
    out = []
    types = declared_types if isinstance(declared_types, dict) else {}
    for block, entries in (payload.get("formulas") or {}).items():
        if not isinstance(entries, dict):
            continue
        for name, entry in entries.items():
            if name.startswith("_"):
                continue  # a note, not a constant
            path = "%s.%s" % (block, name)
            # A constant is in scope when the record has a row for it (by path or by name) or when the
            # entry names its row. A constant older than the inventory is out of scope: there is no row
            # to carry its type, and inventing one here would be the check writing the record.
            declared = None
            if path in types or name in types:
                declared = types.get(path, types.get(name))
            elif isinstance(entry, dict) and entry.get("doc_name"):
                declared = entry.get("type")
            else:
                continue
            if not declared:
                out.append({"code": "formula_type_unknown", "name": path, "type": None,
                            "detail": "the constant carries no declared type"})
            elif declared not in FORMULAS_ALLOWED_TYPES:
                out.append({"code": FORMULA_TYPE_CODES.get(declared, "formula_type_forbidden"),
                            "name": path, "type": declared,
                            "detail": "%s may not live in the formulas block" % declared})
    return out


def freedom_weight_violations(weights, tolerance=1e-9):
    """The three freedom weights: all present, each in (0, 1], and summing to one."""
    if not isinstance(weights, dict):
        return [{"code": "freedoms_weights_missing", "name": "freedoms", "detail": "no weights block"}]
    out, values = [], {}
    for name in FREEDOM_WEIGHTS:
        entry = weights.get(name)
        value = entry.get("value") if isinstance(entry, dict) else entry
        if value is None:
            out.append({"code": "freedoms_weight_missing", "name": name, "detail": "no weight for this component"})
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not (0 < value <= 1):
            out.append({"code": "freedoms_weight_out_of_bounds", "name": name, "value": value,
                        "detail": "a weight must be greater than zero and at most one"})
            continue
        values[name] = float(value)
    if len(values) == len(FREEDOM_WEIGHTS):
        total = sum(values.values())
        if abs(total - 1.0) > tolerance:
            out.append({"code": "freedoms_weights_sum_not_one", "name": "freedoms", "sum": total,
                        "detail": "the three weights must add up to one"})
    return out
