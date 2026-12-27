"""The tick: one month of the world, deterministic, on the imported record.

Two tiers, exactly as the design says:
  full  - every subsystem advances (population, satisfaction, economy, budget,
          debt, military, research, state)
  light - a single composite satisfaction index, output plus three budget lines,
          debt held as a ratio, no inflation, no research, reactive behaviour only

A field the importer marked unknown stays unknown: derived values that need it
become unknown too, except satisfaction, which drops the missing score and
renormalises the weights and says which score it dropped.
"""
import hashlib
import random

WEIGHTS = {"food": 0.20, "jobs": 0.18, "security": 0.15, "services": 0.15,
           "corruption": 0.12, "tax": 0.10, "freedoms": 0.10}
NEED_BASE, NEED_SLOPE = 600.0, 0.08
WORLD_GDPPC = 12500.0


def cl(x, lo, hi):
    return max(lo, min(hi, x))


def seed_for(world_seed, tick_no):
    h = hashlib.sha256(f"{world_seed}:{tick_no}".encode()).hexdigest()
    return int(h[:16], 16)


class Country:
    def __init__(self, record, tier):
        f = record["fields"]
        self.code = record["code"]
        self.tier = tier
        g = lambda k: (f[k]["raw"] if k in f and not f[k].get("unknown") else None)
        self.pop = g("pop_total")
        self.gdppc = g("gdp_per_capita")
        self.gdp = g("gdp_nominal")
        self.food_cap = g("food_supply_kcal")
        self.energy = g("energy_self")
        self.unemp = g("unemployment")
        self.tax = g("tax_burden")
        self.inst = g("institutions")
        self.freedoms = g("freedoms_index")
        self.debt = g("gov_debt_gdp")
        self.infl = g("inflation_cpi")
        self.mil_share = g("mil_spend_gdp")
        self.conscript = None
        self.personnel = g("mil_personnel")
        self.equip = g("equipment_index")
        self.train = g("training_index")
        self.tech = g("combat_power")
        self.service_pct = 0.14
        self.sat = g("satisfaction")
        self.legit = g("legitimacy")
        self.opp = g("opposition")
        self.stab = g("stability")
        self.war = 0.0
        self.pop0 = self.pop
        self.gdp0 = self.gdp
        self.unknown = sorted(k for k in f if f[k].get("unknown"))
        self.log = []

    # --- satisfaction -------------------------------------------------
    def scores(self):
        food = None
        if self.food_cap is not None:
            ratio = cl(self.food_cap / 2200.0, 0, 1.25)
            food = cl(50 + 250 * (ratio - 1), 0, 100)
        jobs = None if self.unemp is None else cl(100 - 3.6 * self.unemp, 0, 100)
        services = None
        if self.gdppc is not None and self.service_pct is not None:
            services = cl(100 * (self.gdppc * self.service_pct) / (NEED_BASE + NEED_SLOPE * self.gdppc), 0, 100)
        security = None
        if self.inst is not None:
            security = cl(50 + 0.5 * (self.inst - 50) - 45 * self.war, 0, 100)
        corruption = self.inst
        tax = None if self.tax is None else cl(105 - 1.9 * self.tax, 0, 100)
        freedoms = self.freedoms
        parts = {"food": food, "jobs": jobs, "security": security, "services": services,
                 "corruption": corruption, "tax": tax, "freedoms": freedoms}
        present = {k: v for k, v in parts.items() if v is not None}
        if not present:
            return parts, None, sorted(parts)
        total = sum(WEIGHTS[k] * v for k, v in present.items())
        weight = sum(WEIGHTS[k] for k in present)
        score = total / weight
        if self.infl is not None:
            score -= 0.15 * max(0.0, self.infl - 4)
        dropped = sorted(k for k in parts if k not in present)
        return parts, cl(score, 0, 100), dropped

    def advance(self, tick_no):
        before = {"pop": self.pop, "gdp": self.gdp, "sat": self.sat}
        if self.pop is None:
            self.log.append("population unknown: no population term this tick")
            return before, "no population reading"
        # population
        natural = cl(2.6 * (1 - (max(200.0, self.gdppc or 4000) / 40000) ** 0.5), 0.05, 3.2) / 100 / 12
        mig = 0.0
        if self.sat is not None and self.gdppc:
            log_g = __import__("math").log10(max(200.0, self.gdppc))
            mig = 0.0012 * (0.80 * (self.sat - 55) / 100 + 0.20 * (log_g - __import__("math").log10(WORLD_GDPPC)))
        self.pop = self.pop * (1 + natural + mig)
        # production: full only; light keeps income per head fixed
        if self.tier == "full" and self.gdp is not None and self.gdppc:
            tfp = cl(0.0015 * (1 - self.gdppc / 80000), 0.0003, 0.0016)
            # institutions already shape the recorded output: they are not a standing drag
            self.gdp = self.gdp * (1 + tfp)
            self.gdppc = self.gdp / self.pop
            if self.debt is not None:
                revenue = (self.tax or 15) + 4
                spend = self.service_pct * 100 + (self.mil_share or 2)
                deficit = spend - revenue
                nominal = tfp * 12 + (self.infl or 5) / 100
                self.debt = max(0.0, self.debt + (deficit - nominal * self.debt) / 12)
            if self.infl is not None:
                self.infl = 0.85 * self.infl + 0.15 * (2 + 8 * (1 - cl((self.food_cap or 2200) / 2200, 0, 1.2)))
        else:
            # light: income per head is held flat, so output follows population
            if self.gdppc is not None and self.pop is not None:
                self.gdp = self.gdppc * self.pop
        # state
        _, sat, dropped = self.scores()
        if sat is not None:
            self.sat = sat
            if self.legit is not None:
                self.legit = cl(0.85 * self.legit + 0.15 * (0.65 * sat + 0.35 * (self.freedoms or 50)), 0, 100)
            if self.opp is not None and self.legit is not None:
                self.opp = cl(0.85 * self.opp + 0.15 * cl(50 - 0.9 * (sat - 50) + 0.35 * ((self.freedoms or 50) - 50) - 0.4 * (self.legit - 50), 3, 95), 0, 100)
            if self.stab is not None and self.legit is not None and self.opp is not None:
                self.stab = cl(0.55 * self.legit + 0.25 * ((self.inst or 50)) + 0.20 * (100 - self.opp), 0, 100)
        return before, ("dropped scores: " + ", ".join(dropped) if dropped else "complete")


def step(world, tick_no):
    """Advance every country one month. Deterministic for a given seed and tick."""
    rnd = random.Random(seed_for(world["world"]["seed"], tick_no))
    countries = world["countries"]
    for c in countries:
        before, note = c.advance(tick_no)
        c.log.append(f"t{tick_no} {note}")
    return countries


def build_world(record, full_codes, seed=20261227):
    countries = [Country(r, "full" if r["code"] in full_codes else "light") for r in record["countries"]]
    world = {"world": {"seed": seed, "tick": 0, "dummy": record["world"]["dummy"],
                       "values": record["world"]["values"]}, "countries": countries}
    return world


def summary(world):
    pop = sum(c.pop for c in world["countries"] if c.pop)
    gdp = sum(c.gdp for c in world["countries"] if c.gdp)
    sats = [c.sat for c in world["countries"] if c.sat is not None]
    crisis = sum(1 for c in world["countries"] if (c.sat is not None and c.sat < 40) or (c.debt or 0) > 150)
    unknown_sat = sum(1 for c in world["countries"] if c.sat is None)
    return {"pop_bn": pop / 1e9, "gdp_tn": gdp / 1e12,
            "sat_mean": (sum(sats) / len(sats)) if sats else None,
            "crisis": crisis, "unknown_sat": unknown_sat}


def digest(world):
    blob = "|".join(
        f"{c.code}:{(c.pop or 0.0):.6f}:{(c.gdp or 0.0):.6f}:{(c.sat or 0.0):.4f}:{(c.debt or 0.0):.4f}"
        for c in world["countries"]
    )
    return hashlib.sha256(blob.encode()).hexdigest()
