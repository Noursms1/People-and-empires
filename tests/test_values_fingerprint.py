"""The performance keys are outside the world identity, and the rule is what keeps them out."""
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
        before, after = draft(), draft()
        after["performance"]["tick_ms_per_country"]["value"] = 300
        self.assertNotEqual(vf.payload_fingerprint(before), vf.payload_fingerprint(after))
        self.assertEqual(vf.identity_fingerprint(before), vf.identity_fingerprint(after))

    def test_without_the_rule_a_performance_change_moves_the_identity(self):
        before, after = draft(), draft()
        after["performance"]["tick_ms_per_country"]["value"] = 300
        self.assertNotEqual(vf.identity_fingerprint(before, exclude=()), vf.identity_fingerprint(after, exclude=()))

    def test_a_life_value_change_moves_both(self):
        before, after = draft(), draft()
        after["schema"]["life"]["age_bands"]["value"] = 19
        self.assertNotEqual(vf.payload_fingerprint(before), vf.payload_fingerprint(after))
        self.assertNotEqual(vf.identity_fingerprint(before), vf.identity_fingerprint(after))

    def test_key_order_in_the_file_moves_neither(self):
        before = draft()
        reordered = {k: before[k] for k in sorted(before, reverse=True)}
        self.assertEqual(vf.payload_fingerprint(before), vf.payload_fingerprint(reordered))
        self.assertEqual(vf.identity_fingerprint(before), vf.identity_fingerprint(reordered))

    def test_a_new_key_under_performance_does_not_move_the_identity(self):
        before, after = draft(), draft()
        after["performance"]["tick_p99_ms"] = {"value": 400, "unit": "milliseconds", "meaning": "tail latency",
                                              "world_identity": False}
        self.assertNotEqual(vf.payload_fingerprint(before), vf.payload_fingerprint(after))
        self.assertEqual(vf.identity_fingerprint(before), vf.identity_fingerprint(after))

    def test_moving_a_life_value_under_performance_still_moves_the_identity(self):
        before, after = draft(), draft()
        moved = after["schema"]["life"].pop("age_bands")
        after["performance"]["age_bands_smuggled"] = moved
        self.assertNotEqual(vf.identity_fingerprint(before), vf.identity_fingerprint(after),
                            "a life value must not escape the identity by changing parent")

    def test_a_performance_revision_names_its_parent_payload(self):
        before = draft()
        after = copy.deepcopy(before)
        after["performance"]["tick_ms_per_country"]["value"] = 300
        rev = vf.both(after, parent_payload_sha256=vf.payload_fingerprint(before))
        self.assertEqual(rev["parent_payload_sha256"], vf.payload_fingerprint(before))
        self.assertEqual(rev["identity_sha256"], vf.identity_fingerprint(before))

    def test_the_draft_is_not_signed_and_not_current(self):
        d = draft()
        current = open(os.path.join(ROOT, "config", "values", "CURRENT"), encoding="utf-8").read().strip()
        self.assertFalse(d["signed"])
        self.assertNotEqual(d["version"], current)
