"""The precondition behind the portability case: today the inventory has a row for every constant.

The case in `proposals/impact_closure/` is a constant that moves with no row to check it
against. That case only says something if the inventory is complete now - otherwise the
missing row is the state of the tree rather than the change, and the case would be asserting
a defect that is already there.

So this reads both sides from the repository as it stands: every coefficient in
`config/values/<CURRENT>.json` under `formulas`, and every row of the printed inventory
`docs/formula-constants.md`. It fails when a constant has no row, when a row names a constant
the values file does not carry, when a value disagrees, or when a case's anchor has moved out
from under it.

The check the case waits for (`tools/constant_inventory.py --check`) is this comparison plus
the failure's name. Until it exists, this test is the half that runs, and
`python3 proposals/impact_closure/run_cases.py` is the half that exits 1.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

VALUES = os.path.join(ROOT, "config", "values")
INVENTORY = os.path.join(ROOT, "docs", "formula-constants.md")
CASE = os.path.join(ROOT, "proposals", "impact_closure", "case_3_constant_without_inventory_row")


def current_values():
    version = open(os.path.join(VALUES, "CURRENT"), encoding="utf-8").read().strip()
    with open(os.path.join(VALUES, version + ".json"), encoding="utf-8") as handle:
        return version, json.load(handle)


def constants(payload):
    """Every coefficient, by `system.name`, with the value the engine would read."""
    out = {}
    for system, entries in (payload.get("formulas") or {}).items():
        if not isinstance(entries, dict):
            continue
        for name, spec in entries.items():
            if name.startswith("_") or not isinstance(spec, dict):
                continue
            out["%s.%s" % (system, name)] = spec.get("value")
    return out


def rows():
    """The inventory's rows, by `system.name`, with the value each row states."""
    out = {}
    with open(INVENTORY, encoding="utf-8") as handle:
        for line in handle:
            if not line.startswith("| ") or line.count("|") < 5:
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 5 or cells[0] in ("النظام", "---") or set(cells[0]) == {"-"}:
                continue
            # A row whose name cell is "-" is a comment the values file carries under the
            # system (a `_`-prefixed key): it has a place in the printed inventory and no
            # coefficient behind it, so it is not a row that has to name a constant.
            if cells[1] == "-":
                continue
            out["%s.%s" % (cells[0], cells[1])] = cells[2]
    return out


class InventoryCoversTheConstants(unittest.TestCase):
    def test_every_constant_has_exactly_one_row(self):
        missing = sorted(set(constants(current_values()[1])) - set(rows()))
        self.assertEqual(missing, [], "constants with no inventory row: " + ", ".join(missing))

    def test_every_row_names_a_constant_that_exists(self):
        extra = sorted(set(rows()) - set(constants(current_values()[1])))
        self.assertEqual(extra, [], "inventory rows with no constant: " + ", ".join(extra))

    def test_every_row_states_the_value_the_engine_reads(self):
        values, inventory = constants(current_values()[1]), rows()
        disagree = ["%s: values %s, row %s" % (name, values[name], inventory[name])
                    for name in sorted(set(values) & set(inventory))
                    if str(values[name]) != inventory[name]]
        self.assertEqual(disagree, [], "rows that disagree with the values file: " + "; ".join(disagree))


class TheCaseCanStillSayWhatItSays(unittest.TestCase):
    def test_the_change_anchor_occurs_once(self):
        edit = json.load(open(os.path.join(CASE, "change.json"), encoding="utf-8"))
        text = open(os.path.join(ROOT, edit["file"]), encoding="utf-8").read()
        self.assertEqual(text.count(edit["find"]), 1,
                         "the anchor has moved; re-anchor case 3 before it says anything about a check")

    def test_the_inventory_row_it_drops_occurs_once(self):
        edit = json.load(open(os.path.join(CASE, "change.json"), encoding="utf-8"))
        text = open(os.path.join(ROOT, edit["inventory_file"]), encoding="utf-8").read()
        self.assertEqual(text.count(edit["drop_row_containing"]), 1,
                         "the row the case drops has moved; re-anchor case 3")


if __name__ == "__main__":
    unittest.main()
