"""Run the DUMMY world forward and print what the tick could and could not compute."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import tempfile

from engine import formulas as formula_mod, importer, runner, store, tick, values as value_mod  # noqa: E402
from tools import make_dummy_data  # noqa: E402

REFERENCE_YEAR = 2025
WORLD_SEED = 20261227   # a world-creation input, not a formula coefficient


def build():
    resolved = value_mod.resolve()
    f = formula_mod.coefficients(resolved["values"])
    spec = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))
    world_values = resolved["values"]["world"]
    catalogue = importer.load_catalogue(os.path.join(ROOT, "data", "catalogue.csv"),
                                       world_values["catalogue"],
                                       importer.declared_entities(world_values))
    readings = make_dummy_data.build([r["code"] for r in catalogue], list(spec))
    countries = importer.import_world(catalogue, spec, readings, REFERENCE_YEAR, f)
    record = {"world": {"dummy": True, "values": value_mod.world_stamp(resolved, commit_sha=None, tick=0)},
              "countries": countries}
    codes = [c["code"] for c in countries]
    world = tick.build_world(record, set(codes[:resolved["values"]["world"]["full_seats"]]), f,
                             seed=WORLD_SEED)
    return world, f


def main(ticks=12):
    world, f = build()
    path = os.path.join(tempfile.mkdtemp(), "dummy-world.db")
    db = store.Store(path, "dummy", world["world"]["values"]["version"],
                     world["world"]["values"]["sha256"], seed=world["world"]["seed"])
    loop = runner.Runner(db, world)
    resolved = value_mod.resolve()
    print("store       ", path)
    print("values      ", resolved["version"], resolved["sha256"][:16],
          "| signed:", resolved["values"].get("signed") or "awaiting signature")
    start_pop = {c.code: c.pop for c in world["countries"]}
    start = tick.summary(world, f)
    print("WORLD: DUMMY (fixture, not a balance result)")
    loop.run(ticks)
    end = tick.summary(world, f)
    print("ticks run   ", loop.tick_no, "| log rows", db.log_count(), "| last snapshot", db.last_tick())
    print("ticks       ", ticks)
    print("population  ", "%.1f bn -> %.1f bn" % (start["pop_bn"], end["pop_bn"]))
    print("output      ", "%.0f tn -> %.0f tn" % (start["gdp_tn"], end["gdp_tn"]))
    print("satisfaction", "mean %.2f -> %.2f, unknown %d -> %d"
          % (start["sat_mean"], end["sat_mean"], start["unknown_sat"], end["unknown_sat"]))
    cov = end["satisfaction_coverage"]
    print("coverage    ", "mean %.1f known + %.1f assumed + %.1f missing = 100 | full known %d, partial %d, on an assumption %d"
          % (cov["known_mean"], cov["assumed_mean"], cov["missing_mean"],
             cov["full_known"], cov["partial_known"], cov["resting_on_an_assumption"]))
    print("missing     ", ", ".join("%s=%d" % kv for kv in cov["missing_components"].items()))
    moved = sum(1 for c in world["countries"] if c.pop is not None and c.pop != start_pop[c.code])
    print("population moved in", moved, "of", len(world["countries"]), "countries")
    print("state       ", "legitimacy known %d, stability known %d"
          % (sum(1 for c in world["countries"] if c.legit is not None),
             sum(1 for c in world["countries"] if c.stab is not None)))
    print("digest      ", tick.state_hash(world)[:16])
    db.close()
    again = store.Store(path, "dummy", world["world"]["values"]["version"],
                        world["world"]["values"]["sha256"], seed=world["world"]["seed"])
    print("reopened at ", again.last_tick(), "| same digest",
          store.state_digest(again.load_state()[1]) == tick.state_hash(world))
    again.close()
    print("sample log  ", " | ".join(world["countries"][0].log[:3]))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
