"""Persistence, measured by five cases.

1. Running the same tick number again changes nothing.
2. A crash after the log write and before the snapshot returns to the same state.
3. A restart from the snapshot produces the same digest.
4. A world opened with a different values version or hash refuses to open.
5. A tick number that already holds a different state is a conflict, not a repeat.

The log and the snapshot are written in one transaction, so a crash between them
leaves neither: there is no log row without the state it belongs to.

The write guard is the primary key, not a read before the write. Two writers that
both find a tick missing cannot both insert it; the loser is told which of the two
things happened, a repeated write of the same state or a conflict over a different
one, and never sees a bare IntegrityError and never gets a quiet False.
"""
import json
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS worlds (
  world_id TEXT PRIMARY KEY,
  values_version TEXT NOT NULL,
  values_sha256 TEXT NOT NULL,
  commit_sha_or_tag TEXT,
  seed INTEGER NOT NULL,
  stamp TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tick_log (
  world_id TEXT NOT NULL,
  tick_no INTEGER NOT NULL,
  state_hash TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (world_id, tick_no)
);
CREATE TABLE IF NOT EXISTS snapshots (
  world_id TEXT NOT NULL,
  tick_no INTEGER NOT NULL,
  state TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (world_id, tick_no)
);
"""


class WorldMismatch(Exception):
    """The world was created on a different values version or hash."""


class TickConflict(Exception):
    """That tick number already holds a different state."""

    def __init__(self, world_id, tick_no, recorded, offered):
        super().__init__(
            "tick %d of world %s already holds a different state (%s), this one is %s"
            % (tick_no, world_id, (recorded or "")[:16], (offered or "")[:16]))
        self.world_id = world_id
        self.tick_no = tick_no
        self.recorded = recorded
        self.offered = offered


def state_digest(state):
    blob = json.dumps(state, sort_keys=True, ensure_ascii=False).encode()
    import hashlib
    return hashlib.sha256(blob).hexdigest()


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path, world_id, values_version, values_sha256,
                 commit_sha_or_tag=None, seed=0, stamp=None, crash_after_log=False):
        self.world_id = world_id
        self.crash_after_log = crash_after_log
        # timeout is the busy timeout: a second writer waits for the lock instead of
        # failing on the spot. isolation_level IMMEDIATE takes the write lock before
        # the reads a write depends on, so two writers cannot both read and then
        # collide on the upgrade.
        self.db = sqlite3.connect(path, timeout=30, isolation_level="IMMEDIATE")
        self.db.executescript(SCHEMA)
        row = self.db.execute(
            "SELECT values_version, values_sha256 FROM worlds WHERE world_id = ?",
            (world_id,)).fetchone()
        if row is None:
            with self.db:
                self.db.execute(
                    "INSERT INTO worlds VALUES (?,?,?,?,?,?,?)",
                    (world_id, values_version, values_sha256, commit_sha_or_tag, seed,
                     json.dumps(stamp, sort_keys=True, ensure_ascii=False) if stamp else None,
                     _now()))
        elif tuple(row) != (values_version, values_sha256):
            raise WorldMismatch(
                "world %s was created on %s (%s), this engine carries %s (%s)"
                % (world_id, row[0], (row[1] or "")[:16], values_version, values_sha256[:16]))

    # --- reads ---------------------------------------------------------
    def last_tick(self):
        row = self.db.execute("SELECT MAX(tick_no) FROM snapshots WHERE world_id = ?",
                              (self.world_id,)).fetchone()
        return row[0] or 0

    def log_count(self):
        return self.db.execute("SELECT COUNT(*) FROM tick_log WHERE world_id = ?",
                               (self.world_id,)).fetchone()[0]

    def stamp(self):
        """The values stamp and every dataset the world was built on."""
        row = self.db.execute("SELECT stamp FROM worlds WHERE world_id = ?",
                              (self.world_id,)).fetchone()
        return json.loads(row[0]) if row and row[0] else None

    def log_rows(self):
        return self.db.execute(
            "SELECT tick_no, state_hash FROM tick_log WHERE world_id = ? ORDER BY tick_no",
            (self.world_id,)).fetchall()

    def load_state(self):
        row = self.db.execute(
            "SELECT tick_no, state FROM snapshots WHERE world_id = ? ORDER BY tick_no DESC LIMIT 1",
            (self.world_id,)).fetchone()
        if row is None:
            return 0, None
        return row[0], json.loads(row[1])

    # --- writes --------------------------------------------------------
    def record_tick(self, tick_no, state):
        """Append one tick, and say which of three things happened.

        True          the tick was recorded.
        False         that tick number already holds this exact state: a repeated
                      write, and writing it again would change nothing.
        TickConflict  that tick number already holds a different state. This is a
                      conflict over which state a tick owns, and it is never
                      reported as a quiet False.
        """
        blob = json.dumps(state, sort_keys=True, ensure_ascii=False)
        digest = state_digest(state)
        try:
            with self.db:                  # one transaction: log and snapshot, or neither
                self.db.execute(
                    "INSERT INTO tick_log VALUES (?,?,?,?)",
                    (self.world_id, tick_no, digest, _now()))
                if self.crash_after_log:
                    raise RuntimeError("simulated crash after the log write, before the snapshot")
                self.db.execute(
                    "INSERT INTO snapshots VALUES (?,?,?,?)",
                    (self.world_id, tick_no, blob, _now()))
        except sqlite3.IntegrityError:
            row = self.db.execute(
                "SELECT state_hash FROM tick_log WHERE world_id = ? AND tick_no = ?",
                (self.world_id, tick_no)).fetchone()
            if row is None:                # not our primary key: not ours to explain
                raise
            if row[0] == digest:
                return False               # the same state, written twice
            raise TickConflict(self.world_id, tick_no, row[0], digest)
        return True

    def close(self):
        self.db.close()
