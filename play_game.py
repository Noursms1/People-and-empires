"""Minimal local playable prototype on top of the existing simulation engine.

Run:
  python play_game.py
Then open http://127.0.0.1:8765
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from engine import formulas as formula_mod, runner as runner_mod, store as store_mod, tick, values as value_mod  # noqa: E402

WORLD_PATH = os.path.join(ROOT, "world", "dummy-world.json")
DB_PATH = os.path.join(ROOT, "world", "play.db")
SIDE_PATH = os.path.join(ROOT, "world", "play.meta.json")
# What went wrong with the policy file, if anything. It is reported to the player
# rather than swallowed: a policy file that cannot be read is not the same thing as
# a player who never set a policy, and only one of them is allowed to be silent.
META_ERROR = {"message": None, "quarantined": None, "read_failed": False}


class MetaWriteRefused(Exception):
    """The policy file could not be read, so it is not written over."""


def _clear_meta_error():
    """One place that says the policy file is fine again: a good read or a good write."""
    META_ERROR["message"] = None
    META_ERROR["quarantined"] = None
    META_ERROR["read_failed"] = False
PLAY_DIR = os.path.join(ROOT, "play")

LOCK = threading.Lock()
GAME = {"runner": None, "store": None, "world": None, "formulas": None, "player": None}


def load_record():
    with open(WORLD_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def build_world(record, resolved, seed=20261227):
    f = formula_mod.coefficients(resolved["values"])
    codes = [c["code"] for c in record["countries"]]
    full = set(codes[: resolved["values"]["world"]["full_seats"]])
    world = tick.build_world(record, full, f, seed=seed)
    return world, f


def save_meta():
    if META_ERROR["read_failed"] and os.path.exists(SIDE_PATH):
        # The file may be perfectly good and only the read failed. Writing now would put
        # this session's policies in place of policies nobody has read, so it is refused.
        raise MetaWriteRefused(META_ERROR["message"] or "the policy file could not be read")
    meta = {
        "player": GAME["player"],
        "policies": {},
    }
    if GAME["world"]:
        for c in GAME["world"]["countries"]:
            meta["policies"][c.code] = {
                "tax": c.tax,
                "mil_share": c.mil_share,
                "service_pct": c.service_pct,
            }
    tmp = SIDE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, SIDE_PATH)          # the old file or the new one, never half of either
    # The file on disk is readable again, so the warning about it is no longer true.
    _clear_meta_error()


def load_meta():
    """The saved policies, or {} with the failure named in META_ERROR.

    A file that will not parse is moved aside, not overwritten and not deleted: the
    bytes a player may still want are kept in a .corrupt-<stamp> file, the error is
    reported, and only then does an empty set of policies begin.
    """
    if not os.path.exists(SIDE_PATH):
        return {}
    try:
        with open(SIDE_PATH, "r", encoding="utf-8") as f:
            meta = json.load(f)
    except OSError as exc:
        # The file may be perfectly good: the path was unreadable, or something that is
        # not a file is sitting there. Moving it aside would hide a working policy file,
        # so it stays where it is and the failure is reported.
        META_ERROR["quarantined"] = None
        META_ERROR["read_failed"] = True
        META_ERROR["message"] = (
            "ملف السياسات مااتقراش (%s). الملف سايبه في مكانه، ومش هيتكتب فوقه، واللعبة "
            "بدأت من غير سياسات." % exc)
        sys.stdout.write("[play] the policy file could not be read (%s); it was left in place. "
                         "Starting with no policies.\n" % exc)
        return {}
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        keep = "%s.corrupt-%s" % (SIDE_PATH, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
        try:
            keep = _quarantine(SIDE_PATH, keep)
            META_ERROR["quarantined"] = keep
            line = "the policy file would not parse (%s); it was moved to %s" % (exc, keep)
            player = ("ملف السياسات ماقراش (%s). اتنسخ في %s، واللعبة بدأت من غير سياسات."
                      % (exc, os.path.basename(keep)))
        except OSError as move_exc:
            META_ERROR["quarantined"] = None
            line = ("the policy file would not parse (%s) and could not be moved aside (%s); "
                    "it is still at %s" % (exc, move_exc, SIDE_PATH))
            player = ("ملف السياسات ماقراش (%s)، وماقدرناش ننقله (%s). هو لسه في %s، واللعبة "
                      "بدأت من غير سياسات." % (exc, move_exc, os.path.basename(SIDE_PATH)))
        META_ERROR["message"] = player
        sys.stdout.write("[play] %s. Starting with no policies.\n" % line)
        return {}
    _clear_meta_error()
    return meta


def default_player(codes):
    """The country a game falls back to when nothing recorded one: Egypt, else the first."""
    return "EGY" if "EGY" in codes else codes[0]


def reload_from_disk():
    """Throw the in-memory world away and rebuild it from what is in the store.

    Returns the state, or None when there is nothing on disk to open.
    """
    try:
        if GAME.get("store"):
            GAME["store"].close()
    except Exception:
        pass
    GAME["store"] = None
    GAME["runner"] = None
    return open_game()


def _quarantine(path, base):
    """Move a file that will not parse to a name that does not exist yet.

    The name is reserved with O_EXCL before the move, so a second broken file written
    in the same second cannot overwrite the archive the first one left behind.
    """
    n = 0
    while True:
        candidate = base if n == 0 else "%s-%d" % (base, n)
        try:
            fd = os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            n += 1
            continue
        os.close(fd)
        break
    try:
        os.replace(path, candidate)
    except OSError:
        try:
            os.unlink(candidate)           # the reservation, not an archive
        except OSError:
            pass
        raise
    return candidate


def apply_policies(meta):
    policies = meta.get("policies", {})
    if not GAME["world"]:
        return
    for c in GAME["world"]["countries"]:
        p = policies.get(c.code)
        if not p:
            continue
        if p.get("tax") is not None:
            c.tax = p["tax"]
        if p.get("mil_share") is not None:
            c.mil_share = p["mil_share"]
        if p.get("service_pct") is not None:
            c.service_pct = p["service_pct"]


def new_game(player_code):
    record = load_record()
    resolved = value_mod.resolve()
    world, f = build_world(record, resolved)
    if GAME.get("store"):
        try:
            GAME["store"].close()
        except Exception:
            pass
        GAME["store"] = None
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    if os.path.exists(SIDE_PATH):
        os.remove(SIDE_PATH)
    st = store_mod.Store(DB_PATH, "dummy", world["world"]["values"]["version"], world["world"]["values"]["sha256"], seed=world["world"]["seed"])
    run = runner_mod.Runner(st, world)
    GAME.update({"runner": run, "store": st, "world": world, "formulas": f, "player": player_code})
    save_meta()
    return game_state()


def open_game():
    if not os.path.exists(DB_PATH) or not os.path.exists(WORLD_PATH):
        return None
    record = load_record()
    resolved = value_mod.resolve()
    world, f = build_world(record, resolved)
    st = store_mod.Store(DB_PATH, "dummy", world["world"]["values"]["version"], world["world"]["values"]["sha256"], seed=world["world"]["seed"])
    run = runner_mod.Runner(st, world)
    meta = load_meta()
    codes = [c.code for c in world["countries"]]
    player = meta.get("player")
    if player not in codes:
        # A policy file that could not be read leaves no player behind. The world is
        # already recovered, so the player comes from it, and the warning stays up.
        player = default_player(codes)
    GAME.update({"runner": run, "store": st, "world": world, "formulas": f, "player": player})
    apply_policies(meta)
    return game_state()


def ensure_game():
    if GAME["runner"] is None:
        state = open_game()
        if state is None:
            record = load_record()
            state = new_game(default_player([c["code"] for c in record["countries"]]))
        return state
    return game_state()


_NAME_CACHE = None

def name_cache():
    global _NAME_CACHE
    if _NAME_CACHE is None:
        rec = load_record()
        _NAME_CACHE = {c["code"]: {"name_ar": c.get("name_ar", c["code"]), "name_en": c.get("name_en", c["code"])} for c in rec["countries"]}
    return _NAME_CACHE


def country_row_fast(c):
    names = name_cache().get(c.code, {"name_ar": c.code, "name_en": c.code})
    return {
        "code": c.code,
        "name_ar": names["name_ar"],
        "name_en": names["name_en"],
        "tier": c.tier,
        "pop": c.pop,
        "gdp": c.gdp,
        "gdppc": c.gdppc,
        "sat": c.sat,
        "legit": c.legit,
        "stab": c.stab,
        "opp": c.opp,
        "debt": c.debt,
        "infl": c.infl,
        "unemp": c.unemp,
        "tax": c.tax,
        "mil_share": c.mil_share,
        "service_pct": c.service_pct,
        "food_cap": c.food_cap,
        "energy": c.energy,
        "inst": c.inst,
        "freedoms": c.freedoms,
        "sat_coverage": c.sat_coverage,
        "unknown_count": len(c.unknown),
        "log": c.log[-12:],
    }


def game_state():
    w = GAME["world"]
    f = GAME["formulas"]
    run = GAME["runner"]
    summary = tick.summary(w, f)
    countries = [country_row_fast(c) for c in w["countries"]]
    countries.sort(key=lambda x: (-(x["pop"] or 0)))
    player = GAME["player"]
    player_row = next((c for c in countries if c["code"] == player), None)
    # history for player
    history = []
    if GAME.get("store") and player:
        try:
            rows = GAME["store"].db.execute(
                "SELECT tick_no, state FROM snapshots WHERE world_id = ? ORDER BY tick_no DESC LIMIT 24",
                (GAME["store"].world_id,)).fetchall()
            for tick_no, blob in reversed(rows):
                st = json.loads(blob)
                cs = st.get("countries", {}).get(player)
                if cs:
                    history.append({"tick": tick_no, "sat": cs.get("sat"), "gdp": cs.get("gdp"), "pop": cs.get("pop"), "debt": cs.get("debt"), "legit": cs.get("legit"), "stab": cs.get("stab")})
        except Exception:
            history = []
    return {
        "tick": run.tick_no,
        "player": player,
        "summary": summary,
        "player_country": player_row,
        "countries": countries,
        "history": history,
        "policy_error": META_ERROR["message"],
    }


def set_policy(code, patch):
    for c in GAME["world"]["countries"]:
        if c.code != code:
            continue
        if "tax" in patch and patch["tax"] is not None:
            c.tax = max(0.0, min(60.0, float(patch["tax"])))
        if "mil_share" in patch and patch["mil_share"] is not None:
            c.mil_share = max(0.0, min(30.0, float(patch["mil_share"])))
        if "service_pct" in patch and patch["service_pct"] is not None:
            c.service_pct = max(0.0, min(0.60, float(patch["service_pct"])))
        save_meta()
        return country_row_fast(c)
    return None


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, (bytes, bytearray)) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        if path == "/api/state":
            with LOCK:
                self._json(200, ensure_game())
            return
        if path == "/api/country":
            with LOCK:
                ensure_game()               # the player is only known once the game is
                code = (qs.get("code") or [GAME.get("player")])[0]
                row = None
                for c in GAME["world"]["countries"]:
                    if c.code == code:
                        row = country_row_fast(c)
                        break
                if row is None:
                    self._json(404, {"error": "not found"})
                else:
                    self._json(200, row)
            return
        if path == "/" or path == "/index.html":
            return self._serve_file(os.path.join(PLAY_DIR, "index.html"), "text/html; charset=utf-8")
        safe = os.path.normpath(os.path.join(PLAY_DIR, path.lstrip("/")))
        if safe.startswith(os.path.normpath(PLAY_DIR)) and os.path.exists(safe) and os.path.isfile(safe):
            ctype = "text/plain; charset=utf-8"
            if safe.endswith(".js"):
                ctype = "application/javascript; charset=utf-8"
            elif safe.endswith(".css"):
                ctype = "text/css; charset=utf-8"
            return self._serve_file(safe, ctype)
        self._json(404, {"error": "not found"})

    def _serve_file(self, path, ctype):
        if not os.path.exists(path):
            self._json(404, {"error": "missing file", "path": path})
            return
        with open(path, "rb") as f:
            data = f.read()
        self._send(200, data, ctype)

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            body = {}
        if parsed.path == "/api/new":
            player = (body.get("player") or "EGY").upper()
            with LOCK:
                self._json(200, new_game(player))
            return
        if parsed.path == "/api/tick":
            n = int(body.get("n") or 1)
            n = max(1, min(120, n))
            with LOCK:
                ensure_game()
                conflict = None
                try:
                    done = GAME["runner"].run(n)
                except store_mod.TickConflict as exc:
                    # Another writer owns this tick number with a different state. The
                    # in-memory world has already moved, so it is thrown away and rebuilt
                    # from the store, and the player is told what happened.
                    conflict = exc
                    done = 0
                if conflict is not None or (done == 0 and n > 0):
                    # desync recovery: reload from persisted state
                    st = reload_from_disk()
                    if st is None:
                        st = new_game(GAME.get("player") or default_player(
                            [c["code"] for c in load_record()["countries"]]))
                    if conflict is not None:
                        state = game_state()
                        state["advanced"] = 0
                        state["conflict"] = str(conflict)
                        self._json(409, state)
                        return
                try:
                    save_meta()
                except MetaWriteRefused:
                    pass                   # the state already carries the reason
                state = game_state()
                state["advanced"] = done
                self._json(200, state)
            return
        if parsed.path == "/api/policy":
            with LOCK:
                ensure_game()               # the player is only known once the game is
                code = (body.get("code") or GAME.get("player")).upper()
                try:
                    row = set_policy(code, body.get("policy") or {})
                except MetaWriteRefused as exc:
                    state = game_state()
                    state["advanced"] = 0
                    self._json(409, {"error": "policy_file_unreadable", "detail": str(exc),
                                     "state": state})
                    return
                if row is None:
                    self._json(404, {"error": "not found"})
                else:
                    self._json(200, {"ok": True, "country": row, "state": game_state()})
            return
        self._json(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        sys.stdout.write("[play] " + (fmt % args) + "\n")


def main():
    os.makedirs(os.path.join(ROOT, "world"), exist_ok=True)
    os.makedirs(PLAY_DIR, exist_ok=True)
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Play server running on http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        with LOCK:
            if GAME.get("store"):
                GAME["store"].close()


if __name__ == "__main__":
    main()
