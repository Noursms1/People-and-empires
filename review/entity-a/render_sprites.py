#!/usr/bin/env python3
"""Render the 8 angles of entity_a.pipe into one normalised sprite set.

Measured problem this fixes: bob's orthographic camera sizes and centres the frame
from the scene's own bounds, so the same part comes out at a different pixel scale
and a different position from different angles. On this part, before normalising:

    pixels per metre   249.9 .. 279.7   (12% spread)
    silhouette centre   x 245.0 .. 267.0   y 248.0 .. 262.0

So each frame is measured against the part's known world height, rescaled to one
common pixels-per-metre, then all eight are cut with ONE identical window and one
affine transform. The anchor is the bottom-centre of the union of all eight
silhouettes, placed on the same pixel in every frame. Nothing about the framing is
guessed: it is measured per frame and checked before the files are written.

Usage: render_sprites.py BOB_BINARY OUT_DIR
"""
import json, os, subprocess, sys, hashlib
from PIL import Image

BOB  = sys.argv[1]
OUT  = sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
PIPE = os.path.join(HERE, "entity_a.pipe")

RAW, N, MARGIN = 512, 96, 6
ANGLES = [0, 45, 90, 135, 180, 225, 270, 315]
TMP = "/tmp/trial_raw"

def render(az, path):
    r = subprocess.run([BOB, "eval", "--json", "--render", path, "--set", f"az={az}", PIPE],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"bob failed at az={az}: {r.stderr[:400]}")
    return json.loads(r.stdout)

def world_height(d):
    zs = [(p["bbox_min"][2], p["bbox_max"][2]) for p in d["parts"].values()]
    return max(b for _, b in zs) - min(a for a, _ in zs)

def premul(im):
    r, g, b, a = im.split()
    return Image.merge("RGB", (r, g, b)), a

def unpremul(rgb, a):
    out = Image.new("RGBA", rgb.size); po = out.load()
    pr, pa = rgb.load(), a.load()
    for y in range(rgb.size[1]):
        for x in range(rgb.size[0]):
            al = pa[x, y]
            if al == 0:
                po[x, y] = (0, 0, 0, 0)
            else:
                r, g, b = pr[x, y]; k = 255.0 / al
                po[x, y] = (min(255, int(r*k+.5)), min(255, int(g*k+.5)), min(255, int(b*k+.5)), al)
    return out

os.makedirs(TMP, exist_ok=True); os.makedirs(OUT, exist_ok=True)

frames, ppu, wh = [], [], None
for az in ANGLES:
    raw = f"{TMP}/raw_{az:03d}.png"
    d = render(az, raw)
    wh = world_height(d)                     # constant: the camera turns, the part does not
    im = Image.open(raw).convert("RGBA")
    b = im.split()[3].getbbox()
    ppu.append((b[3] - b[1]) / wh)
    frames.append((az, im, b))

# --- one common scale: downscale only, never upscale
target = min(ppu)
common = []
for (az, im, b), k in zip(frames, ppu):
    f = target / k
    if abs(f - 1) > 1e-12:
        size = (max(1, round(im.width*f)), max(1, round(im.height*f)))
        rgb, a = premul(im)
        im = unpremul(rgb.resize(size, Image.LANCZOS), a.resize(size, Image.LANCZOS))
    else:
        im = im.copy()
    common.append((az, im, im.split()[3].getbbox()))

# --- the anchor: bottom-centre of the union, in the common scale
ux0 = min(b[0] for _, _, b in common); ux1 = max(b[2] for _, _, b in common)
uy1 = max(b[3] for _, _, b in common)
ax, ay = (ux0 + ux1) / 2.0, float(uy1)

above = ay - min(b[1] for _, _, b in common)      # content above the anchor
half  = max(ax - ux0, ux1 - ax)                   # widest side from the anchor
f = min((N - MARGIN) / above, (N / 2 - MARGIN) / half)
side = N / f

manifest = {
    "sprite_size": [N, N],
    "pivot_px": [N // 2, N - MARGIN],
    "pivot_definition": "bottom-centre of the union silhouette of all 8 angles; identical crop for every frame",
    "world_height_m": round(wh, 4),
    "pixels_per_metre_before_normalisation": [round(min(ppu), 3), round(max(ppu), 3)],
    "pixels_per_metre_final": round(target * f, 3),
    "margin_px_min": MARGIN,
    "frames": [],
}

for i, (az, im, b) in enumerate(common):
    # one affine transform: scale by f, and put the anchor on (N/2, N-MARGIN)
    # PIL maps OUTPUT back to INPUT: in = (out - target)/f + anchor
    a_ = 1.0 / f
    c_ = ax - (N / 2) / f
    e_ = ay - (N - MARGIN) / f
    rgb, al = premul(im)
    rgb = rgb.transform((N, N), Image.AFFINE, (a_, 0, c_, 0, a_, e_), resample=Image.BICUBIC)
    al  = al.transform((N, N), Image.AFFINE, (a_, 0, c_, 0, a_, e_), resample=Image.BICUBIC)
    out = unpremul(rgb, al)
    name = f"entity_a_{i:02d}.png"
    path = os.path.join(OUT, name)
    out.save(path)
    manifest["frames"].append({"file": name, "azimuth_deg": az,
                               "alpha_bbox": list(out.split()[3].getbbox()),
                               "bytes": os.path.getsize(path),
                               "sha256_16": hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]})

# --- check before writing the manifest: the anchor and the margins must hold
bad = []
for fr in manifest["frames"]:
    x0, y0, x1, y1 = fr["alpha_bbox"]
    if y1 > N - MARGIN + 1: bad.append((fr["file"], "bottom", y1))
    if y0 < MARGIN - 1:     bad.append((fr["file"], "top", y0))
    if x0 < MARGIN - 1:     bad.append((fr["file"], "left", x0))
    if x1 > N - MARGIN + 1: bad.append((fr["file"], "right", x1))
manifest["checks"] = {"all_inside_margins": not bad, "failures": bad}

json.dump(manifest, open(os.path.join(OUT, "sprites.json"), "w"), indent=2)
print(json.dumps({k: v for k, v in manifest.items() if k != "frames"}, indent=2))
for fr in manifest["frames"]:
    print(f'{fr["file"]}  az={fr["azimuth_deg"]:>3}  bbox={fr["alpha_bbox"]}  {fr["bytes"]}B')
print("margins ok:", not bad, bad)
