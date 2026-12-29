"""Contrast sheet: one sprite over four backgrounds at three on-screen silhouette
widths (24, 32, 40 px). Sizes are the silhouette's own width, not the PNG box:
the 96 px box is ~35% transparent, so a 24 px box is a ~15 px object."""
import json, os, random
from PIL import Image, ImageDraw, ImageFont

N, SPR, OUT, AZ = 96, "out", "out/contrast_sheet.png", 1
BGS = [("map navy  #0a1426", (10, 20, 38)),
       ("country green  #3ddc97", (61, 220, 151)),
       ("country yellow  #ffcc66", (255, 204, 102)),
       ("over map dots", None)]
SIZES = [24, 32, 40]
man = json.load(open(f"{SPR}/sprites.json"))
frac = sum(f["silhouette_wh"][0] for f in man["frames"]) / len(man["frames"]) / N

def dots_bg(w, h):
    im = Image.new("RGB", (w, h), (10, 20, 38)); d = ImageDraw.Draw(im)
    r = random.Random(7)                                  # fixed seed
    for _ in range(int(w * h / 620)):
        x, y = r.randrange(w), r.randrange(h); rad = r.choice([2, 3, 3, 4, 5])
        d.ellipse([x-rad, y-rad, x+rad, y+rad],
                  fill=r.choice([(255,107,107),(255,204,102),(61,220,151),(78,161,255)]))
    return im

def scaled(sil_px):
    im = Image.open(f"{SPR}/entity_a_{AZ:02d}.png").convert("RGBA")
    n = max(1, round(sil_px / frac))
    return im.resize((n, n), Image.LANCZOS)

def rim_stats(sil_px):
    im = scaled(sil_px); px = list(im.getdata())
    light = sum(1 for r,g,b,a in px if a > 40 and r > 200 and g > 200 and b > 185)
    dark  = sum(1 for r,g,b,a in px if a > 40 and r < 45 and g < 50 and b < 45)
    lit   = sum(1 for r,g,b,a in px if a > 40)
    return light, dark, lit

CW, CH, PAD, TOP = 236, 150, 12, 68
W = PAD + len(BGS) * (CW + PAD)
H = TOP + len(SIZES) * (CH + PAD) + 34
sheet = Image.new("RGB", (W, H), (16, 20, 28)); d = ImageDraw.Draw(sheet)
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
except Exception: font = ImageFont.load_default()

d.text((PAD, 8), "same sprite, four backgrounds, three on-screen silhouette widths",
       fill=(226, 234, 242), font=font)
for c, (name, _c) in enumerate(BGS):
    d.text((PAD + c * (CW + PAD), 30), name, fill=(150, 172, 196), font=font)

rows = []
for r, sil in enumerate(SIZES):
    y = TOP + r * (CH + PAD)
    d.text((PAD, y - 16), f"silhouette {sil} px wide", fill=(226, 234, 242), font=font)
    for c, (_name, col) in enumerate(BGS):
        x = PAD + c * (CW + PAD)
        cell = dots_bg(CW, CH) if col is None else Image.new("RGB", (CW, CH), col)
        im = scaled(sil)
        true_x = x + 10 + (sil - im.width) // 2
        cell.paste(im, (true_x - x, (CH - im.height) // 2), im)
        dd = ImageDraw.Draw(cell)                       # 40 px scale bar under true size
        dd.line([(x + 10, CH - 14), (x + 10 + sil, CH - 14) if False else (x + 10, CH - 14)],
                fill=(255, 255, 255))
        dd.line([(x + 10, CH - 16), (x + 10, CH - 12)], fill=(255, 255, 255))
        dd.line([(x + 10 + sil - 1, CH - 16), (x + 10 + sil - 1, CH - 12)], fill=(255, 255, 255))
        dd.line([(x + 10, CH - 14), (x + 10 + sil - 1, CH - 14)], fill=(255, 255, 255))
        z = im.resize((im.width * 6, im.height * 6), Image.NEAREST)
        if z.height > CH - 10:
            k = (CH - 10) / z.height; z = z.resize((int(z.width * k), CH - 10), Image.NEAREST)
        if z.width > CW // 2:
            k = (CW // 2) / z.width; z = z.resize((CW // 2, int(z.height * k)), Image.NEAREST)
        cell.paste(z, (CW - z.width - 8, (CH - z.height) // 2), z)
        sheet.paste(cell, (x, y))
        rows.append((sil, c, *rim_stats(sil)))

d.text((PAD, H - 24), "left: true size, bar = the 24/32/40 px measure.  right: same pixels at ~6x.",
       fill=(140, 158, 176), font=font)
sheet.save(OUT)
print("wrote", OUT, sheet.size, "| silhouette fraction of box %.3f" % frac)
for sil, c, light, dark, lit in rows:
    if c == 0:
        print(f"  sil={sil:>2}  lit px={lit:>4}  light-rim px={light:>3} ({100*light/lit:.1f}%)  dark-rim px={dark:>3} ({100*dark/lit:.1f}%)")
