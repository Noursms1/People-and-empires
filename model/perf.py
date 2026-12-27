import time, random, tracemalloc
src=open('model.py').read().split('out = {}')[0]
g={}; exec(src,g)
Country=g['Country']
random.seed(7)
def make(i):
    return Country(f"C{i}", f"Country {i}",
        pop=random.choice([2,5,10,30,60,120,300]) * random.uniform(0.6,1.4),
        gdppc=random.uniform(900, 90000), edu=random.uniform(25,95),
        inst=random.uniform(20,95), free=random.uniform(20,95),
        food=random.uniform(0.3,1.3), energy=random.uniform(0.2,3),
        mil=random.uniform(0.4,6), tax=random.uniform(8,35),
        debt=random.uniform(0,180), conscript=random.uniform(0.002,0.02),
        equip=random.uniform(20,90), train=random.uniform(25,90),
        morale=random.uniform(30,90), tech=random.uniform(15,90),
        u=random.uniform(3,25), service_pct=random.uniform(0.07,0.22))
countries=[make(i) for i in range(195)]
tracemalloc.start()
t0=time.perf_counter()
for m in range(60):
    for c in countries:
        c.war = 0.3 if (m>30 and c.code in ("C3","C7")) else 0.0
        c.tick()
dt=time.perf_counter()-t0
cur,peak=tracemalloc.get_traced_memory()
print(f"195 countries x 60 ticks: {dt:.2f}s total, {dt/60*1000:.1f} ms per tick (whole world, one month)")
print(f"per country per tick: {dt/60/195*1e6:.0f} microseconds")
print(f"memory traced: {cur/1e6:.1f} MB current, {peak/1e6:.1f} MB peak")
print(f"24 ticks (one real day): {dt/60*24*1000:.0f} ms of compute")
print(f"a 25-year world (900 ticks): {dt/60*900:.1f}s of compute")
