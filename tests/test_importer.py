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
