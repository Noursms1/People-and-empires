"""Derived fields: computed from inputs, never read, never filled in.

The same functions run at import (tick 0) and inside the tick, so a derived field
cannot quietly become available later because the tick happened to compute it.
If the inputs are present, the value exists; if they are not, the field stays
unknown and says which input was missing.

A satisfaction score always carries its coverage: the weight of the components
that were present, out of 100, and the names of the ones that were not. A score
computed from three components is not the same reading as one computed from seven.
"""
WEIGHTS = {"food": 0.20, "jobs": 0.18, "security": 0.15, "services": 0.15,
           "corruption": 0.12, "tax": 0.10, "freedoms": 0.10}
NEED_BASE, NEED_SLOPE = 600.0, 0.08
# design constant, not yet in config/values: listed in docs/formula-constants.md
DESIGN_SERVICE_SHARE = 0.14


def cl(x, lo, hi):
    return max(lo, min(hi, x))


def gdp_per_capita(gdp, pop):
    if gdp is None or not pop:
        return None, "gdp_nominal or pop_total missing"
    return gdp / pop, None


def satisfaction_scores(*, kcal, unemployment, institutions, tax_burden, freedoms,
                        gdppc, service_share=DESIGN_SERVICE_SHARE, war=0.0, inflation=None):
    """Seven component scores, their weighted mean, the missing names and the coverage."""
    parts = {}
    parts["food"] = None if kcal is None else cl(50 + 250 * (cl(kcal / 2200.0, 0, 1.25) - 1), 0, 100)
    parts["jobs"] = None if unemployment is None else cl(100 - 3.6 * unemployment, 0, 100)
    parts["services"] = None if (gdppc is None or service_share is None) else cl(
        100 * (gdppc * service_share) / (NEED_BASE + NEED_SLOPE * gdppc), 0, 100)
    parts["security"] = None if institutions is None else cl(50 + 0.5 * (institutions - 50) - 45 * war, 0, 100)
    parts["corruption"] = institutions
    parts["tax"] = None if tax_burden is None else cl(105 - 1.9 * tax_burden, 0, 100)
    parts["freedoms"] = freedoms
    present = {k: v for k, v in parts.items() if v is not None}
    missing = sorted(k for k in parts if k not in present)
    if not present:
        return parts, None, missing, 0.0
    total = sum(WEIGHTS[k] * v for k, v in present.items())
    weight = sum(WEIGHTS[k] for k in present)
    score = total / weight
    if inflation is not None:
        score -= 0.15 * max(0.0, inflation - 4)
    coverage = round(100 * weight, 1)
    return parts, cl(score, 0, 100), missing, coverage
