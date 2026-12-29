# تحت السطح — the buried entity

> «اللي اتدفن ما ماتش». The entity was removed by decree and buried under three display
> depths (−1، −2، −3), not defeated in a war. Its counterpart on the surface is `PSE`.

## Catalogue and declaration

- `data/catalogue.csv` carries one column `entity`: 194 `state` rows + 1 `subsurface` row
  (`ISR`), still 195 rows. `engine/importer.py` reads the split and checks it against the
  values file, so `GOLDEN`, `CANONICAL_GOLDEN` and every engine digest stay pinned.
- `config/entities.json` declares the split, the counterpart, the display depths and the
  three answers by depth («فاكرين» / «مش لوحدنا» / «طالعين»). The counts in it are the counts
  in `config/values/<version>.json`; a test keeps the two files saying the same thing.
- The declaration's words are an **answer key on the server**. `play_game.ANSWER_KEY` holds
  them keyed by term id, and `engine.underground.decipher` is the one function that applies
  them. Nothing calls it at the start of a game: every term stays `missing`, every meaning
  stays `None`, and no payload and no page carries a word from the key.

## Language and dictionary (`engine/lang.py`, `engine/underground.py`)

- A word is the term's form in an invented language: a pure function of the world seed and
  the term id, with no `random` and no `hash()`. It is generated once at import and stored
  with the world.
- A symbol is SVG path data built from drawn marks, never Arabic or Latin letters. Terms are
  ordered by id; the first keeps the drawing the seed gives it, and a later term whose
  drawing collides with an earlier one takes `retry:k` as its salt until it differs. The salt
  is recorded on the term, so adding a term that sorts last never moves an earlier symbol.
- The dictionary starts empty: `0.0 من 100 معروف (0 من 3)`, every `state` is `missing`, every
  `meaning` is `None`, and the tooltip says the term is not deciphered. Coverage keeps the
  shape satisfaction coverage has: the known share of the terms with its denominator beside
  it.
- The terms reach a view through `/api/layers` and `/api/underground`. Both carry the same
  layer: the symbols, the coverage, and the display levels. Neither carries a word from the
  answer key, and neither carries a meaning.

## Serve-time entity rule (`play_game.py`)

A buried entity has no surface services, so the services assumption is removed only for
`entity == "subsurface"` in the served rows:

| | coverage | assumed | missing | composite |
|---|---|---|---|---|
| ISR (subsurface) | 42.0 | 0.0 | 58.0 | 76.1469 |
| PSE (surface) | 60.0 | 0.0 | 40.0 | engine score |
| EGY (surface) | 50.0 | 15.0 (services, مفترض) | 35.0 | engine score |

The composite is renormalised over the remaining measured weights. The engine's canonical
world and `GOLDEN` do not move; the rule is applied in `layers_state` and tested in
`tests/test_map_overlay.py`.

## Map and panel (`play/map.js`, `play/panel.js`)

- `play/index.html` stays byte-for-byte untouched; both scripts are attached at serve time by
  `attach_panel()`.
- Surface paths: 239 = 194 catalogue states + 45 regions outside the catalogue. `ISR` has no
  filled surface polygon and no country colour. Its dashed footprint is drawn only when the
  underground layer is opened.
- The cube stack is anchored at a presentational point on the entity's footprint, with a
  dashed connector back to the region when that point falls outside the outline. The legend
  and the payload both say the position is presentational, not a geographic measurement.
- The legend folds under 560px behind an «إظهار» button; the four zoom buttons stay inside
  the map region and shrink when the map is short.
- The panel shows the subsurface entity by its code and the layer name, never by a region
  name, plus «قاموس تحت السطح: 0.0 من 100 معروف (0 من 3)». Unknown readings stay «مش مقاسة»,
  assumed ones are labelled «مفترض», and the `DUMMY` banner fails closed.
