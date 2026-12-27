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
                        gdppc, f, war=0.0, inflation=None):
    """Seven component scores, their weighted mean, the missing names and the coverage."""
    w = weights(f)
    parts = {}
    parts["food"] = None if kcal is None else cl(
        f["satisfaction.food_base"]
        + f["satisfaction.food_slope"] * (cl(kcal / f["satisfaction.kcal_need"], 0,
                                             f["satisfaction.food_ratio_cap"]) - 1), 0, 100)
    parts["jobs"] = None if unemployment is None else cl(
        f["satisfaction.jobs_base"] - f["satisfaction.jobs_slope"] * unemployment, 0, 100)
    parts["services"] = None if gdppc is None else cl(
        100 * (gdppc * f["satisfaction.service_share"])
        / (f["satisfaction.need_base"] + f["satisfaction.need_slope"] * gdppc), 0, 100)
    parts["security"] = None if institutions is None else cl(
        f["satisfaction.security_base"]
        + f["satisfaction.security_slope"] * (institutions - f["satisfaction.security_midpoint"])
        - f["satisfaction.security_war_penalty"] * war, 0, 100)
    parts["corruption"] = institutions
    parts["tax"] = None if tax_burden is None else cl(
        f["satisfaction.tax_base"] - f["satisfaction.tax_slope"] * tax_burden, 0, 100)
    parts["freedoms"] = freedoms
    present = {k: v for k, v in parts.items() if v is not None}
    missing = sorted(k for k in parts if k not in present)
    if not present:
        return parts, None, missing, 0.0
    total = sum(w[k] * v for k, v in present.items())
    weight = sum(w[k] for k in present)
    score = total / weight
    if inflation is not None:
        score -= f["satisfaction.inflation_penalty"] * max(
            0.0, inflation - f["satisfaction.inflation_free"])
    coverage = round(100 * weight, 1)
    return parts, cl(score, 0, 100), missing, coverage
