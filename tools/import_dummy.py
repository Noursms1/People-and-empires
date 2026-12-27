"""Import a DUMMY world. Never real data, and labelled dummy everywhere."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import importer, values as value_mod  # noqa: E402
from tools import make_dummy_data  # noqa: E402

REFERENCE_YEAR = 2025
ITEMS = {"pop_total": 0.30, "gdp_nominal": 0.30, "trade_flows": 0.20,
         "mil_spend_gdp": 0.10, "net_migration": 0.10}


def percentile_scores(countries, item):
    vals = [(c["code"], c["fields"][item]["raw"]) for c in countries
            if not c["fields"][item].get("unknown")]
    vals.sort(key=lambda kv: kv[1])
    n = len(vals)
    return {code: (i + 1) / n for i, (code, _) in enumerate(vals)} if n else {}


def founding_score(countries):
    percents = {item: percentile_scores(countries, item) for item in ITEMS}
    scores = {}
    for c in countries:
        total, weight = 0.0, 0.0
        for item, w in ITEMS.items():
            p = percents[item].get(c["code"])
            if p is None:
                continue                      # unknown: excluded, weights renormalise
            total += w * min(1.0, p)
            weight += w
        scores[c["code"]] = total / weight if weight else None
    return scores


def commit_sha_for(path):
    try:
        return subprocess.check_output(
            ["git", "log", "-1", "--format=%H", "--", path], cwd=ROOT, text=True).strip() or None
    except Exception:
        return None


def main():
    resolved = value_mod.resolve()
    spec = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))
    catalogue = importer.load_catalogue(
        os.path.join(ROOT, "data", "catalogue.csv"),
        resolved["values"]["world"]["catalogue"],
    )
    readings = make_dummy_data.build([r["code"] for r in catalogue], list(spec))
    countries = importer.import_world(catalogue, spec, readings, REFERENCE_YEAR)
    missing = importer.missing_report(countries, spec)
    scores = founding_score(countries)

    stamp = value_mod.world_stamp(
        resolved,
        commit_sha=commit_sha_for("config/values/%s.json" % resolved["version"]),
        tick=0,
    )
    world = {
        "world": {
            "dummy": True,
            "label": "DUMMY - not a real world, no real readings",
            "reference_year": REFERENCE_YEAR,
            "values": stamp,
            "catalogue_rows": len(countries),
            "fields": len(spec),
        },
        "countries": countries,
    }
    out = os.path.join(ROOT, "world", "dummy-world.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(world, f, ensure_ascii=False, indent=1)

    print("WORLD: DUMMY (not real data)")
    print("values      ", stamp["version"], stamp["sha256"][:16], "commit", (stamp["commit_sha_or_tag"] or "none")[:7])
    print("catalogue   ", len(countries), "countries,", len(spec), "fields, reference year", REFERENCE_YEAR)
    print("unknowns    ", sum(missing.values()), "of", len(countries) * len(spec), "readings")
    print("per field   ", ", ".join(f"{k}={v}" for k, v in list(missing.items())[:6]), "...")
    ranked = sorted(((s, c) for c, s in scores.items() if s is not None), reverse=True)[:12]
    names = {c["code"]: c["name_ar"] for c in countries}
    print("first 12 by founding score on DUMMY data:")
    for i, (s, code) in enumerate(ranked, 1):
        print(f"  {i:2d}. {code} {names[code]}  {s:.3f}")
    print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
