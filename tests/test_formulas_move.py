"""Moving the coefficients into the values file changed no value.

The three digests below were taken from the code as it stood before the move
(commit 82b05e1), run against the same fixture generator this test uses, with the
same seed and the same import. The generator draws every dummy value from a hash of
(seed, country, field), so growing the field map cannot shift a value and the
comparison still means what it meant on the day of the move. If any coefficient had
moved by a hair, one of these would change.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas, importer, tick, values  # noqa: E402
from tools import make_dummy_data  # noqa: E402

SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))
CAT = importer.load_catalogue(os.path.join(ROOT, "data", "catalogue.csv"), 195)
FORMULAS = formulas.coefficients(values.resolve()["values"])
SEED = 20261227

GOLDEN = {
    1: "bc8d1f0bfed840447c969647349aea7962c7692653313273341d15cbf46e689f",
    6: "f7747b65cca6c1e3c4f35ab9eaa24cc4846f4d1fa5baa832b6abf118147e3216",
    12: "862a7410fd53861e5d612f8079e9e4a5bd47127824f4f2d2cef34eac81b10668",
}
GOLDEN_MEAN = 71.740675


def world():
    readings = make_dummy_data.build([r["code"] for r in CAT], list(SPEC))
    countries = importer.import_world(CAT, SPEC, readings, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "v0.3", "sha256": "x"}},
              "countries": countries}
    codes = [c["code"] for c in countries]
    return tick.build_world(record, set(codes[:100]), FORMULAS, seed=SEED)


class FormulasMove(unittest.TestCase):
    def test_the_same_world_gives_the_same_digest_after_the_move(self):
        w = world()
        for t in range(1, 13):
            tick.step(w, t)
            if t in GOLDEN:
                self.assertEqual(tick.state_hash(w), GOLDEN[t], "digest moved at tick %d" % t)
        self.assertEqual(round(tick.summary(w, FORMULAS)["sat_mean"], 6), GOLDEN_MEAN)

    def test_every_coefficient_is_read_from_the_values_file(self):
        values_file = values.resolve()["values"]
        declared = formulas.coefficients(values_file)
        self.assertGreater(len(declared), 50)
        for system in formulas.SYSTEMS:
            self.assertIn(system, values_file["formulas"])
        for name, spec in values_file["formulas"].items():
            for key, entry in spec.items():
                if key.startswith("_"):
                    continue
                self.assertIn("unit", entry, "%s.%s has no unit" % (name, key))
                self.assertIn("meaning", entry, "%s.%s has no meaning" % (name, key))


if __name__ == "__main__":
    unittest.main()
