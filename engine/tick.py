"""The tick: one month of the world, deterministic, on the imported record.

Two tiers, exactly as the design says:
  full  - every subsystem advances (population, satisfaction, economy, budget,
          debt, military, research, state)
  light - a single composite satisfaction index, output plus three budget lines,
          debt held as a ratio, no inflation, no research, reactive behaviour only

A field the importer marked unknown stays unknown. A formula whose input is
missing holds its output where it is and logs which input was missing; nothing is
replaced by a fallback constant. Satisfaction drops the missing score, renormalises
over what is present, and records its coverage out of 100.

Every coefficient is read from the values file through engine/formulas.py.
"""
import hashlib
import math
import random
from collections import Counter

from . import derive


def cl(x, lo, hi):
    return max(lo, min(hi, x))


def seed_for(world_seed, tick_no):
    h = hashlib.sha256(f"{world_seed}:{tick_no}".encode()).hexdigest()
    return int(h[:16], 16)


class Country:
    def __init__(self, record, tier, f):
        fields = record["fields"]
        self.f = f
        self.code = record["code"]
        self.tier = tier
        # surface state or subsurface entity: a subsurface entity has no surface
        # services, so that component is unknown for it rather than assumed
        self.entity = record.get("entity", "state")

        def g(k):
            if k not in fields:
                return None
            entry = fields[k]
            if entry.get("unknown"):
                return None
            if "raw" in entry:
                return entry["raw"]
            if "computed" in entry:
                return entry["computed"]
            if "design" in entry:
                return entry["design"]
            return None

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
        self.service_pct = f["satisfaction.service_share"]
        self.cleanliness = g("cleanliness_index")
        self.service_spend_pc = g("service_spend_pc")
        self.sat = g("satisfaction")
        sat_entry = fields.get("satisfaction", {})
        self.sat_coverage = sat_entry.get("coverage")
        self.sat_assumed = sat_entry.get("assumed")
        self.sat_assumed_inputs = sat_entry.get("assumed_inputs", [])
        self.sat_missing_weight = sat_entry.get("missing_weight")
        self.sat_missing = sat_entry.get("missing", [])
        self.legit = g("legitimacy")
        self.opp = g("opposition")
        self.stab = g("stability")
        self.war = 0.0
        self.pop0 = self.pop
        self.gdp0 = self.gdp
        self.unknown = sorted(k for k in fields if fields[k].get("unknown"))
        self.derived_unknown = []
        self.log = []

    # --- satisfaction -------------------------------------------------
    def scores(self):
        """One implementation, shared with the importer: derive.satisfaction_scores."""
        parts, score, missing, known, on_assumption, not_known, assumed = derive.satisfaction_scores(
            kcal=self.food_cap, unemployment=self.unemp, institutions=self.inst,
            tax_burden=self.tax, freedoms=self.freedoms, gdppc=self.gdppc,
            cleanliness_index=self.cleanliness, service_spend_pc=self.service_spend_pc,
            f=self.f, war=self.war, inflation=self.infl,
            surface=self.entity != "subsurface")
        self.sat_coverage, self.sat_assumed = known, on_assumption
        self.sat_missing_weight = not_known
        self.sat_assumed_inputs, self.sat_missing = assumed, missing
        return parts, score, missing

    def advance(self, tick_no):
        """One month. A formula runs only when every input it needs is known.

        No input is ever replaced by a fallback constant: a missing reading holds
        the dependent value where it is and the log names the input that was missing.
        """
        f = self.f
        before = {"pop": self.pop, "gdp": self.gdp, "sat": self.sat}
        note = "complete"

        missing_pop = [n for n, v in (("income per head", self.gdppc), ("satisfaction", self.sat))
                       if v is None]
        if self.pop is None:
            self.log.append("population unknown: no population reading")
            note = "population unknown: no reading"
        elif missing_pop:
            self.log.append("population held: needs " + ", ".join(missing_pop))
            note = "population held: needs " + ", ".join(missing_pop)
        else:
            natural = cl(
                f["population.growth_max_pct"]
                * (1 - (max(f["population.income_floor_usd"], self.gdppc)
                        / f["population.income_saturation_usd"]) ** 0.5),
                f["population.growth_min_pct"], f["population.growth_ceiling_pct"]) / 100 / 12
            log_g = math.log10(max(f["population.income_floor_usd"], self.gdppc))
            mig = f["population.migration_rate"] * (
                f["population.migration_weight_satisfaction"]
                * (self.sat - f["population.migration_neutral_satisfaction"]) / 100
                + f["population.migration_weight_income"]
                * (log_g - math.log10(f["population.world_gdppc_usd"])))
            self.pop = self.pop * (1 + natural + mig)

            if self.tier == "full" and self.gdp is not None:
                tfp = cl(
                    f["economy.tfp_max"] * (1 - self.gdppc / f["economy.tfp_saturation_gdppc"]),
                    f["economy.tfp_min"], f["economy.tfp_ceiling"])
                self.gdp = self.gdp * (1 + tfp)
                self.gdppc = self.gdp / self.pop
                if self.debt is not None:
                    missing_debt = [n for n, v in (("tax burden", self.tax),
                                                   ("military share", self.mil_share),
                                                   ("inflation", self.infl)) if v is None]
                    if missing_debt:
                        self.log.append("debt held: needs " + ", ".join(missing_debt))
                    else:
                        revenue = self.tax + f["debt.revenue_tax_add"]
                        spend = self.service_pct * 100 + self.mil_share
                        deficit = spend - revenue
                        nominal = tfp * 12 + self.infl / 100
                        self.debt = max(0.0, self.debt + (deficit - nominal * self.debt) / 12)
                if self.infl is not None:
                    if self.food_cap is None:
                        self.log.append("inflation held: needs food supply")
                    else:
                        self.infl = (
                            f["economy.inflation_smoothing"] * self.infl
                            + f["economy.inflation_new_weight"] * (
                                f["economy.inflation_base_pct"]
                                + f["economy.inflation_food_span"] * (1 - cl(
                                    self.food_cap / f["satisfaction.kcal_need"], 0,
                                    f["economy.inflation_food_ratio_cap"]))))
            else:
                # light: income per head is held flat, so output follows population
                if self.gdppc is not None:
                    self.gdp = self.gdppc * self.pop

        # the state does not need a population reading, so it always runs
        _, sat, missing = self.scores()
        if sat is None:
            self.derived_unknown = ["satisfaction"]
            self.log.append("satisfaction unknown: no score could be computed")
            note = "satisfaction unknown: no component"
        else:
            self.derived_unknown = []
            self.derived_note = {"formula": "weighted seven scores, renormalised",
                                 "coverage_known": self.sat_coverage,
                                 "coverage_assumed": self.sat_assumed,
                                 "coverage_missing": self.sat_missing_weight,
                                 "assumed_inputs": self.sat_assumed_inputs,
                                 "missing": missing}
            self.sat = sat
            note = ("satisfaction %.2f coverage %s known + %s assumed + %s missing = 100"
                    " (missing %s%s)"
                    % (sat, self.sat_coverage, self.sat_assumed, self.sat_missing_weight,
                       "+".join(missing) if missing else "none",
                       "; assumed on " + "+".join(self.sat_assumed_inputs)
                       if self.sat_assumed_inputs else ""))
            if self.legit is not None:
                if self.freedoms is None:
                    self.log.append("legitimacy held: needs the freedoms index")
                else:
                    self.legit = cl(
                        f["legitimacy.smoothing"] * self.legit
                        + f["legitimacy.new_weight"] * (
                            f["legitimacy.satisfaction_weight"] * sat
                            + f["legitimacy.freedoms_weight"] * self.freedoms), 0, 100)
            if self.opp is not None and self.legit is not None:
                if self.freedoms is None:
                    self.log.append("opposition held: needs the freedoms index")
                else:
                    self.opp = cl(
                        f["stability.opposition_smoothing"] * self.opp
                        + f["stability.opposition_new_weight"] * cl(
                            f["stability.opposition_base"]
                            - f["stability.opposition_satisfaction_slope"] * (sat - f["stability.opposition_midpoint"])
                            + f["stability.opposition_freedoms_slope"] * (self.freedoms - f["stability.opposition_midpoint"])
                            - f["stability.opposition_legitimacy_slope"] * (self.legit - f["stability.opposition_midpoint"]),
                            f["stability.opposition_floor"], f["stability.opposition_ceiling"]),
                        0, 100)
            if self.stab is not None and self.legit is not None and self.opp is not None:
                if self.inst is None:
                    self.log.append("stability held: needs institutions")
                else:
                    self.stab = cl(
                        f["stability.legitimacy_weight"] * self.legit
                        + f["stability.institutions_weight"] * self.inst
                        + f["stability.opposition_weight"] * (100 - self.opp), 0, 100)
        return before, note


def step(world, tick_no, boundary=None):
    """Advance every country one month. Deterministic for a given seed and tick.

    ``boundary`` is the tick boundary, and it runs first: the speech layer's verifier
    applies the orders due for this tick before the engine advances, so a pact accepted
    last tick is in force for this one. The engine does not import the layer; a caller that
    has no layer passes nothing, and the tick is exactly what it was.
    """
    if boundary is not None:
        boundary(world, tick_no)
    world["world"]["tick"] = tick_no
    countries = world["countries"]
    for c in countries:
        before, note = c.advance(tick_no)
        c.log.append(f"t{tick_no} {note}")
    return countries


def build_world(record, full_codes, formulas, seed=None):
    seed = seed if seed is not None else record["world"].get("seed", 0)
    countries = [Country(r, "full" if r["code"] in full_codes else "light", formulas)
                 for r in record["countries"]]
    world = {"world": {"seed": seed, "tick": 0, "dummy": record["world"]["dummy"],
                       "values": record["world"]["values"]}, "countries": countries}
    return world


def summary(world, formulas):
    pop = sum(c.pop for c in world["countries"] if c.pop)
    gdp = sum(c.gdp for c in world["countries"] if c.gdp)
    sats = [c.sat for c in world["countries"] if c.sat is not None]
    crisis_level = formulas["satisfaction.crisis_level"]
    crisis_debt = formulas["debt.crisis_gdp_pct"]
    crisis = sum(1 for c in world["countries"]
                 if (c.sat is not None and c.sat < crisis_level) or (c.debt or 0) > crisis_debt)
    unknown_sat = sum(1 for c in world["countries"] if c.sat is None)
    known = [c for c in world["countries"] if c.sat is not None]
    covs = [c.sat_coverage for c in known if c.sat_coverage is not None]
    missing_names = Counter()
    for c in known:
        for name in c.sat_missing:
            missing_names[name] += 1
    assumed_weights = [c.sat_assumed or 0.0 for c in known]
    missing_weights = [c.sat_missing_weight or 0.0 for c in known]
    coverage = {
        "known_mean": (sum(covs) / len(covs)) if covs else None,
        "assumed_mean": (sum(assumed_weights) / len(assumed_weights)) if assumed_weights else None,
        "missing_mean": (sum(missing_weights) / len(missing_weights)) if missing_weights else None,
        "full_known": sum(1 for v in covs if v >= 99.9),
        "partial_known": sum(1 for v in covs if v < 99.9),
        "resting_on_an_assumption": sum(1 for v in assumed_weights if v > 0),
        "known_histogram": dict(sorted(Counter(covs).items())),
        "missing_components": dict(missing_names.most_common()),
    }
    return {"pop_bn": pop / 1e9, "gdp_tn": gdp / 1e12,
            "sat_mean": (sum(sats) / len(sats)) if sats else None,
            "crisis": crisis, "unknown_sat": unknown_sat, "satisfaction_coverage": coverage}


# What a snapshot holds and a restart puts back. The policy keys are here because a seat
# changes them through a write route: a lever that moves the world and sits outside the
# record is a lever nobody can audit, and the state hash could not see it move.
STATE_KEYS = ("pop", "gdp", "gdppc", "sat", "sat_coverage", "sat_assumed",
              "sat_missing_weight", "sat_assumed_inputs", "sat_missing", "debt",
              "infl", "legit", "opp", "stab", "log",
              "tax", "mil_share", "service_pct")


def restore(world, state):
    """Put a stored state back onto a world rebuilt from the same imported record.

    The snapshot holds what moves. The inputs a formula needs stay in the record,
    which is rebuilt from the archived values version, never from a live pointer.
    """
    for c in world["countries"]:
        saved = state.get("countries", {}).get(c.code)
        if not saved:
            continue
        for key in STATE_KEYS:
            setattr(c, key, saved.get(key))
    world["world"]["tick"] = state.get("world", {}).get("tick", 0)
    return world


def state(world):
    """The world as plain data: what a snapshot stores and a restart reloads."""
    return {"world": world["world"],
            "countries": {c.code: {"tier": c.tier, "pop": c.pop, "gdp": c.gdp, "gdppc": c.gdppc,
                                   "sat": c.sat, "sat_coverage": c.sat_coverage,
                                   "sat_assumed": c.sat_assumed,
                                   "sat_missing_weight": c.sat_missing_weight,
                                   "sat_assumed_inputs": c.sat_assumed_inputs,
                                   "sat_missing": c.sat_missing, "debt": c.debt,
                                   "infl": c.infl, "legit": c.legit, "opp": c.opp,
                                   "stab": c.stab, "log": c.log,
                                   "tax": c.tax, "mil_share": c.mil_share,
                                   "service_pct": c.service_pct}
                          for c in world["countries"]}}


def digest(world):
    """The world's identity: the same hash a snapshot and a restart must agree on."""
    return state_hash(world)


def state_hash(world):
    import json
    return hashlib.sha256(json.dumps(state(world), sort_keys=True, ensure_ascii=False).encode()).hexdigest()
