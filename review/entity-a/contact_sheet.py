#!/usr/bin/env python3
"""Build the review contact sheet from the rendered sprite set.

Three rows of evidence on the game map's own background colour (#0a1426):
  row 1  the eight sprites at native 96 px, canvas outline and pivot marked
  row 2  the same eight at 48 px
  row 3  the same eight at 24 px
Rows 2 and 3 are there because the only question that matters for these is
whether the form still reads when it is small on the map.

Usage: contact_sheet.py SPRITE_DIR OUT_PNG
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

SRC, OUTP = sys.argv[1], sys.argv[2]
BG   = (10, 20, 38)          # #0a1426, play/index.html
INK  = (150, 180, 210)
DIM  = (70, 90, 115)
GRID = (26, 40, 62)
PIV  = (255, 190, 90)

man = json.load(open(os.path.join(SRC, "sprites.json")))
frames = man["frames"]
N = man["sprite_size"][0]
px, py = man["pivot_px"]

_FONTS = {}
def font(sz):
    if sz in _FONTS: return _FONTS[sz]
    f = None
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"):
        if os.path.exists(p):
            try: f = ImageFont.truetype(p, sz); break
            except Exception: pass
    if f is None:
        try: f = ImageFont.load_default(size=sz)
        except TypeError: f = ImageFont.load_default()
    _FONTS[sz] = f
    return f

CELL, PAD = N, 22
COLS = 4
ROWS = 2
W = COLS * (CELL + PAD) + PAD
H = 74 + ROWS * (CELL + PAD + 18) + 3 * (40 + PAD) + 60
img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.text((PAD, 16), "entity_a  8 angles  transparent PNG  %dx%d  pivot (%d,%d)" % (N, N, px, py), font=font(15), fill=INK)
d.text((PAD, 40), "bob %s  |  %.1f px per metre  |  one crop for all frames" % (
        man.get("bob_revision", "pinned"), man["pixels_per_metre_final"]), font=font(11), fill=DIM)

# row 1: native size, canvas outline + pivot
y0 = 74
for i, fr in enumerate(frames):
    cx = PAD + (i % COLS) * (CELL + PAD)
    cy = y0 + (i // COLS) * (CELL + PAD + 18)
    sp = Image.open(os.path.join(SRC, fr["file"])).convert("RGBA")
    d.rectangle([cx, cy, cx + CELL - 1, cy + CELL - 1], outline=GRID)
    img.paste(sp, (cx, cy), sp)
    d.line([cx + px - 3, cy + py, cx + px + 3, cy + py], fill=PIV)
    d.line([cx + px, cy + py - 3, cx + px, cy + py + 3], fill=PIV)
    d.text((cx + 2, cy + CELL + 3), "%d deg" % fr["azimuth_deg"], font=font(11), fill=INK)

# rows 2 and 3: 48 px and 24 px
y = y0 + ROWS * (CELL + PAD + 18) + 8
for size, label in ((48, "at 48 px"), (24, "at 24 px")):
    d.text((PAD, y), label, font=font(11), fill=DIM)
    for i, fr in enumerate(frames):
        cx = PAD + i * ((W - 2 * PAD) // 8) + (((W - 2 * PAD) // 8) - size) // 2
        cy = y + 16
        sp = Image.open(os.path.join(SRC, fr["file"])).convert("RGBA").resize((size, size), Image.LANCZOS)
        img.paste(sp, (cx, cy), sp)
    y += 16 + CELL - 8 + PAD

img.save(OUTP)
print("wrote", OUTP, img.size)
