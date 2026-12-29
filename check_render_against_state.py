"""PE-GOV-1 checker: the page may draw only what the engine's state says.

Reads state/state.json (written by the engine only) and render.json (what the page
says it drew) and fails, by name, on any disagreement.

Rules implemented, by number from the contract:
  2  the page computes no ownership, colour or position of its own
  3  what is not in the state is not drawn
  4  tick and world seed must match
  5  the page records what it drew
  6  every failure names the item
  7  no state file, or an empty one, is a failure, not a pass
"""
from __future__ import annotations

import json
import math
import os
import urllib.request

PALETTE = {"player": "#2F6B4F", "enemy": "#963434", "neutral": "#78808A"}
TOLERANCE_PX = 0.5
RENDER_URL = "http://127.0.0.1:8765/render.json"

NO_WRITER = ("rule 7: there is no writer for the state yet - state/state.json does not exist "
             "(tick zero refuses until the constants exist). This is a failure, not a pass.")


def _load(path, what, failures):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as exc:                                    # noqa: BLE001
        failures.append(f"{what} could not be parsed: {exc}")
        return None


def _merc_y(lat):
    lat = max(min(lat, 89.5), -89.5)
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def _project(frame, lon, lat):
    """equirect and mercator are the two defined frames; anything else is a named failure."""
    lon0, lat0, lon1, lat1 = frame["bbox"]
    w, h = frame["size"]
    pad = frame.get("pad", 0)
    if frame.get("projection") == "mercator":
        x0, x1 = lon0, lon1
        y0, y1 = _merc_y(lat1), _merc_y(lat0)
        yv = _merc_y(lat)
    else:
        x0, x1 = lon0, lon1
        y0, y1 = lat1, lat0
        yv = lat
    x = pad + (lon - x0) / (x1 - x0) * (w - 2 * pad)
    y = pad + (yv - y0) / (y1 - y0) * (h - 2 * pad)
    return x, y


def check(state_path="state/state.json", render_path="render.json", render_url=RENDER_URL):
    """Return a list of failures. An empty list means the page matches the state."""
    failures = []

    state = _load(state_path, "state", failures)
    if state is None:
        if not os.path.exists(state_path):
            failures.append(NO_WRITER)
        return failures

    for key in ("schema", "tick", "world_seed"):
        if key not in state:
            failures.append(f"state is not signed: {key} is missing (rule 4)")
    provinces = state.get("provinces") or []
    if not provinces:
        failures.append("rule 7: the state carries no provinces - an empty state is a failure, "
                        "not a page that matches it")
    if failures:
        return failures

    render = _load(render_path, "render", failures)
    if render is None and render_url:
        try:
            with urllib.request.urlopen(render_url, timeout=5) as fh:
                render = json.loads(fh.read().decode("utf-8"))
        except Exception:                                       # noqa: BLE001
            failures.append("rule 5: the page did not record what it drew - no render.json on disk "
                            f"and nothing at {render_url}")
            return failures
    if render is None:
        return failures

    if render.get("schema") != "pe.render/1":
        failures.append(f"render is not signed pe.render/1: {render.get('schema')!r} (rule 5)")
    if render.get("state_tick") != state.get("tick"):
        failures.append(f"rule 4: the page drew tick {render.get('state_tick')!r} "
                        f"but the state is tick {state.get('tick')!r}")
    if render.get("world_seed") != state.get("world_seed"):
        failures.append(f"rule 4: the page drew world seed {render.get('world_seed')!r} "
                        f"but the state is {state.get('world_seed')!r}")

    frame = render.get("frame") or {}
    if frame.get("projection") not in ("equirect", "mercator"):
        failures.append(f"rule 2: unsupported frame projection {frame.get('projection')!r} "
                        "(defined: 'equirect', 'mercator')")
        return failures
    if not frame.get("bbox") or not frame.get("size"):
        failures.append("rule 5: the render does not say which frame it drew into")
        return failures

    state_prov = {p["id"]: p for p in provinces}
    drawn_prov = {p["id"]: p for p in (render.get("provinces") or [])}
    for pid, drawn in drawn_prov.items():
        if pid not in state_prov:
            failures.append(f"rule 3: province {pid} is drawn but is not in the state")
            continue
        want = state_prov[pid].get("owner")
        if drawn.get("owner") != want:
            failures.append(f"rule 2: province {pid} is drawn as {drawn.get('owner')!r} "
                            f"but the state says {want!r}")
        expected_fill = PALETTE.get(want)
        if drawn.get("fill") and expected_fill and drawn["fill"].upper() != expected_fill.upper():
            failures.append(f"rule 6: province {pid} is filled {drawn['fill']} "
                            f"but {want} is {expected_fill}")
    for pid in state_prov:
        if pid not in drawn_prov:
            failures.append(f"rule 5: province {pid} is in the state but the page never drew it")

    for kind, key in (("unit", "units"), ("building", "buildings"), ("creature", "creatures")):
        st = {u["id"]: u for u in (state.get(key) or [])}
        dr = {u["id"]: u for u in (render.get(key) or [])}
        for uid, drawn in dr.items():
            if uid not in st:
                failures.append(f"rule 3: {kind} {uid} is drawn but is not in the state")
                continue
            if "count" in st[uid] and drawn.get("count") != st[uid]["count"]:
                failures.append(f"rule 2: {kind} {uid} is drawn with count {drawn.get('count')!r} "
                                f"but the state says {st[uid]['count']!r}")
            if "lon" in st[uid] and "lat" in st[uid]:
                ex, ey = _project(frame, st[uid]["lon"], st[uid]["lat"])
                dx = abs(float(drawn.get("x", 1e9)) - ex)
                dy = abs(float(drawn.get("y", 1e9)) - ey)
                if dx > TOLERANCE_PX or dy > TOLERANCE_PX:
                    failures.append(f"rule 2: {kind} {uid} is drawn at ({drawn.get('x')}, {drawn.get('y')}) "
                                    f"but its coordinates project to ({ex:.1f}, {ey:.1f}) - off by "
                                    f"({dx:.1f}, {dy:.1f}) px")
        for uid in st:
            if uid not in dr:
                failures.append(f"rule 5: {kind} {uid} is in the state but the page never drew it")
    return failures


def main():
    failures = check()
    if failures:
        print(f"FAIL: the page does not match the state ({len(failures)} finding(s))")
        for f in failures:
            print("  - " + f)
        raise SystemExit(1)
    print("OK: every drawn item matches the state, and every state item is drawn")
    raise SystemExit(0)


if __name__ == "__main__":
    main()
