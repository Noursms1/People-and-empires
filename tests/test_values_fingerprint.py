"""The performance subtree is outside the world identity, and the rule is what keeps it out."""
import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import values_fingerprint as vf  # noqa: E402

DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")


def draft():
    return json.load(open(DRAFT, encoding="utf-8"))


class TwoFingerprints(unittest.TestCase):
    def test_a_performance_change_moves_the_payload_and_not_the_identity(self):
        before = draft()
        after = copy.deepcopy(before)
        after["performance"]["tick_ms_per_country"]["value"] = 300
        self.assertNotEqual(vf.payload_fingerprint(before), vf.payload_fingerprint(after))
        self.assertEqual(vf.identity_fingerprint(before), vf.identity_fingerprint(after))

    def test_without_the_rule_a_performance_change_moves_the_identity(self):
        before = draft()
        after = copy.deepcopy(before)
        after["performance"]["tick_ms_per_country"]["value"] = 300
        self.assertNotEqual(vf.identity_fingerprint(before, exclude=()),
                            vf.identity_fingerprint(after, exclude=()))

    def test_a_life_value_change_moves_both(self):
        before = draft()
        after = copy.deepcopy(before)
        after["schema"]["life"]["age_bands"]["value"] = 19
        self.assertNotEqual(vf.payload_fingerprint(before), vf.payload_fingerprint(after))
        self.assertNotEqual(vf.identity_fingerprint(before), vf.identity_fingerprint(after))

    def test_the_draft_is_not_signed_and_not_current(self):
        d = draft()
        current = open(os.path.join(ROOT, "config", "values", "CURRENT"), encoding="utf-8").read().strip()
        self.assertFalse(d["signed"])
        self.assertNotEqual(d["version"], current)
