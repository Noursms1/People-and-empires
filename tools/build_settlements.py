# -*- coding: utf-8 -*-
"""Build the settlements model: capitals, cities and villages for every country.

Run:  python3 tools/build_settlements.py [out.json]
Then: python3 -m unittest discover -s tests

The counts come from config/values/v0.7.proposal-settlements.json, whose status is
`proposal`: the numbers are a design proposal, not a measured population and not current
values. engine.values.resolve() still returns v0.4.1 and does not read this file, so the
proposal cannot leak into play by being present.

The country names are real (data/catalogue.csv). Every name below a country is generated
by engine/lang.py, and every point is drawn inside the country's own border ring.
"""
import csv
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import settlements  # noqa: E402

PROPOSAL = os.path.join(ROOT, "config", "values", "v0.7.proposal-settlements.json")
WORLD = os.path.join(ROOT, "world", "dummy-world.json")
CATALOGUE = os.path.join(ROOT, "data", "catalogue.csv")
CENTROIDS = os.path.join(ROOT, "play", "centroids.json")
BORDERS = os.path.join(ROOT, "play", "borders.json")
OUT = os.path.join(ROOT, "data", "settlements.json")

WIDTH, HEIGHT = 1920, 960            # the map's viewBox, play/map.js


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def proposal():
    doc = load_json(PROPOSAL)
    if doc.get("status") != "proposal":
        raise SystemExit("%s is not a proposal (status=%r): the builder only reads a proposal"
                         % (os.path.relpath(PROPOSAL, ROOT), doc.get("status")))
    return doc["settlements"]


def build():
    record = load_json(WORLD)
    seed = record["world"]["seed"]
    reserved = {t["word"] for t in record["world"]["underground"]["terms"]}
    with open(CATALOGUE, encoding="utf-8") as f:
        catalogue = list(csv.DictReader(f))
    counts = proposal()
    return settlements.build(catalogue, load_json(CENTROIDS), load_json(BORDERS),
                             counts, seed, reserved, WIDTH, HEIGHT)


def blob_of(doc):
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=1) + "\n"


def main():
    started = time.perf_counter()
    blob = blob_of(build())
    path = sys.argv[1] if len(sys.argv) > 1 else OUT
    with open(path, "w", encoding="utf-8") as f:
        f.write(blob)
    digest = hashlib.sha256(blob.encode("utf-8")).hexdigest()
    print("written", os.path.relpath(path, ROOT), len(blob), "bytes",
          "gen_seconds=%.3f" % (time.perf_counter() - started))
    print("sha256", digest)
    return digest


if __name__ == "__main__":
    main()
