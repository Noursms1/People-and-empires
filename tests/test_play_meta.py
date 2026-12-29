"""The policy file: written whole, and never read as empty when it is broken.

Two things a player must not lose without being told: their policies, when a write
is interrupted, and the reason, when a file will not parse. Both are measured here
rather than promised in prose.
"""
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from engine import formulas, store, values  # noqa: E402


class PolicyFile(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="policy-")
        self.path = os.path.join(self.dir, "play.meta.json")
        self._saved = play_game.SIDE_PATH
        play_game.SIDE_PATH = self.path
        play_game.META_ERROR.update({"message": None, "quarantined": None})
        play_game.GAME.update({"world": None, "runner": None, "store": None,
                               "formulas": None, "player": None})

    def tearDown(self):
        play_game.SIDE_PATH = self._saved
        shutil.rmtree(self.dir, ignore_errors=True)

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(text)

    def corrupt_files(self):
        return sorted(n for n in os.listdir(self.dir) if ".corrupt-" in n)

    def test_a_write_that_fails_leaves_the_old_file_readable(self):
        self.write(json.dumps({"player": "EGY", "policies": {"EGY": {"tax": 22.0}}}))
        play_game.GAME["player"] = "EGY"

        with mock.patch.object(play_game.json, "dump", side_effect=RuntimeError("disk full")):
            with self.assertRaises(RuntimeError):
                play_game.save_meta()

        with open(self.path, encoding="utf-8") as f:
            still_there = json.load(f)
        self.assertEqual(still_there["policies"]["EGY"]["tax"], 22.0)
        self.assertEqual(play_game.load_meta()["player"], "EGY")

    def test_a_saved_file_parses_and_leaves_no_temporary_behind(self):
        play_game.GAME["player"] = "EGY"
        play_game.save_meta()
        self.assertEqual(os.listdir(self.dir), ["play.meta.json"])
        self.assertIn("policies", play_game.load_meta())

    def test_a_corrupt_file_is_moved_aside_and_its_bytes_are_kept(self):
        broken = '{"player": "EGY", "policies": {"EGY": {"tax": 2'
        self.write(broken)

        self.assertEqual(play_game.load_meta(), {})
        self.assertIsNotNone(play_game.META_ERROR["message"])
        self.assertIn("ماقراش", play_game.META_ERROR["message"])
        self.assertIn("play.meta.json.corrupt-", play_game.META_ERROR["message"])
        self.assertFalse(os.path.exists(self.path), "the broken file is still in the way")
        kept = self.corrupt_files()
        self.assertEqual(len(kept), 1, "the bytes were not kept")
        with open(os.path.join(self.dir, kept[0]), encoding="utf-8") as f:
            self.assertEqual(f.read(), broken)

    def test_a_second_read_after_the_move_does_not_report_the_error_again(self):
        self.write("{")
        play_game.load_meta()
        first = play_game.META_ERROR["message"]
        play_game.load_meta()
        self.assertEqual(play_game.META_ERROR["message"], first)

    def test_the_error_reaches_the_state_the_page_reads(self):
        resolved = values.resolve()
        record = play_game.load_record()
        world, f = play_game.build_world(record, resolved)
        play_game.GAME.update({
            "world": world, "formulas": f, "player": record["countries"][0]["code"],
            "runner": types.SimpleNamespace(tick_no=0),
            "store": types.SimpleNamespace(db=store.Store(
                os.path.join(self.dir, "play.db"), "w", resolved["version"],
                resolved["sha256"]).db, world_id="w"),
        })
        self.write("not json at all")
        play_game.load_meta()

        state = play_game.game_state()
        self.assertIsNotNone(state["policy_error"])
        self.assertIn("ماقراش", state["policy_error"])

    def test_a_successful_save_clears_the_warning(self):
        """The banner must go away when the policy file is written again, not before."""
        self.write("{")
        play_game.load_meta()
        self.assertIsNotNone(play_game.META_ERROR["message"])

        play_game.GAME["player"] = "EGY"
        play_game.save_meta()
        self.assertIsNone(play_game.META_ERROR["message"])
        self.assertIn("policies", play_game.load_meta())

    def test_a_failed_save_keeps_the_warning(self):
        self.write("{")
        play_game.load_meta()
        before = play_game.META_ERROR["message"]
        self.assertIsNotNone(before)
        with mock.patch.object(play_game.json, "dump", side_effect=RuntimeError("disk full")):
            with self.assertRaises(RuntimeError):
                play_game.save_meta()
        self.assertEqual(play_game.META_ERROR["message"], before)

    def test_a_second_corrupt_file_does_not_erase_the_first(self):
        """Two broken files under the same clock second keep two archives."""
        with mock.patch.object(play_game.time, "strftime", return_value="20261229T120000Z"):
            self.write("first broken file")
            play_game.load_meta()
            self.write("second broken file")
            play_game.load_meta()
        kept = self.corrupt_files()
        self.assertEqual(len(kept), 2, "the second quarantine overwrote the first")
        contents = []
        for name in kept:
            with open(os.path.join(self.dir, name), encoding="utf-8") as f:
                contents.append(f.read())
        self.assertEqual(sorted(contents), ["first broken file", "second broken file"])

    def test_an_unreadable_path_is_not_moved_aside(self):
        """A path that cannot be read is reported, and left where it is."""
        os.makedirs(self.path)                 # opening a directory raises OSError, not a parse error
        try:
            self.assertEqual(play_game.load_meta(), {})
            self.assertIsNotNone(play_game.META_ERROR["message"])
            self.assertIsNone(play_game.META_ERROR["quarantined"])
            self.assertTrue(os.path.isdir(self.path), "a readable-looking path was moved aside")
            self.assertEqual(self.corrupt_files(), [])
        finally:
            os.rmdir(self.path)

    def test_a_read_failure_is_not_written_over(self):
        """The file may be good; a failed read must not let a save replace it."""
        if os.geteuid() == 0:
            self.skipTest("root reads a 000 file anyway")
        body = '{"player": "EGY", "policies": {"EGY": {"tax": 22.0}}}'
        self.write(body)
        os.chmod(self.path, 0)
        try:
            self.assertEqual(play_game.load_meta(), {})
            self.assertTrue(play_game.META_ERROR["read_failed"])
            with self.assertRaises(play_game.MetaWriteRefused):
                play_game.save_meta()
        finally:
            os.chmod(self.path, 0o600)
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(f.read(), body, "a file nobody read was written over")


if __name__ == "__main__":
    unittest.main()
