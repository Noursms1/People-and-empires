"""The throne's perspective, its coverage table, and the engine tree it was measured on.

The spec at docs/throne-perspective.md names units and fields; config/throne-coverage.json says, for
each one, whether the engine records it, derives it by a written rule, or does not have it at all.
Those two files and the tree can drift apart in silence, so this module holds them together:

- a source is a file plus a symbol, and every symbol is looked for in the file, so a field cannot be
  described as available without one;
- an absent row carries no source at all, and the parts it names as existing elsewhere are labelled
  as parts or as the nearest thing, never as coverage;
- the denominator is unique rows: one row per underlying record, so the covered and the not-covered
  numbers sit on the same count;
- the document's table and the JSON carry the same rows with the same statuses, in both directions;
- the measurement head is named in both files, and it is the engine tree, not the document.

Nothing here imports the engine, and the last check proves no engine module reads the table.
"""
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(ROOT, "config", "throne-coverage.json")
DOC = os.path.join(ROOT, "docs", "throne-perspective.md")

STATUSES = ("recorded", "derived", "absent")
SCOPES = ("partial", "as_a_file", "none")
SCOPE_LABELS = {"partial": "absent \u00b7 partial",
                "as_a_file": "absent \u00b7 as a file",
                "none": "absent \u00b7 none"}
ZOOM_ORDER = ["world", "state", "city", "building", "creature", "event"]
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def table():
    with open(TABLE, encoding="utf-8") as f:
        return json.load(f)


def rows():
    return table()["rows"]


def doc():
    with open(DOC, encoding="utf-8") as f:
        return f.read()


def flat():
    """The document with its line breaks flattened, so a sentence is read as a sentence."""
    return " ".join(doc().split())


def row(ident):
    for item in rows():
        if item["id"] == ident:
            return item
    raise AssertionError("no row named %s" % ident)


def status_label(item):
    if item["status"] != "absent":
        return item["status"]
    return SCOPE_LABELS[item["absent_scope"]]


def source_exists(where):
    """A citation is a file that exists and a symbol that is in it. Both are checked."""
    path = os.path.join(ROOT, where["file"])
    assert os.path.isfile(path), "cited file does not exist: %s" % where["file"]
    with open(path, encoding="utf-8") as f:
        text = f.read()
    assert where["symbol"] in text, "%r is not in %s" % (where["symbol"], where["file"])


def doc_table():
    """The document's own table: id, status label, in the order written.

    The document carries a second, narrower table: the named layer's twenty-one fields with the record
    each belongs to (section 14-1). It is not this table's rows and it is held by its own check, so it is
    skipped here rather than read as a coverage row with a missing status.
    """
    out = []
    inside_named_layer_fields = False
    for line in doc().splitlines():
        if "<!-- named-layer-fields -->" in line:
            inside_named_layer_fields = True
            continue
        if "<!-- /named-layer-fields -->" in line:
            inside_named_layer_fields = False
            continue
        if inside_named_layer_fields or not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        ident = cells[0].strip("`")
        out.append((ident, cells[2]))
    return out


class TheSourceOfEveryRow(unittest.TestCase):
    """A covered row names a source that resolves; an absent row names none."""

    def test_every_recorded_row_names_a_source_that_resolves(self):
        for item in rows():
            if item["status"] != "recorded":
                continue
            self.assertIn("source", item, "%s is recorded with no source" % item["id"])
            source_exists(item["source"])

    def test_every_extra_source_resolves_too(self):
        for item in rows():
            for extra in item.get("also", []):
                source_exists(extra)

    def test_a_derived_row_would_have_to_name_its_rule(self):
        for item in rows():
            if item["status"] == "derived":
                self.assertIn("rule", item, "%s is derived with no rule named" % item["id"])
                source_exists(item["rule"])

    def test_an_absent_row_carries_no_source(self):
        for item in rows():
            if item["status"] != "absent":
                continue
            self.assertNotIn("source", item, "%s is absent and carries a source" % item["id"])
            self.assertIn(item["absent_scope"], SCOPES)
            self.assertTrue(item.get("note", "").strip(),
                            "%s is absent with no note saying how far" % item["id"])

    def test_the_parts_an_absent_row_names_are_labelled_and_resolve(self):
        for item in rows():
            for part in item.get("parts", []):
                self.assertIn(part["role"], ("part", "nearest"),
                              "%s names a part that is not labelled" % item["id"])
                self.assertNotEqual(part["role"], "source")
                source_exists(part)

    def test_no_status_is_outside_the_three(self):
        for item in rows():
            self.assertIn(item["status"], STATUSES)


class TheDenominator(unittest.TestCase):
    """One row per underlying record, and the counts on that one number."""

    def test_no_row_appears_twice(self):
        seen = [item["id"] for item in rows()]
        self.assertEqual(len(seen), len(set(seen)))

    def test_no_two_rows_share_an_underlying_record(self):
        records = [item["record"] for item in rows()]
        self.assertEqual(len(records), len(set(records)),
                         "two rows stand on the same record: %s" % records)

    def test_the_totals_are_the_rows(self):
        totals = table()["totals"]
        self.assertEqual(totals["rows"], len(rows()))
        self.assertEqual(totals["recorded"],
                         sum(1 for i in rows() if i["status"] == "recorded"))
        self.assertEqual(totals["derived"],
                         sum(1 for i in rows() if i["status"] == "derived"))
        self.assertEqual(totals["absent"],
                         sum(1 for i in rows() if i["status"] == "absent"))

    def test_the_covered_and_the_absent_are_the_same_denominator(self):
        totals = table()["totals"]
        self.assertEqual(totals["recorded"] + totals["derived"] + totals["absent"],
                         totals["rows"])

    def test_the_partial_count_sits_inside_the_absent_group(self):
        totals = table()["totals"]
        scopes = [i.get("absent_scope") for i in rows() if i["status"] == "absent"]
        self.assertEqual(totals["absent_partial"], scopes.count("partial"))
        self.assertEqual(totals["absent_as_a_file"], scopes.count("as_a_file"))
        self.assertEqual(totals["absent_none"], scopes.count("none"))
        self.assertEqual(totals["absent_partial"] + totals["absent_as_a_file"]
                         + totals["absent_none"], totals["absent"])

    def test_the_six_zoom_units_are_all_rows_and_in_his_order(self):
        zoom = [i["id"] for i in rows() if "zoom" in i["appears_in"]]
        self.assertEqual(zoom, ZOOM_ORDER)

    def test_every_row_says_where_in_the_perspective_it_appears(self):
        for item in rows():
            self.assertTrue(item.get("appears_in"), "%s appears nowhere" % item["id"])


class TheTableAndTheDocument(unittest.TestCase):
    """The document and the JSON carry the same rows, in both directions."""

    def test_every_row_in_the_json_is_in_the_document(self):
        written = dict(doc_table())
        for item in rows():
            self.assertIn(item["id"], written, "%s is in the table and not in the document"
                          % item["id"])

    def test_every_row_in_the_document_is_in_the_json(self):
        known = {item["id"] for item in rows()}
        for ident, _ in doc_table():
            self.assertIn(ident, known, "%s is in the document and not in the table" % ident)

    def test_the_document_gives_each_row_the_same_status(self):
        written = dict(doc_table())
        for item in rows():
            self.assertEqual(written[item["id"]], status_label(item),
                             "%s reads %r in the document and %r in the table"
                             % (item["id"], written[item["id"]], status_label(item)))

    def test_the_document_says_it_is_a_spec_and_not_code(self):
        text = flat()
        self.assertIn("This document is a spec", text)
        self.assertIn("not code", text)
        self.assertIn("not an implemented interface", text)

    def test_the_document_carries_the_display_rule(self):
        text = flat()
        self.assertIn("shows recorded rows and derived rows only", text)
        self.assertIn("does not appear in the interface at all", text)
        self.assertIn("not as a blank that implies the thing exists", text)

    def test_the_document_names_the_complaint_record_the_build_gave_it(self):
        self.assertIn("engine/complaints.py", flat())

    def test_the_document_records_the_correction_rather_than_dropping_it(self):
        text = flat()
        self.assertIn("a place is written once at entry and never updated", text)
        self.assertIn("corrected", text)

    def test_the_measurement_head_is_named_in_both_and_is_the_engine_tree(self):
        head = table()["measured_at"]["head"]
        self.assertRegex(head, HEX40)
        self.assertIn(head, doc())
        self.assertTrue(table()["measured_at"]["ref"].strip(),
                        "the head is named with no ref beside it")
        self.assertIn("engine tree", table()["measured_at"]["what_is_measured"])
        self.assertIn("engine tree at", doc())


class TheEngineReadsNothingFromThis(unittest.TestCase):
    """The table states the structure; no engine module reads it."""

    def test_no_engine_module_mentions_the_table(self):
        watched = ["engine", "model", "play", "page"]
        hits = []
        for folder in watched:
            for dirpath, _, names in os.walk(os.path.join(ROOT, folder)):
                for name in names:
                    path = os.path.join(dirpath, name)
                    if os.path.getsize(path) > 2_000_000:
                        continue
                    with open(path, encoding="utf-8", errors="ignore") as f:
                        text = f.read()
                    if "throne-coverage" in text or "throne_coverage" in text:
                        hits.append(os.path.relpath(path, ROOT))
        with open(os.path.join(ROOT, "play_game.py"), encoding="utf-8") as f:
            if "throne-coverage" in f.read():
                hits.append("play_game.py")
        self.assertEqual(hits, [], "the table is read by: %s" % hits)


class TheEarlierMeasurement(unittest.TestCase):
    """The measurement before this head, kept with its counts and the correction it needed."""

    def test_the_earlier_measurement_sits_on_the_same_denominator(self):
        previous = table()["previous_measurement"]
        self.assertEqual(previous["recorded"] + previous["derived"] + previous["absent"],
                         table()["totals"]["rows"])

    def test_every_row_that_changed_says_what_it_was_and_what_it_is(self):
        previous = table()["previous_measurement"]
        for change in previous["changed"]:
            item = row(change["id"])
            self.assertEqual(change["now"], item["status"],
                             "%s says it is now %r" % (change["id"], change["now"]))
            self.assertNotEqual(change["was"], change["now"])
            self.assertTrue(change["because"].strip())

    def test_the_changes_explain_the_difference_between_the_two_counts(self):
        previous = table()["previous_measurement"]
        totals = table()["totals"]
        moved = sum(1 for change in previous["changed"] if change["now"] == "recorded")
        was = sum(1 for change in previous["changed"] if change["was"] == "recorded")
        self.assertEqual(totals["recorded"] - previous["recorded"], moved - was)

    def test_the_correction_says_what_was_wrong_and_that_it_was_kept(self):
        correction = table()["previous_measurement"]["correction"]
        self.assertIn("no position at any granularity", correction["what"])
        self.assertIn("old entry location", correction["why_it_was_wrong"])
        self.assertIn("corrected", correction["recorded_as"])


class TheOtherTableIsNotItsComparator(unittest.TestCase):
    """What this table measures, and that the visibility number is not its comparator."""

    def test_the_table_says_what_it_measures(self):
        self.assertIn("whether a value EXISTS", table()["what_it_measures"])

    def test_the_visibility_table_is_named_as_no_comparator(self):
        self.assertIn("config/throne-visibility.json", table()["not_its_comparator"])
        self.assertIn("NOT this table's comparator", table()["not_its_comparator"])

    def test_recorded_is_not_visibility(self):
        self.assertIn("nothing about who may see it", table()["not_the_same_as_visibility"])

    def test_the_document_says_the_same_where_the_table_sits(self):
        self.assertIn("is **not its comparator**", flat())


class TheEmptyDerivedGroup(unittest.TestCase):
    """Derived is zero today, and the two near misses are named and resolve."""

    def test_derived_is_empty_and_says_why(self):
        empty = table()["derived_is_empty"]
        self.assertTrue(empty["why"].strip())
        self.assertEqual(table()["totals"]["derived"], 0)

    def test_the_near_misses_it_names_resolve(self):
        for miss in table()["derived_is_empty"]["near_misses_the_spec_does_not_name"]:
            source_exists(miss)


if __name__ == "__main__":
    unittest.main()
