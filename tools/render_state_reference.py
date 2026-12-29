"""Reference renderer: reads state/state.json, draws it, and records what it drew (render.json).

This is the kit's reference implementation of PE-GOV-1, not a page for the game. It draws only
what the state contains: no ownership, colour or position is computed outside the declared
projection and palette.
"""
from __future__ import annotations

import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont


HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "look-kit")
if not os.path.isdir(KIT):
    KIT = "/downloads/look-kit"
STATE = os.path.join(HERE, "..", "state", "state.json")
OUT_PNG = os.path.join(HERE, "..", "state-demo.png")
OUT_JSON = os.path.join(HERE, "..", "render.json")

S = 2
W, H = 1440, 910
BANNER_H = 54
MAP_H = H
FRAME = {"bbox": [21.6, 21.667, 39.6, 31.806], "size": [W, H], "pad": 0, "projection": "mercator"}
PALETTE = {"player": "#2F6B4F", "enemy": "#963434", "neutral": "#78808A"}
ALPHA = {"player": 0.47, "enemy": 0.47, "neutral": 0.34}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def merc_y(lat):
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def _inv_merc(my):
    return math.degrees(2 * math.atan(math.exp(my)) - math.pi / 2)


def _frame():
    """The banner sits over the bottom of the frame; the map keeps the whole bbox."""
    return list(FRAME["bbox"])


def project(lon, lat):
    lon0, lat0, lon1, lat1 = _frame()
    x = (lon - lon0) / (lon1 - lon0) * W
    y = (merc_y(lat1) - merc_y(lat)) / (merc_y(lat1) - merc_y(lat0)) * MAP_H
    return x, y


def rgb(hexs):
    hexs = hexs.lstrip("#")
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


def ar(text):
    """DejaVu + PIL already join and order Arabic correctly; reshaping here made it worse."""
    return text


def main():
    state = json.load(open(STATE, encoding="utf-8"))
    geo = json.load(open(os.path.join(KIT, "geometry", "provinces.geojson"), encoding="utf-8"))
    rings = {}
    for f in geo["features"]:
        g = f["geometry"]
        rings[f["properties"]["name"]] = ([g["coordinates"][0]] if g["type"] == "Polygon"
                                          else [p[0] for p in g["coordinates"]])

    img = Image.open(os.path.join(KIT, "base", "country.png")).convert("RGB").resize((W * S, H * S), Image.LANCZOS)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    drawn_prov = []
    for p in state["provinces"]:
        fill = PALETTE[p["owner"]]
        for ring in rings.get(p["name"], []):
            pts = [(x * S, y * S) for x, y in (project(lon, lat) for lon, lat in ring)]
            if len(pts) > 2:
                od.polygon(pts, fill=rgb(fill) + (int(255 * ALPHA[p["owner"]]),))
        drawn_prov.append({"id": p["id"], "owner": p["owner"], "fill": fill})
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    d = ImageDraw.Draw(img)

    for p in state["provinces"]:
        for ring in rings.get(p["name"], []):
            pts = [(x * S, y * S) for x, y in (project(lon, lat) for lon, lat in ring)]
            if len(pts) > 2:
                d.line(pts + [pts[0]], fill=(255, 255, 255), width=S, joint="curve")

    f_name = ImageFont.truetype(FONT, 9 * S)
    boxes = []
    unit_pts = [project(u["lon"], u["lat"]) for u in state["units"]]
    for p in state["provinces"]:
        x, y = project(p["lon"], p["lat"])
        if any(math.hypot(x - ux, y - uy) < 40 for ux, uy in unit_pts):
            continue
        tw = d.textlength(p["name"], font=f_name) / S
        box = (x - tw / 2 - 2, y - 5, x + tw / 2 + 2, y + 8)
        if any(not (box[2] < b[0] or box[0] > b[2] or box[3] < b[1] or box[1] > b[3]) for b in boxes):
            continue
        boxes.append(box)
        d.text((x * S - tw * S / 2, y * S - 4 * S), p["name"], font=f_name, fill=(255, 255, 255))

    r = 15 * S
    f_cnt = ImageFont.truetype(FONT_B, 14 * S)
    drawn_units, drawn_buildings, drawn_creatures = [], [], []
    for u in state["units"]:
        x, y = project(u["lon"], u["lat"])
        col = rgb(PALETTE[u["owner"]])
        d.ellipse([x * S - r, y * S - r, x * S + r, y * S + r], fill=col, outline=(255, 255, 255), width=2 * S)
        if u["kind"] == "naval":
            d.polygon([(x * S - r * 0.7, y * S + 2 * S), (x * S + r * 0.7, y * S + 2 * S), (x * S + r * 0.4, y * S + r * 0.5),
                       (x * S - r * 0.4, y * S + r * 0.5)], fill=(255, 255, 255))
        elif u["kind"] == "air":
            d.polygon([(x * S, y * S - r * 0.7), (x * S + r * 0.2, y * S), (x * S + r * 0.75, y * S + r * 0.3),
                       (x * S + r * 0.15, y * S + r * 0.25), (x * S, y * S + r * 0.65),
                       (x * S - r * 0.15, y * S + r * 0.25), (x * S - r * 0.75, y * S + r * 0.3),
                       (x * S - r * 0.2, y * S)], fill=(255, 255, 255))
        else:
            d.rounded_rectangle([x * S - r * 0.6, y * S - r * 0.25, x * S + r * 0.6, y * S + r * 0.3],
                                radius=r * 0.15, fill=(255, 255, 255))
        if "count" in u:
            txt = str(u["count"]); tw = d.textlength(txt, font=f_cnt)
            tx, ty = x * S - tw / 2, y * S + r + 2 * S
            for dx, dy in ((-S, 0), (S, 0), (0, -S), (0, S)):   # dark halo, so the count reads on any ground
                d.text((tx + dx, ty + dy), txt, font=f_cnt, fill=(25, 22, 18))
            d.text((tx, ty), txt, font=f_cnt, fill=(255, 255, 255))
        drawn_units.append({"id": u["id"], "kind": u["kind"], "x": round(x, 1), "y": round(y, 1),
                            **({"count": u["count"]} if "count" in u else {})})
    for b in state.get("buildings", []):
        x, y = project(b["lon"], b["lat"]); s = 11 * S
        d.polygon([(x * S - s, y * S + s), (x * S - s, y * S - s / 2), (x * S, y * S - s),
                   (x * S + s, y * S - s / 2), (x * S + s, y * S + s)], fill=rgb(PALETTE["player"]), outline=(255, 255, 255))
        drawn_buildings.append({"id": b["id"], "kind": b["kind"], "x": round(x, 1), "y": round(y, 1)})
    for c in state.get("creatures", []):
        x, y = project(c["lon"], c["lat"]); s = 11 * S
        d.polygon([(x * S, y * S - s), (x * S + s, y * S), (x * S, y * S + s), (x * S - s, y * S)],
                  fill=(108, 76, 138), outline=(255, 255, 255))
        drawn_creatures.append({"id": c["id"], "kind": c["kind"], "x": round(x, 1), "y": round(y, 1)})

    # the banner is drawn only because the state carries it
    banner = state.get("banner") or {}
    if banner.get("show"):
        top = (H - BANNER_H) * S
        d.rectangle([0, top, W * S, H * S], fill=(255, 244, 214))
        d.line([0, top, W * S, top], fill=(196, 150, 40), width=2 * S)
        f_b = ImageFont.truetype(FONT_B, 16 * S)
        f_tag = ImageFont.truetype(FONT_B, 13 * S)
        d.text((18 * S, top + 16 * S), "DEMO", font=f_tag, fill=(150, 90, 20))
        d.text((92 * S, top + 12 * S), ar(banner["text"]), font=f_b, fill=(92, 58, 10))

    img.resize((W, H), Image.LANCZOS).save(OUT_PNG)
    render = {
        "schema": "pe.render/1",
        "state_tick": state["tick"],
        "world_seed": state["world_seed"],
        "frame": {"bbox": [round(v, 4) for v in _frame()], "size": [W, H], "pad": 0,
                  "projection": "mercator"},
        "provinces": drawn_prov,
        "units": drawn_units,
        "buildings": drawn_buildings,
        "creatures": drawn_creatures,
        "banner_drawn": bool(banner.get("show")),
        "drawn_by": "tools/render_state_reference.py (reference implementation of PE-GOV-1)",
    }
    json.dump(render, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"png": OUT_PNG, "render": OUT_JSON, "provinces": len(drawn_prov),
                      "units": len(drawn_units), "banner": render["banner_drawn"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
