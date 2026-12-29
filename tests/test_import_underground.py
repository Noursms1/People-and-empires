"""The underground record can be rebuilt from the world's own seed, byte for byte.

tools/import_underground.py exists so the terms can be regenerated without re-importing the
world. That is only safe if a rebuild reproduces the record the world already carries, and if
a catalogue that disagrees with the declaration is refused before anything is written. Both
are checked here, on the real files, without writing them.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import import_underground  # noqa: E402

WORLD = os.path.join(ROOT, "world", "dummy-world.json")
ENTITIES = os.path.join(ROOT, "config", "entities.json")


class TheRebuildIsTheStoredRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(WORLD, encoding="utf-8") as f:
            cls.raw = f.read()
        cls.record = json.loads(cls.raw)
        with open(ENTITIES, encoding="utf-8") as f:
            cls.declaration = json.load(f)
        cls.rows = import_underground.read_catalogue()

    def test_the_rebuild_reproduces_the_file_byte_for_byte(self):
        rebuilt = import_underground.regenerate(self.record, self.declaration, self.rows)
        self.assertEqual(import_underground.dump(rebuilt), self.raw,
                         "a rebuild changed the world file, so it is a rewrite, not a regeneration")
        self.assertEqual(rebuilt["world"]["underground"], self.record["world"]["underground"])

    def test_the_rebuild_keeps_the_dictionary_empty_and_carries_no_answer(self):
        rebuilt = import_underground.regenerate(self.record, self.declaration, self.rows)
        terms = rebuilt["world"]["underground"]["terms"]
        self.assertEqual([t["state"] for t in terms], ["missing", "missing", "missing"])
        self.assertEqual([t["meaning"] for t in terms], [None, None, None])
        self.assertEqual(rebuilt["world"]["underground"]["coverage"]["known"], 0.0)
        dumped = json.dumps(terms, ensure_ascii=False)
        self.assertNotRegex(dumped, r"[\u0600-\u06FF]", "a rebuild carried a word into the world")

    def test_the_rebuild_counts_the_rows_it_read(self):
        self.assertEqual(import_underground.subsurface_codes(self.rows), ["ISR"])
        self.assertEqual(len(self.rows), 195)
        self.assertEqual(sum((r.get("entity") or "").strip() == "state" for r in self.rows), 194)


class TheDeclarationIsCheckedBeforeWriting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(WORLD, encoding="utf-8") as f:
            cls.record = json.load(f)
        with open(ENTITIES, encoding="utf-8") as f:
            cls.declaration = json.load(f)
        cls.rows = import_underground.read_catalogue()

    def test_a_catalogue_with_another_subsurface_code_is_refused(self):
        rows = [dict(r) for r in self.rows]
        for row in rows:
            if row["code"] == "ISR":
                row["code"] = "ISX"
        with self.assertRaises(SystemExit):
            import_underground.regenerate(self.record, self.declaration, rows)

    def test_a_catalogue_with_one_state_too_many_is_refused(self):
        rows = [dict(r) for r in self.rows]
        for row in rows:
            if (row.get("entity") or "").strip() == "subsurface":
                row["entity"] = "state"
        with self.assertRaises(SystemExit):
            import_underground.regenerate(self.record, self.declaration, rows)


if __name__ == "__main__":
    unittest.main()
