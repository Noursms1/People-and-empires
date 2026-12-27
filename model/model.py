"""Reference simulation model for the living-world strategy game.
Deterministic monthly ticks. Calibrated for plausible orders of magnitude,
not for forecasting. Produces every number quoted in the design page.
"""
import json
import math

WORLD_GDPPC = 12500.0


def cl(x, lo, hi):
    return max(lo, min(hi, x))


class Country:
    def __init__(self, code, name, pop, gdppc, edu, inst, free, food, energy,
                 mil, tax, debt, conscript, equip, train, morale, tech, u,
                 service_pct=0.16, research_pct=0.008, nontax=4.0):
        self.code = code
        self.name = name
        self.pop = pop
        self.gdppc = gdppc
        self.edu = edu
        self.inst = inst
        self.free = free
        self.food_cap = food
        self.energy = energy
        self.mil_share = mil
        self.tax = tax
        self.nontax = nontax
        self.debt = debt
        self.conscript = conscript
        self.equip = equip
        self.train = train
        self.morale = morale
        self.tech = tech
        self.u = u
        self.service_pct = service_pct
        self.research_pct = research_pct
        self.personnel = pop * conscript
        self.sat = 50.0
        self.legit = 50.0
        self.stab = 55.0
        self.opp = 30.0
        self.infl = 6.0
        self.war = 0.0
        self.war_months = 0
        self.food_ratio = 1.0
        self.mig_cum = 0.0
        self.casualties = 0.0
        self.defaults = 0
        self.austerity_months = 0
        self.Y = pop * gdppc / 1000.0
        self.K = self.Y * 2.6
        self.A = self.Y / (self.K ** 0.35 * self.employed() ** 0.65)
        self.hist = []
        self.set_baseline()

    # ---- helpers ------------------------------------------------------
    def employed(self):
        workforce = self.pop * (0.46 + 0.20 * self.edu / 100) - self.personnel * 0.85
        return max(0.05, workforce * (1 - self.u / 100))

    def defense(self):
        tech_mult = 1 + self.tech / 150
        return (self.personnel ** 0.6) * (self.equip ** 0.5) * (self.morale / 100) \
            * tech_mult * (0.6 + 0.4 * self.train / 100)

    def subscores(self):
        food_s = cl(50 + 250 * (self.food_ratio - 1), 0, 100)
        jobs_s = cl(100 - 3.6 * self.u, 0, 100)
        service_pc = self.Y * self.service_pct * 1000 / self.pop
        need = 600 + 0.08 * self.gdppc
        services_s = cl(100 * service_pc / need, 0, 100)
        security_s = cl(50 + 0.5 * (self.inst - 50) - 45 * self.war
                        - 30 * max(0, self.opp - 60) / 40, 0, 100)
        corruption_s = cl(self.inst, 0, 100)
        tax_s = cl(105 - 1.9 * self.tax, 0, 100)
        free_s = cl(self.free, 0, 100)
        sat = (0.20 * food_s + 0.18 * jobs_s + 0.15 * security_s
               + 0.15 * services_s + 0.12 * corruption_s + 0.10 * tax_s
               + 0.10 * free_s) - 0.15 * max(0.0, self.infl - 4)
        return dict(food=food_s, jobs=jobs_s, security=security_s,
                    services=services_s, corruption=corruption_s,
                    tax=tax_s, free=free_s, sat=cl(sat, 0, 100))

    def set_baseline(self):
        import_access = cl(0.9 * min(1.0, self.gdppc / 12000), 0, 0.9)
        self.food_ratio = cl(self.food_cap + import_access, 0, 1.2)
        s = self.subscores()
        self.sat = s["sat"]
        self.legit = 0.65 * self.sat + 0.35 * self.free
        self.stab = cl(0.55 * self.legit + 0.25 * s["security"] + 0.20 * (100 - self.opp), 0, 100)

    # ---- one month ----------------------------------------------------
    def tick(self):
        prev_Y = self.Y

        # food
        import_access = cl(0.9 * min(1.0, self.gdppc / 12000), 0, 0.9)
        if self.debt > 150:
            import_access *= 0.6
        self.food_ratio = cl((self.food_cap + import_access) * (1 - 0.40 * self.war), 0, 1.2)

        # demography
        natural = cl(2.6 * (1 - math.sqrt(self.gdppc / 40000)), 0.05, 3.2)
        if self.food_ratio < 1:
            natural -= 1.0 * (1 - self.food_ratio)
        log_g = math.log10(max(200.0, self.gdppc))
        mig_rate = 0.0012 * (0.80 * (self.sat - 55) / 100
                             + 0.20 * (log_g - math.log10(WORLD_GDPPC)))
        mig = self.pop * cl(mig_rate, -0.0012, 0.0010) - self.pop * 0.0012 * self.war
        casualties = self.personnel * 0.020 * self.war
        self.casualties += casualties
        self.mig_cum += mig
        self.pop = max(0.05, self.pop * (1 + natural / 100 / 12) - casualties + mig)

        # production
        L = self.employed()
        m = len(self.hist) + 1
        tfp = cl(0.0015 * (1 - self.gdppc / 80000), 0.0003, 0.0016)
        A = self.A * (1 + tfp) ** m * (1 + self.tech / 400) \
            * (1 - 0.15 * (1 - self.inst / 100)) * (1 - 0.30 * self.war)
        self.Y = A * self.K ** 0.35 * L ** 0.65
        self.gdppc = self.Y * 1000 / self.pop
        real_growth = self.Y / max(0.001, prev_Y) - 1

        savings = cl(0.22 - 0.10 * self.war - 0.05 * max(0, self.debt - 80) / 40, 0.05, 0.30)
        fdi = 0.020 * (self.stab / 60) * (1 - 0.5 * self.war) * (1 if self.debt < 150 else 0.2)
        invest = (savings + fdi) * self.Y / 12
        self.K = self.K + invest - self.K * 0.045 / 12 - self.K * 0.004 * self.war

        # government
        revenue = self.Y * (self.tax + self.nontax) / 100 * (1 - 0.35 * (1 - self.inst / 100))
        service = self.Y * self.service_pct
        mil_spend = self.Y * self.mil_share / 100
        research = self.Y * self.research_pct
        rate = cl(0.03 + 0.05 * max(0, self.debt - 60) / 40 + 0.05 * self.war, 0.03, 0.16)
        interest = self.Y * (self.debt / 100) * rate
        deficit = service + mil_spend + research + interest - revenue
        nominal = max(-0.02, real_growth * 12 + self.infl / 100)
        self.debt = max(0.0, self.debt + (deficit / self.Y * 100 - nominal * self.debt) / 12)

        if self.debt > 250:
            self.debt = 100.0
            self.defaults += 1
            self.infl += 30
            self.sat -= 8
            self.legit -= 10
            self.K *= 0.90
            self.inst = cl(self.inst - 3, 0, 100)
        elif self.debt > 150:                      # forced adjustment
            self.service_pct = max(0.05, self.service_pct * 0.985)
            self.tax = min(45, self.tax + 0.05)
            self.austerity_months += 1

        monetize = max(0.0, deficit) / self.Y * (1 if self.debt > 90 else 0)
        self.infl = 0.85 * self.infl + 0.15 * (2 + 60 * monetize + 8 * (1 - self.food_ratio) + 10 * self.war)

        # labour market
        u_nat = cl(9 - 4 * self.edu / 100, 3, 14)
        self.u = cl(0.88 * self.u + 0.12 * u_nat - 45 * real_growth + 0.6 * self.war, 2, 45)

        # politics
        s = self.subscores()
        self.sat = s["sat"]
        weariness = min(1.0, self.war_months / 24)
        legit_target = 0.65 * self.sat + 0.35 * self.free - 25 * weariness
        self.legit = cl(0.85 * self.legit + 0.15 * legit_target, 0, 100)
        opp_target = cl(50 - 0.9 * (self.sat - 50) + 0.35 * (self.free - 50)
                        - 0.4 * (self.legit - 50), 3, 95)
        self.opp = cl(0.85 * self.opp + 0.15 * opp_target, 0, 100)
        self.stab = cl(0.55 * self.legit + 0.25 * s["security"] + 0.20 * (100 - self.opp), 0, 100)

        # military
        required = self.Y * (0.015 + 0.020 * self.war)
        f = cl(mil_spend / max(0.001, required), 0.2, 2.0)
        self.morale = cl(self.morale + 0.20 * (cl(25 + 45 * f, 0, 100) - self.morale) - 3 * self.war, 0, 100)
        self.train = cl(self.train + 0.10 * (cl(45 * f, 0, 100) - self.train), 0, 100)
        self.equip = cl(self.equip + 0.30 * f - 0.15 - 0.6 * self.war, 0, 100)

        # institutional decay and unrest
        if self.service_pct < 0.10:
            self.inst = cl(self.inst - 0.04, 0, 100)
        if self.sat < 40:
            self.inst = cl(self.inst - 0.02, 0, 100)

        # technology
        self.tech = cl(self.tech + 0.10 * (self.research_pct / 0.008) * (self.edu / 100)
                       * (1 - self.tech / 110), 0, 100)

        if self.war > 0:
            self.war_months += 1

        self.hist.append(dict(
            m=m, pop=self.pop, gdppc=self.gdppc, Y=self.Y, sat=self.sat,
            legit=self.legit, stab=self.stab, opp=self.opp, debt=self.debt,
            u=self.u, infl=self.infl, mig=self.mig_cum, morale=self.morale,
            tech=self.tech, casualties=self.casualties, defaults=self.defaults,
            defense=self.defense(), service_pct=self.service_pct, subs=s,
        ))

    def run(self, months, war=None, policy=None):
        if policy:
            for k, v in policy.items():
                setattr(self, k, v)
        for _ in range(months):
            self.war = war(len(self.hist)) if war else 0.0
            self.tick()


def copy(c, **over):
    d = dict(code=c.code, name=c.name, pop=c.pop, gdppc=c.gdppc, edu=c.edu,
             inst=c.inst, free=c.free, food=c.food_cap, energy=c.energy,
             mil=c.mil_share, tax=c.tax, debt=c.debt, conscript=c.conscript,
             equip=c.equip, train=c.train, morale=c.morale, tech=c.tech,
             u=c.u, service_pct=c.service_pct, research_pct=c.research_pct,
             nontax=c.nontax)
    d.update(over)
    return Country(**d)


# Approximate starting values as design inputs, not verified statistics.
BASE = [
    Country("EGY", "Egypt", 110, 3600, 55, 42, 30, 0.72, 0.85, 1.6, 15, 90, 0.011, 45, 55, 50, 40, 7.5, 0.14),
    Country("NOR", "Norway", 5.6, 90000, 92, 93, 96, 1.15, 3.2, 2.0, 44, 42, 0.008, 70, 80, 78, 78, 4.0, 0.20),
    Country("SGP", "Singapore", 6.0, 85000, 90, 95, 45, 0.10, 0.05, 3.0, 13, 170, 0.006, 85, 90, 88, 85, 3.0, 0.16),
    Country("NGA", "Nigeria", 230, 2200, 38, 30, 45, 0.95, 1.10, 0.9, 8, 45, 0.004, 30, 35, 45, 25, 15.0, 0.10),
    Country("IND", "India", 1450, 2900, 60, 52, 55, 0.98, 0.75, 2.2, 12, 82, 0.005, 55, 60, 62, 55, 8.0, 0.12),
]


def snap(c, m0, m1):
    a, b = c.hist[m0 - 1], c.hist[m1 - 1]
    return dict(name=c.name,
                pop0=a["pop"], pop1=b["pop"], pop_pct=(b["pop"] / a["pop"] - 1) * 100,
                g0=a["gdppc"], g1=b["gdppc"], g_pct=(b["gdppc"] / a["gdppc"] - 1) * 100,
                y0=a["Y"], y1=b["Y"], sat0=a["sat"], sat1=b["sat"],
                debt1=b["debt"], u1=b["u"], infl1=b["infl"], mig=b["mig"],
                mig_pct=b["mig"] / a["pop"] * 100, defaults=b["defaults"],
                defense0=a["defense"], defense1=b["defense"])


out = {}

print("=== 1. TEN YEARS, DEFAULT POLICY ===")
rows = []
for base in BASE:
    c = copy(base)
    c.run(120)
    r = snap(c, 1, 120)
    rows.append(r)
    print(f"{r['name']:10} pop {r['pop0']:6.1f}->{r['pop1']:6.1f} ({r['pop_pct']:+5.1f}%)  "
          f"gdppc {r['g0']:6.0f}->{r['g1']:6.0f} ({r['g_pct']:+5.1f}%)  sat {r['sat0']:4.1f}->{r['sat1']:4.1f}  "
          f"debt {r['debt1']:5.0f}%  u {r['u1']:4.1f}  infl {r['infl1']:4.0f}%  "
          f"mig {r['mig']:+5.1f}M ({r['mig_pct']:+5.2f}%)  default {r['defaults']}")
out["ten_years"] = rows

print()
print("=== 2. FOUR BUDGET MIXES, EGYPT-LIKE, 10 YEARS ===")
mixes = {
    "balanced": dict(mil_share=1.6, service_pct=0.16, research_pct=0.008, tax=15),
    "military-heavy": dict(mil_share=7.0, service_pct=0.09, research_pct=0.004, tax=15),
    "people-first": dict(mil_share=1.2, service_pct=0.22, research_pct=0.020, tax=15),
    "people-first + tax": dict(mil_share=1.2, service_pct=0.22, research_pct=0.020, tax=21),
}
mix_rows, mix_series = [], {}
for label, pol in mixes.items():
    c = copy(BASE[0])
    c.run(240, policy=pol)
    r = snap(c, 1, 240)
    r["label"] = label
    r["austerity"] = c.austerity_months
    mix_rows.append(r)
    mix_series[label] = [round(h["sat"], 1) for h in c.hist]
    print(f"{label:20} sat {r['sat0']:4.1f}->{r['sat1']:4.1f}  gdppc {r['g1']:5.0f} ({r['g_pct']:+5.1f}%)  "
          f"debt {r['debt1']:5.0f}%  infl {r['infl1']:4.0f}%  mig {r['mig']:+5.1f}M ({r['mig_pct']:+5.2f}%)  "
          f"def {r['defense0']:5.1f}->{r['defense1']:5.1f}  default {r['defaults']}  aust {r['austerity']}m")
out["mixes"] = mix_rows
out["series"] = {k: [v for i, v in enumerate(vals) if (i + 1) % 6 == 0] for k, vals in mix_series.items()}

print()
print("=== 3. WAR: 24 MONTHS AT 0.7, THEN 60 MONTHS OF PEACE ===")
c = copy(BASE[0])
c.run(12)
pre = dict(pop=c.pop, gdppc=c.gdppc, sat=c.sat, debt=c.debt, Y=c.Y)
c.run(24, war=lambda m: 0.7)
at_war = dict(pop=c.pop, gdppc=c.gdppc, sat=c.sat, debt=c.debt, Y=c.Y,
              casualties=c.casualties, morale=c.morale)
c.run(60)
after = dict(pop=c.pop, gdppc=c.gdppc, sat=c.sat, debt=c.debt, Y=c.Y,
             casualties=c.casualties, morale=c.morale)
print(f"before  pop {pre['pop']:6.1f}M  gdppc {pre['gdppc']:6.0f}  sat {pre['sat']:4.1f}  debt {pre['debt']:4.0f}%")
print(f"at 24m  pop {at_war['pop']:6.1f}M  gdppc {at_war['gdppc']:6.0f}  sat {at_war['sat']:4.1f}  debt {at_war['debt']:4.0f}%  dead {at_war['casualties']*1000:5.0f}k  morale {at_war['morale']:.0f}")
print(f"+60m    pop {after['pop']:6.1f}M  gdppc {after['gdppc']:6.0f}  sat {after['sat']:4.1f}  debt {after['debt']:4.0f}%  dead {after['casualties']*1000:5.0f}k")
out["war"] = dict(before=pre, at_war=at_war, after=after)

print()
print("=== 4. SATISFACTION SERIES (every 6 months) ===")
for k, v in out["series"].items():
    print(f"{k:20}", v)

with open("/downloads/mizan/model_out.json", "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("\nwrote /downloads/mizan/model_out.json")
