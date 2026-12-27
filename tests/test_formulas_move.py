"""The engine's own digests, pinned. The two comparisons behind them are in docs/proofs.md.

`docs/proofs.md` records the out-of-process runs: engine 3bdcfda against engine
82b05e1 for the formulas move, and engine 82b05e1 against engine e4d7aeb for the
field-map growth, both equal on every tick. This test pins what the engine produces
after the deliberate coverage and cleanliness changes, so a coefficient or formula
that moves will fail it.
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
    1: "1014bdd3e6c160c24725db89e9b5be367d9623d029e44dabbd3582187a07b66d",
    6: "971b28392c87f3769e4560f5e458313f61535334367eb7ef1e042aec8019df96",
    12: "3ace0510adf1d4c26e9e9cec740116b301049c41d25cea98e332ed8cb7a85702",
}
GOLDEN_MEAN = 67.87194


def run_world():
    readings = make_dummy_data.build([r["code"] for r in CAT], list(SPEC))
    countries = importer.import_world(CAT, SPEC, readings, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "v0.3", "sha256": "x"}},
              "countries": countries}
    codes = [c["code"] for c in countries]
    return tick.build_world(record, set(codes[:100]), FORMULAS, seed=SEED)


class Digests(unittest.TestCase):
    def test_the_engine_reproduces_its_pinned_digests(self):
        w = run_world()
        for t in range(1, 13):
            tick.step(w, t)
            if t in GOLDEN:
                self.assertEqual(tick.state_hash(w), GOLDEN[t], "digest moved at tick %d" % t)
        self.assertEqual(round(tick.summary(w, FORMULAS)["sat_mean"], 6), GOLDEN_MEAN)


if __name__ == "__main__":
    unittest.main()
