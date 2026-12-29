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

from engine import formulas, importer, store, tick, values  # noqa: E402
from tools import make_dummy_data  # noqa: E402

SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))
CAT = importer.load_catalogue(os.path.join(ROOT, "data", "catalogue.csv"), 195)
FORMULAS = formulas.coefficients(values.resolve()["values"])
SEED = 20261227

# Re-pinned on 29 Dec 2026 for one deliberate change: ISR is a subsurface entity, so its
# services component is unknown instead of resting on an assumption (docs/proofs.md, 5).
# The change is proved to be the only cause: importing the same catalogue with ISR left as
# a surface state reproduces the previous digests byte for byte (1014bdd3 / 971b2839 / 3ace0510)
# and the previous mean 67.87194.
#
# Re-pinned again on 30 Dec 2026 for one deliberate change: the three policy keys (tax,
# mil_share, service_pct) are in the state now, so a lever that moves the world is inside
# the record and inside the hash (engine/tick.py STATE_KEYS). Proved to be the only cause:
# taking those three keys out of the state at ticks 1, 6 and 12 reproduces the previous
# digests byte for byte (016fbcd0 / 17f3e94d / 6b2b1575 exact, 49abc9fa / b54ead81 /
# d8122ba2 canonical), and the mean satisfaction is unchanged at 67.83975.
GOLDEN = {
    1: "4b627b76bcd47be56f99436e2288678791698625c00204a371b92572b6bcd3f1",
    6: "ddba7deafa6e73cf005b9525b1fbdcdb9dcbdbe29703029693951106150666c6",
    12: "88cb38f70c3467153f3bbab0e297e9d85ce7560a23b5ef8a770b33f423af3619",
}
# The same three ticks through the canonical fingerprint: every float rounded to nine
# significant digits (1e-9 relative) before hashing, so a 1-ULP difference in math.log10
# cannot move it. This is what the engine is compared against in every environment.
CANONICAL_GOLDEN = {
    1: "b6cbf278f748e8f243e898cbc3390e666b8677b11d9562db92754048c27fd3af",
    6: "76dbe09f8040588715b9e5fc282a6882f708046e109df60e0945a38d3ca15e80",
    12: "81b2455f21e5e02f25f9a8810bfc723b7ddb75cccb4c5c689ea44c5c595bd101",
}

# The environment the exact digests were measured in. math.log10 is not correctly rounded and
# differs by 1 ULP between libms, so the exact digest is a guard for this environment only: on
# any other it would report a change that did not happen. The canonical digest is what every
# environment is held to.
MEASUREMENT_ENVIRONMENT = ("3.10.12", "x86_64", "glibc 2.35")


def in_measurement_environment():
    import platform
    libc = "%s %s" % platform.libc_ver()
    return (platform.python_version(), platform.machine(), libc) == MEASUREMENT_ENVIRONMENT


GOLDEN_MEAN = 67.83975


def run_world():
    readings = make_dummy_data.build([r["code"] for r in CAT], list(SPEC))
    countries = importer.import_world(CAT, SPEC, readings, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "v0.3", "sha256": "x"}},
              "countries": countries}
    codes = [c["code"] for c in countries]
    return tick.build_world(record, set(codes[:100]), FORMULAS, seed=SEED)


class Digests(unittest.TestCase):
    def test_the_engine_reproduces_its_pinned_canonical_digests(self):
        """Every environment: a coefficient or a formula that moves still fails here."""
        w = run_world()
        for t in range(1, 13):
            tick.step(w, t)
            if t in CANONICAL_GOLDEN:
                self.assertEqual(store.canonical_state_digest(tick.state(w)), CANONICAL_GOLDEN[t],
                                 "canonical digest moved at tick %d" % t)
        self.assertEqual(round(tick.summary(w, FORMULAS)["sat_mean"], 6), GOLDEN_MEAN)

    @unittest.skipUnless(in_measurement_environment(),
                         "exact digests are measured on %s; math.log10 differs by 1 ULP elsewhere"
                         % (MEASUREMENT_ENVIRONMENT,))
    def test_the_exact_digest_matches_in_the_environment_it_was_measured_in(self):
        """The exactness guard, kept for the environment the digests were taken in."""
        w = run_world()
        for t in range(1, 13):
            tick.step(w, t)
            if t in GOLDEN:
                self.assertEqual(tick.state_hash(w), GOLDEN[t], "exact digest moved at tick %d" % t)


if __name__ == "__main__":
    unittest.main()
