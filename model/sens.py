import json
src = open('model.py').read().split('out = {}')[0]
g = {}
exec(src, g)
Country, copy, BASE, snap = g['Country'], g['copy'], g['BASE'], g['snap']

def run(policy=None, over=None, months=60, war=None):
    c = copy(BASE[0], **(over or {}))
    c.run(months, war=war, policy=policy)
    return c

base = run()
def d(c):
    return dict(sat=c.sat - base.sat, gdppc=(c.gdppc/base.gdppc-1)*100,
                debt=c.debt-base.debt, mig=c.mig_cum-base.mig_cum,
                defense=(c.defense()/base.defense()-1)*100)

levers = {
    "+1pp military": dict(mil=2.6),
    "+1pp services": dict(service_pct=0.17),
    "+1pp research": dict(research_pct=0.018),
    "+1pp tax": dict(tax=16),
    "+5 institutions": dict(inst=47),
    "+5 freedoms": dict(free=35),
    "+0.05 food self-sufficiency": dict(food=0.77),
    "+0.2pp conscription": dict(conscript=0.013),
}
print("=== SENSITIVITY: 5 YEARS FROM EGYPT-LIKE BASE (baseline sat %.1f, gdppc %.0f, debt %.0f%%) ===" % (base.sat, base.gdppc, base.debt))
print(f"{'lever':32}{'dSat':>7}{'dGDPpc%':>10}{'dDebt':>8}{'dMigM':>8}{'dDefense%':>11}")
sens = {}
for name, over in levers.items():
    c = run(over=over)
    x = d(c)
    sens[name] = x
    print(f"{name:32}{x['sat']:+7.1f}{x['gdppc']:+10.1f}{x['debt']:+8.0f}{x['mig']:+8.2f}{x['defense']:+11.1f}")

print()
print("=== FAILURE 1: ARM THEN FIGHT (mil 7%, war 24m at 0.8, then peace) ===")
c = copy(BASE[0])
c.run(12, policy=dict(mil_share=7.0, service_pct=0.09, research_pct=0.004))
print(f"  armed 1y  sat {c.sat:.1f} debt {c.debt:.0f}% def {c.defense():.1f} infl {c.infl:.0f}%")
c.run(24, war=lambda m: 0.8)
mid = dict(sat=c.sat, debt=c.debt, dead=c.casualties, infl=c.infl, morale=c.morale, gdppc=c.gdppc, pop=c.pop)
print(f"  at 36m    sat {c.sat:.1f} debt {c.debt:.0f}% dead {c.casualties*1000:.0f}k infl {c.infl:.0f}% morale {c.morale:.0f} gdppc {c.gdppc:.0f}")
c.run(84)
end = dict(sat=c.sat, debt=c.debt, dead=c.casualties, infl=c.infl, gdppc=c.gdppc, pop=c.pop,
           defaults=c.defaults, mig=c.mig_cum, defense=c.defense(), austerity=c.austerity_months, inst=c.inst)
print(f"  at 120m   sat {c.sat:.1f} debt {c.debt:.0f}% dead {c.casualties*1000:.0f}k infl {c.infl:.0f}% gdppc {c.gdppc:.0f} pop {c.pop:.1f}M defaults {c.defaults} mig {c.mig_cum:+.1f}M inst {c.inst:.0f}")
war_case = dict(mid=mid, end=end)

print()
print("=== FAILURE 2: A STATE THAT FALLS (weak institutions, hungry, armed) ===")
frag = Country("FRG","Fragile", 60, 1500, 30, 20, 20, 0.45, 0.6, 8.0, 8, 60, 0.020, 20, 25, 35, 15, 22.0, 0.08)
print(f"  start sat {frag.sat:.1f} legit {frag.legit:.0f} stab {frag.stab:.0f} opp {frag.opp:.0f}")
frag.run(60)
print(f"  +5y   sat {frag.sat:.1f} legit {frag.legit:.0f} stab {frag.stab:.0f} opp {frag.opp:.0f} debt {frag.debt:.0f}% infl {frag.infl:.0f}% gdppc {frag.gdppc:.0f} pop {frag.pop:.1f}M mig {frag.mig_cum:+.1f}M default {frag.defaults}")
frag.run(60)
print(f"  +10y  sat {frag.sat:.1f} legit {frag.legit:.0f} stab {frag.stab:.0f} opp {frag.opp:.0f} debt {frag.debt:.0f}% infl {frag.infl:.0f}% gdppc {frag.gdppc:.0f} pop {frag.pop:.1f}M mig {frag.mig_cum:+.1f}M default {frag.defaults}")
fragile = dict(sat=frag.sat, legit=frag.legit, stab=frag.stab, opp=frag.opp, debt=frag.debt,
               infl=frag.infl, gdppc=frag.gdppc, pop=frag.pop, mig=frag.mig_cum, defaults=frag.defaults)

json.dump(dict(sens=sens, war=war_case, fragile=fragile), open('extra.json','w'), indent=1)
print("\nwrote extra.json")
