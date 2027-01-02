"""A step must be recordable from the thread that answers the request.

The store is a sqlite connection, and a sqlite connection belongs to the thread that
opened it. `ThreadingHTTPServer` answers each request on a new thread, so a connection
kept in `GAME` is used from threads that do not own it. On `4ec6379` the first step from
the page answers 500 with

    sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in
    that same thread

and the world never advances: the panel's step buttons do nothing.

The cases are the defect in the order it shows.

1. A world is opened on one thread and a step runs on another. The step has to be
   recorded, and the log has to hold exactly it.
2. Two steps over HTTP in a row. Each has to answer 200, the counter has to rise by
   exactly one per request, and the snapshot the store holds has to be the state the
   response carried.
3. Steps that arrive at the same time. Every request has to be answered, the counter
   has to end at the number of requests, and the log must hold each tick number once:
   a step is neither lost nor doubled.

Run:  python3 -m unittest tests.test_tick_threads -v
"""
import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import play_game  # noqa: E402


class OneWorldOneFile(unittest.TestCase):
    """A file of its own per case, and the reads the cases make of what was saved."""

    def setUp(self):
        self.saved_paths = (play_game.DB_PATH, play_game.SIDE_PATH)
        self.dir = tempfile.mkdtemp(prefix="pe-ticks-")
        play_game.DB_PATH = os.path.join(self.dir, "play.db")
        play_game.SIDE_PATH = os.path.join(self.dir, "play.meta.json")
        self.forget()

    def tearDown(self):
        self.forget()
        play_game.DB_PATH, play_game.SIDE_PATH = self.saved_paths

    def forget(self):
        store = play_game.GAME.get("store")
        if store is not None:
            try:
                store.close()
            except Exception:
                pass
        play_game.GAME.update({"runner": None, "store": None, "world": None,
                               "formulas": None, "player": None, "world_id": None})

    def logged_ticks(self):
        db = sqlite3.connect(play_game.DB_PATH)
        try:
            return [row[0] for row in db.execute("SELECT tick_no FROM tick_log ORDER BY tick_no")]
        finally:
            db.close()

    def saved_snapshot(self):
        db = sqlite3.connect(play_game.DB_PATH)
        try:
            row = db.execute("SELECT tick_no, state FROM snapshots ORDER BY tick_no DESC LIMIT 1").fetchone()
        finally:
            db.close()
        return (row[0], json.loads(row[1])) if row else (None, None)


class AStepFromAnotherThread(OneWorldOneFile):
    def test_a_world_opened_on_one_thread_takes_a_step_on_another(self):
        made = {}

        def open_there():
            made["state"] = play_game.new_game("EGY")

        opener = threading.Thread(target=open_there, name="open-the-world")
        opener.start()
        opener.join()
        self.assertEqual(made["state"]["tick"], 0, "the fixture did not open a world at tick 0")

        try:
            done = play_game.GAME["runner"].run(1)
        except sqlite3.ProgrammingError as error:
            self.fail("a step from another thread was refused: %s" % error)

        self.assertEqual(done, 1, "the step was not recorded")
        self.assertEqual(self.logged_ticks(), [1],
                         "the log does not hold exactly the step that was taken")
        tick_no, saved = self.saved_snapshot()
        self.assertEqual(tick_no, 1, "no snapshot was written for the step")
        self.assertEqual(play_game.game_state()["tick"], 1,
                         "the state the server reports is not the state it saved")


class StepsOverHttp(OneWorldOneFile):
    def setUp(self):
        super().setUp()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), play_game.Handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d" % self.port

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        super().tearDown()

    def post(self, path, body):
        request = urllib.request.Request(self.url + path, data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode("utf-8", "replace")[:300]
        except Exception as error:      # the handler died before answering: no response at all
            return 0, "no answer: %s" % error

    def test_two_steps_in_a_row_advance_one_each_and_save_what_they_return(self):
        # The world is opened here, on this thread, the way the page's first /api/state
        # opens it on the thread that answered it; the steps then arrive on other threads.
        play_game.new_game("EGY")

        status, first = self.post("/api/tick", {"n": 1})
        self.assertEqual(status, 200, "the first step was not answered: %r" % (first,))
        self.assertEqual(first.get("tick"), 1, "the first step did not advance the world: %r" % (first,))
        self.assertEqual(first.get("advanced"), 1)

        status, second = self.post("/api/tick", {"n": 1})
        self.assertEqual(status, 200, "the second step was not answered: %r" % (second,))
        self.assertEqual(second.get("tick"), 2, "the second step did not advance the world: %r" % (second,))
        self.assertEqual(second.get("advanced"), 1)

        self.assertEqual(self.logged_ticks(), [1, 2],
                         "the log does not hold one row per step")
        tick_no, saved = self.saved_snapshot()
        self.assertEqual(tick_no, 2, "the snapshot is not the step the response reported")
        egypt = next(row for row in second["countries"] if row["code"] == "EGY")
        self.assertEqual(saved["countries"]["EGY"]["pop"], egypt["pop"],
                         "the saved state is not the state the response carried")
        self.assertEqual(saved["countries"]["EGY"]["sat"], egypt["sat"])

    def test_steps_that_arrive_together_are_neither_lost_nor_doubled(self):
        answers = []
        lock = threading.Lock()

        def step():
            answer = self.post("/api/tick", {"n": 1})
            with lock:
                answers.append(answer)

        threads = [threading.Thread(target=step, name="step-%d" % i) for i in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        codes = sorted(status for status, _ in answers)
        self.assertEqual(codes, [200, 200, 200, 200],
                         "a step was not answered: %r" % (answers,))
        ticks = sorted(body["tick"] for _, body in answers)
        self.assertEqual(ticks, [1, 2, 3, 4],
                         "the steps did not each advance the world once: %r" % (ticks,))
        self.assertEqual(self.logged_ticks(), [1, 2, 3, 4],
                         "a step was lost or written twice")
        tick_no, _ = self.saved_snapshot()
        self.assertEqual(tick_no, 4)


if __name__ == "__main__":
    unittest.main()
