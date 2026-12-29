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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from engine import derive as derive_mod, formulas as formula_mod, labels as label_mod, runner as runner_mod, seat as seat_mod, speech as speech_mod, store as store_mod, tick, underground as underground_mod, values as value_mod, verifier as verifier_mod, worlds as worlds_mod  # noqa: E402

WORLD_PATH = os.path.join(ROOT, "world", "dummy-world.json")
DB_PATH = os.path.join(ROOT, "world", "play.db")
SIDE_PATH = os.path.join(ROOT, "world", "play.meta.json")
PLAY_DIR = os.path.join(ROOT, "play")
ENTITIES_PATH = os.path.join(ROOT, "config", "entities.json")

LOCK = threading.Lock()
GAME = {"runner": None, "store": None, "world": None, "formulas": None, "player": None,
        "diplomacy": None, "seats": None}

# The speech layer's parameters, resolved once, like the values file. A world keeps the
# version it was created on: moving config/speech/CURRENT must not change a world in play.
SPEECH = speech_mod.resolve()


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


def save_meta():
    """The one thing the side file still holds: who is playing.

    The policy keys used to be written here, beside the world and outside the record: a
    lever that moved the world and left no trace in the snapshot or the state hash. They
    are in the state now (engine/tick.py STATE_KEYS), and every change goes through the
    verifier and into the append-only ledger, so the side file carries no world number.
    """
    meta = {"player": GAME["player"], "player_id": GAME.get("player_id")}
    with open(SIDE_PATH, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


def load_meta():
    if not os.path.exists(SIDE_PATH):
        return {}
    with open(SIDE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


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
    seats = wire_layer(st, world, record, resolved, f)
    GAME.update({"runner": run, "store": st, "world": world, "formulas": f,
                 "player": player_code, "seats": seats})
    save_meta()
    state = game_state()
    # The credential is handed out once, to the client that created the world, and stored
    # by that client. It is never served again: a route that reissues it would make the
    # identity gate decorative. Lose it and you start a new world.
    state["seat_key"] = seat_key(st, player_code)
    for row in st.seat_rows():
        if row["code"] == player_code:
            state["counterpart_id"] = row["counterpart_id"]
    return state


def wire_layer(st, world, record, resolved, formulas):
    """Every world gets its seats, its own store, and its own verifier.

    A world is the unit (the owner's correction, 30 Dec 2026): the surface world holds the
    surface seats, and the buried entity is the root of a world of its own. Each world's
    ledger is keyed by that world in the same database, so a message cannot be filed in a
    world it does not belong to. The boundary is the one hook the engine calls: the layer
    never reaches into the tick.
    """
    worlds = worlds_mod.Worlds(record, resolved["values"],
                               human_codes=[GAME.get("player") or "EGY"],
                               surface_id=st.world_id)
    GAME["worlds"] = worlds
    values = world["world"]["values"]
    layers = {}
    for world_id, seats in worlds.seats.items():
        wstore = st if world_id == st.world_id else store_mod.Store(
            DB_PATH, world_id, values["version"], values["sha256"], seed=world["world"]["seed"])
        if not wstore.seat_rows():
            player_id = GAME.get("player_id") or "player-" + seat_mod.issue_counterpart()
            GAME["player_id"] = player_id
            wstore.add_player(player_id, GAME.get("player") or "player")
            rows = {}
            for code, seat in seats.items():
                row = dict(seat.as_row(), key=seat_mod.issue_key(SPEECH["limits"]))
                if seat.human:
                    row["counterpart_id"] = seat_mod.issue_counterpart()
                    wstore.add_counterpart(row["counterpart_id"], world_id, code, player_id)
                rows[code] = row
            wstore.add_seats(rows)
        rows = wstore.seat_rows()
        seated = {row["code"]: seat_mod.Seat(row["code"], row["layer"], row["entity"],
                                             row["human"], row["muted"],
                                             world_id=world_id, root=row["root"])
                  for row in rows}
        layers[world_id] = verifier_mod.Diplomacy(wstore, world, worlds, SPEECH["limits"],
                                                  resolved["values"], formulas)
        layers[world_id].seats = seated
    for world_id, layer in layers.items():
        layer.peer_stores = {other: other_layer.store
                             for other, other_layer in layers.items() if other != world_id}
    GAME["layers"] = layers
    GAME["diplomacy"] = layers[st.world_id]
    return layers[st.world_id].seats


def seat_key(st, code):
    for row in st.seat_rows():
        if row["code"] == code:
            return row["key"]
    return None


def boundary_of(diplomacy):
    """The boundary the runner calls at the start of every tick."""
    def boundary(world, tick_no):
        diplomacy.boundary(tick_no)
    return boundary


def open_game():
    if not os.path.exists(DB_PATH) or not os.path.exists(WORLD_PATH):
        return None
    record = load_record()
    resolved = value_mod.resolve()
    world, f = build_world(record, resolved)
    st = store_mod.Store(DB_PATH, "dummy", world["world"]["values"]["version"], world["world"]["values"]["sha256"], seed=world["world"]["seed"])
    run = runner_mod.Runner(st, world)
    meta = load_meta()
    GAME.update({"runner": run, "store": st, "world": world, "formulas": f,
                 "player": meta.get("player"), "player_id": meta.get("player_id"),
                 "seats": None})
    wire_layer(st, world, record, resolved, f)
    # A policy written after the last snapshot is not in the snapshot yet. The ledger holds
    # it, so it is replayed here: the snapshot owns the values up to its tick, the ledger
    # owns the ones after it, and no fact has two owners.
    for row in GAME["diplomacy"].store.ledger_rows("policy"):
        if int(row["tick"]) >= st.last_tick():
            for c in world["countries"]:
                if c.code == row["record"]["code"]:
                    setattr(c, row["record"]["field"], row["record"]["value"])
    run.boundary = boundary_of(GAME["diplomacy"])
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
    """A seat's own levers, through the verifier: bounds from config, change in the ledger."""
    verdict = GAME["diplomacy"].apply_policy(code, patch)
    if not verdict.get("ok"):
        return verdict
    for c in GAME["world"]["countries"]:
        if c.code == code:
            verdict["country"] = country_row_fast(c)
            break
    return verdict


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
        """One response, and no cross-origin permission.

        The server answered every request with Access-Control-Allow-Origin: * before this,
        which let any page in any tab drive the game's write routes. Nothing here needs a
        cross-origin caller: the map page is served from this origin. A page elsewhere can
        still send a request; it cannot read the answer, and a write needs a seat key it
        cannot have.
        """
        data = body if isinstance(body, (bytes, bytearray)) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def do_OPTIONS(self):
        """A preflight is answered without granting another origin anything."""
        self.send_response(204)
        self.send_header("Allow", "GET,POST,OPTIONS")
        self.end_headers()

    # --- identity on the write routes ----------------------------------
    def _seat(self):
        """The seat whose key the caller presented, or (None, refusal)."""
        presented = self.headers.get("X-Seat-Key") or ""
        code = seat_mod.authenticate(GAME["store"].seat_rows(), presented)
        if code is None:
            return None, speech_mod.refusal(
                "NOT_AUTHORIZED", speech_mod.GATE_IDENTITY, "credential",
                "the key of a seat in this world",
                "no key, or a key that belongs to no seat",
                "a write route is written by a seat, and a seat proves itself with its key",
                None, GAME["world"]["world"].get("tick"))
        return code, None

    def _refuse(self, verdict):
        """A refusal keeps its closed code; only the transport status changes."""
        code = verdict.get("code")
        status = 403 if code in ("NOT_AUTHORIZED", "UNKNOWN_SEAT", "SEAT_MUTED") else (
            400 if code == "SCHEMA_INVALID" else 200)
        self._json(status, verdict)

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
        if path == "/api/speech":
            world_id = (qs.get("world") or [GAME.get("worlds").surface_id if GAME.get("worlds") else "dummy"])[0]
            with LOCK:
                ensure_game()
                layer = (GAME.get("layers") or {}).get(world_id)
                if layer is None:
                    return self._refuse(speech_mod.refusal(
                        "WRONG_WORLD", speech_mod.GATE_IDENTITY, "world",
                        "a world this server plays", world_id,
                        "every world is its own world", None, None))
                rows = layer.transcript()
                self._json(200, {"world": world_id, "count": len(rows),
                                 "chain_ok": layer.store.ledger_chain_ok(), "rows": rows})
            return
        if path == "/api/capability":
            code = (qs.get("code") or [GAME.get("player")])[0].upper()
            with LOCK:
                ensure_game()
                world_id = GAME["worlds"].world_of(code) if GAME.get("worlds") else None
                layer = (GAME.get("layers") or {}).get(world_id)
                if layer is None:
                    return self._refuse(speech_mod.refusal(
                        "UNKNOWN_SEAT", speech_mod.GATE_IDENTITY, "code",
                        "a seat in this world", code, "a code that is a seat in no world has no sheet",
                        None, None))
                self._json(200, {"code": code, "world": world_id,
                                 "lines": layer.capabilities(code)})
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
        if parsed.path == "/api/tick":
            n = int(body.get("n") or 1)
            n = max(1, min(120, n))
            with LOCK:
                ensure_game()
                seat_code, bad = self._seat()
                if bad:
                    return self._refuse(bad)
                done = GAME["runner"].run(n)
                if done == 0 and n > 0:
                    # desync recovery: reload from persisted state
                    try:
                        if GAME.get("store"):
                            GAME["store"].close()
                    except Exception:
                        pass
                    GAME["store"] = None
                    GAME["runner"] = None
                    st = open_game()
                    if st is None:
                        st = new_game(GAME.get("player") or "EGY")
                save_meta()
                state = game_state()
                state["advanced"] = done
                self._json(200, state)
            return
        if parsed.path == "/api/policy":
            with LOCK:
                ensure_game()
                seat_code, bad = self._seat()
                if bad:
                    return self._refuse(bad)
                asked = (body.get("code") or "").upper()
                if asked and asked != seat_code:
                    return self._refuse(speech_mod.refusal(
                        "NOT_AUTHORIZED", speech_mod.GATE_IDENTITY, "code", seat_code, asked,
                        "the country comes from the credential, not from the body",
                        None, GAME["world"]["world"].get("tick")))
                verdict = set_policy(seat_code, body.get("policy") or {})
                if not verdict.get("ok"):
                    return self._refuse(verdict)
                self._json(200, {"ok": True, "country": verdict["country"],
                                 "state": game_state()})
            return
        if parsed.path == "/api/speech":
            with LOCK:
                ensure_game()
                raw = body.get("speech")
                world_id = raw.get("world") if isinstance(raw, dict) else None
                tick_now = GAME["world"]["world"].get("tick")
                layer = (GAME.get("layers") or {}).get(world_id)
                if layer is None:
                    return self._refuse(speech_mod.refusal(
                        "WRONG_WORLD", speech_mod.GATE_IDENTITY, "world",
                        "a world this server plays", world_id,
                        "every world is its own world; an unknown world is not spoken into",
                        None, tick_now))
                presented = self.headers.get("X-Seat-Key") or ""
                holder_world = None
                for wid, other in GAME["layers"].items():
                    if seat_mod.authenticate(other.store.seat_rows(), presented):
                        holder_world = wid
                        break
                if holder_world is None:
                    return self._refuse(speech_mod.refusal(
                        "NOT_AUTHORIZED", speech_mod.GATE_IDENTITY, "credential",
                        "the key of a seat in some world", "no seat holds this key",
                        "a message is written by a seat, and a seat is in one world",
                        raw.get("speech_id") if isinstance(raw, dict) else None, tick_now))
                if holder_world != world_id:
                    return self._refuse(speech_mod.refusal(
                        "WRONG_WORLD", speech_mod.GATE_IDENTITY, "world", holder_world,
                        world_id,
                        "the message is filed in the world of the seat that writes it",
                        raw.get("speech_id") if isinstance(raw, dict) else None, tick_now))
                verdict = layer.send(raw, presented)
                self._refuse(verdict) if not verdict.get("ok") else self._json(200, verdict)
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
