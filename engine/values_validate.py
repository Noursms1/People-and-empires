"""One owner per fact in the values payload.

The named cap has a single owner: the category detail. The totals are derived from it, and the
loader refuses a payload whose detail does not add up. Advisers live inside the government
category, so an adviser count larger than that category is refused rather than silently
overspending the cap.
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


def violations(payload):
    """Every way the payload can hold the same fact twice, or spend more than the cap."""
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
    return out
