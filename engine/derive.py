"""Derived fields: computed from inputs, never read, never filled in.

The same functions run at import (tick 0) and inside the tick, so a derived field
cannot quietly become available later because the tick happened to compute it.
If the inputs are present, the value exists; if they are not, the field stays
unknown and says which input was missing.

Every coefficient comes from the values file (engine/formulas.py). A satisfaction
score always carries its coverage: the weight of the components that were present,
out of 100, and the names of the ones that were not.
"""
COMPONENTS = ("food", "jobs", "security", "services", "corruption", "tax", "freedoms")


def cl(x, lo, hi):
    return max(lo, min(hi, x))


def weights(f):
    return {name: f["satisfaction.weight_" + name] for name in COMPONENTS}


def gdp_per_capita(gdp, pop):
    if gdp is None or not pop:
        return None, "gdp_nominal or pop_total missing"
    return gdp / pop, None


def satisfaction_scores(*, kcal, unemployment, institutions, tax_burden, freedoms,
                        gdppc, cleanliness_index, service_spend_pc, f, war=0.0, inflation=None,
                        surface=True):
    """Seven component scores, their weighted mean, the missing names and the coverage.

    Coverage comes back in two parts: the weight resting on readings, and the weight
    resting on an assumption. `service_share` fills in for a missing spending reading,
    so a score built on it is not the same as one built on readings, and the two are
    never added into one number.

    `surface` says whether the entity is a surface state. A subsurface entity has no
    surface services: the component is unknown for it, and it is never put on an
    assumption, because there is no reading that could exist to replace.
    """
    w = weights(f)
    parts = {}
    parts["food"] = None if kcal is None else cl(
        f["satisfaction.food_base"]
        + f["satisfaction.food_slope"] * (cl(kcal / f["satisfaction.kcal_need"], 0,
                                             f["satisfaction.food_ratio_cap"]) - 1), 0, 100)
    parts["jobs"] = None if unemployment is None else cl(
        f["satisfaction.jobs_base"] - f["satisfaction.jobs_slope"] * unemployment, 0, 100)
    assumed = set()
    need = None if gdppc is None else (f["satisfaction.need_base"]
                                       + f["satisfaction.need_slope"] * gdppc)
    if not surface:
        parts["services"] = None
    elif gdppc is None:
        parts["services"] = None
    elif service_spend_pc is not None:
        parts["services"] = cl(100 * service_spend_pc / need, 0, 100)
    else:
        # the spending reading is missing: the design share stands in for it, and the
        # component is marked as resting on an assumption, never on a reading
        parts["services"] = cl(100 * (gdppc * f["satisfaction.service_share"]) / need, 0, 100)
        assumed.add("services")
    parts["security"] = None if institutions is None else cl(
        f["satisfaction.security_base"]
        + f["satisfaction.security_slope"] * (institutions - f["satisfaction.security_midpoint"])
        - f["satisfaction.security_war_penalty"] * war, 0, 100)
    # cleanliness_index is CPI as published: high means clean, the same direction as
    # the corruption score, so no inversion happens on this path
    parts["corruption"] = None if cleanliness_index is None else cl(cleanliness_index, 0, 100)
    parts["tax"] = None if tax_burden is None else cl(
        f["satisfaction.tax_base"] - f["satisfaction.tax_slope"] * tax_burden, 0, 100)
    parts["freedoms"] = freedoms
    present = {k: v for k, v in parts.items() if v is not None}
    missing = sorted(k for k in parts if k not in present)
    if not present:
        return parts, None, missing, 0.0, 0.0, 100.0, sorted(assumed)
    total = sum(w[k] * v for k, v in present.items())
    weight = sum(w[k] for k in present)
    score = total / weight
    if inflation is not None:
        score -= f["satisfaction.inflation_penalty"] * max(
            0.0, inflation - f["satisfaction.inflation_free"])
    known = round(100 * sum(w[k] for k in present if k not in assumed), 1)
    on_assumption = round(100 * sum(w[k] for k in present if k in assumed), 1)
    not_known = round(100 - known - on_assumption, 1)
    return parts, cl(score, 0, 100), missing, known, on_assumption, not_known, sorted(assumed)
