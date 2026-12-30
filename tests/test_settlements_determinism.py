# -*- coding: utf-8 -*-
"""The settlements model is one file, and a fresh build is the same bytes.

The build is the whole proof: same seed, same data, same file, byte for byte. The hash is
the name of the model, so a change to a name, a point or a rule shows up as a different
hash instead of as a quiet difference nobody looked at.
"""
import hashlib
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build_settlements  # noqa: E402

MODEL = os.path.join(ROOT, "data", "settlements.json")
# The model this branch ships. A different hash is a different model, and it is re-stated
# here on purpose rather than discovered at run time.
MODEL_SHA256 = "12075bfdcf64a79a910c193c189e6ad35bafc70ca7cb653c6668f558b4c9bb25"


class AFreshBuildIsTheCommittedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(MODEL, "rb") as f:
            cls.committed = f.read()
        cls.fresh = build_settlements.blob_of(build_settlements.build()).encode("utf-8")

    def test_a_fresh_build_is_byte_for_byte_the_committed_file(self):
        self.assertEqual(hashlib.sha256(self.fresh).hexdigest(),
                         hashlib.sha256(self.committed).hexdigest(),
                         "the build and data/settlements.json disagree")
        self.assertEqual(self.fresh, self.committed,
                         "data/settlements.json is not a fresh build, byte for byte")

    def test_the_hash_is_the_one_this_branch_ships(self):
        self.assertEqual(hashlib.sha256(self.committed).hexdigest(), MODEL_SHA256,
                         "data/settlements.json is not the model this branch pins")

    def test_the_build_carries_no_clock_and_no_process_state(self):
        # A clock or a per-process hash would make two runs differ; the model names its
        # seed and its inputs instead, and both runs read the same ones.
        doc = json.loads(self.committed.decode("utf-8"))
        self.assertEqual(doc["seed"], json.load(open(os.path.join(ROOT, "world", "dummy-world.json"),
                                                     encoding="utf-8"))["world"]["seed"])
        self.assertNotIn("built_at", doc)
        self.assertNotIn("timestamp", doc)


if __name__ == "__main__":
    unittest.main()
