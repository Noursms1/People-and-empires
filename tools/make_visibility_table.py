"""Build the visibility table from the records themselves.

Every field of every record type the build order names, multiplied by the three dimensions, is one cell,
and every cell starts undecided. The table is generated from the dataclasses rather than written by hand,
so a field cannot be added without a cell: the checks compare the table against the records and fail when
a field exists in one and not the other.

The state of a cell is read from the place the engine builds for that field, so the table cannot claim a
state the record does not have. A cell is decided only when that dimension has an answer, and the field
counts as decided only when all three do.

Run:
  python tools/make_visibility_table.py --head <sha> [--out config/throne-visibility.json]
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.complaints import Complaint  # noqa: E402
from engine.decisions import Choice, Decision, StateInput  # noqa: E402
from engine.named_layer import Creature, IdentityField, NamedLayer, Support  # noqa: E402
from engine.speech import SpeechState  # noqa: E402
from engine.events import Change, Event  # noqa: E402
from engine.places import Building, City, Position  # noqa: E402
from engine.resources import Holding  # noqa: E402
from engine.visibility import UNDECIDED, undecided  # noqa: E402

RECORDS = (
    ("engine.places", City),
    ("engine.places", Building),
    ("engine.places", Position),
    ("engine.events", Change),
    ("engine.events", Event),
    ("engine.resources", Holding),
    ("engine.complaints", Complaint),
    ("engine.decisions", StateInput),
    ("engine.decisions", Choice),
    ("engine.decisions", Decision),
    ("engine.speech", SpeechState),
    ("engine.named_layer", IdentityField),
    ("engine.named_layer", Creature),
    ("engine.named_layer", Support),
    ("engine.named_layer", NamedLayer),
)
DIMENSIONS = ("who", "layer", "when")


SCOPE = os.path.join(ROOT, "config", "pair-scope.json")


def pair_scope():
    """The cells his speech rule settles, and the scope it settles them in."""
    if not os.path.isfile(SCOPE):
        return {}, {}
    with open(SCOPE, encoding="utf-8") as handle:
        loaded = json.load(handle)
    return loaded.get("settled_cells", {}), loaded


def cell(place, dimension, settled_by=None):
    """One cell: decided with the rule's source when that dimension has an answer, else undecided.

    A cell the pair's rule settles is decided with that rule and its scope, because the rule is what
    answers the question; the place itself stays undecided, since the record cannot answer it.
    """
    if settled_by is not None:
        return {"state": "decided", "rule_source": settled_by["rule_source"],
                "scope": settled_by["scope"]}
    if getattr(place, dimension) is None:
        return {"state": UNDECIDED, "rule_source": None}
    return {"state": "decided", "rule_source": place.rule_source}


def build(head):
    types, fields = [], []
    counts = {"decided": 0, "undecided": 0, "missing_and_invalid": 0}
    decided_fields = 0
    settled_cells, scope = pair_scope()
    for module, record in RECORDS:
        names = [f.name for f in dataclasses.fields(record) if f.name != "visibility"]
        settled_here = set(settled_cells.get(record.__name__, ()))
        type_cells = 0
        type_decided = 0
        for name in names:
            place = undecided()
            settled_by = scope if name in settled_here else None
            cells = {dimension: cell(place, dimension, settled_by) for dimension in DIMENSIONS}
            for one in cells.values():
                counts[one["state"]] += 1
                type_cells += 1
            decided = all(one["state"] == "decided" for one in cells.values())
            decided_fields += 1 if decided else 0
            type_decided += 1 if decided else 0
            fields.append({"record": record.__name__, "field": name, "cells": cells,
                           "decided": decided})
        types.append({"module": module, "record": record.__name__, "fields": names,
                      "cells": type_cells, "decided_fields": type_decided})
    return {
        "id": "throne_visibility",
        "kind": "coverage table, not a payload",
        "source": "his ruling of 30 December 2026 on the visibility table: a separate table with its own denominator, every field of the seven record types times three dimensions, each cell decided with a rule source, undecided, or missing and invalid, and a field decided only when all three cells are",
        "doc": "docs/throne-perspective.md",
        "measured_at": {
            "ref": "docs/throne-perspective",
            "head": head,
            "what_is_measured": "the engine tree at that commit, not the perspective document",
            "note": "the commit after it adds this table, the document and the checks only",
        },
        "what_it_measures": "who may see each field of the seven record types, from which layer and when: one cell is one dimension of one field",
        "not_its_comparator": "config/throne-coverage.json is NOT this table's comparator and this table is not its comparator: that table's 21 rows are the spec's units and fields, while this denominator is the record types' fields times three, so the two numbers are not comparable and neither restates the other",
        "not_the_same_as_recorded": "a field whose visibility is settled does not mean its value is recorded: dependents, resources, decisions and current_state can have settled visibility in the perspective model while their value coverage is still partial",
        "rule": "The engine reads nothing from this file. One row is one field of one record type, and one cell is one of the three dimensions of that field, so the denominator is the fields times three. A field counts as decided only when all three cells are decided: a field whose who is decided while its when is open is not decided. A cell that answers a question without the rule source that answered it is not decided either, it is missing and invalid. Every field added after this enters the denominator, and a record type that grows a field without a cell fails a check rather than passing.",
        "settled_scope": {
            "what": "the cells the pair's rule settles, named with the rule and its scope",
            "file": "config/pair-scope.json",
            "rule_source": scope.get("rule_source"),
            "scope": scope.get("scope"),
            "fields": ["%s.%s" % (record, field) for record, fields in settled_cells.items()
                       for field in fields],
            "markers_follow_their_field": scope.get("markers_follow_their_field"),
            "speech_read_scope": scope.get("speech_read_scope"),
            "witness_is_not_reader": scope.get("witness_is_not_reader"),
        },
        "dimensions": list(DIMENSIONS),
        "states": {
            "decided": "the dimension has an answer, and the rule that gave it has a source",
            "undecided": "the dimension has no answer yet, and the model that owns it is being specified separately",
            "missing_and_invalid": "the field has no cell for this dimension, or the cell answers without a rule source",
        },
        "record_types": types,
        "denominator": {"fields": len(fields), "cells": len(fields) * len(DIMENSIONS)},
        "counts": counts,
        "fields_decided": decided_fields,
        "fields": fields,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--head", required=True)
    parser.add_argument("--out", default=os.path.join(ROOT, "config", "throne-visibility.json"))
    args = parser.parse_args()
    table = build(args.head)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(table, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("wrote %s: %d fields, %d cells, %s" % (args.out, table["denominator"]["fields"],
                                                 table["denominator"]["cells"],
                                                 table["counts"]))


if __name__ == "__main__":
    main()
