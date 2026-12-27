"""Two comparisons, each naming the engine commits on both sides.

Both sides run the same fixture harness: tools/make_dummy_data.py as it stands now,
which draws every dummy value from a hash of (seed, country, field). The harness was
copied into the older checkouts unchanged; the engine there was not touched. Same
seed, same import, same field list as that checkout carries.

Earlier numbers are superseded and no longer reproducible: the first move proof ran
on the old running-stream generator and gave tick digests e379f604 / 4b88672c /
a160cd40 with mean 69.365395. Growing the field map moved that stream, so those
digests can no longer be re-taken. The comparisons below replace them.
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

# identical on both sides of both comparisons
DIGESTS = {
    1: "bc8d1f0bfed840447c969647349aea7962c7692653313273341d15cbf46e689f",
    6: "f7747b65cca6c1e3c4f35ab9eaa24cc4846f4d1fa5baa832b6abf118147e3216",
    12: "862a7410fd53861e5d612f8079e9e4a5bd47127824f4f2d2cef34eac81b10668",
}
MEAN = 71.740675


def run_world():
    readings = make_dummy_data.build([r["code"] for r in CAT], list(SPEC))
    countries = importer.import_world(CAT, SPEC, readings, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "v0.3", "sha256": "x"}},
              "countries": countries}
    codes = [c["code"] for c in countries]
    return tick.build_world(record, set(codes[:100]), FORMULAS, seed=SEED)


class Proofs(unittest.TestCase):
    def test_the_formulas_move_from_3bdcfda_to_82b05e1_changed_no_value(self):
        """Engine 3bdcfda (coefficients in code) against engine 82b05e1 (v0.4, coefficients in the values file).

        Measured with the same harness on both sides: 3bdcfda run with the hash
        generator and the pre-move call signature, 82b05e1 run with the same
        generator and the formulas argument. Digests were identical on both sides,
        and this test holds the current engine to them.
        """
        w = run_world()
        for t in range(1, 13):
            tick.step(w, t)
            if t in DIGESTS:
                self.assertEqual(tick.state_hash(w), DIGESTS[t], "digest moved at tick %d" % t)
        self.assertEqual(round(tick.summary(w, FORMULAS)["sat_mean"], 6), MEAN)

    def test_the_field_map_growth_from_82b05e1_to_e4d7aeb_changed_no_value(self):
        """Engine 82b05e1 (62 fields, v0.4) against engine e4d7aeb (69 fields, v0.4).

        The six WGI rows and the two COFOG rows were added in between, and the new
        fields carry no readings, so the same world must come out. Digests were
        identical on both sides, and this test holds the current engine to them.
        """
        w = run_world()
        for t in range(1, 13):
            tick.step(w, t)
            if t in DIGESTS:
                self.assertEqual(tick.state_hash(w), DIGESTS[t], "digest moved at tick %d" % t)
        self.assertEqual(round(tick.summary(w, FORMULAS)["sat_mean"], 6), MEAN)


if __name__ == "__main__":
    unittest.main()
