"""Persistence, measured by four cases.

1. Running the same tick number again changes nothing.
2. A crash after the log write and before the snapshot returns to the same state.
3. A restart from the snapshot produces the same digest.
4. A world opened with a different values version or hash refuses to open.

The log and the snapshot are written in one transaction, so a crash between them
leaves neither: there is no log row without the state it belongs to.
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


def state_digest(state):
    blob = json.dumps(state, sort_keys=True, ensure_ascii=False).encode()
    import hashlib
    return hashlib.sha256(blob).hexdigest()


# How much of a float the canonical fingerprint keeps. Twelve significant digits is
# four short of the ~15.95 a double carries, so a change of one unit in the last place
# cannot survive the rounding at any magnitude. A count of decimal places cannot do
# this job: at six places a value near 1e12 still moves by about 2e-4 per unit in the
# last place, which is two hundred times the step.
# The declared tolerance is 1e-9 relative: nine significant digits. One ULP of math.log10 is
# about 1e-16 relative, so it is absorbed; a real change to a coefficient or a formula moves the
# number by far more than the ninth digit, so it is not. The tolerance lives here, in one place,
# and a test proves both sides of it.
CANONICAL_SIGNIFICANT_DIGITS = 9


def canonical_number(value):
    """A float with its last digits dropped, relative to its own size."""
    if value != value or value in (float("inf"), float("-inf")):
        return value
    if value == 0.0:
        return 0.0
    return float("%.*g" % (CANONICAL_SIGNIFICANT_DIGITS, value))


def canonical_state(value):
    """A copy of the state with every float passed through canonical_number."""
    if isinstance(value, float):
        return canonical_number(value)
    if isinstance(value, dict):
        return {k: canonical_state(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [canonical_state(v) for v in value]
    return value


def canonical_state_digest(state):
    """The state's fingerprint with the last digits of every float dropped.

    Same encoding as state_digest (sorted keys, UTF-8, sha256), computed on a copy, so
    the state handed in is never touched. This is the fingerprint two environments can
    compare; state_digest stays the exact one, and nothing that used it moves.
    """
    return state_digest(canonical_state(state))


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path, world_id, values_version, values_sha256,
                 commit_sha_or_tag=None, seed=0, stamp=None, crash_after_log=False):
        self.world_id = world_id
        self.crash_after_log = crash_after_log
        self.db = sqlite3.connect(path)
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
        """Append one tick. False when that tick number is already recorded."""
        exists = self.db.execute(
            "SELECT 1 FROM tick_log WHERE world_id = ? AND tick_no = ?",
            (self.world_id, tick_no)).fetchone()
        if exists:
            return False
        blob = json.dumps(state, sort_keys=True, ensure_ascii=False)
        with self.db:                      # one transaction: log and snapshot, or neither
            self.db.execute(
                "INSERT INTO tick_log VALUES (?,?,?,?)",
                (self.world_id, tick_no, state_digest(state), _now()))
            if self.crash_after_log:
                raise RuntimeError("simulated crash after the log write, before the snapshot")
            self.db.execute(
                "INSERT INTO snapshots VALUES (?,?,?,?)",
                (self.world_id, tick_no, blob, _now()))
        return True

    def close(self):
        self.db.close()
