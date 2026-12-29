import csv
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas, importer, values  # noqa: E402

CAT = os.path.join(ROOT, "data", "catalogue.csv")
FIELDS = os.path.join(ROOT, "data", "fields.csv")


def write_rows(path, rows, columns):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


class ImporterRefusals(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        with open(CAT, encoding="utf-8") as f:
            self.cat = list(csv.DictReader(f))
        self.spec = importer.load_field_spec(FIELDS)

    def test_195_rows_accepted_and_194_refused(self):
        rows = importer.load_catalogue(CAT, 195)
        self.assertEqual(len(rows), 195)
        short = os.path.join(self.tmp, "short.csv")
        write_rows(short, self.cat[:194], list(self.cat[0].keys()))
        with self.assertRaises(importer.ImportRefused) as ctx:
            importer.load_catalogue(short, 195)
        self.assertEqual(ctx.exception.code, "catalogue_rows")

    def test_duplicate_code_refused(self):
        rows = [dict(r) for r in self.cat]
        rows[5]["code"] = rows[4]["code"]
        path = os.path.join(self.tmp, "dup.csv")
        write_rows(path, rows, list(rows[0].keys()))
        with self.assertRaises(importer.ImportRefused) as ctx:
            importer.load_catalogue(path, 195)
        self.assertEqual(ctx.exception.code, "duplicate_code")

    def test_field_without_source_refused(self):
        with open(FIELDS, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        rows[3]["source"] = ""
        path = os.path.join(self.tmp, "fields.csv")
        write_rows(path, rows, list(rows[0].keys()))
        with self.assertRaises(importer.ImportRefused) as ctx:
            importer.load_field_spec(path)
        self.assertEqual(ctx.exception.code, "field_spec_incomplete")

    def test_design_field_claiming_a_year_refused(self):
        with open(FIELDS, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        design = next(r for r in rows if r["kind"] == "design")
        design["measured_year"] = "2024"
        path = os.path.join(self.tmp, "fields2.csv")
        write_rows(path, rows, list(rows[0].keys()))
        with self.assertRaises(importer.ImportRefused) as ctx:
            importer.load_field_spec(path)
        self.assertEqual(ctx.exception.code, "field_spec_year")


class CatalogueEntities(unittest.TestCase):
    """The catalogue is 194 surface states and 1 subsurface entity, and the file is counted.

    The declared numbers live in the values file the engine reads. Counting the file here
    is what stops the declaration drifting away from the rows.
    """

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        with open(CAT, encoding="utf-8") as f:
            self.cat = list(csv.DictReader(f))

    def write(self, rows, name="cat.csv"):
        path = os.path.join(self.tmp, name)
        write_rows(path, rows, list(rows[0].keys()))
        return path

    def test_the_declared_split_is_the_file_counted_row_by_row(self):
        declared = importer.declared_entities(values.resolve()["values"]["world"])
        rows = importer.load_catalogue(CAT, 195, declared)
        counted = importer.entity_counts(rows)
        self.assertEqual(len(rows), 195)
        self.assertEqual(counted["state"], declared["state"])
        self.assertEqual(counted["subsurface"], declared["subsurface"])
        self.assertEqual(counted, {"state": 194, "subsurface": 1})

    def test_an_entity_outside_the_two_is_refused(self):
        rows = [dict(r) for r in self.cat]
        rows[3]["entity"] = "surface"
        with self.assertRaises(importer.ImportRefused) as ctx:
            importer.load_catalogue(self.write(rows), 195)
        self.assertEqual(ctx.exception.code, "catalogue_entity")

    def test_a_row_with_no_entity_is_refused(self):
        rows = [dict(r) for r in self.cat]
        rows[3]["entity"] = ""
        with self.assertRaises(importer.ImportRefused) as ctx:
            importer.load_catalogue(self.write(rows), 195)
        self.assertEqual(ctx.exception.code, "catalogue_entity")

    def test_a_split_that_contradicts_the_declaration_is_refused(self):
        with self.assertRaises(importer.ImportRefused) as ctx:
            importer.load_catalogue(CAT, 195, {"state": 195, "subsurface": 0})
        self.assertEqual(ctx.exception.code, "catalogue_entity_split")

    def test_the_rows_carry_their_entity_into_the_world(self):
        spec = importer.load_field_spec(FIELDS)
        rows = importer.load_catalogue(CAT, 195, importer.declared_entities(values.resolve()["values"]["world"]))
        countries = importer.import_world(rows, spec, {}, 2025, F)
        by_code = {c["code"]: c["entity"] for c in countries}
        self.assertEqual(by_code["ISR"], "subsurface")
        self.assertEqual(by_code["PSE"], "state")
        self.assertEqual(sorted(set(by_code.values())), ["state", "subsurface"])


F = formulas.coefficients(values.resolve()["values"])


class ImportRules(unittest.TestCase):
    def setUp(self):
        self.spec = importer.load_field_spec(FIELDS)
        self.cat = importer.load_catalogue(CAT, 195)

    def test_missing_reading_is_unknown_never_zero(self):
        readings = {self.cat[0]["code"]: {"pop_total": (None, None)}}
        countries = importer.import_world(self.cat, self.spec, readings, 2025, F)
        first = countries[0]["fields"]["pop_total"]
        self.assertTrue(first["unknown"])
        self.assertNotIn("raw", first)

    def test_reading_outside_the_window_is_unknown(self):
        readings = {self.cat[0]["code"]: {"pop_total": (5.0e6, 2019)}}
        countries = importer.import_world(self.cat, self.spec, readings, 2025, F)
        entry = countries[0]["fields"]["pop_total"]
        self.assertTrue(entry["unknown"])
        self.assertIn("outside", entry["reason"])

    def test_reading_inside_the_window_keeps_source_and_year(self):
        readings = {self.cat[0]["code"]: {"pop_total": (5.0e6, 2024)}}
        countries = importer.import_world(self.cat, self.spec, readings, 2025, F)
        entry = countries[0]["fields"]["pop_total"]
        self.assertEqual(entry["raw"], 5.0e6)
        self.assertEqual(entry["year"], 2024)
        self.assertTrue(entry["source"])

    def test_missing_report_is_per_field(self):
        readings = {self.cat[0]["code"]: {"pop_total": (1.0, 2025)}}
        countries = importer.import_world(self.cat, self.spec, readings, 2025, F)
        report = importer.missing_report(countries, self.spec)
        self.assertEqual(report["pop_total"], 194)
        self.assertEqual(len(report), len(self.spec))


if __name__ == "__main__":
    unittest.main()
