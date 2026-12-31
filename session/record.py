"""The session record: one play session, and the six parts PE-ACCEPT-1 requires.

The pack (docs/acceptance/PE-ACCEPT-1.md) names the six parts: session identity, inputs,
visual evidence, engine evidence, review, replay. This module is the format and nothing
else: it writes one directory per session, one session.json that carries the six parts,
and the files those parts point at, each hashed with sha256.

No game number is computed here. A fingerprint is taken of a state the engine produced,
with the engine's own two digests (engine/store.py): the exact one and the canonical one.
Nothing is written back onto a state, and the engine is never asked to change a number.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from datetime import datetime, timezone

from engine import store as store_mod, tick

FORMAT = "pe-session/1"
PARTS = ("identity", "inputs", "visual", "engine", "review", "replay")

# The boundary, in the owner's words, verbatim. It travels inside every record and inside
# the pack itself: a gate read without it is read as a claim about the numbers, and it is
# not one. One string, one place; the pack quotes it from here.
BOUNDARY = (
    "دي بوابة قابلية اللعب وصدق العرض، مش بوابة صحة الأرقام أو القواعد. "
    "الرقم الغلط ممكن يترسم حلو ويتلعب بسلاسة. صحة المحرك تفضل بالفيكسترات "
    "والاختبارات والمصادر، والمجهول يفضل مجهول حتى لو شكله في الصفحة مقنع."
)

# The files whose content decides a run. A head that moved by adding a document is a
# different commit, not a different run; a change under one of these prefixes is a
# different run, whether it was committed or not.
CODE_PREFIXES = ("engine/", "play/", "session/", "config/values/", "world/")


# --- small helpers ---------------------------------------------------------------
def sha256_bytes(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _git(root, *args):
    try:
        done = subprocess.run(("git", "-C", root) + args, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:      # no git here: say unknown
        return None, str(exc)
    if done.returncode != 0:
        return None, (done.stderr or "").strip() or "git exited %d" % done.returncode
    return done.stdout, None


def _tracked_under(root):
    """Every file under CODE_PREFIXES that exists on disk, tracked or not.

    Untracked counts: a module written but not yet committed is part of the run that ran.
    """
    out = _git(root, "ls-files", "-z")[0] or ""
    extra = _git(root, "ls-files", "-z", "--others", "--exclude-standard")[0] or ""
    names = {n for n in (out + extra).split("\0") if n}
    return sorted(n for n in names if n.startswith(CODE_PREFIXES)
                  and os.path.isfile(os.path.join(root, n)))


def code_tree_sha256(root):
    """One digest over the content of every file that decides a run, path by path."""
    h = hashlib.sha256()
    for name in _tracked_under(root):
        h.update(name.encode("utf-8") + b"\0" + sha256_file(os.path.join(root, name)).encode() + b"\n")
    return h.hexdigest()


def code_identity(root):
    """The code hash the session ran, in the shape the owner asked for at 13:17.

    git_head and the tree state, plus the diff hash when the tree was not clean, plus one
    digest over the deciding files so that a head which moved by adding a document is not
    mistaken for a different run. When git is not there the hash is unknown, not empty.
    """
    head, head_why = _git(root, "rev-parse", "HEAD")
    status, _ = _git(root, "status", "--porcelain")
    if head is None:
        return {"git_head": None, "tree_state": "unknown", "changed_files": [],
                "diff_sha256": None, "untracked": [],
                "code_tree_sha256": code_tree_sha256(root),
                "why": "git is not readable here: %s. The code hash is unknown, not empty." % head_why}
    changed = [line[3:].strip() for line in (status or "").splitlines() if line.strip()]
    untracked = [line[3:].strip() for line in (status or "").splitlines() if line.startswith("??")]
    diff, _ = _git(root, "diff", "HEAD")
    return {
        "git_head": head.strip(),
        "tree_state": "clean" if not changed else "dirty",
        "changed_files": changed,
        "untracked": untracked,
        "diff_sha256": sha256_bytes(diff or "") if changed else None,
        "code_tree_sha256": code_tree_sha256(root),
        "why": None,
    }


def scenario_identity(root, world_path, player):
    """The scenario: which world, which values, which seed, which seat.

    The record file is hashed as it sits on disk. Its own `world` block names the values
    version and hash the store will refuse to open without, so the two are read from the
    file rather than from a live pointer.
    """
    with open(world_path, "r", encoding="utf-8") as handle:
        record = json.load(handle)
    world = record.get("world", {})
    return {
        "world_file": os.path.relpath(world_path, root),
        "world_sha256": sha256_file(world_path),
        "world_label": world.get("label"),
        "dummy": bool(world.get("dummy")),
        "seed": world.get("seed"),
        "reference_year": world.get("reference_year"),
        "values_version": (world.get("values") or {}).get("version"),
        "values_sha256": (world.get("values") or {}).get("sha256"),
        "countries": len(record.get("countries", [])),
        "player": player,
    }


def scenario_id(scenario):
    """The scenario's identity: what decides the world, and nothing about its label."""
    keys = ("world_sha256", "seed", "values_version", "values_sha256", "player", "reference_year")
    return sha256_bytes(canonical_json({k: scenario.get(k) for k in keys}))


def checkpoint(state):
    """Both fingerprints of one engine state, at the tick the state carries."""
    return {"tick": (state.get("world") or {}).get("tick"),
            "exact": store_mod.state_digest(state),
            "canonical": store_mod.canonical_state_digest(state)}


def state_codes_sha256(state_or_payload):
    """A digest of the set of country codes a state or a page payload carries."""
    rows = state_or_payload.get("countries")
    if isinstance(rows, dict):
        codes = sorted(rows.keys())
    else:
        codes = sorted((row or {}).get("code") for row in (rows or []))
    return sha256_bytes("\n".join(c for c in codes if c))


def now():
    local = datetime.now().astimezone()
    return {"utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "local": local.isoformat(timespec="seconds"),
            "timezone": str(local.tzinfo)}


def _snapshot(store, tick_no):
    """One stored snapshot's text, read straight from the store's table."""
    row = store.db.execute("SELECT state FROM snapshots WHERE world_id = ? AND tick_no = ?",
                           (store.world_id, tick_no)).fetchone()
    return row[0] if row else None


# --- the writer ------------------------------------------------------------------
class Session:
    """One session directory, written part by part.

    The server owns this object while a session runs: it adds the inputs the engine
    actually served and the stages the page actually drew, and it closes the record with
    the engine evidence. The review and the replay are added afterwards by their own
    tools, into the same file.
    """

    def __init__(self, root, directory, data):
        self.root = root
        self.dir = directory
        self.data = data

    # -- creation -------------------------------------------------------------
    @classmethod
    def create(cls, root, out_dir, *, label, player, viewport, world_path, user_agent=None):
        root = os.path.abspath(root)
        out_dir = os.path.abspath(out_dir)
        os.makedirs(out_dir, exist_ok=True)
        os.makedirs(os.path.join(out_dir, "shots"), exist_ok=True)
        os.makedirs(os.path.join(out_dir, "snapshots"), exist_ok=True)
        scenario = scenario_identity(root, world_path, player)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        sid = "pe-%s-%s" % (stamp, sha256_bytes(label + stamp)[:6])
        data = {
            "format": FORMAT,
            "session_id": sid,
            "repo_root": root,
            "label": label,
            "boundary": BOUNDARY,
            "identity": {
                "code": code_identity(root),
                "seed": scenario["seed"],
                "scenario": scenario,
                "scenario_id": scenario_id(scenario),
                "player": player,
                "screen": dict(viewport or {}, source="page:window"),
                "user_agent": user_agent,
                "started_at": now(),
            },
            "inputs": [],
            "visual": {"stages": [], "recording": None, "screenshots_dir": "shots"},
            "engine": None,
            "review": None,
            "replay": None,
        }
        session = cls(root, out_dir, data)
        session.save()
        return session

    @classmethod
    def load(cls, directory, root=None):
        with open(os.path.join(directory, "session.json"), "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return cls(root, os.path.abspath(directory), data)

    def save(self):
        path = os.path.join(self.dir, "session.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, ensure_ascii=False, indent=1, sort_keys=False)
        return path

    def rel(self, path):
        return os.path.relpath(path, self.dir)

    # -- inputs ---------------------------------------------------------------
    def add_input(self, *, kind, request, tick_before, tick_after, state, payload,
                  affects_engine, source="page", clock_epoch_ms=None, command_id=None,
                  accept_seq=None):
        """One player action, bound to its position and to the tick it left the engine on.

        `accept_seq` is the order the engine accepted the command in, and it is the order a
        replay feeds them back in: the arrival clock decides nothing.
        """
        entry = {
            "seq": len(self.data["inputs"]) + 1,
            "accept_seq": accept_seq,
            "command_id": command_id,
            "kind": kind,
            "source": source,
            "request": request,
            "affects_engine": bool(affects_engine),
            "tick_before": tick_before,
            "tick_after": tick_after,
            "position": "%d/%d" % (len(self.data["inputs"]) + 1, 0),   # the total is set at close
            "clock_epoch_ms": clock_epoch_ms,
            "served": None if payload is None else {
                "payload_sha256": sha256_bytes(canonical_json(payload)),
                "tick": payload.get("tick"),
                "countries": len(payload.get("countries") or []),
                "codes_sha256": state_codes_sha256(payload)},
            "stage": None,
            "frames": None,
        }
        if state is not None:
            entry["state"] = checkpoint(state)
        self.data["inputs"].append(entry)
        return entry

    def pending_inputs(self):
        return [i for i in self.data["inputs"] if i["stage"] is None]

    # -- stages ---------------------------------------------------------------
    def add_stage(self, *, name, drawn, served_lookup, expected_codes=None, unmapped_codes=None,
                  screenshot=None, clock_epoch_ms=None, expected_tick=None):
        """One required stage: what the page drew, what the engine served, and the picture.

        The comparison is the governance check in evidence form. The engine's state decides
        which countries exist on the surface (the entity declaration says one of them is
        buried) and the geometry file decides which of them has a shape; the map has to draw
        exactly that set, at the tick the page says it is showing, and nothing the payload
        does not carry.
        """
        drawn = drawn or {}
        codes = sorted(drawn.get("codes") or [])
        tick_drawn = drawn.get("tick")
        served = served_lookup.get(tick_drawn)
        expected = sorted(expected_codes or [])
        unmapped = set(unmapped_codes or [])
        stage = {
            "name": name,
            "tick": tick_drawn,
            "clock_epoch_ms": clock_epoch_ms,
            "drawn": {"tick": tick_drawn, "tick_text": drawn.get("tick_text"),
                      "paths": drawn.get("paths"), "countries": len(codes),
                      "codes_sha256": sha256_bytes("\n".join(codes))},
            "expected": {"countries": len(expected), "codes_sha256": sha256_bytes("\n".join(expected)),
                         "source": ("the engine's entity split, read through the geometry file the "
                                    "page draws: every surface country that has a ring")},
            "expected_tick": expected_tick,
            "served": None,
            "match": False,
            "why": None,
            "screenshot": None,
            "frames": None,
        }
        same_set = bool(expected) and stage["drawn"]["codes_sha256"] == stage["expected"]["codes_sha256"]
        same_paths = stage["drawn"]["paths"] == len(codes)
        same_tick = expected_tick is None or tick_drawn == expected_tick
        if served is None:
            stage["why"] = ("the page drew tick %r, and the engine never served a payload at "
                            "that tick in this session" % (tick_drawn,))
        else:
            stage["served"] = {"tick": served["tick"], "countries": served["countries"],
                               "codes_sha256": served["codes_sha256"],
                               "payload_sha256": served["payload_sha256"]}
        # every country the payload carries is either drawn or is one the engine declares
        # buried; a country that is neither would be a state the page lost on the way
        uncovered = []
        if served is not None:
            drawn_set = set(codes)
            uncovered = [c for c in (served.get("codes") or [])
                         if c not in drawn_set and c not in unmapped]
        stage["payload_covered"] = not uncovered
        stage["match"] = bool(same_set and same_paths and same_tick and served is not None
                              and not uncovered)
        if not stage["match"]:
            reasons = []
            if not same_tick:
                reasons.append("the page drew tick %s while the engine is at tick %s"
                               % (tick_drawn, expected_tick))
            if served is None:
                reasons.append("no served payload at that tick")
            if not same_set:
                reasons.append("drew %d countries and the engine's surface has %d"
                               % (len(codes), len(expected)))
            if not same_paths:
                reasons.append("reported %s paths for %d countries" % (drawn.get("paths"), len(codes)))
            if uncovered:
                reasons.append("the payload carries countries the map did not draw: %s"
                               % ", ".join(uncovered[:5]))
            stage["why"] = "; ".join(reasons)
        if screenshot:
            path = screenshot.get("path")
            if path and os.path.exists(os.path.join(self.dir, path)):
                stage["screenshot"] = {"path": path, "bytes": os.path.getsize(os.path.join(self.dir, path)),
                                       "sha256": sha256_file(os.path.join(self.dir, path))}
                if screenshot.get("sha256") and screenshot["sha256"] != stage["screenshot"]["sha256"]:
                    stage["screenshot"]["why"] = ("the driver reported %s and the file hashes to %s"
                                                  % (screenshot["sha256"], stage["screenshot"]["sha256"]))
            else:
                stage["screenshot"] = {"path": path, "missing": True}
        for entry in self.pending_inputs():
            entry["stage"] = name
        self.data["visual"]["stages"].append(stage)
        return stage

    def set_visual(self, recording, frame_ranges):
        """Attach the recording and the frame range each stage covers, once it is encoded."""
        self.data["visual"]["recording"] = recording
        for stage in self.data["visual"]["stages"]:
            rng = (frame_ranges or {}).get(stage["name"])
            stage["frames"] = rng
            for entry in self.data["inputs"]:
                if entry["stage"] == stage["name"]:
                    entry["frames"] = rng

    # -- engine evidence ------------------------------------------------------
    def close_engine(self, *, store, world, start_tick, end_tick, build_fresh):
        """The log, the snapshots, and both fingerprints before and after, on the tick map."""
        world_row = store.db.execute(
            "SELECT world_id, values_version, values_sha256, commit_sha_or_tag, seed, created_at "
            "FROM worlds WHERE world_id = ?", (store.world_id,)).fetchone()
        rows = store.log_rows()
        # Read-only SQL over the store's own tables. The engine's store is not edited: the
        # capture reads what the tick wrote, and writes nothing back into it.
        in_range = [{"tick_no": n, "state_hash": h, "created_at": c}
                    for (n, h, c) in store.db.execute(
                        "SELECT tick_no, state_hash, created_at FROM tick_log "
                        "WHERE world_id = ? AND tick_no BETWEEN ? AND ? ORDER BY tick_no",
                        (store.world_id, start_tick + 1, end_tick)).fetchall()]
        gaps = [n for n in range(start_tick + 1, end_tick + 1)
                if n not in {r["tick_no"] for r in in_range}]

        before_state = None
        if start_tick == 0:
            fresh, _ = build_fresh()
            before_state = tick.state(fresh)
        else:
            snap = _snapshot(store, start_tick)
            before_state = json.loads(snap) if snap else None
        after_state = None
        snap = _snapshot(store, end_tick)
        if snap:
            after_state = json.loads(snap)

        def write_snapshot(state, tick_no):
            if state is None:
                return None
            rel = os.path.join("snapshots", "tick-%04d.json" % tick_no)
            path = os.path.join(self.dir, rel)
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(state, handle, ensure_ascii=False, sort_keys=True)
            return {"path": rel, "bytes": os.path.getsize(path), "sha256": sha256_file(path)}

        chain = []
        for row in in_range:
            snap_text = _snapshot(store, row["tick_no"])
            if snap_text is None:
                chain.append({"tick_no": row["tick_no"], "snapshot": "missing"})
                continue
            chain.append({"tick_no": row["tick_no"],
                          "snapshot_sha256": store_mod.state_digest(json.loads(snap_text)),
                          "log_state_hash": row["state_hash"],
                          "agree": store_mod.state_digest(json.loads(snap_text)) == row["state_hash"]})

        self.data["engine"] = {
            "world": {"world_id": world_row[0], "values_version": world_row[1],
                      "values_sha256": world_row[2], "commit_sha_or_tag": world_row[3],
                      "seed": world_row[4], "created_at": world_row[5]},
            "start_tick": start_tick,
            "end_tick": end_tick,
            "tick_log": in_range,
            "log_rows_total": len(rows),
            "gaps": gaps,
            "before": {"tick": start_tick,
                       "exact": checkpoint(before_state)["exact"] if before_state else None,
                       "canonical": checkpoint(before_state)["canonical"] if before_state else None,
                       "snapshot": write_snapshot(before_state, start_tick),
                       "source": ("a world rebuilt from the same record with the same seed"
                                  if start_tick == 0 else "the stored snapshot at the start tick")},
            "after": {"tick": end_tick,
                      "exact": checkpoint(after_state)["exact"] if after_state else None,
                      "canonical": checkpoint(after_state)["canonical"] if after_state else None,
                      "snapshot": write_snapshot(after_state, end_tick),
                      "source": "the stored snapshot at the end tick"},
            "chain": {"rows": chain, "ok": all(r.get("agree") for r in chain) if chain else None},
            "note": ("the engine state carries the tick it is at and what moves; a policy the "
                     "player set is not in it until a tick runs, so a policy input is bound by "
                     "its position and shows in the checkpoint of the tick after it"),
        }
        total = len(self.data["inputs"])
        for entry in self.data["inputs"]:
            entry["position"] = "%d/%d" % (entry["seq"], total)
        self.save()
        return self.data["engine"]

    def set_review(self, review):
        self.data["review"] = review
        self.save()

    def set_replay(self, replay):
        self.data["replay"] = replay
        self.save()
