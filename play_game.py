"""Minimal local playable prototype on top of the existing simulation engine.

Run:
  python play_game.py
Then open http://127.0.0.1:8765
"""
from __future__ import annotations

import contextlib
import json
import os
import platform
import re
import sqlite3
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from engine import derive as derive_mod, formulas as formula_mod, labels as label_mod, runner as runner_mod, store as store_mod, tick, underground as underground_mod, values as value_mod  # noqa: E402

WORLD_PATH = os.path.join(ROOT, "world", "dummy-world.json")
DB_PATH = os.path.join(ROOT, "world", "play.db")
SIDE_PATH = os.path.join(ROOT, "world", "play.meta.json")
PLAY_DIR = os.path.join(ROOT, "play")
ENTITIES_PATH = os.path.join(ROOT, "config", "entities.json")

# The world id every save written before the new-world slice carries: the server opened
# the store once, as "dummy", and a new game replaced the file instead of adding a world.
FIRST_WORLD_ID = "dummy"
# The sidecar's shape. Before this slice it held one world's player and policies with no
# world id, because there was one world; that shape is read as the first world's entry.
META_FORMAT = 2

LOCK = threading.Lock()
GAME = {"runner": None, "world": None, "formulas": None,
        "player": None, "world_id": None}


# --- the store, one connection per request ---------------------------------
# The store is a sqlite connection, and a connection belongs to the thread that opened it
# (engine/store.py opens it plainly; that is the store's own contract). The server answers
# each request on a new thread (ThreadingHTTPServer), so a connection kept in GAME was used
# from threads that did not own it, and every step after the first raised
#     sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in
#     that same thread
# which the page saw as a 500 and the world never advanced. A request now opens its own
# store and closes it before it answers: nothing about the connection outlives the request,
# and the log row, its digest and its snapshot stay in the one transaction that
# Store.record_tick writes.
def store_for(world, world_id):
    """A store on this world, opened on the calling thread. The caller closes it."""
    values = world["world"]["values"]
    return store_mod.Store(DB_PATH, world_id, values["version"], values["sha256"],
                           seed=world["world"]["seed"])


@contextlib.contextmanager
def world_store(world=None, world_id=None):
    """The store for the open world, on the calling thread, closed when the block ends."""
    store = store_for(world or GAME["world"], world_id or GAME.get("world_id"))
    try:
        yield store
    finally:
        store.close()


class Game:
    """The open world, driven one request at a time.

    `run` opens the store on the calling thread, continues from the last snapshot, records
    each step, and closes the store again, so no connection is shared between threads.
    `tick_no` is the last step this process has recorded or loaded.
    """

    def __init__(self, world, world_id):
        self.world = world
        self.world_id = world_id
        with world_store(world, world_id) as store:
            self.tick_no = store.last_tick()

    def run(self, count):
        with world_store(self.world, self.world_id) as store:
            runner = runner_mod.Runner(store, self.world)   # continues from the last snapshot
            done = runner.run(count)
            self.tick_no = runner.tick_no
            return done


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
    f = formula_mod.coefficients(resolved["values"])
    codes = [c["code"] for c in record["countries"]]
    full = set(codes[: resolved["values"]["world"]["full_seats"]])
    world = tick.build_world(record, full, f, seed=seed)
    return world, f


def world_ids():
    """The worlds this file holds, oldest first. Empty when there is no file yet."""
    if not os.path.exists(DB_PATH):
        return []
    db = sqlite3.connect(DB_PATH)
    try:
        rows = db.execute("SELECT world_id FROM worlds ORDER BY created_at, rowid").fetchall()
    except sqlite3.DatabaseError:      # no schema yet: an empty file is no world
        return []
    finally:
        db.close()
    return [row[0] for row in rows]


def taken_world_ids():
    """Every id that already means a world: the file's rows and the sidecar's entries.

    An id the sidecar remembers and the file has no rows for is not a free id. It is the
    record of a world whose rows are gone, and a new world that took it would replace that
    record's player and policies without saying so. So the id stays taken, and the entry
    stays exactly as it is.
    """
    taken = set(world_ids())
    taken.update((load_meta().get("worlds") or {}).keys())
    return taken


def fresh_world_id():
    """An id no world has used: not in the file, not in the sidecar: "dummy", "dummy-2"...

    A new world takes an id of its own instead of the old world's, so the store keeps
    the old world's rows: its registry row, its tick log and its snapshots are keyed by
    (world_id, ...) and nothing has to be moved or removed to make room.
    """
    taken = taken_world_ids()
    if FIRST_WORLD_ID not in taken:
        return FIRST_WORLD_ID
    n = 2
    while "%s-%d" % (FIRST_WORLD_ID, n) in taken:
        n += 1
    return "%s-%d" % (FIRST_WORLD_ID, n)


def save_meta():
    """Record the open world's player and policies, and leave every other world's alone."""
    world_id = GAME.get("world_id")
    if not world_id:
        return
    meta = load_meta()
    entry = {"player": GAME["player"], "policies": {}}
    if GAME["world"]:
        for c in GAME["world"]["countries"]:
            entry["policies"][c.code] = {
                "tax": c.tax,
                "mil_share": c.mil_share,
                "service_pct": c.service_pct,
            }
    meta["format"] = META_FORMAT
    meta["current"] = world_id
    meta.setdefault("worlds", {})[world_id] = entry
    with open(SIDE_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def load_meta():
    """The sidecar: one entry per world, and which world the player is in."""
    if not os.path.exists(SIDE_PATH):
        return {"format": META_FORMAT, "current": None, "worlds": {}}
    with open(SIDE_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)
    if isinstance(meta.get("worlds"), dict):
        return meta
    # The one-world shape: it is the first world's entry, that being the only id the
    # server ever wrote, so an old save keeps its player and its policy values.
    return {
        "format": META_FORMAT,
        "current": FIRST_WORLD_ID,
        "worlds": {FIRST_WORLD_ID: {"player": meta.get("player"),
                                    "policies": meta.get("policies") or {}}},
    }


def world_meta(meta, world_id):
    """One world's entry in the sidecar, or an empty one for a world it does not name."""
    return (meta.get("worlds") or {}).get(world_id) or {}


def apply_policies(entry):
    policies = (entry or {}).get("policies", {})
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
    """Start a world beside the worlds the file already holds.

    Nothing is removed. The new world gets an id of its own, so the old world keeps its
    registry row, its tick log, its snapshots and the message log the store carries (the
    speech ledger lives in the same file); the sidecar gains the new world's entry and
    points at it, and every older entry stays as it was. A new world is not a licence to
    delete a played one: the game's own premise is a world that does not end.
    """
    record = load_record()
    resolved = value_mod.resolve()
    world, f = build_world(record, resolved)
    if os.path.dirname(DB_PATH):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    world_id = fresh_world_id()
    GAME.update({"world": world, "formulas": f, "player": player_code, "world_id": world_id})
    GAME["runner"] = Game(world, world_id)      # writes the world's row, then closes
    save_meta()
    return game_state()


def open_game(world_id=None):
    """Open a world from the file: the one named, else the one the player is in."""
    if not os.path.exists(DB_PATH) or not os.path.exists(WORLD_PATH):
        return None
    record = load_record()
    resolved = value_mod.resolve()
    world, f = build_world(record, resolved)
    meta = load_meta()
    world_id = world_id or meta.get("current") or FIRST_WORLD_ID
    entry = world_meta(meta, world_id)
    GAME.update({"world": world, "formulas": f, "player": entry.get("player"),
                 "world_id": world_id})
    GAME["runner"] = Game(world, world_id)
    apply_policies(entry)
    return game_state()


def worlds_state():
    """Every world the file holds, with the one that is open marked."""
    ensure_game()
    meta = load_meta()
    db = sqlite3.connect(DB_PATH)
    try:
        rows = db.execute(
            "SELECT w.world_id, w.created_at, "
            "(SELECT MAX(tick_no) FROM snapshots s WHERE s.world_id = w.world_id) "
            "FROM worlds w ORDER BY w.created_at, w.rowid").fetchall()
    finally:
        db.close()
    worlds = []
    for world_id, created_at, last_tick in rows:
        worlds.append({
            "world_id": world_id,
            "created_at": created_at,
            "last_tick": last_tick or 0,
            "player": world_meta(meta, world_id).get("player"),
            "current": world_id == GAME.get("world_id"),
        })
    return {"current": GAME.get("world_id"), "worlds": worlds}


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


def game_state(store=None):
    """The state the page reads, computed from the open world.

    A caller inside a request passes the store that request owns; a caller with no
    request (a test, a restart) gets a session of its own on its own thread.
    """
    if store is None:
        with world_store() as session:
            return game_state(session)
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
    if store is not None and player:
        try:
            rows = store.db.execute(
                "SELECT tick_no, state FROM snapshots WHERE world_id = ? ORDER BY tick_no DESC LIMIT 24",
                (store.world_id,)).fetchall()
            for tick_no, blob in reversed(rows):
                st = json.loads(blob)
                cs = st.get("countries", {}).get(player)
                if cs:
                    history.append({"tick": tick_no, "sat": cs.get("sat"), "gdp": cs.get("gdp"), "pop": cs.get("pop"), "debt": cs.get("debt"), "legit": cs.get("legit"), "stab": cs.get("stab")})
        except Exception:
            history = []
    return {
        "tick": run.tick_no if run is not None else store.last_tick(),
        "world_id": GAME.get("world_id"),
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


PANEL_TAG = b'<script src="/panel.js"></script>'
MAP_TAG = b'<script src="/map.js"></script>'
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
        return html.replace(b"</body>", PANEL_TAG + MAP_TAG + b"</body>", 1), True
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
            with LOCK:
                self._json(200, ensure_game())
            return
        if path == "/api/country":
            code = (qs.get("code") or [GAME.get("player")])[0]
            with LOCK:
                ensure_game()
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
        if path == "/api/layers":
            with LOCK:
                self._json(200, layers_state())
            return
        if path == "/api/underground":
            with LOCK:
                self._json(200, underground_public())
            return
        if path == "/api/worlds":
            with LOCK:
                self._json(200, worlds_state())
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
        if parsed.path == "/api/open":
            world_id = str(body.get("world") or "").strip()
            with LOCK:
                if world_id not in world_ids():
                    self._json(404, {"error": "no such world", "world": world_id})
                    return
                self._json(200, open_game(world_id))
            return
        if parsed.path == "/api/tick":
            n = int(body.get("n") or 1)
            n = max(1, min(120, n))
            with LOCK:
                ensure_game()
                done = GAME["runner"].run(n)
                if done == 0 and n > 0:
                    # desync recovery: reload the world from what the store holds
                    state = open_game(GAME.get("world_id"))
                    if state is None:
                        state = new_game(GAME.get("player") or "EGY")
                save_meta()
                state = game_state()
                state["advanced"] = done
                self._json(200, state)
            return
        if parsed.path == "/api/policy":
            code = (body.get("code") or GAME.get("player") or "EGY").upper()
            with LOCK:
                ensure_game()
                row = set_policy(code, body.get("policy") or {})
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


if __name__ == "__main__":
    main()
