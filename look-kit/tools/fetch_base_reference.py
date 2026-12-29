import math, os, json, subprocess
import numpy as np
from PIL import Image

W, H = 1440, 1080
CACHE = "/tmp/look/cache"
os.makedirs(CACHE, exist_ok=True)

def merc(lon, lat):
    return ((lon + 180.0) / 360.0,
            (1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0)

def inv_merc(x, y):
    return x * 360.0 - 180.0, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y))))

MAP_TOP, MAP_BOT = 86, 996

def bbox_for(lon_c, lat_c, lon_span):
    x0, _ = merc(lon_c - lon_span / 2, lat_c)
    x1, _ = merc(lon_c + lon_span / 2, lat_c)
    dx = x1 - x0
    dy = dx * (MAP_BOT - MAP_TOP) / W
    _, yc = merc(lon_c, lat_c)
    return (lon_c - lon_span / 2, inv_merc(0, yc + dy / 2)[1], lon_c + lon_span / 2, inv_merc(0, yc - dy / 2)[1])

def url(layer, date, tms, z, x, y):
    mid = f"default/{date}" if date else "default"
    return f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/{mid}/{tms}/{z}/{y}/{x}.jpg"

def fetch(layer, date, tms, z, x, y):
    p = os.path.join(CACHE, f"{layer}_{date or 'static'}_{z}_{x}_{y}.jpg")
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        return p
    subprocess.run(["curl", "-s", "-m", "30", "-o", p, url(layer, date, tms, z, x, y)], check=False)
    return p if os.path.exists(p) and os.path.getsize(p) > 1000 else None

def stitch(layer, date, tms, bbox, z):
    lon0, lat0, lon1, lat1 = bbox
    x0, y1 = merc(lon0, lat0); x1, y0 = merc(lon1, lat1)
    n = 2 ** z
    tx0, tx1 = int(x0 * n), int(x1 * n)
    ty0, ty1 = int(y0 * n), int(y1 * n)
    canvas = Image.new("RGB", ((tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256), (0, 0, 0))
    got = 0; tot = 0
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            tot += 1
            p = fetch(layer, date, tms, z, tx, ty)
            if not p:
                continue
            try:
                canvas.paste(Image.open(p).convert("RGB"), ((tx - tx0) * 256, (ty - ty0) * 256))
                got += 1
            except Exception:
                pass
    cx0 = int(round((x0 * n - tx0) * 256)); cx1 = int(round((x1 * n - tx0) * 256))
    cy0 = int(round((y0 * n - ty0) * 256)); cy1 = int(round((y1 * n - ty0) * 256))
    return canvas.crop((cx0, cy0, cx1, cy1)), (got, tot)

def median_composite(arrays):
    """per-pixel median across dates; near-black pixels (no data) are dropped."""
    st = np.stack(arrays).astype(np.int16)
    dark = st.sum(axis=3) < 45
    st = np.where(dark[..., None], np.nan, st)
    with np.errstate(all="ignore"):
        med = np.nanmedian(st, axis=0)
    med = np.nan_to_num(med, nan=0.0)
    return Image.fromarray(np.clip(med, 0, 255).astype(np.uint8))

def build(name, layer, tms, lon_c, lat_c, lon_span, z, dates):
    bbox = bbox_for(lon_c, lat_c, lon_span)
    arrs, stats = [], []
    for d in dates:
        crop, st = stitch(layer, d, tms, bbox, z)
        arrs.append(np.asarray(crop))
        stats.append({"date": d, "tiles": st, "size": crop.size})
    out = median_composite(arrs) if len(arrs) > 1 else Image.fromarray(arrs[0])
    native = out.size
    out = out.resize((W, MAP_BOT - MAP_TOP), Image.LANCZOS)
    out.save(f"/tmp/look/{name}.png")
    m_per_px = (lon_span * 111320.0 * math.cos(math.radians(lat_c))) / native[0]
    meta = {"name": name, "layer": layer, "tms": tms, "dates": dates, "bbox": [round(v, 3) for v in bbox],
            "zoom": z, "native_px": list(native), "frame_px": [W, MAP_BOT - MAP_TOP], "upscale": round(W / native[0], 3),
            "m_per_px_native": round(m_per_px, 1), "tiles": stats}
    print(json.dumps({k: v for k, v in meta.items() if k != "tiles"}))
    return meta

if __name__ == "__main__":
    metas = []
    metas.append(build("base1", "BlueMarble_NextGeneration", "GoogleMapsCompatible_Level8",
                       30.6, 26.85, 18.0, 8, [None]))
    if False: metas.append(build("base2", "MODIS_Terra_CorrectedReflectance_TrueColor", "GoogleMapsCompatible_Level9",
                       31.1, 30.2, 3.9, 9, ["2026-06-20", "2026-07-05", "2026-07-20", "2026-08-04", "2026-08-19", "2026-09-03"]))
    json.dump(metas, open("/tmp/look/base-meta.json", "w"), indent=1)
