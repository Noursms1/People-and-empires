"""One owner of the engine and the store: every game command is one serialized operation.

Why this exists. The play server answers each request on its own thread, and the store keeps
one SQLite connection. SQLite refuses a connection used from a thread other than the one that
opened it, so a tick that landed on a second connection raised and was lost — and a browser
opens several connections, so that was ordinary play, not an edge case.

Allowing the connection to be shared does not fix it. Two threads on one connection can
interleave inside a statement, and a tick is a read-modify-write: read the last tick number,
advance the world, write the log row and the snapshot. Two of those against one world are not
atomic no matter which thread owns the socket. A store per thread moves the problem into
SQLite's own write contention and into an order nobody decided. A single-threaded server
stops the race by making one slow request or one idle connection block the whole page.

So the engine has one owner, and this is it: one thread, one queue, one connection that never
leaves it. A request submits a command and waits for its result. The command runs end to end
inside the owner — read the state, apply the input, advance the tick, write the log, the
fingerprint and the snapshot in one transaction — and the answer is returned only after the
commit. Nothing else touches the engine or the store.

Two things make the order the same every time the session is replayed:

- every command carries a client id, and the same id returns the previous result instead of
  running again, so a retried request cannot tick twice;
- every accepted command is given a sequence number, and the session record replays the
  inputs in that order, not in the order the requests happened to arrive.
"""
from __future__ import annotations

import queue
import threading


class CommandFailed(Exception):
    """The operation raised; the owner has already put the engine back on its last commit."""

    def __init__(self, error):
        super().__init__(str(error))
        self.error = error


class EngineOwner:
    """One thread that owns the engine, and the queue the requests wait on."""

    MAX_REMEMBERED_COMMANDS = 512

    def __init__(self, bootstrap=None, name="pe-engine-owner"):
        self.bootstrap = bootstrap
        self.jobs = queue.Queue()
        self.thread = threading.Thread(target=self._loop, name=name, daemon=True)
        self.started = False
        self.accept_seq = 0
        self.results = {}
        self.seqs = {}
        self.startup_error = None
        self._lock = threading.Lock()

    # -- life -----------------------------------------------------------------
    def start(self):
        with self._lock:
            if not self.started:
                self.thread.start()
                self.started = True
        return self

    def _loop(self):
        try:
            if self.bootstrap:
                self.bootstrap()
        except BaseException as exc:                 # the page will say so, not hang
            self.startup_error = exc
        while True:
            job = self.jobs.get()
            if job is None:
                return
            try:
                job["result"] = job["fn"]()
            except BaseException as exc:
                job["error"] = exc
            finally:
                job["done"].set()

    def stop(self, timeout=10):
        if not self.started:
            return
        self.jobs.put(None)
        self.thread.join(timeout)
        self.started = False

    # -- work -----------------------------------------------------------------
    def submit(self, fn, timeout=180):
        """Run fn on the owner thread and wait for it. One operation at a time, in order."""
        self.start()
        if self.startup_error is not None:
            raise CommandFailed(self.startup_error)
        job = {"fn": fn, "done": threading.Event()}
        self.jobs.put(job)
        if not job["done"].wait(timeout):
            raise CommandFailed("the engine owner did not answer within %ss" % timeout)
        if "error" in job:
            raise job["error"]
        return job["result"]

    def command(self, command_id, fn, timeout=180):
        """One player command: idempotent by its client id, and numbered in acceptance order.

        The id is checked inside the serialized operation, so two copies of the same command
        arriving at once cannot both run.
        """
        def run():
            if command_id and command_id in self.results:
                return {"result": self.results[command_id],
                        "accept_seq": self.seqs[command_id],
                        "replayed": True}
            result = fn()
            self.accept_seq += 1
            if command_id:
                self.results[command_id] = result
                self.seqs[command_id] = self.accept_seq
                if len(self.results) > self.MAX_REMEMBERED_COMMANDS:
                    for old in list(self.results)[:len(self.results) - self.MAX_REMEMBERED_COMMANDS]:
                        self.results.pop(old, None)
                        self.seqs.pop(old, None)
            return {"result": result, "accept_seq": self.accept_seq, "replayed": False}
        return self.submit(run, timeout=timeout)

    def summary(self):
        return {"started": self.started, "accepted_commands": self.accept_seq,
                "remembered_commands": len(self.results)}
