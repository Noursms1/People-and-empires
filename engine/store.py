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
-- The seats and their credentials, written once when the world is created.
CREATE TABLE IF NOT EXISTS seats (
  world_id TEXT NOT NULL,
  code TEXT NOT NULL,
  layer TEXT NOT NULL,
  entity TEXT NOT NULL,
  human INTEGER NOT NULL,
  muted INTEGER NOT NULL,
  key TEXT NOT NULL,
  root INTEGER NOT NULL,
  counterpart_id TEXT,
  PRIMARY KEY (world_id, code)
);
-- Identity is two layers (the owner's fourth rule, 30 Dec 2026): a player is a person,
-- verified once at the account level, and a counterpart is that player's representative in
-- one world, with an id of its own. The link is a row, never a name and never an order.
CREATE TABLE IF NOT EXISTS players (
  player_id TEXT PRIMARY KEY,
  label TEXT NOT NULL,
  verified_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS counterparts (
  counterpart_id TEXT PRIMARY KEY,
  world_id TEXT NOT NULL,
  code TEXT NOT NULL,
  player_id TEXT NOT NULL,
  relation TEXT NOT NULL,
  control TEXT NOT NULL,
  created_at TEXT NOT NULL
);
-- The speech ledger: every message, every refusal, every order and every commitment
-- event, in one append-only chain. Two triggers make the append-only part a property of
-- the store rather than a promise in prose.
CREATE TABLE IF NOT EXISTS speech_ledger (
  world_id TEXT NOT NULL,
  seq INTEGER NOT NULL,
  kind TEXT NOT NULL,
  speech_id TEXT,
  tick INTEGER,
  record TEXT NOT NULL,
  prev_hash TEXT NOT NULL,
  hash TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (world_id, seq)
);
CREATE TRIGGER IF NOT EXISTS speech_ledger_no_update
BEFORE UPDATE ON speech_ledger
BEGIN
  SELECT RAISE(ABORT, 'the speech ledger is append-only: no row is edited');
END;
CREATE TRIGGER IF NOT EXISTS speech_ledger_no_delete
BEFORE DELETE ON speech_ledger
BEGIN
  SELECT RAISE(ABORT, 'the speech ledger is append-only: no row is deleted');
END;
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
        # The play server answers on a thread per request, and the store is opened once
        # when the world is opened. Every write route holds the server's lock, so the
        # connection is shared between threads on purpose; without this flag sqlite
        # refuses to use a connection outside the thread that created it.
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        self._migrate()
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

    def _migrate(self):
        """A database written by an older build is brought forward, not refused.

        CREATE TABLE IF NOT EXISTS leaves an existing table alone, so a column added after
        a world was saved has to be added here. Only additions are made: nothing is dropped
        and no row is rewritten.
        """
        columns = {row[1] for row in self.db.execute("PRAGMA table_info(seats)")}
        if columns and "root" not in columns:
            with self.db:
                self.db.execute("ALTER TABLE seats ADD COLUMN root INTEGER NOT NULL DEFAULT 0")
        if columns and "counterpart_id" not in columns:
            with self.db:
                self.db.execute("ALTER TABLE seats ADD COLUMN counterpart_id TEXT")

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

    # --- seats ---------------------------------------------------------
    def add_seats(self, seats):
        """Write the world's seats and their keys once, at world creation.

        A second call leaves the existing rows alone: a seat's key is issued once, and a
        restart must not hand out a new one.
        """
        with self.db:
            for code in sorted(seats):
                seat = seats[code]
                self.db.execute(
                    "INSERT OR IGNORE INTO seats VALUES (?,?,?,?,?,?,?,?,?)",
                    (self.world_id, code, seat["layer"], seat["entity"],
                     int(bool(seat["human"])), int(bool(seat["muted"])), seat["key"],
                     int(bool(seat.get("root"))), seat.get("counterpart_id")))

    def seat_rows(self):
        rows = self.db.execute(
            "SELECT code, layer, entity, human, muted, key, root, counterpart_id FROM seats "
            "WHERE world_id = ? ORDER BY code", (self.world_id,)).fetchall()
        return [{"code": r[0], "layer": r[1], "entity": r[2], "human": bool(r[3]),
                 "muted": bool(r[4]), "key": r[5], "root": bool(r[6]),
                 "counterpart_id": r[7]} for r in rows]

    # --- players and counterparts --------------------------------------
    def add_player(self, player_id, label, verified_at=None):
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO players VALUES (?,?,?)",
                            (player_id, label, verified_at or _now()))

    def add_counterpart(self, counterpart_id, world_id, code, player_id,
                        relation="represents", control="undecided"):
        """The explicit link: player -> counterpart -> world. Nothing derives it."""
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO counterparts VALUES (?,?,?,?,?,?,?)",
                (counterpart_id, world_id, code, player_id, relation, control, _now()))

    def counterpart_rows(self):
        rows = self.db.execute(
            "SELECT counterpart_id, world_id, code, player_id, relation, control "
            "FROM counterparts ORDER BY world_id, code").fetchall()
        return [{"counterpart_id": r[0], "world_id": r[1], "code": r[2], "player_id": r[3],
                 "relation": r[4], "control": r[5]} for r in rows]

    def player_rows(self):
        rows = self.db.execute("SELECT player_id, label, verified_at FROM players "
                               "ORDER BY player_id").fetchall()
        return [{"player_id": r[0], "label": r[1], "verified_at": r[2]} for r in rows]

    def player_of(self, counterpart_id):
        """The player behind a counterpart, or None: the one link accounting follows."""
        row = self.db.execute(
            "SELECT p.player_id FROM counterparts c JOIN players p ON p.player_id = c.player_id "
            "WHERE c.counterpart_id = ?", (counterpart_id,)).fetchone()
        return row[0] if row else None

    def set_muted(self, code, muted):
        with self.db:
            self.db.execute("UPDATE seats SET muted = ? WHERE world_id = ? AND code = ?",
                            (int(bool(muted)), self.world_id, code))

    # --- the speech ledger ---------------------------------------------
    def append_ledger(self, kind, record, speech_id=None, tick=None):
        """Append one row and return its sequence number and hash.

        The hash chains to the row before it, so an edit anywhere in the middle breaks
        every hash after it, and ledger_chain_ok() can say so. The append is one
        transaction: a row is either there with its hash or not there at all.
        """
        import hashlib
        blob = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        with self.db:
            last = self.db.execute(
                "SELECT seq, hash FROM speech_ledger WHERE world_id = ? ORDER BY seq DESC LIMIT 1",
                (self.world_id,)).fetchone()
            seq = (last[0] + 1) if last else 1
            prev = last[1] if last else ""
            digest = hashlib.sha256((prev + blob).encode("utf-8")).hexdigest()
            self.db.execute(
                "INSERT INTO speech_ledger VALUES (?,?,?,?,?,?,?,?,?)",
                (self.world_id, seq, kind, speech_id, tick, blob, prev, digest, _now()))
        return {"seq": seq, "kind": kind, "hash": digest, "prev_hash": prev}

    def ledger_rows(self, kind=None):
        """The ledger in order, parsed. A read never writes: replay generates nothing."""
        if kind is None:
            rows = self.db.execute(
                "SELECT seq, kind, speech_id, tick, record, prev_hash, hash "
                "FROM speech_ledger WHERE world_id = ? ORDER BY seq",
                (self.world_id,)).fetchall()
        else:
            rows = self.db.execute(
                "SELECT seq, kind, speech_id, tick, record, prev_hash, hash "
                "FROM speech_ledger WHERE world_id = ? AND kind = ? ORDER BY seq",
                (self.world_id, kind)).fetchall()
        return [{"seq": r[0], "kind": r[1], "speech_id": r[2], "tick": r[3],
                 "record": json.loads(r[4]), "prev_hash": r[5], "hash": r[6]}
                for r in rows]

    def ledger_count(self):
        return self.db.execute("SELECT COUNT(*) FROM speech_ledger WHERE world_id = ?",
                               (self.world_id,)).fetchone()[0]

    def ledger_chain_ok(self):
        """Every row's hash still follows from the row before it."""
        import hashlib
        prev = ""
        for row in self.ledger_rows():
            blob = json.dumps(row["record"], sort_keys=True, ensure_ascii=False,
                              separators=(",", ":"))
            if row["prev_hash"] != prev:
                return False
            if row["hash"] != hashlib.sha256((prev + blob).encode("utf-8")).hexdigest():
                return False
            prev = row["hash"]
        return True

    def close(self):
        self.db.close()
