"""Engine-side map renderer (PE-GOV-1, rule 10: the page does not draw).

Takes state/state.json and returns one standalone SVG: base image, province paths filled by
owner, borders, unit tokens, labels, and the demo banner when provenance is 'demo'.

Fixed pixel sizes live here, once. Nothing in this file is scaled by zoom:
    TOKEN_PX 28   the unit token, diameter
    TOKEN_FONT_PX 11   the count inside it
    BORDER_PX 1   a province border
    LABEL_PX 9    a province name
    BANNER_PX 44  the demo strip

Projection: the look kit's frame, mercator, bbox and size from look-kit/base/meta.json.
Usage:
    python3 tools/render_map_svg.py state.json out.svg [--base ...] [--geometry ...] [--no-embed]
"""
from __future__ import annotations

import base64
import io
import json
import math
import os
import sys

# ---- fixed sizes, said once ----
TOKEN_PX = 28
TOKEN_FONT_PX = 11
BORDER_PX = 1
LABEL_PX = 9
BANNER_PX = 44
LABEL_HALO_PX = 2

FRAME = {"bbox": [21.6, 21.667, 39.6, 31.806], "size": [1440, 910], "projection": "mercator"}
PALETTE = {"player": "#2F6B4F", "enemy": "#963434", "neutral": "#78808A"}
FILL_OPACITY = {"player": 0.47, "enemy": 0.47, "neutral": 0.34}
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "look-kit")


def merc_y(lat):
    lat = max(min(lat, 89.5), -89.5)
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def project(lon, lat):
    lon0, lat0, lon1, lat1 = FRAME["bbox"]
    w, h = FRAME["size"]
    x = (lon - lon0) / (lon1 - lon0) * w
    y = (merc_y(lat1) - merc_y(lat)) / (merc_y(lat1) - merc_y(lat0)) * h
    return x, y


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _ring_area(rings):
    """Planar area of the largest ring, only used to order labels."""
    if not rings:
        return 0.0
    ring = max(rings, key=len)
    a = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        a += x1 * y2 - x2 * y1
    return abs(a) / 2


def load_geometry(path):
    gj = json.load(open(path, encoding="utf-8"))
    out = {}
    for f in gj["features"]:
        g = f["geometry"]
        rings = [g["coordinates"][0]] if g["type"] == "Polygon" else [p[0] for p in g["coordinates"]]
        out[f["properties"]["name"]] = rings
    return out


def embed_image(path, quality=82):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def icon(kind, cx, cy, r, colour):
    """Our own glyphs, drawn as paths. Fixed size: r is TOKEN_PX / 2, never zoomed."""
    if kind == "naval":
        return (f'<path d="M{cx - r * 0.62:.1f},{cy + r * 0.05:.1f} L{cx + r * 0.62:.1f},{cy + r * 0.05:.1f} '
                f'L{cx + r * 0.34:.1f},{cy + r * 0.46:.1f} L{cx - r * 0.34:.1f},{cy + r * 0.46:.1f} Z" fill="#fff"/>')
    if kind == "air":
        return (f'<path d="M{cx:.1f},{cy - r * 0.55:.1f} L{cx + r * 0.18:.1f},{cy - r * 0.02:.1f} '
                f'L{cx + r * 0.62:.1f},{cy + r * 0.22:.1f} L{cx + r * 0.14:.1f},{cy + r * 0.20:.1f} '
                f'L{cx:.1f},{cy + r * 0.50:.1f} L{cx - r * 0.14:.1f},{cy + r * 0.20:.1f} '
                f'L{cx - r * 0.62:.1f},{cy + r * 0.22:.1f} L{cx - r * 0.18:.1f},{cy - r * 0.02:.1f} Z" fill="#fff"/>')
    return (f'<rect x="{cx - r * 0.46:.1f}" y="{cy - r * 0.20:.1f}" width="{r * 0.92:.1f}" height="{r * 0.40:.1f}" '
            f'rx="{r * 0.12:.1f}" fill="#fff"/>')


def render(state, geometry, base_href=None):
    w, h = FRAME["size"]
    parts = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'data-schema="pe.map/1" data-provenance="{esc(state.get("provenance", "unknown"))}" '
        f'data-tick="{esc(state.get("tick"))}" data-world-seed="{esc(state.get("world_seed"))}" '
        f'data-rendered-by="engine:tools/render_map_svg.py">')
    parts.append(
        "<style>"
        f".province{{stroke:#fff;stroke-width:{BORDER_PX}px;stroke-linejoin:round}}"
        f".province-label{{font:bold {LABEL_PX}px 'DejaVu Sans',sans-serif;fill:#fff;"
        f"paint-order:stroke;stroke:rgba(20,18,16,.75);stroke-width:{LABEL_HALO_PX}px}}"
        f".token-count{{font:bold {TOKEN_FONT_PX}px 'DejaVu Sans',sans-serif;fill:#fff;"
        f"paint-order:stroke;stroke:rgba(20,18,16,.8);stroke-width:2px}}"
        f".banner{{font:bold 15px 'DejaVu Sans',sans-serif;fill:#5c3a0a}}"
        ".banner-tag{font:bold 12px 'DejaVu Sans',sans-serif;fill:#966414}"
        "</style>")
    if base_href:
        parts.append(f'<image x="0" y="0" width="{w}" height="{h}" preserveAspectRatio="none" '
                     f'xlink:href="{base_href}" href="{base_href}"/>')
    else:
        parts.append(f'<rect x="0" y="0" width="{w}" height="{h}" fill="#0d1b2a"/>')

    parts.append('<g id="provinces">')
    for p in state["provinces"]:
        d = []
        for ring in geometry.get(p["name"], []):
            pts = [project(lon, lat) for lon, lat in ring]
            if len(pts) < 3:
                continue
            d.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
        if not d:
            continue
        colour = PALETTE[p["owner"]]
        parts.append(f'<path class="province" id="prov-{esc(p["id"])}" data-province="{esc(p["id"])}" '
                     f'data-owner="{esc(p["owner"])}" fill="{colour}" '
                     f'fill-opacity="{FILL_OPACITY[p["owner"]]}" d="{"".join(d)}"/>')
    parts.append("</g>")

    # labels: largest province first, and a label is dropped rather than drawn on top of another
    # label or on top of a unit token. A dropped label is reported, never silently moved.
    parts.append('<g id="labels">')
    token_pts = [project(u["lon"], u["lat"]) for u in state["units"]]
    token_pts += [project(b["lon"], b["lat"]) for b in state.get("buildings", [])]
    placed, dropped = [], []
    order = sorted(state["provinces"], key=lambda p: -_ring_area(geometry.get(p["name"], [])))
    # a label first tries its centroid, then a few short hops around it, before it is dropped.
    # every candidate is checked against the labels already placed and against the unit tokens.
    hops = [(0, 0), (0, -13), (0, 13), (-16, 0), (16, 0), (0, -26), (0, 26), (-22, -13), (22, 13)]
    for p in order:
        cx, cy = project(p["lon"], p["lat"])
        half = 0.29 * LABEL_PX * len(p["name"])
        pick = None
        for dx, dy in hops:
            x, y = cx + dx, cy + dy
            box = (x - half - 2, y - LABEL_PX - 2, x + half + 2, y + 3 + 2)
            if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in placed):
                continue
            if any(math.hypot(x - tx, y - ty) < TOKEN_PX for tx, ty in token_pts):
                continue
            pick = (x, y, box)
            break
        if pick is None:
            dropped.append(p["id"])
            continue
        x, y, box = pick
        placed.append(box)
        parts.append(f'<text class="province-label" data-label="{esc(p["id"])}" x="{x:.1f}" y="{y:.1f}" '
                     f'text-anchor="middle">{esc(p["name"])}</text>')
    parts.append("</g>")
    parts.append(f'<g id="label-report" data-placed="{len(placed)}" '
                 f'data-dropped="{esc(",".join(dropped))}" display="none"/>')

    r = TOKEN_PX / 2
    parts.append('<g id="units">')
    for u in state["units"]:
        x, y = project(u["lon"], u["lat"])
        colour = PALETTE[u["owner"]]
        parts.append(f'<g class="unit" data-unit="{esc(u["id"])}" data-kind="{esc(u["kind"])}" '
                     f'data-owner="{esc(u["owner"])}" transform="translate(0,0)">')
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{colour}" stroke="#fff" stroke-width="2"/>')
        parts.append(icon(u["kind"], x, y, r, colour))
        if "count" in u:
            parts.append(f'<text class="token-count" x="{x:.1f}" y="{y + r + TOKEN_FONT_PX + 1:.1f}" '
                         f'text-anchor="middle">{esc(u["count"])}</text>')
        parts.append("</g>")
    for b in state.get("buildings", []):
        x, y = project(b["lon"], b["lat"])
        parts.append(f'<g class="building" data-building="{esc(b["id"])}">'
                     f'<rect x="{x - r * 0.7:.1f}" y="{y - r * 0.7:.1f}" width="{r * 1.4:.1f}" '
                     f'height="{r * 1.4:.1f}" fill="{PALETTE[b["owner"]]}" stroke="#fff" stroke-width="2"/></g>')
    for c in state.get("creatures", []):
        x, y = project(c["lon"], c["lat"])
        parts.append(f'<g class="creature" data-creature="{esc(c["id"])}">'
                     f'<path d="M{x:.1f},{y - r:.1f} L{x + r:.1f},{y:.1f} L{x:.1f},{y + r:.1f} '
                     f'L{x - r:.1f},{y:.1f} Z" fill="#6c4c8a" stroke="#fff" stroke-width="2"/></g>')
    parts.append("</g>")

    banner = state.get("banner") or {}
    if banner.get("show"):
        top = h - BANNER_PX
        parts.append(f'<g id="banner" data-banner="1"><rect x="0" y="{top}" width="{w}" height="{BANNER_PX}" '
                     f'fill="#fff4d6"/><rect x="0" y="{top}" width="{w}" height="2" fill="#c49628"/>'
                     f'<text class="banner-tag" x="16" y="{top + 27}">DEMO</text>'
                     f'<text class="banner" x="74" y="{top + 28}">{esc(banner.get("text", ""))}</text></g>')
    parts.append("</svg>")
    return "\n".join(parts)


def main(argv):
    state_path = argv[1] if len(argv) > 1 else "state/state.json"
    out_path = argv[2] if len(argv) > 2 else "map.svg"
    kit = KIT if os.path.isdir(KIT) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "look-kit")
    base_path = os.path.join(kit, "base", "country.png")
    geo_path = os.path.join(kit, "geometry", "provinces.geojson")
    embed = "--no-embed" not in argv
    for i, a in enumerate(argv):
        if a == "--base" and i + 1 < len(argv):
            base_path = argv[i + 1]
        if a == "--geometry" and i + 1 < len(argv):
            geo_path = argv[i + 1]
    state = json.load(open(state_path, encoding="utf-8"))
    geometry = load_geometry(geo_path)
    href = embed_image(base_path) if (embed and os.path.exists(base_path)) else (
        os.path.relpath(base_path, os.path.dirname(os.path.abspath(out_path))) if os.path.exists(base_path) else None)
    svg = render(state, geometry, href)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    open(out_path, "w", encoding="utf-8").write(svg)
    print(json.dumps({"svg": out_path, "bytes": len(svg.encode("utf-8")),
                      "provinces": len(state["provinces"]), "units": len(state["units"]),
                      "embedded_base": bool(embed and href and href.startswith("data:"))}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv)
