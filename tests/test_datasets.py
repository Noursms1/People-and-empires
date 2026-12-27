"""A world archives the exact inputs it was built on: values and every dataset."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import store, values  # noqa: E402

WGI = {"name": "World Bank WGI", "version": "WGI 2026 update (1996-2025)",
       "sha256": "b" * 64, "retrieved_on": "2026-12-27"}


class DatasetArchive(unittest.TestCase):
    def test_the_stamp_carries_each_dataset_with_its_hash_and_date(self):
        resolved = values.resolve()
        stamp = values.world_stamp(resolved, commit_sha="abc", datasets=[WGI])
        self.assertEqual(stamp["version"], resolved["version"])
        self.assertEqual(stamp["datasets"][0]["sha256"], WGI["sha256"])
        self.assertEqual(stamp["datasets"][0]["retrieved_on"], "2026-12-27")

    def test_a_world_keeps_the_stamp_after_it_is_reopened(self):
        path = os.path.join(tempfile.mkdtemp(), "world.db")
        resolved = values.resolve()
        stamp = values.world_stamp(resolved, commit_sha="abc", datasets=[WGI])
        first = store.Store(path, "w1", resolved["version"], resolved["sha256"], stamp=stamp)
        first.close()
        again = store.Store(path, "w1", resolved["version"], resolved["sha256"])
        self.assertEqual(again.stamp()["datasets"][0]["name"], "World Bank WGI")
        self.assertEqual(again.stamp()["sha256"], resolved["sha256"])
        again.close()

    def test_a_world_without_datasets_still_stamps_its_values(self):
        resolved = values.resolve()
        stamp = values.world_stamp(resolved)
        self.assertNotIn("datasets", stamp)
        self.assertEqual(stamp["sha256"], resolved["sha256"])


if __name__ == "__main__":
    unittest.main()
