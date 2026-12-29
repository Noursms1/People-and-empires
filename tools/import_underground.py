"""Rebuild the buried entity's underground record in the world, and nothing else.

The terms are a pure function of the world seed and the term id (engine/underground.py),
so the record can be rebuilt without re-importing the world: this reads the world record,
rebuilds the terms from the seed it carries and from the catalogue's subsurface rows,
writes them back with the coverage they measure, and prints both. The rebuild is checked
against the declaration in config/entities.json before anything is written, and it prints
whether the record it wrote is the record that was already there.

The top-level `underground` key the play layer reads is not touched: this writes
world.world.underground, the key the engine's world record carries.
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import underground  # noqa: E402

WORLD_PATH = os.path.join(ROOT, "world", "dummy-world.json")
CATALOGUE = os.path.join(ROOT, "data", "catalogue.csv")
ENTITIES = os.path.join(ROOT, "config", "entities.json")


def read_catalogue(path=CATALOGUE):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def subsurface_codes(rows):
    return sorted(r["code"] for r in rows if (r.get("entity") or "").strip() == "subsurface")


def regenerate(record, declaration, rows):
    """The world record with its underground terms rebuilt from its own seed."""
    codes = subsurface_codes(rows)
    states = [r for r in rows if (r.get("entity") or "").strip() == "state"]
    if len(states) != declaration["surface_states"]:
        raise SystemExit("refused: %d surface states in the catalogue, %d in the declaration"
                         % (len(states), declaration["surface_states"]))
    if len(codes) != declaration["subsurface_entities"]:
        raise SystemExit("refused: %d subsurface entities in the catalogue, %d in the declaration"
                         % (len(codes), declaration["subsurface_entities"]))
    if codes != sorted(declaration["subsurface_codes"]):
        raise SystemExit("refused: the catalogue's subsurface codes are %s, the declaration's are %s"
                         % (codes, sorted(declaration["subsurface_codes"])))
    world = dict(record["world"])
    terms = underground.build(world["seed"], codes)
    world["underground"] = {"terms": terms, "coverage": underground.coverage(terms)}
    return dict(record, world=world)


def dump(record):
    """The world file's own formatting, so a rebuild that changes nothing changes no byte."""
    return json.dumps(record, ensure_ascii=False, indent=1)


def main():
    with open(ENTITIES, encoding="utf-8") as f:
        declaration = json.load(f)
    with open(WORLD_PATH, encoding="utf-8") as f:
        record = json.load(f)
    before = dump(record)
    rebuilt = regenerate(record, declaration, read_catalogue())
    after = dump(rebuilt)
    coverage = rebuilt["world"]["underground"]["coverage"]
    print("underground", len(rebuilt["world"]["underground"]["terms"]), "terms,",
          coverage["known"], "of 100 known (", coverage["deciphered"], "of",
          coverage["terms"], ")", "seed", rebuilt["world"]["seed"])
    print("record", "unchanged" if after == before else "rewritten")
    if after != before:
        with open(WORLD_PATH, "w", encoding="utf-8") as f:
            f.write(after)


if __name__ == "__main__":
    main()
