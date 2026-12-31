"""Minimal local playable prototype on top of the existing simulation engine.

Run:
  python play_game.py
Then open http://127.0.0.1:8765
"""
from __future__ import annotations

import json
import os
import platform
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from engine import derive as derive_mod, formulas as formula_mod, labels as label_mod, runner as runner_mod, store as store_mod, tick, underground as underground_mod, values as value_mod  # noqa: E402
import play_owner  # noqa: E402
from session import capture as capture_mod, record as record_mod, world as session_world  # noqa: E402

WORLD_PATH = os.path.join(ROOT, "world", "dummy-world.json")
DB_PATH = os.path.join(ROOT, "world", "play.db")
SIDE_PATH = os.path.join(ROOT, "world", "play.meta.json")
PLAY_DIR = os.path.join(ROOT, "play")
ENTITIES_PATH = os.path.join(ROOT, "config", "entities.json")

GAME = {"runner": None, "store": None, "world": None, "formulas": None, "player": None,
        "session": None}

# The acceptance pack's capture (docs/acceptance/PE-ACCEPT-1.md). It records what the
# engine served and what the page drew; it never changes what either of them does.
SESSION_ROOT = os.path.join(ROOT, "sessions")


def record_input(kind, request, tick_before, tick_after, payload, command_id=None, accept_seq=None):
    """One player action, written into the running session when there is one.

    Called from inside LOCK, at the request that actually changed the engine: a session
    records the action the engine answered, not one a script says it performed.
    """
    rec = GAME.get("session")
    if not rec:
        return None
    state = tick.state(GAME["world"]) if GAME.get("world") else None
    rec.note_served(payload)
    return rec.add_input(kind=kind, request=request, tick_before=tick_before,
                         tick_after=tick_after, state=state, payload=payload,
                         affects_engine=True, source="page",
                         clock_epoch_ms=int(time.time() * 1000),
                         command_id=command_id, accept_seq=accept_seq)


def load_record():
    with open(WORLD_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_declaration():
    """The entity declaration the repo carries: 194 surface states, one buried entity."""
    with open(ENTITIES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


DECLARATION = load_declaration()
# The buried entity's answers, server-side only: what a term resolves to once the game
# deciphers it. Nothing deciphers a term at the start, so every term stays missing with no
# meaning, and no payload or page carries a word from this key. The key is read here so the
# server holds it; a client never does.
ANSWER_KEY = underground_mod.answer_key(DECLARATION, DECLARATION.get("subsurface_codes") or [])


def build_world(record, resolved, seed=20261227):
    """The world, built by session/world.py so the server, the capture and the replay agree."""
    return session_world.build(record, resolved, seed)


def save_meta():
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
    with open(SIDE_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def load_meta():
    if not os.path.exists(SIDE_PATH):
        return {}
    with open(SIDE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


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
    GAME.update({"runner": run, "store": st, "world": world, "formulas": f, "player": meta.get("player")})
    apply_policies(meta)
    return game_state()


def ensure_game():
    if GAME["runner"] is None:
        state = open_game()
        if state is None:
            record = load_record()
            codes = [c["code"] for c in record["countries"]]
            player = "EGY" if "EGY" in codes else codes[0]
            state = new_game(player)
        return state
    return game_state()


# --- the engine has one owner -------------------------------------------------------
_OWNER = None
_OWNER_LOCK = threading.Lock()


def owner():
    """The single owner of the engine and the store. Created on first use."""
    global _OWNER
    with _OWNER_LOCK:
        if _OWNER is None:
            _OWNER = play_owner.EngineOwner(_bootstrap).start()
        return _OWNER


def reset_engine(db_path=None, side_path=None):
    """Point the server at a database and start its owner on it. A test injects its own."""
    global _OWNER, DB_PATH, SIDE_PATH
    with _OWNER_LOCK:
        if _OWNER is not None:
            try:                       # the store's connection lives on the owner thread
                _OWNER.submit(lambda: GAME["store"] and GAME["store"].close())
            except Exception:
                pass
            _OWNER.stop()
            _OWNER = None
        # a new engine starts from nothing: the old world, runner and store are not reused
        GAME.update({"runner": None, "store": None, "world": None, "formulas": None,
                     "player": None, "session": None})
        if db_path:
            DB_PATH = db_path
        if side_path:
            SIDE_PATH = side_path
        _OWNER = play_owner.EngineOwner(_bootstrap).start()
        return _OWNER


def _bootstrap():
    """The first thing the owner does: open or create the world it will serve."""
    ensure_game()


# The operations below run only on the owner thread. They are the whole of a game command:
# read the state, apply the input, write, and answer — nothing half done.
def do_new(player):
    before = GAME["runner"].tick_no if GAME.get("runner") else 0
    payload = new_game(player)
    return before, 0, payload


def do_tick(n):
    """Advance the world. A failure leaves it on its last commit, not half advanced."""
    ensure_game()
    before = GAME["runner"].tick_no
    try:
        done = GAME["runner"].run(n)
    except BaseException:
        # the world in memory may be advanced while the store is not: put it back on the
        # last committed snapshot, so no state advances without the log that records it
        open_game()
        raise
    if done == 0 and n > 0:
        # desync recovery: reload from persisted state
        try:
            if GAME.get("store"):
                GAME["store"].close()
        except Exception:
            pass
        GAME["store"] = None
        GAME["runner"] = None
        if open_game() is None:
            new_game(GAME.get("player") or "EGY")
    save_meta()
    payload = game_state()
    payload["advanced"] = done
    after = GAME["runner"].tick_no if GAME.get("runner") else before
    return before, after, payload


def do_policy(code, patch):
    ensure_game()
    tick_now = GAME["runner"].tick_no if GAME.get("runner") else 0
    row = set_policy(code, patch)
    if row is None:
        return None
    return tick_now, row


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
        "entity": getattr(c, "entity", "state"),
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
        "dummy": bool(w["world"].get("dummy")),
        "world_label": w["world"].get("label") or (
            "DUMMY - not a real world, no real readings" if w["world"].get("dummy") else None
        ),
        "summary": summary,
        "player_country": player_row,
        "countries": countries,
        "history": history,
    }


LAYER_LABELS = {
    "food": "الأكل",
    "jobs": "الشغل",
    "security": "الأمن",
    "services": "الخدمات",
    "corruption": "الفساد",
    "tax": "الضرائب",
    "freedoms": "الحريات",
}


def layers_state():
    """The seven satisfaction layers, from the equations the engine actually runs.

    Weights come from the archived values file; component scores come from
    Country.scores(), the same derive.satisfaction_scores path the tick uses.
    An unmeasured component stays None: the UI says "not measured", never zero.

    The entity split travels with the data: each row carries its entity type, and the
    two denominators are counted here once so no view has to count them again.
    """
    ensure_game()
    f = GAME["formulas"]
    weights = derive_mod.weights(f)
    components = [
        {"key": k, "label": LAYER_LABELS[k], "weight": weights[k]}
        for k in derive_mod.COMPONENTS
    ]
    countries = {}
    for c in GAME["world"]["countries"]:
        parts, score, missing = c.scores()
        countries[c.code] = {
            "entity": getattr(c, "entity", "state"),
            "parts": parts,
            "sat": score,
            "assumed": list(c.sat_assumed_inputs),
            "assumed_weight": c.sat_assumed,
            "missing": missing,
            "missing_weight": c.sat_missing_weight,
            "coverage": c.sat_coverage,
        }
    subsurface = sorted(code for code, row in countries.items() if row["entity"] == "subsurface")
    surface = sorted(code for code, row in countries.items() if row["entity"] == "state")
    return {
        "version": value_mod.resolve()["values"]["version"],
        "components": components,
        "countries": countries,
        "entity_counts": {"state": len(surface), "subsurface": len(subsurface),
                          "total": len(countries)},
        "surface_count": len(surface),
        "subsurface_count": len(subsurface),
        "surface_codes": surface,
        "subsurface_codes": subsurface,
        "surface_border_codes": surface_border_codes(subsurface),
        "underground": underground_state(subsurface),
        # every text label the underground layer uses, from the one map that holds them
        "labels": label_mod.LABELS,
    }


BORDERS_PATH = os.path.join(PLAY_DIR, "borders.json")
_BORDERS = None

# The underground layer is a view, not a measurement: the repo holds no depth data, so
# the number of cubes and their spacing are chosen for legibility and declared as such.
UNDERGROUND_GRID = {"cols": 4, "depth_levels": 3}
UNDERGROUND_GRID_WHY = ("display only: the repo holds no depth data, so the number of "
                        "cubes and their spacing are chosen for legibility, not measured")


_RECORD = None


def world_record():
    """The world record the game is played on, read once."""
    global _RECORD
    if _RECORD is None:
        _RECORD = load_record()
    return _RECORD


def borders():
    """The geometry file the map draws, read once."""
    global _BORDERS
    if _BORDERS is None:
        with open(BORDERS_PATH, "r", encoding="utf-8") as f:
            _BORDERS = json.load(f)
    return _BORDERS


def surface_border_codes(subsurface_codes):
    """The codes the surface layer draws: every ring in the geometry file except the

    subsurface entities. The geometry file is kept as it is; the exclusion happens here,
    once, so the surface path is decided in one place and can be counted in a test.
    """
    skip = set(subsurface_codes)
    return sorted(code for code in borders() if code not in skip)


def ring_points(d):
    """The ring's vertices, in the map's viewBox units."""
    return [(float(a), float(b)) for a, b in
            re.findall(r"[ML]\s*(-?\d+(?:\.\d+)?)[,\s]+(-?\d+(?:\.\d+)?)", d or "")]


def point_in_ring(point, ring):
    """Ray casting: is the point inside this ring? The ring is a display outline, not a border."""
    x, y = point
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def area_centroid(ring):
    """The area-weighted centroid of the ring, in the map's viewBox units.

    The centre of the shape's area, not of the box around it: this footprint is two lobes
    with a corridor between them, so its box centre falls in the corridor and away from the
    shape. A display point, like the ring itself.
    """
    if not ring:
        return None
    a2 = cx = cy = 0.0
    for i in range(len(ring)):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % len(ring)]
        cross = x0 * y1 - x1 * y0
        a2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if not a2:
        return None
    return {"x": round(cx / (3 * a2), 2), "y": round(cy / (3 * a2), 2)}


def polygon_centre(ring):
    """The centre of the ring's vertices. A display point, like the ring itself."""
    if not ring:
        return None
    return {"x": round(sum(p[0] for p in ring) / len(ring), 2),
            "y": round(sum(p[1] for p in ring) / len(ring), 2)}


def path_bbox(d):
    """The bounding box of a ring, in the map's viewBox units."""
    pairs = re.findall(r"[ML]\s*(-?\d+(?:\.\d+)?)[,\s]+(-?\d+(?:\.\d+)?)", d or "")
    if not pairs:
        return None
    xs = [float(a) for a, _ in pairs]
    ys = [float(b) for _, b in pairs]
    return {"x0": min(xs), "y0": min(ys), "x1": max(xs), "y1": max(ys)}


def underground_state(subsurface_codes):
    """The underground view layer: cubes under the region, not one of the seven.

    Nothing in it is measured. The footprint is the bounding box of the region's ring in
    play/borders.json, the depth is a display level (negative: below the surface), and
    the grid is chosen for legibility. The layer is off until it is toggled on.

    The components are the terms of the underground dictionary: each one carries a drawn
    symbol and a word, and neither is a translation. Both are read from the world record,
    which stored them at import; nothing here generates a word.
    """
    geo = borders()
    record = world_record()
    stored = record.get("world", {}).get("underground", {})
    codes = set(subsurface_codes)
    terms = [t for t in stored.get("terms", []) if t.get("entity") in codes]
    entities = {}
    for code in subsurface_codes:
        box = path_bbox(geo.get(code))
        ring = ring_points(geo.get(code))
        cubes = []
        if box:
            for level in range(UNDERGROUND_GRID["depth_levels"]):
                for col in range(UNDERGROUND_GRID["cols"]):
                    cubes.append({"col": col, "level": level, "depth": -(level + 1),
                                  "term": underground_mod.term_id(code, level + 1)})
        anchor = None
        if box:
            # The stack is anchored at the centre of the footprint's area, not at its bottom
            # edge and not at the centre of the box around it: the bottom edge put it under
            # the neighbours, and the box centre falls in the corridor between the two lobes.
            # The point is a display position either way, and it says so.
            centroid = area_centroid(ring)
            anchor = {
                "x": centroid["x"],
                "y": centroid["y"],
                "kind": "area-weighted centroid of the footprint's ring: a display position, not a geographic measurement",
                "inside_ring": point_in_ring(((box["x0"] + box["x1"]) / 2, (box["y0"] + box["y1"]) / 2), ring),
                "polygon_centre": polygon_centre(ring),
            }
            anchor["connector"] = bool(not anchor["inside_ring"] and anchor["polygon_centre"])
        entities[code] = {
            "code": code,
            "footprint": dict(box or {}, kind="bounding box of the region's ring in play/borders.json"),
            "anchor": anchor,
            "grid": dict(UNDERGROUND_GRID, why=UNDERGROUND_GRID_WHY),
            "cubes": cubes,
        }
    # A term's form and its salt stay on the server. The payload carries what a view
    # needs and nothing it could read a vocabulary out of: a term that has not been
    # deciphered reaches the page as a state and a drawn symbol, never as letters.
    public_terms = [
        {k: v for k, v in term.items() if k not in ("word", "symbol_salt")}
        for term in terms
    ]
    return {
        "key": "underground",
        "label": label_mod.LABELS["underground.layer"],
        "visible_by_default": False,
        "is_satisfaction_layer": False,
        "depth_unit": "display level below the surface, not a measurement",
        "depth_unit_label": label_mod.LABELS["underground.depth_unit"],
        "not_deciphered": label_mod.LABELS["underground.not_deciphered"],
        "entities": entities,
        "dictionary": underground_mod.dictionary(public_terms),
    }


def subsurface_codes():
    """The codes the played world declares as subsurface entities."""
    return sorted(c.code for c in GAME["world"]["countries"]
                  if getattr(c, "entity", "state") == "subsurface")


def underground_public():
    """/api/underground: the underground view /api/layers carries, under its own route.

    One shape, two routes: the layer and the words it does not carry are decided in
    underground_state, so a test can read either route and see the same thing.
    """
    ensure_game()
    return underground_state(subsurface_codes())


def set_policy(code, patch):
    """One country's policy, clamped by session/world.py so a replay clamps it the same way."""
    if not GAME.get("world"):
        return None
    c = session_world.apply_policy(GAME["world"], code, patch)
    if c is None:
        return None
    save_meta()
    return country_row_fast(c)


PANEL_TAG = b'<script src="/panel.js"></script>'
MAP_TAG = b'<script src="/map.js"></script>'
# The acceptance capture reports what the page drew; it draws nothing and changes no number.
SESSION_TAG = b'<script src="/session.js"></script>'
PANEL_MISSING_NOTICE = (
    '<div id="pe-panel-missing" role="alert" dir="rtl" style="position:fixed;bottom:0;left:0;'
    'right:0;z-index:30;background:#5a1f1f;color:#ffe8e8;font:13px/1.4 system-ui,sans-serif;'
    'padding:8px 12px;text-align:center">\u0644\u0648\u062d\u0629 \u0627\u0644\u062a\u062d\u0643\u0645 '
    '\u0645\u0627 \u0627\u062a\u062d\u0645\u0651\u0644\u062a\u0634: \u0627\u0644\u0635\u0641\u062d\u0629 '
    '\u0645\u0627\u0644\u0647\u0627\u0634 &lt;/body&gt;.</div>'
)


def attach_panel(html):
    """Attach the control overlay to the map page, and never raise.

    Returns (html, attached). The script tag goes before </body>; a page with no
    </body> keeps its bytes and gets a visible notice instead of the panel.
    """
    if PANEL_TAG in html:
        return html, True
    if b"</body>" in html:
        return html.replace(b"</body>", PANEL_TAG + MAP_TAG + SESSION_TAG + b"</body>", 1), True
    notice = PANEL_MISSING_NOTICE.encode("utf-8")
    if b"</html>" in html:
        return html.replace(b"</html>", notice + b"</html>", 1), False
    return html + notice, False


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
            self._json(200, owner().submit(ensure_game))
            return
        if path == "/api/country":
            code = (qs.get("code") or [GAME.get("player")])[0]

            def one():
                ensure_game()
                for c in GAME["world"]["countries"]:
                    if c.code == code:
                        return country_row_fast(c)
                return None

            row = owner().submit(one)
            if row is None:
                self._json(404, {"error": "not found"})
            else:
                self._json(200, row)
            return
        if path == "/api/layers":
            self._json(200, owner().submit(layers_state))
            return
        if path == "/api/underground":
            self._json(200, owner().submit(underground_public))
            return
        if path == "/api/session":
            rec = GAME.get("session")
            self._json(200, {"active": bool(rec), "summary": rec.summary() if rec else None,
                             "owner": owner().summary()})
            return
        if path == "/api/env":
            self._json(200, {
                "python": platform.python_version(),
                "machine": platform.machine(),
                "libc": "%s %s" % platform.libc_ver(),
                "values_version": value_mod.resolve()["values"]["version"],
            })
            return
        if path == "/" or path == "/index.html":
            return self._serve_index()
        safe = os.path.normpath(os.path.join(PLAY_DIR, path.lstrip("/")))
        if safe.startswith(os.path.normpath(PLAY_DIR)) and os.path.exists(safe) and os.path.isfile(safe):
            ctype = "text/plain; charset=utf-8"
            if safe.endswith(".js"):
                ctype = "application/javascript; charset=utf-8"
            elif safe.endswith(".css"):
                ctype = "text/css; charset=utf-8"
            return self._serve_file(safe, ctype)
        self._json(404, {"error": "not found"})

    def _serve_index(self):
        """Serve the map page with the control overlay attached, without editing it.

        The map is the thing that has to keep working: if the page cannot carry the
        overlay, the page is served anyway, the panel is the part that fails, and the
        failure is said in the log and on the page rather than in a broken response.
        """
        path = os.path.join(PLAY_DIR, "index.html")
        if not os.path.exists(path):
            self._json(404, {"error": "missing file", "path": path})
            return
        with open(path, "rb") as f:
            html = f.read()
        html, attached = attach_panel(html)
        if not attached:
            self.log_error("the control overlay was not attached: play/index.html has no </body>")
        self._send(200, html, "text/html; charset=utf-8")

    def _serve_file(self, path, ctype):
        if not os.path.exists(path):
            self._json(404, {"error": "missing file", "path": path})
            return
        with open(path, "rb") as f:
            data = f.read()
        self._send(200, data, ctype)

    def _answer(self, answer, payload, command_id):
        """The payload as the page gets it, with the command's place in the acceptance order."""
        out = dict(payload) if isinstance(payload, dict) else {"result": payload}
        out["command"] = {"id": command_id, "accept_seq": answer["accept_seq"],
                          "replayed": answer["replayed"]}
        return out

    def do_POST(self):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            body = {}
        command_id = body.get("command_id") or None

        if parsed.path == "/api/new":
            player = (body.get("player") or "EGY").upper()
            answer = owner().command(command_id, lambda: do_new(player))
            before, after, payload = answer["result"]
            if not answer["replayed"]:
                owner().submit(lambda: record_input("new", {"player": player}, before, after,
                                                    payload, command_id, answer["accept_seq"]))
            self._json(200, self._answer(answer, payload, command_id))
            return

        if parsed.path == "/api/tick":
            n = max(1, min(120, int(body.get("n") or 1)))
            try:
                answer = owner().command(command_id, lambda: do_tick(n))
            except Exception as exc:
                self._json(500, {"error": "the tick did not commit: %s" % exc,
                                 "command": {"id": command_id, "accept_seq": None}})
                return
            before, after, payload = answer["result"]
            if not answer["replayed"]:
                owner().submit(lambda: record_input("tick", {"n": n}, before, after,
                                                    payload, command_id, answer["accept_seq"]))
            self._json(200, self._answer(answer, payload, command_id))
            return

        if parsed.path == "/api/policy":
            code = (body.get("code") or GAME.get("player") or "EGY").upper()
            patch = body.get("policy") or {}
            answer = owner().command(command_id, lambda: do_policy(code, patch))
            if answer["result"] is None:
                self._json(404, {"error": "not found"})
                return
            tick_now, row = answer["result"]
            payload = {"ok": True, "country": row, "state": owner().submit(ensure_game)}
            if not answer["replayed"]:
                owner().submit(lambda: record_input("policy", {"code": code, "policy": patch},
                                                    tick_now, tick_now, payload["state"],
                                                    command_id, answer["accept_seq"]))
            self._json(200, self._answer(answer, payload, command_id))
            return

        if parsed.path == "/api/session/start":
            def start():
                ensure_game()
                viewport = body.get("viewport") or {}
                player = (body.get("player") or GAME.get("player") or "EGY").upper()
                seed = record_mod.scenario_identity(ROOT, WORLD_PATH, player)["seed"]
                rec = capture_mod.open_session(
                    ROOT, body.get("out") or SESSION_ROOT, label=body.get("label") or "play session",
                    player=player, viewport=viewport, world_path=WORLD_PATH,
                    user_agent=body.get("user_agent"),
                    build_fresh=lambda: build_world(load_record(), value_mod.resolve(), seed=seed))
                GAME["session"] = rec
                return {"format": record_mod.FORMAT, "parts": list(record_mod.PARTS),
                        "session_id": rec.session.data["session_id"], "dir": rec.out_dir,
                        "boundary": record_mod.BOUNDARY,
                        "start_tick": GAME["runner"].tick_no if GAME.get("runner") else 0,
                        "seed": seed,
                        "scenario_id": rec.session.data["identity"]["scenario_id"]}
            self._json(200, owner().submit(start))
            return

        if parsed.path == "/api/session/view":
            # A player action that changes no engine state: a selection, a layer, a zoom.
            # It is still a player action, so it is recorded, with affects_engine false.
            def view():
                rec = GAME.get("session")
                if not rec:
                    return None
                tick_now = GAME["runner"].tick_no if GAME.get("runner") else 0
                return rec.add_input(kind=body.get("kind") or "view",
                                     request=body.get("request") or {},
                                     tick_before=tick_now, tick_after=tick_now,
                                     state=None, payload=None, affects_engine=False,
                                     source="page",
                                     clock_epoch_ms=int(time.time() * 1000))["seq"]
            seq = owner().submit(view)
            if seq is None:
                self._json(409, {"error": "no session is running"})
            else:
                self._json(200, {"ok": True, "seq": seq})
            return

        if parsed.path == "/api/session/stage":
            def stage():
                rec = GAME.get("session")
                if not rec:
                    return None
                expected = [code for code in surface_border_codes(subsurface_codes())
                            if code in borders()]
                return rec.add_stage(name=body.get("name") or "stage",
                                     drawn=body.get("drawn") or {},
                                     expected_codes=expected,
                                     unmapped_codes=subsurface_codes(),
                                     screenshot=body.get("screenshot"),
                                     clock_epoch_ms=body.get("clock_epoch_ms"),
                                     expected_tick=body.get("expected_tick"))
            result = owner().submit(stage)
            if result is None:
                self._json(409, {"error": "no session is running"})
            else:
                self._json(200, {"ok": True, "name": result["name"], "tick": result["tick"],
                                 "match": result["match"], "why": result["why"]})
            return

        if parsed.path == "/api/session/visual":
            def visual():
                rec = GAME.get("session")
                if not rec:
                    return False
                rec.set_visual(body.get("recording") or {}, body.get("frames") or {})
                return True
            if not owner().submit(visual):
                self._json(409, {"error": "no session is running"})
            else:
                self._json(200, {"ok": True})
            return

        if parsed.path == "/api/session/stop":
            def stop():
                rec = GAME.get("session")
                if not rec:
                    return None
                if not GAME.get("store"):
                    ensure_game()
                engine = rec.finish(store=GAME["store"], world=GAME["world"],
                                    end_tick=body.get("end_tick"))
                GAME["session"] = None
                return {"ok": True, "session_id": rec.session.data["session_id"],
                        "dir": rec.out_dir, "engine": {
                            "start_tick": engine["start_tick"],
                            "end_tick": engine["end_tick"],
                            "log_rows": len(engine["tick_log"]),
                            "gaps": engine["gaps"],
                            "before": {k: engine["before"][k] for k in ("tick", "exact", "canonical")},
                            "after": {k: engine["after"][k] for k in ("tick", "exact", "canonical")}}}
            result = owner().submit(stop)
            if result is None:
                self._json(409, {"error": "no session is running"})
            else:
                self._json(200, result)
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
        owner().stop()


if __name__ == "__main__":
    main()
