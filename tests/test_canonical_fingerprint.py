"""The canonical fingerprint: same world, same digest, on a different libm.

The exact fingerprint (store.state_digest) hashes the numbers as the machine computed
them. Two environments whose libm rounds math.log10 differently produce different
numbers for the same world, so the exact digest cannot be compared across machines. The
canonical digest drops the digits a last-place difference lives in, and is the one two
environments can agree on. The exact one stays exact; nothing that used it moves.
"""
import copy
import json
import math
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import store  # noqa: E402

# One value at every magnitude the state actually holds: satisfaction and indices near
# 1, population and money up to 1e15, and the small shares and rates below 1.
MAGNITUDES = [1e-6, 1e-3, 1.0, 1e3, 1e6, 1e9, 1e12, 1e15]


def state_with(value, key="value"):
    return {"countries": {"EGY": {key: value, "sat": 51.5, "pop": 1.1e8}},
            "world": {"tick": 3}}


class TwoFingerprints(unittest.TestCase):
    def test_a_one_ulp_change_moves_the_exact_digest_at_every_magnitude(self):
        for m in MAGNITUDES:
            value = m * 1.2345678901234567
            moved = math.nextafter(value, math.inf)
            self.assertNotEqual(store.state_digest(state_with(value)),
                                store.state_digest(state_with(moved)),
                                "the exact digest should see a last-place change at %g" % m)

    def test_a_one_ulp_change_does_not_move_the_canonical_digest_at_any_magnitude(self):
        """The bound the canonical fingerprint is for: a libm difference is invisible."""
        for m in MAGNITUDES:
            value = m * 1.2345678901234567
            for direction in (math.inf, -math.inf):
                moved = math.nextafter(value, direction)
                self.assertNotEqual(value, moved)
                self.assertEqual(store.canonical_state_digest(state_with(value)),
                                 store.canonical_state_digest(state_with(moved)),
                                 "a last-place change survived the canonical rounding at %g" % m)

    def test_a_change_bigger_than_the_step_moves_both(self):
        for m in MAGNITUDES:
            value = m * 1.2345678901234567
            bigger = value * (1 + 10 ** -(store.CANONICAL_SIGNIFICANT_DIGITS - 1))
            self.assertNotEqual(value, bigger)
            self.assertNotEqual(store.state_digest(state_with(value)),
                                store.state_digest(state_with(bigger)))
            self.assertNotEqual(store.canonical_state_digest(state_with(value)),
                                store.canonical_state_digest(state_with(bigger)),
                                "a change above the step must not be rounded away at %g" % m)

    def test_the_step_is_a_named_constant(self):
        self.assertEqual(store.CANONICAL_SIGNIFICANT_DIGITS, 12)

    def test_the_state_handed_in_is_not_modified(self):
        state = state_with(1.2345678901234567, key="gdp")
        before = copy.deepcopy(state)
        store.canonical_state_digest(state)
        self.assertEqual(state, before)

    def test_the_exact_digest_is_still_the_hash_of_the_state_as_it_is(self):
        """The old fingerprint keeps its definition, and the new one is an addition."""
        state = state_with(1.2345678901234567, key="gdp")
        blob = json.dumps(state, sort_keys=True, ensure_ascii=False).encode()
        import hashlib
        self.assertEqual(store.state_digest(state), hashlib.sha256(blob).hexdigest())
        self.assertNotEqual(store.state_digest(state), store.canonical_state_digest(state))

    def test_ints_and_strings_are_left_alone(self):
        state = {"pop": 110000000, "name": "EGY", "sat": None, "flag": True}
        self.assertEqual(store.canonical_state(state), state)


if __name__ == "__main__":
    unittest.main()
