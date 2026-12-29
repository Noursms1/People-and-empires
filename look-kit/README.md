# Look kit — the map look `play/` can consume

This is **not a page**. There is no HTML app here and nothing to open on its own. It is a set of
files `play/` can load to get the look the user picked (satellite ground, provinces coloured by
owner, units as icons), plus one spec (this file) so nobody has to ask us a question.

Everything here is public domain or drawn by us. Nothing is taken from `conflictnations.com`,
and nothing from that site is stored in these files.

## Files

| path | what it is | licence |
| --- | --- | --- |
| `base/country.png` | Egypt in frame, 1440×910, satellite ground | NASA Blue Marble Next Generation, public domain |
| `base/delta.png` | the Delta and Cairo, 1440×910, satellite ground | NASA MODIS Terra true colour (median of 6 dates), public domain |
| `base/meta.json` | bbox, projection, ground resolution, source ids, attribution strings, zoom limits | — |
| `geometry/provinces.geojson` | Egypt's 27 governorates, polygons, lon/lat | Natural Earth 1:10m admin-1, public domain |
| `geometry/centroids.json` | one label point per governorate | computed from the geometry above |
| `palette.json` | owner colours, border and label furniture | ours |
| `icons/*.svg` | armour, naval, air, stack chip, faction flag | ours, drawn for this kit |
| `preview/look-country.png`, `preview/look-delta.png` | the two renders the user was shown: this is the target look | ours |
| `tools/fetch_base_reference.py` | exactly how the two bases were fetched (layer ids, dates, zoom, bbox math) | ours |

## Coordinate systems

- **Geometry** (`provinces.geojson`, `centroids.json`): WGS84 lon/lat, `[lon, lat]`, EPSG:4326.
- **Rasters** (`base/*.png`): Web Mercator, already cropped to the bbox in `base/meta.json` and
  resampled to the frame. So the raster needs no projection maths: it is a flat image of that bbox.
- **Overlay maths**: to draw lon/lat geometry on top of a raster, use the raster's bbox and the
  Mercator formula. That is the only thing to implement:

```js
const merc = (lon, lat) => {
  const x = (lon + 180) / 360;
  const y = (1 - Math.log(Math.tan(lat * Math.PI / 180) + 1 / Math.cos(lat * Math.PI / 180)) / Math.PI) / 2;
  return [x, y];
};

// per frame, from base/meta.json
const { bbox_wgs84: [lon0, lat0, lon1, lat1], size_px: [W, H] } = meta.frames.delta;
const [x0, y0] = merc(lon0, lat1);   // north-west
const [x1, y1] = merc(lon1, lat0);   // south-east
const toPx = (lon, lat) => {
  const [x, y] = merc(lon, lat);
  return [(x - x0) / (x1 - x0) * W, (y - y0) / (y1 - y0) * H];
};
```

`tools/render_reference.py` is a working Python implementation of the same three steps
(project, fill, draw) if a reference is easier to read than this page.

## How `play/` loads it

Draw in this order, all inside one `<svg viewBox="0 0 1440 910">`:

1. **Ground** — the raster, as an image, no scaling maths:
   `<image href="base/delta.png" x="0" y="0" width="1440" height="910"/>`
2. **Owner fill** — one path per province, `fill` from `palette.json`, `fill-opacity` from the same
   entry (0.47 for a held province, 0.34 for neutral). Build the `d` attribute from
   `provinces.geojson` with `toPx`, one `M…L…Z` subpath per ring.
3. **Borders** — the same paths, `fill="none"`, `stroke="#FFFFFF"`, `stroke-width="1.2"`.
4. **Labels** — province names at `centroids.json`, 9px, white with a 1px dark halo.
5. **Units** — inline `icons/armour.svg` etc. at 24×24 inside a `stack-chip.svg` circle filled with
   the owner colour, the count in 15px white bold at the centre. Their map puts icons on the
   polygons; so do we.
6. **Flags and arrows** — `icons/flag-ours.svg` at a capital, a dashed curved arrow with an
   arrowhead for a move (ours) or an attack (theirs).

Both frames are 1440×910, so one layout works for both zoom levels; only the raster and the bbox
change. Icons should stay 24px at both levels — that is what makes a zoom read as a zoom.

## Licences and the exact attribution strings

Put these in the page (a corner line is enough; keep the strings verbatim):

- Country frame: `Imagery: NASA Blue Marble Next Generation (NASA Earth Observatory / NASA GIBS), public domain.`
- Close frame: `Imagery: NASA MODIS Terra true colour (NASA EOSDIS GIBS), public domain. Median composite of six dates, June-September 2026.`
- Geometry: `Boundaries: Natural Earth 1:10m admin-1, public domain.`

Both NASA layers are public domain: no fee, no share-alike, no permission needed, commercial use
included. Natural Earth is the same. The icons and the palette are ours.

## Real zoom: how deep this honestly goes

- The **country** frame is at about **545 m per pixel** (GIBS zoom 8). That is the finest Blue
  Marble has; zooming past it adds pixels, not detail.
- The **close** frame is at about **264 m per pixel** (GIBS zoom 9). MODIS is a 250 m instrument,
  so this is the floor for this source. The frame is 1.014× the imagery, i.e. essentially 1:1:
  the detail in `preview/look-delta.png` is real imagery, not an upscaled blur.
- To go deeper, in order of what we would reach for:
  - **Sentinel-2 L2A** — Copernicus, free and open including commercial use, attribution.
    10 m per pixel, usable to about zoom 14.
  - **Landsat 8/9 Collection 2** — USGS, public domain. 30 m per pixel, about zoom 12.
  - **OpenStreetMap vector tiles** — ODbL, attribution plus share-alike, for roads and place names
    at any zoom.
- One source was **rejected on licence**: EOX Sentinel-2 cloudless looks superb and is cloud-free,
  but its WMTS capabilities declare **CC BY-NC-SA 4.0** (non-commercial, share-alike). Checked at
  `https://tiles.maps.eox.at/wmts/1.0.0/WMTSCapabilities.xml` on 29 Dec 2026. It is not used
  anywhere in this kit.

## What is real here and what is a sample

- **Real**: the coastlines and terrain, the 27 governorate polygons and their names, the ground
  resolution and the bboxes.
- **Sample**: the owner assignment in the previews (ours / theirs / neutral), the unit positions,
  counts and the two arrows. They are there to show the look, not to be game state. The engine's
  own state should drive them.
- **Not here**: a world map. This kit is Egypt only, because Egypt is the country the engine has
  geometry for. The same pipeline works for any country Natural Earth covers; the world view needs
  a decision about the base (Sentinel-2 mosaic vs. OSM) that we have not taken.

## Drop-in for the current `play/` format

`play/` on his machine draws SVG paths in an equirectangular frame: `w=1920, h=960, pad=10`, with
`x = 10 + ((lon+180)/360) * 1900` and `y = 10 + ((90-lat)/180) * 940`, and centroids stored as
`[lat, lon]`. Two files here are already in exactly that shape, so `play/` can load them without
converting anything:

- `geometry/borders-egypt-play.json` — `{ "<governorate name>": "M…L…Z" }`, one path string per
  province, same 1920×960 space as `play/borders.json`. Note the keys are governorate names, where
  `play/borders.json` keys are ISO3 country codes: merge the two objects, they do not collide.
- `geometry/centroids-egypt-play.json` — `{ "<governorate name>": [lat, lon] }`, their order.

If `play/` would rather switch to a real projection, use `geometry/provinces.geojson` and the
Mercator maths above; the two forms describe the same 27 polygons.
