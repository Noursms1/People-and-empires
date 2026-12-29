"""Import a DUMMY world. Never real data, and labelled dummy everywhere."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas as formula_mod, importer, underground, values as value_mod  # noqa: E402
from tools import make_dummy_data  # noqa: E402

REFERENCE_YEAR = 2025
WORLD_SEED = 20261227      # the world seed the underground language is drawn from
# the values file names the five founding items; the field map names the columns
ITEM_FIELDS = {"population": "pop_total", "gdp_nominal": "gdp_nominal",
               "trade_openness": "trade_flows", "military_spend": "mil_spend_gdp",
               "net_migration": "net_migration"}


def percentile_scores(countries, item):
    vals = [(c["code"], c["fields"][item]["raw"]) for c in countries
            if not c["fields"][item].get("unknown")]
    vals.sort(key=lambda kv: kv[1])
    n = len(vals)
    return {code: (i + 1) / n for i, (code, _) in enumerate(vals)} if n else {}


def founding_score(countries, items):
    percents = {ITEM_FIELDS[n]: percentile_scores(countries, ITEM_FIELDS[n]) for n in items}
    scores = {}
    for c in countries:
        total, weight = 0.0, 0.0
        for item, w in items.items():
            field = ITEM_FIELDS[item]
            p = percents[field].get(c["code"])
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
    world_values = resolved["values"]["world"]
    catalogue = importer.load_catalogue(
        os.path.join(ROOT, "data", "catalogue.csv"),
        world_values["catalogue"],
        importer.declared_entities(world_values),
    )
    readings = make_dummy_data.build([r["code"] for r in catalogue], list(spec))
    f = formula_mod.coefficients(resolved["values"])
    countries = importer.import_world(catalogue, spec, readings, REFERENCE_YEAR, f)
    missing = importer.missing_report(countries, spec)
    fs = resolved["values"]["founding_score"]
    items = fs["items"]
    scores = founding_score(countries, items)
    undefined = [code for code, s in scores.items() if s is None]
    limit = 0.10 * len(countries)
    if len(undefined) > limit:
        raise SystemExit("refused: %d of %d have no founding score, over the 10%% limit in %s"
                         % (len(undefined), len(countries), resolved["version"]))

    stamp = value_mod.world_stamp(
        resolved,
        commit_sha=commit_sha_for("config/values/%s.json" % resolved["version"]),
        tick=0,
    )
    subsurface = [c["code"] for c in countries if c.get("entity") == "subsurface"]
    # The underground terms are built here, once, and stored with the world: a view reads
    # the word and the symbol, it never generates either.
    terms = underground.build(WORLD_SEED, subsurface)
    world = {
        "world": {
            "dummy": True,
            "label": "DUMMY - not a real world, no real readings",
            "reference_year": REFERENCE_YEAR,
            "seed": WORLD_SEED,
            "values": stamp,
            "catalogue_rows": len(countries),
            "entities": importer.entity_counts(catalogue),
            "underground": {"terms": terms, "coverage": underground.coverage(terms)},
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
    print("underground ", len(terms), "terms, dictionary coverage known",
          underground.coverage(terms)["known"], "of", underground.coverage(terms)["denominator"])
    print("unknowns    ", sum(missing.values()), "of", len(countries) * len(spec), "readings")
    print("per field   ", ", ".join(f"{k}={v}" for k, v in list(missing.items())[:6]), "...")
    print("founding    ", "missing per item:",
          ", ".join("%s=%d" % (name, sum(1 for c in countries
                                         if c["fields"][ITEM_FIELDS[name]].get("unknown")))
                    for name in items),
          "| undefined:", len(undefined), "of", len(countries))
    known = [c["fields"]["satisfaction"].get("coverage") or 0.0 for c in countries]
    assumed = [c["fields"]["satisfaction"].get("assumed") or 0.0 for c in countries]
    missing = [c["fields"]["satisfaction"].get("missing_weight") or 0.0 for c in countries]
    print("satisfaction", "unknown:",
          sum(1 for c in countries if c["fields"]["satisfaction"].get("unknown")),
          "| coverage mean %.1f known + %.1f assumed + %.1f missing = 100 | full known %d of %d"
          % (sum(known) / len(known), sum(assumed) / len(assumed),
             sum(missing) / len(missing), sum(1 for v in known if v >= 99.9), len(known)))
    ranked = sorted(((s, c) for c, s in scores.items() if s is not None), reverse=True)[:12]
    names = {c["code"]: c["name_ar"] for c in countries}
    print("first 12 by founding score on DUMMY data:")
    for i, (s, code) in enumerate(ranked, 1):
        print(f"  {i:2d}. {code} {names[code]}  {s:.3f}")
    print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
