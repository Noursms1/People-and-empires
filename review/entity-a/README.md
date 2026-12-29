# entity_a - one form, eight angle sprites (round 2)

Isolated trial for a single map creature: one `.pipe` script, eight transparent
PNG sprites, plus the measurements that decide whether it works as a map
element. Nothing here is wired into the game.

Round 1 answer was "works as an asset factory, not yet as a map element".
Round 2 changes the form, the crop, the rim, and measures the result on screen.

## What changed

| | round 1 | round 2 |
|---|---|---|
| form | domed shell body | body and head are boxes with straight edges and one 0.045 bevel |
| mean silhouette width | 69.00 px of 96 | 61.12 px of 96 |
| silhouette as a share of the box | 71.9 % | 63.7 % |
| rim | none | 1 px light inside 1 px dark, from alpha dilation |
| on-screen width at 390 px, below-surface view | 14 px at 96 map units | 42 px at 309 map units |

The cube body is the reason the box share fell: a box is narrower relative to
its height than the old domed shell was, and the two-pixel rim takes four
pixels of the crop budget. The numbers are in "Cube identity vs silhouette"
below. Nothing about this was changed silently.

## The form

`entity_a.pipe` builds every part from axis-aligned boxes, so the silhouette is
made of straight edges rather than a dome:

- `_body` `box(1.16, 0.88, 0.72, z0=0.14) | bevel(all, 0.045, segs=1)`
- two top blocks `box(0.28, 0.28, 0.22)` at x = ±0.36, y 0.22, z 0.86
- head `box(0.50, 0.40, 0.40, z0=0.20)` at y -0.60
- four legs `box(0.17, 0.17, 0.16)` at x = ±0.39, y = ±0.28
- two eyes `box(0.10, 0.03, 0.10)` at z 0.44, x = ±0.10, placed as two separate
  parts (a `mirror()` copy merges into one piece and warns)

Values: body `#98a285`, block `#b8c1a6`, head `#aab393`, leg `#7f8a70`,
eye `#14170f`. Camera `((10 sin az), (-10 cos az), 3.70)` looking at
`(0, 0, 0.42)`, fov 22, orthographic. Render 512 px, 24 spp, transparent,
`world(top=(0.62,0.72,0.85), horizon=(0.80,0.78,0.72), strength=0.55)`,
`sun(dir=(-0.40,-0.60,-1.0), strength=2.0)`.

The build reports zero warnings and every part is watertight.

## Reproduce

```
bob 7534cf796d80b7f8e25a39d527825c07d521bb35   # dist/bob-linux-x86_64
python3 render_sprites.py /path/to/bob out
```

`render_sprites.py` shells out to bob for each of the eight azimuths (0, 45,
90, ... 315), normalises scale, crops, applies the rim, and writes
`sprites.json`. Same bob binary, same script, same bytes out.

## Per-angle alpha box

96 x 96 canvas. `silhouette` is the alpha box of the part itself; `with rim` is
the alpha box after the two-pixel rim, which is what actually ships.

| file | az | silhouette | box (x0,y0,x1,y1) | with rim | sha256 (first 16) |
|---|---|---|---|---|---|
| entity_a_00.png | 0 | 58 x 56 | 22, 25, 80, 81 | 62 x 60 | see sha256.txt |
| entity_a_01.png | 45 | 62 x 56 | 13, 20, 75, 76 | 66 x 60 | |
| entity_a_02.png | 90 | 58 x 55 | 10, 23, 68, 78 | 62 x 59 | |
| entity_a_03.png | 135 | 65 x 56 | 15, 25, 80, 81 | 69 x 60 | |
| entity_a_04.png | 180 | 61 x 56 | 25, 32, 86, 88 | 65 x 60 | |
| entity_a_05.png | 225 | 64 x 55 | 17, 25, 81, 80 | 68 x 59 | |
| entity_a_06.png | 270 | 59 x 55 | 27, 23, 86, 78 | 63 x 59 | |
| entity_a_07.png | 315 | 62 x 56 | 15, 20, 77, 76 | 66 x 60 | |

Mean silhouette 61.12 x 55.5 px. Pivot (48, 88): bottom-centre of the union
silhouette of all eight angles, in image space, not a projected world point -
at this camera elevation a near leg draws lower than a far one. One crop and
one pivot for every frame, so the sprite never jumps when the angle changes.

bob's orthographic camera frames from scene bounds, so pixels per metre drifts
between angles: 257.7 to 315.5 before normalisation, 22.4 % spread. The script
renormalises against the part's known world height (0.97 m) before cropping,
which brings every frame to 57.1 px/m.

## Rim

bob has no outline, so the script adds one after the render, on the alpha
channel only:

1. dilate alpha with a fixed 3x3 max filter -> 1 px growth
2. dilate alpha with a fixed 5x5 max filter -> 2 px growth
3. ring 1 = 3x3 minus original, painted `#f6f3e8` (light, inner)
4. ring 2 = 5x5 minus 3x3, painted `#12160e` (dark, outer)
5. composite dark, then light, then the part

Integer operations, fixed kernel, fixed order, no randomness. Byte-identical
across runs; `sha256.txt` is the check.

Two tones because one does not work: a light rim alone separates on the navy
map but disappears on the country green and yellow, and a dark rim alone
vanishes on navy.

Survival when the sprite is scaled down to a 24, 32 and 40 px silhouette
(share of lit pixels that are rim):

| silhouette | light rim | dark rim |
|---|---|---|
| 24 px | 0.4 % | 5.0 % |
| 32 px | 2.2 % | 6.6 % |
| 40 px | 3.6 % | 9.7 % |

At 24 px the light rim is essentially gone and the dark rim carries the
separation. If a crisp light rim is wanted at that size, the rim has to be
applied at display size or the sprite has to ship larger than 96 px.

## Contrast sheet

`contrast_sheet.png`: the same sprite over map navy `#0a1426`, country green
`#3ddc97`, country yellow `#ffcc66`, and over map dots, at 24, 32 and 40 px
silhouette width. Left of each cell is the sprite at true size with a measure
bar, right is the same pixels at about 6x so the rim can be inspected.

## On-screen width at 390

Measured, not calculated: `review.html` draws the real map at a forced 390 x 844
box, screenshots it with and without the sprite, and the changed-pixel box is
the sprite's extent on screen. Below-surface view (map scrimmed to 62 %).

| map units | box on screen | measured silhouette |
|---|---|---|
| 96 | 19.5 px | 14 x 12 px |
| 186 | 37.8 px | 26 x 24 px |
| 247 | 50.2 px | 34 x 30 px |
| 309 | 62.8 px | 42 x 39 px |

So the 40 px target is met at **309 map units**, where the sprite box is 62.8 px
on a 390 px screen and the silhouette itself measures 42 px (the two-pixel rim
accounts for the extra 2 px). At round 1's 96 units the same measurement is
14 px, which is the number behind "not yet a map element".

Chrome headless clamps its layout viewport to about 500 px, so a
`--window-size=390` screenshot is a 500 px layout clipped to 390. The harness
forces the device box with `vw`/`vh` instead; without that the sprite measures
90 % of its box instead of 64 % and every number here is wrong.

## Cube identity vs silhouette

The cube body costs silhouette, and this is the cost:

- round 1 domed shell: mean 69.00 px of 96 (71.9 %)
- round 2 boxes: mean 61.12 px of 96 (63.7 %)
- display size for a 40 px silhouette: 274 units (round 1 form) vs 309 (round 2)

Widening the body from 1.16 to 1.34 recovered 0.13 px of mean width (61.12 to
61.25), so the crop is not body-width-limited - it is height-limited, and the
one-crop rule means the tallest angle sets the scale for all eight. A per-angle
crop would buy at most 8 % (66 px widest against 61 px mean) and would break the
single-pivot requirement, so it is not done here.

Net: the form now reads as a box from every angle, and it costs 11.4 % of the
silhouette's share of the box. The map element is still usable, at 309 units
rather than 96.

## Files

- `entity_a.pipe` - the form
- `render_sprites.py` - bob call, scale normalisation, crop, rim, manifest
- `contact_sheet.py` - eight angles at 96, 48 and 24 px
- `test_sheet.py` - the four-background, three-size contrast sheet
- `review.html` - the map harness used for the on-screen measurement
- `sprites.json` - per-angle boxes, pivot, px/m, checks
- `sha256.txt` - every file in this directory

## Not in the repo

bob itself and its runtime dependencies are not added. The script calls a bob
binary from outside the repo; the pinned commit above is what produced these
bytes.
