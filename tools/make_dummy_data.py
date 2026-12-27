"""Dummy readings. Labelled dummy everywhere they surface: never a real world."""
import random

RANGES = {
    "pop_total": (0.4e6, 1.4e9), "pop_0_14 / 15_64 / 65plus": (12, 50),
    "birth_rate": (7, 42), "death_rate": (4, 16), "net_migration": (-8e5, 8e5),
    "education_index": (25, 96), "urban_share": (20, 95),
    "food_supply_kcal": (1900, 3600), "undernourishment": (1, 30),
    "unemployment": (2, 28), "tax_burden": (5, 40), "corruption_index": (15, 92),
    "service_spend_pc": (60, 12000), "freedoms_index": (10, 95), "satisfaction": (25, 90),
    "gdp_nominal": (2e9, 2.5e13), "gdp_per_capita": (600, 110000), "sector_shares": (8, 70),
    "gdp_growth_real": (-4, 9), "inflation_cpi": (0, 40), "gov_debt_gdp": (0, 190),
    "reserves_months": (0.4, 30), "energy_self": (0.05, 3.2),
    "mil_spend_gdp": (0.3, 8), "mil_personnel": (2000, 2.5e6), "equipment_index": (10, 92),
    "training_index": (15, 92), "supply_index": (15, 92), "geography_defensibility": (10, 95),
    "combat_power": (1, 100), "institutions": (18, 96), "rule_of_law": (18, 96),
    "regime_type": (0, 3), "election_cycle": (24, 60), "legitimacy": (20, 92),
    "opposition": (5, 80), "stability": (20, 95), "area_km2": (300, 1.7e7),
    "arable_share": (0.4, 62), "water_stress": (0.1, 5), "oil_gas_reserves": (0, 3e11),
    "mineral_rents": (0, 28), "trade_flows": (1e8, 5e12), "recognition": (0, 2),
}


def build(codes, field_names, seed=7, unknown_rate=0.07, reference_year=2025):
    rnd = random.Random(seed)
    readings = {}
    for code in codes:
        per = {}
        for name in field_names:
            if rnd.random() < unknown_rate:
                per[name] = (None, None)          # an explicit missing reading
                continue
            lo, hi = RANGES.get(name, (0.0, 100.0))
            value = rnd.uniform(lo, hi)
            year = reference_year if rnd.random() < 0.75 else reference_year - rnd.choice([1, 1, 2, 3])
            per[name] = (round(value, 2), year)
        # keep the dummy readings internally consistent: GDP from income per head,
        # and trade from a plausible openness ratio. Random-but-consistent, still dummy.
        pop = per.get("pop_total", (None, None))[0]
        gdppc = per.get("gdp_per_capita", (None, None))[0]
        if pop and gdppc:
            gdp = pop * gdppc
            per["gdp_nominal"] = (round(gdp, 2), per["gdp_per_capita"][1])
            per["trade_flows"] = (round(gdp * rnd.uniform(0.2, 1.4), 2), per["gdp_nominal"][1])
            per["service_spend_pc"] = (round(gdppc * rnd.uniform(0.05, 0.22), 2), per["gdp_per_capita"][1])
        readings[code] = per
    return readings
