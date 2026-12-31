"""The engine has one owner, and this file proves it by breaking it first.

Before the fix the play server ran each request on its own thread against one SQLite
connection in a module global. SQLite refuses a connection used from a thread other than the
one that opened it, so a tick that landed on a second connection raised and was lost, and a
browser opens several connections.

The first test reproduces that loss on the old path. The rest prove what the owner has to
hold: a known number of commands from concurrent threads makes exactly that many ticks, the
log is contiguous with no duplicates, every row is bound to its snapshot and fingerprint, a
repeated command id ticks nothing, a failure mid-tick leaves no advanced state and no
half-written log, and the same seed and inputs replayed in acceptance order give the same
fingerprints.
"""
import glob
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402
from engine import store as store_mod, tick  # noqa: E402
from session import replay as replay_mod  # noqa: E402


class TheLossBeforeTheFix(unittest.TestCase):
    def test_a_tick_run_off_the_owner_thread_raises_and_the_tick_is_lost(self):
        """The old path, kept as the fixture: the operation on the calling thread."""
        directory = tempfile.mkdtemp(prefix="pe-owner-legacy-")
        play_game.reset_engine(db_path=os.path.join(directory, "legacy.db"),
                               side_path=os.path.join(directory, "legacy.meta.json"))
        play_game.owner().submit(play_game.ensure_game)      # the connection lives on the owner
        before = play_game.owner().submit(lambda: play_game.GAME["runner"].tick_no)
        errors = []

        def old_path():
            try:
                play_game.GAME["runner"].run(1)              # exactly what the old handler did
            except BaseException as exc:                     # noqa: BLE001 - the failure is the finding
                errors.append(exc)

        worker = threading.Thread(target=old_path)
        worker.start()
        worker.join(30)
        after = play_game.owner().submit(lambda: play_game.GAME["runner"].tick_no)
        self.assertTrue(errors, "the old path should have raised")
        self.assertIsInstance(errors[0], sqlite3.ProgrammingError)
        self.assertEqual(after, before, "and the tick it was asked for is lost")


class AfterTheFix(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.mkdtemp(prefix="pe-owner-")
        play_game.reset_engine(db_path=os.path.join(self.directory, "world.db"),
                               side_path=os.path.join(self.directory, "world.meta.json"))
        self.owner = play_game.owner()
        self.owner.submit(play_game.ensure_game)

    def tearDown(self):
        self.owner.stop()

    def tick_no(self):
        return self.owner.submit(lambda: play_game.GAME["runner"].tick_no)

    # 1 and 2 -------------------------------------------------------------------
    def test_concurrent_commands_make_exactly_that_many_ticks_and_a_contiguous_log(self):
        workers = 12
        failures = []

        def one(i):
            try:
                self.owner.command("cmd-%d" % i, lambda: play_game.do_tick(1))
            except BaseException as exc:                     # noqa: BLE001
                failures.append(exc)

        threads = [threading.Thread(target=one, args=(i,)) for i in range(workers)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(120)
        self.assertEqual(failures, [], "no command may fail")
        self.assertEqual(self.tick_no(), workers, "one command, one tick")

        rows = self.owner.submit(lambda: play_game.GAME["store"].log_rows())
        numbers = [row[0] for row in rows]
        self.assertEqual(numbers, list(range(1, workers + 1)), "contiguous, no gaps, no duplicates")
        self.assertEqual(len(set(numbers)), len(numbers))
        self.assertEqual(self.owner.summary()["accepted_commands"], workers)

    # 3 -------------------------------------------------------------------------
    def test_every_log_row_is_the_hash_of_its_own_snapshot(self):
        for i in range(3):
            self.owner.command("c%d" % i, lambda: play_game.do_tick(1))
        rows = self.owner.submit(lambda: play_game.GAME["store"].log_rows())
        for tick_no, state_hash in rows:
            snapshot = self.owner.submit(lambda n=tick_no: store_mod.json.loads(
                play_game.GAME["store"].db.execute(
                    "SELECT state FROM snapshots WHERE world_id = ? AND tick_no = ?",
                    (play_game.GAME["store"].world_id, n)).fetchone()[0]))
            self.assertEqual(store_mod.state_digest(snapshot), state_hash)

    # 4 -------------------------------------------------------------------------
    def test_a_repeated_command_id_ticks_nothing_and_returns_the_previous_result(self):
        first = self.owner.command("same-id", lambda: play_game.do_tick(1))
        second = self.owner.command("same-id", lambda: play_game.do_tick(1))
        self.assertFalse(first["replayed"])
        self.assertTrue(second["replayed"])
        self.assertEqual(second["accept_seq"], first["accept_seq"])
        self.assertEqual(self.tick_no(), 1, "the second copy must not tick")
        self.assertEqual(len(self.owner.submit(lambda: play_game.GAME["store"].log_rows())), 1)

    # 5 -------------------------------------------------------------------------
    def test_a_failure_during_a_tick_leaves_no_advanced_state_and_no_half_written_log(self):
        self.owner.command("ok", lambda: play_game.do_tick(1))
        before_tick = self.tick_no()
        before_digest = self.owner.submit(
            lambda: store_mod.state_digest(tick.state(play_game.GAME["world"])))
        # the engine's own failure fixture: the store raises after the log write, before the snapshot
        self.owner.submit(lambda: setattr(play_game.GAME["store"], "crash_after_log", True))
        with self.assertRaises(RuntimeError):
            self.owner.command("boom", lambda: play_game.do_tick(1))
        self.assertEqual(self.tick_no(), before_tick, "no tick is counted")
        rows = self.owner.submit(lambda: play_game.GAME["store"].log_rows())
        self.assertEqual([row[0] for row in rows], list(range(1, before_tick + 1)),
                         "no log row for the tick that failed")
        after_digest = self.owner.submit(
            lambda: store_mod.state_digest(tick.state(play_game.GAME["world"])))
        self.assertEqual(after_digest, before_digest, "the world is back on its last commit")

    # 6 -------------------------------------------------------------------------
    def test_a_session_replays_the_same_in_acceptance_order_whatever_the_file_order(self):
        sessions = sorted(glob.glob(os.path.join(ROOT, "sessions", "pe-*", "session.json")))
        if not sessions:
            self.skipTest("no recorded session in the tree to replay")
        source = os.path.dirname(sessions[-1])
        straight = replay_mod.replay(source, root=ROOT, write=False)
        self.assertTrue(straight["exact_all_match"], straight["why"])

        copy_dir = os.path.join(tempfile.mkdtemp(prefix="pe-order-"), "s")
        shutil.copytree(source, copy_dir)
        path = os.path.join(copy_dir, "session.json")
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        data["inputs"] = list(reversed(data["inputs"]))       # the file order is not the order
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False)
        reversed_order = replay_mod.replay(copy_dir, root=ROOT, write=False)
        self.assertEqual(reversed_order["verdict"], straight["verdict"])
        self.assertEqual(reversed_order["checkpoints"][-1]["replay"]["exact"],
                         straight["checkpoints"][-1]["replay"]["exact"])


class TheServerAnswersThroughTheOwner(unittest.TestCase):
    def test_the_handlers_do_not_touch_the_engine_directly(self):
        with open(os.path.join(ROOT, "play_game.py"), encoding="utf-8") as handle:
            source = handle.read()
        self.assertNotIn("with LOCK:", source, "the old lock around the handler bodies is gone")
        self.assertIn("owner().command(", source)
        self.assertIn("owner().submit(", source)


if __name__ == "__main__":
    unittest.main()
