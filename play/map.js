/* Filled-country map layer over the shipped page.
 *
 * play/index.html stays byte-for-byte untouched. This script runs after it and
 * replaces window.render, so the map keeps using index.html's state and 15-second
 * refresh while gaining filled country polygons, crisp non-scaling strokes, full
 * touch/mouse pan and zoom, and the seven satisfaction layers that
 * engine/derive.py computes from config/values/v0.4.json.
 */
(() => {
  'use strict';

  const W = 1920, H = 960;
  const css = `
    #dimensions{display:none}
    #map{top:calc(var(--pe-top-h,46px) + var(--pe-layers-h,46px))!important;bottom:var(--pe-sheet-h,40px)!important;left:0!important;right:0!important;width:auto!important;height:auto!important}
    #map svg{width:100%!important;height:100%!important}
    #pe-map-layers{position:fixed;top:var(--pe-top-h,46px);left:0;right:0;z-index:18;display:flex;align-items:flex-start;justify-content:center;gap:3px;padding:4px 6px;background:rgba(8,16,29,.86);border-bottom:1px solid #243b5c;box-sizing:border-box}
    .pe-layer{display:flex;flex-direction:column;align-items:center;gap:1px;flex:1 1 0;min-width:0;background:none;border:0;color:#cfe0f7;font:10px/1.2 system-ui,Tahoma,Arial,sans-serif;cursor:pointer;padding:2px 1px;white-space:nowrap}
    .pe-layer.pe-on{color:#fff}
    .pe-layer .pe-cube{width:22px;height:22px;box-sizing:border-box;border:2px solid #3b567b;border-radius:5px;display:flex;align-items:center;justify-content:center;background:#0e1e34}
    .pe-layer.pe-on .pe-cube{border-color:#7fc0ff;box-shadow:0 0 0 2px rgba(79,161,255,.25)}
    .pe-layer .pe-cube i{display:block;width:13px;height:13px;border-radius:2px}
    .pe-layer .pe-name{font-size:10px;overflow:hidden;text-overflow:ellipsis;max-width:100%}
    .pe-layer .pe-w{font-size:8px;color:#7b96b8;direction:ltr;unicode-bidi:isolate}
    #pe-map-legend{position:fixed;z-index:18;left:8px;top:calc(var(--pe-top-h,46px) + var(--pe-layers-h,46px) + 8px);max-width:195px;background:rgba(8,16,29,.86);border:1px solid #243b5c;border-radius:10px;padding:6px 8px;color:#e8f1ff;font:11px/1.4 system-ui,Tahoma,Arial,sans-serif}
    #pe-map-legend .pe-lt{font-weight:700;font-size:12px;margin-bottom:3px}
    #pe-map-legend .pe-ls{color:#93aac8;font-size:10px}
    #pe-map-legend .pe-dummy{color:#ffdda1;font-size:10px;margin-top:4px}
    #pe-map-legend .pe-ramp{height:6px;border-radius:4px;margin:5px 0 3px;background:linear-gradient(90deg,#ff6b6b,#ffcc66,#3ddc97)}
    #pe-map-legend .pe-keys{display:flex;gap:8px;flex-wrap:wrap;color:#93aac8;font-size:10px}
    #pe-map-legend .pe-swatch{display:inline-block;width:9px;height:9px;border-radius:2px;vertical-align:middle;margin-left:3px;border:1px solid #3b567b;background:repeating-linear-gradient(45deg,#243952,#243952 2px,#0e1e34 2px,#0e1e34 4px)}
    #pe-map-legend button{background:#162b49;color:#e8f1ff;border:1px solid #3b567b;border-radius:6px;padding:2px 6px;font:inherit;margin-top:5px;cursor:pointer}
    #pe-map-legend .pe-legend-head{display:flex;align-items:center;gap:6px;justify-content:space-between}
    #pe-map-legend .pe-legend-toggle{display:none;margin:0;padding:1px 7px;font-size:10px;white-space:nowrap}
    @media (max-width:560px){
      #pe-map-zoom{gap:4px}
      #pe-map-zoom button{width:30px;height:30px;font-size:14px}
      #pe-map-legend{max-width:min(64vw,195px);padding:5px 7px}
      #pe-map-legend .pe-lt{font-size:11px;margin:0}
      #pe-map-legend .pe-legend-toggle{display:inline-block}
      #pe-map-legend:not(.pe-open) .pe-legend-body{display:none}
    }
    #pe-map-zoom{position:fixed;z-index:18;right:8px;top:calc(var(--pe-top-h,46px) + var(--pe-layers-h,46px) + 8px);bottom:calc(var(--pe-sheet-h,40px) + 8px);display:flex;flex-direction:column;justify-content:flex-end;gap:5px}
    #pe-map-zoom button{width:34px;height:34px;border-radius:9px;background:rgba(16,34,58,.92);color:#e8f1ff;border:1px solid #3b567b;font:15px/1 system-ui,sans-serif;cursor:pointer;touch-action:manipulation}
    #pe-map-tip{position:fixed;z-index:19;left:50%;top:calc(var(--pe-top-h,46px) + var(--pe-layers-h,46px) + 8px);transform:translateX(-50%);max-width:88vw;background:rgba(8,16,29,.94);border:1px solid #3b567b;border-radius:10px;padding:6px 10px;color:#e8f1ff;font:12px/1.4 system-ui,Tahoma,Arial,sans-serif;display:none;text-align:center}
    .pe-label{font-family:system-ui,Tahoma,Arial,sans-serif;fill:#e8f1ff;paint-order:stroke;stroke:rgba(8,16,29,.9);text-anchor:middle;pointer-events:none;font-weight:600}
    .pe-country{transition:fill-opacity .12s ease}
    .pe-country:hover{fill-opacity:1;stroke:#a9d4ff}
    #pe-map-layers .pe-sep{width:1px;align-self:stretch;background:#243b5c;margin:0 4px;order:99}
    .pe-layer.pe-under{order:100}
    .pe-layer.pe-under .pe-cube{border-style:dashed;border-color:#4a7a63;background:#0b1a24}
    .pe-layer.pe-under .pe-cube i{background:repeating-linear-gradient(180deg,#5fd6a8,#5fd6a8 3px,#2f6d5b 3px,#2f6d5b 6px)}
    @media (max-width:560px){
      .pe-layer{min-width:32px;gap:1px;padding:1px}
      .pe-layer .pe-cube{width:22px;height:22px}
      .pe-layer span{font-size:9px}
      .pe-layer .pe-cube i{width:12px;height:12px}
    }
    .pe-layer.pe-under.pe-on .pe-cube{border-color:#5fd6a8;box-shadow:0 0 0 2px rgba(95,214,168,.22)}
    .pe-under-entity text{font-family:system-ui,Tahoma,Arial,sans-serif;font-weight:600;paint-order:stroke;stroke:rgba(8,16,29,.85)}
    .pe-under-entity .pe-ut{fill:#bfe9d6;font-size:11px;text-anchor:middle}
    .pe-under-entity .pe-depth{fill:#7fc0ff;font-size:9px;text-anchor:end;direction:ltr;unicode-bidi:isolate}
  `;
  const st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

  const bar = document.createElement('div');
  bar.id = 'pe-map-layers';
  bar.setAttribute('role', 'group');
  bar.setAttribute('aria-label', label('map.layers_aria'));
  document.body.appendChild(bar);

  const legend = document.createElement('div');
  legend.id = 'pe-map-legend';
  document.body.appendChild(legend);

  const zoom = document.createElement('div');
  zoom.id = 'pe-map-zoom';
  zoom.innerHTML = `<button data-zoom="in" aria-label="${label('map.zoom_in')}">+</button>`
    + `<button data-zoom="out" aria-label="${label('map.zoom_out')}">−</button>`
    + `<button data-zoom="focus" aria-label="${label('map.zoom_focus')}">⌂</button>`
    + `<button data-zoom="world" aria-label="${label('map.zoom_world')}">◌</button>`;
  document.body.appendChild(zoom);

  const tip = document.createElement('div');
  tip.id = 'pe-map-tip';
  document.body.appendChild(tip);

  let LAYERS = null;      // /api/layers payload
  let layersTick = null;  // tick the payload was read at
  let active = null;      // null = composite satisfaction, else component key
  // The underground layer is a view, not one of the seven, and it starts closed.
  // Opening the page with #underground starts it open, so a link can show it.
  let underground = /underground/i.test(location.hash);
  // Under 560px the legend starts folded to one title line and a toggle; above it the CSS
  // shows the body and hides the toggle, so this flag does nothing there.
  let legendOpen = false;
  let tipTimer = null;
  let firstFit = false;

  function n(v, d = 1) {
    if (v === null || v === undefined || Number.isNaN(v)) return '—';
    if (window.PE_I18N) return window.PE_I18N.num(v, d);
    return String(v);
  }
  // A country's name in the reader's language, from the browser's own data by code.
  function countryName(code) {
    if (window.PE_I18N) return window.PE_I18N.regionName(code);
    return code || '';
  }
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function lerp(a, b, t) { return a.map((x, i) => Math.round(x + (b[i] - x) * t)); }
  function rgb(c) { return `rgb(${c[0]},${c[1]},${c[2]})`; }
  function scoreColor(v) {
    if (v === null || v === undefined || Number.isNaN(v)) return 'url(#pe-unknown)';
    const t = clamp(v, 0, 100) / 100;
    return rgb(t < 0.5 ? lerp([255, 107, 107], [255, 204, 102], t * 2)
                       : lerp([255, 204, 102], [61, 220, 151], (t - 0.5) * 2));
  }
  // Every text label this map uses comes from the payload's catalog, by key: play/i18n.js
  // reads it in the reader's language and engine/labels.py holds the six. The payload's
  // `labels` map (the default language) is the last resort if the catalog did not load.
  function label(key, vars) {
    if (window.PE_I18N) return window.PE_I18N.t(key, vars);
    const map = (LAYERS && LAYERS.labels) || {};
    const text = map[key];
    if (text === undefined) return key;
    return String(text).replace(/\{(\w+)\}/g, (m, k) => (vars && vars[k] !== undefined ? vars[k] : m));
  }

  function observed(countries, code) {
    return (countries || []).find(c => c.code === code) || null;
  }
  function isSubsurface(code) {
    const row = observed(STATE?.countries, code);
    if (row) return row.entity === 'subsurface';
    return (LAYERS?.subsurface_codes || []).includes(code);
  }
  // The surface layer draws exactly the codes the server names: every ring in
  // play/borders.json except the subsurface entities. Deciding it there is what makes
  // the surface path countable (239 = 194 catalogue states + 45 regions outside the
  // catalogue) instead of a number the script happens to produce.
  function surfaceBorderCodes() {
    if (LAYERS?.surface_border_codes) return LAYERS.surface_border_codes;
    return Object.keys(BORDERS || {}).filter(code => !isSubsurface(code));
  }
  function valueFor(code) {
    const row = observed(STATE?.countries, code);
    if (!row) return { value: null, assumed: false, coverage: null };
    if (active && LAYERS?.countries?.[code]) {
      const l = LAYERS.countries[code];
      return { value: l.parts[active], assumed: l.assumed.includes(active), coverage: l.coverage };
    }
    return { value: row.sat, assumed: false, coverage: row.sat_coverage };
  }
  function activeMeta() {
    if (active) {
      const component = LAYERS?.components?.find(c => c.key === active);
      if (!component) return null;
      return { key: component.key, label: label(component.label_key || 'layer.' + component.key), weight: component.weight };
    }
    return { key: 'sat', label: label('map.sat_label'), weight: 1 };
  }
  function meanScore() {
    let sum = 0, count = 0;
    // The map average is a surface average: the subsurface entity is not a country
    // on this map, so it does not enter the mean.
    for (const code of surfaceBorderCodes()) {
      const v = valueFor(code).value;
      if (v !== null && v !== undefined) { sum += v; count += 1; }
    }
    return count ? sum / count : null;
  }
  function bboxOf(code) {
    const d = BORDERS?.[code];
    if (!d) return null;
    const nums = d.match(/-?\d+(?:\.\d+)?/g)?.map(Number) || [];
    if (nums.length < 4) return null;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let i = 0; i + 1 < nums.length; i += 2) {
      x0 = Math.min(x0, nums[i]); x1 = Math.max(x1, nums[i]);
      y0 = Math.min(y0, nums[i + 1]); y1 = Math.max(y1, nums[i + 1]);
    }
    return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  }

  // The SVG uses viewBox 0 0 1920 960 with the default "meet" fit, so one CSS
  // pixel equals `base` viewBox units and the letterbox offsets are ox, oy.
  function geom() {
    const svg = document.getElementById('svgmap');
    if (!svg) return null;
    const r = svg.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    const base = Math.min(r.width / W, r.height / H);
    return { svg, r, base, ox: (r.width - base * W) / 2, oy: (r.height - base * H) / 2 };
  }
  function clientToView(g, cx, cy) {
    return [(cx - g.r.left - g.ox) / g.base, (cy - g.r.top - g.oy) / g.base];
  }
  function zoomAt(factor, cx, cy) {
    const g = geom();
    if (!g) return;
    const [vx, vy] = clientToView(g, cx, cy);
    const wx = (vx - Z.x) / Z.scale, wy = (vy - Z.y) / Z.scale;
    const ns = clamp(Z.scale * factor, 0.5, 400);
    Z.scale = ns;
    Z.x = vx - wx * ns;
    Z.y = vy - wy * ns;
    applyTransform();
  }
  function worldView() {
    Z.scale = 1; Z.x = 0; Z.y = 0;
    applyTransform();
  }
  function focusPlayer() {
    const g = geom();
    if (!g) return;
    const b = bboxOf(STATE?.player);
    if (!b) { worldView(); return; }
    const screen = Math.min(g.r.width, g.r.height);
    Z.scale = clamp((screen * 0.72) / (Math.max(b.w, b.h, 1) * g.base), 0.5, 400);
    const vx = (g.r.width / 2 - g.ox) / g.base, vy = (g.r.height / 2 - g.oy) / g.base;
    Z.x = vx - Z.scale * (b.x + b.w / 2);
    Z.y = vy - Z.scale * (b.y + b.h / 2);
    applyTransform();
  }

  function fitLayout() {
    const root = document.documentElement;
    const top = document.getElementById('pe-top');
    const sheet = document.getElementById('pe-sheet');
    if (top) root.style.setProperty('--pe-top-h', top.offsetHeight + 'px');
    root.style.setProperty('--pe-layers-h', bar.offsetHeight + 'px');
    if (sheet) {
      root.style.setProperty('--pe-sheet-h', (sheet.classList.contains('pe-collapsed') ? 40 : sheet.offsetHeight) + 'px');
    }
    updateDimensions();
  }
  new MutationObserver(e => {
    if (e.some(m => m.target.id === 'pe-sheet')) fitLayout();
  }).observe(document.body, { attributes: true, subtree: true, attributeFilter: ['class'] });

  function renderBar() {
    if (!LAYERS?.components) return;
    const comps = LAYERS.components;
    const u = LAYERS.underground;
    const underBtn = u ? `<span class="pe-sep" aria-hidden="true"></span>
      <button class="pe-layer pe-under${underground ? ' pe-on' : ''}" data-underground="1"
        aria-pressed="${underground ? 'true' : 'false'}" title="${label('underground.layer')} — ${label('underground.depth_unit')}">
        <span class="pe-cube"><i></i></span>
        <span>${label('underground.layer')}</span><span class="pe-w">${label('map.under_badge')}</span>
      </button>` : '';
    bar.innerHTML = comps.map(c => {
      const vals = Object.values(LAYERS.countries || {}).map(x => x.parts[c.key]).filter(v => v !== null && v !== undefined);
      const avg = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
      const on = active === c.key ? ' pe-on' : '';
      const name = label(c.label_key || 'layer.' + c.key);
      return `<button class="pe-layer${on}" data-layer="${c.key}" title="${label('map.layer_title', { label: name, weight: n(c.weight * 100, 0) })}">
        <span class="pe-cube"><i style="background:${scoreColor(avg)}"></i></span>
        <span class="pe-name">${name}</span><span class="pe-w">${n(c.weight * 100, 0)}%</span>
      </button>`;
    }).join('') + underBtn;
    fitLayout();
  }
  function renderLegend() {
    const meta = activeMeta();
    const avg = meanScore();
    const u = LAYERS?.underground;
    const cov = u && u.dictionary && u.dictionary.coverage;
    const notMeasured = label('common.not_measured');
    const dictLine = cov ? label('underground.dictionary', {
      layer: label('underground.layer'), known: n(cov.known, 1), deciphered: cov.deciphered,
      terms: cov.terms, not_deciphered: label('underground.not_deciphered'),
    }) : '';
    const underLine = underground && u ? `<div class="pe-ls" style="margin-top:4px;color:#bfe9d6">${label('underground.legend', {
      layer: label('underground.layer'), entities: Object.keys(u.entities || {}).join(', '),
      depth_unit: label('underground.depth_unit'),
    })}<br>${dictLine}<br>${label('underground.position')}</div>` : '';
    legend.classList.toggle('pe-open', legendOpen);
    legend.innerHTML = `<div class="pe-legend-head">
        <span class="pe-lt">${meta ? (active
          ? label('map.legend_title_layer', { label: meta.label, weight: n(meta.weight * 100, 0) })
          : label('map.legend_title_plain', { label: meta.label })) : ''}</span>
        <button class="pe-legend-toggle" data-legend-toggle="1" aria-expanded="${legendOpen ? 'true' : 'false'}">${legendOpen ? label('legend.toggle_close') : label('legend.toggle_open')}</button>
      </div>
      <div class="pe-legend-body">
        <div class="pe-ls">${label('map.legend_mean', { value: avg === null ? notMeasured : n(avg, 1) })}</div>
        <div class="pe-ramp"></div>
        <div class="pe-keys"><span>${n(0, 0)}</span><span>${n(100, 0)}</span><span><i class="pe-swatch"></i>${notMeasured}</span></div>
        ${(STATE?.dummy !== false) ? `<div class="pe-dummy">${label('map.dummy_banner')}</div>` : ''}
        ${underLine}
        ${active ? `<button data-layer="sat">${label('map.back_to_sat')}</button>` : ''}
      </div>`;
  }

  function updateDimensions() {
    const g = document.getElementById('pe-labels');
    const geomInfo = geom();
    if (!g || !geomInfo) return;
    const screen = Z.scale * geomInfo.base;   // CSS px per map unit
    const unit = 11 / screen;                 // keep labels ~11 CSS px at every zoom
    g.setAttribute('font-size', unit.toFixed(3));
    g.setAttribute('stroke-width', (2.6 / screen).toFixed(3));
    g.querySelectorAll('.pe-code').forEach(el => { el.style.display = screen >= 1.5 ? '' : 'none'; });
    g.querySelectorAll('.pe-name').forEach(el => { el.style.display = screen >= 3.0 ? '' : 'none'; });
    // The underground cubes keep a constant screen size: they are drawn in screen units
    // inside a group that undoes the map scale, so a 13px cube is 13px at every zoom.
    const k = screen > 0 ? 1 / screen : 1;
    const svg = geomInfo.svg;
    svg.querySelectorAll('.pe-under-entity').forEach(el => {
      el.setAttribute('transform', `translate(${el.dataset.ax} ${el.dataset.ay}) scale(${k.toFixed(4)})`);
    });
    window.__Z = Z;
  }
  window.updateDimensions = updateDimensions;

  function applyTransform() {
    const vp = document.getElementById('viewport');
    if (vp) vp.setAttribute('transform', `translate(${Z.x} ${Z.y}) scale(${Z.scale})`);
    updateDimensions();
  }

  function showTip(code) {
    const row = observed(STATE?.countries, code);
    if (!row) return;
    const v = valueFor(code);
    const meta = activeMeta();
    const layerName = meta ? meta.label : label('map.sat_label');
    const value = v.value === null || v.value === undefined ? label('common.not_measured') : n(v.value, 1);
    const tag = v.assumed ? ' · ' + label('common.assumed') : '';
    const cov = v.coverage === null || v.coverage === undefined ? '' : ' · ' + label('map.tip_coverage', { value: n(v.coverage, 0) });
    const where = isSubsurface(code) ? label('underground.layer') + ' · ' : '';
    const name = isSubsurface(code) ? label('underground.entity') : countryName(code);
    tip.textContent = `${where}${name} (${code}) — ${layerName}: ${value}${tag}${cov}`;
    tip.style.display = 'block';
    clearTimeout(tipTimer);
    tipTimer = setTimeout(() => { tip.style.display = 'none'; }, 3500);
  }

  // --- the underground layer -----------------------------------------
  // Cubes under the region. Nothing here is measured: the footprint is the bounding box
  // of the region's ring in play/borders.json, the depth is a display level that the
  // server declares, and the grid is chosen for legibility.
  // The stack is drawn in screen units, so it keeps its size at every zoom. Under 560px it
  // is drawn smaller, or a fixed-size stack covers the neighbours of a small region.
  function underSize() {
    const s = window.innerWidth <= 560 ? 0.7 : 1;
    return { cube: 13 * s, half: 7.15 * s, side: 7.8 * s, gap: 2.6 * s, top: 26, shift: 5.5 * s };
  }
  const UNDER_SHADE = [
    ['#5fd6a8', '#2f7f66', '#256353'],
    ['#49b58c', '#256b56', '#1b5245'],
    ['#37956f', '#1c5545', '#154237'],
  ];

  function cubeFaces(c, cols, U) {
    const w = U.cube, h = U.half, v = U.side;
    const cx = (c.col - (cols - 1) / 2) * (w + U.gap) + c.level * U.shift;
    const cy = U.top + h + c.level * (h + v + U.gap);
    const shade = UNDER_SHADE[Math.min(c.level, UNDER_SHADE.length - 1)];
    return `<path d="M${cx.toFixed(1)} ${(cy - h).toFixed(1)}L${(cx + w / 2).toFixed(1)} ${cy.toFixed(1)}L${cx.toFixed(1)} ${(cy + h).toFixed(1)}L${(cx - w / 2).toFixed(1)} ${cy.toFixed(1)}Z" fill="${shade[0]}"/>`
      + `<path d="M${(cx - w / 2).toFixed(1)} ${cy.toFixed(1)}L${cx.toFixed(1)} ${(cy + h).toFixed(1)}L${cx.toFixed(1)} ${(cy + h + v).toFixed(1)}L${(cx - w / 2).toFixed(1)} ${(cy + v).toFixed(1)}Z" fill="${shade[1]}"/>`
      + `<path d="M${(cx + w / 2).toFixed(1)} ${cy.toFixed(1)}L${cx.toFixed(1)} ${(cy + h).toFixed(1)}L${cx.toFixed(1)} ${(cy + h + v).toFixed(1)}L${(cx + w / 2).toFixed(1)} ${(cy + v).toFixed(1)}Z" fill="${shade[2]}"/>`;
  }

  function footprintMarkup() {
    const u = LAYERS?.underground;
    if (!u || !u.entities) return '';
    let out = '';
    for (const e of Object.values(u.entities)) {
      const d = (BORDERS || {})[e.code];
      if (!d) continue;
      out += `<path class="pe-under-footprint" data-code="${e.code}" d="${d}" fill="none" stroke="#5fd6a8" stroke-width="1.2" stroke-dasharray="3 3" vector-effect="non-scaling-stroke" pointer-events="none"/>`;
      // The stack sits at the centre of the footprint, and that centre can fall outside the
      // region's own outline. A dashed line from the region's centre to the stack says which
      // region the cubes belong to; the position is a display position either way.
      const a = e.anchor;
      if (a && a.connector && a.polygon_centre) {
        out += `<line class="pe-under-connector" data-code="${e.code}" x1="${a.polygon_centre.x}" y1="${a.polygon_centre.y}" x2="${a.x}" y2="${a.y}" stroke="#5fd6a8" stroke-width="1" stroke-dasharray="2 2" vector-effect="non-scaling-stroke" pointer-events="none"/>`;
      }
    }
    return out;
  }

  // Opening the layer brings its region into view and moves the panel out of the way;
  // closing it puts the map back where it was. A layer nobody can see is not a layer.
  function focusUnderground() {
    const u = LAYERS?.underground;
    if (!u || !u.entities) return;
    const e = Object.values(u.entities)[0];
    const f = e && e.footprint;
    if (!f || f.x0 === undefined) return;
    const cx = (f.x0 + f.x1) / 2, cy = (f.y0 + f.y1) / 2;
    const span = Math.max(1, f.x1 - f.x0);
    // On a narrow screen the region is only a few pixels wide, so it is zoomed in further:
    // the stack is drawn at a fixed screen size and would otherwise cover its neighbours.
    const share = window.innerWidth <= 560 ? 3.5 : 7;
    Z.scale = clamp((W / share) / span, 4, 120);
    Z.x = W / 2 - cx * Z.scale;
    Z.y = H / 2 - cy * Z.scale;
  }

  let zBefore = null;
  function openUnderground() {
    const sheet = document.getElementById('pe-sheet');
    if (sheet && !sheet.classList.contains('pe-collapsed')) {
      const t = document.getElementById('pe-toggle');
      if (t) t.click();                      // the panel's own collapse, not a second copy
    }
    zBefore = { scale: Z.scale, x: Z.x, y: Z.y };
    focusUnderground();
  }
  function toggleUnderground() {
    underground = !underground;
    if (underground) {
      openUnderground();
    } else if (zBefore) {
      Z.scale = zBefore.scale; Z.x = zBefore.x; Z.y = zBefore.y;
      zBefore = null;
    }
    render();
  }

  function termAtLevel(u, code, level) {
    const terms = (u && u.dictionary && u.dictionary.terms) || [];
    return terms.find(t => t.entity === code && t.level === level) || null;
  }

  function showTermTip(term) {
    const u = LAYERS && LAYERS.underground;
    if (!u) return;
    const cov = (u.dictionary && u.dictionary.coverage) || { known: 0, deciphered: 0, terms: 0 };
    tip.textContent = label('underground.term_tip', {
      id: term.id, not_deciphered: label('underground.not_deciphered'), depth: term.depth,
      known: n(cov.known, 1), deciphered: cov.deciphered, terms: cov.terms,
    });
    tip.style.display = 'block';
    clearTimeout(tipTimer);
    tipTimer = setTimeout(() => { tip.style.display = 'none'; }, 4000);
  }

  function undergroundMarkup() {
    const u = LAYERS?.underground;
    if (!u || !u.entities) return '';
    let out = '';
    for (const e of Object.values(u.entities)) {
      const f = e.footprint || {};
      if (f.x0 === undefined || !e.cubes || !e.cubes.length) continue;
      const cols = (e.grid && e.grid.cols) || 1;
      // The subsurface entity carries no region name: a name would be a surface label
      // borrowed for something that has not been deciphered. Its code and the layer
      // label are all it gets until the terms are known.
      const levels = [...new Set(e.cubes.map(c => c.level))].sort((a, b) => a - b);
      // A component is shown as the symbol it was drawn with, never as letters: no Arabic
      // and no Latin name, because none of these terms has been deciphered.
      const U = underSize();
      const edge = -(cols / 2) * (U.cube + U.gap);   // the stack's left edge
      const depthLabels = levels.map(level => {
        const cy = U.top + U.half + level * (U.half + U.side + U.gap);
        const term = termAtLevel(u, e.code, level + 1);
        const mark = term ? `<g class="pe-symbol" data-term="${term.id}" transform="translate(${(edge - 15).toFixed(1)},${(cy - 6).toFixed(1)})">`
          + `<title>${label('underground.term_title', { not_deciphered: label('underground.not_deciphered'), depth: term.depth })}</title>`
          + `<path d="${term.symbol}" fill="none" stroke="#bfe9d6" stroke-width="1.6"/></g>` : '';
        const depth = `<text class="pe-depth" x="${(edge - 19).toFixed(1)}" y="${(cy + U.half / 2).toFixed(1)}">−${level + 1}</text>`;
        return mark + depth;
      }).join('');
      const a = e.anchor || { x: (f.x0 + f.x1) / 2, y: f.y1 };
      out += `<g class="pe-under-entity" data-code="${e.code}" data-ax="${Number(a.x).toFixed(2)}" data-ay="${Number(a.y).toFixed(2)}">`
        + `<text class="pe-ut" x="0" y="12">${e.code} · ${label('underground.layer')}</text>`
        + e.cubes.map(c => cubeFaces(c, cols, U)).join('')
        + depthLabels
        + `</g>`;
    }
    return out;
  }

  function render() {
    if (typeof STATE === 'undefined' || !STATE) return;
    fitLayout();
    if (!LAYERS || layersTick !== STATE.tick) {
      layersTick = STATE.tick;
      fetch('/api/layers').then(r => r.json()).then(d => {
        LAYERS = d;
        window.PE_LAYERS = d;
        // #underground opens the layer from the start, with the same focus and the same
        // panel collapse the toggle gives it
        if (underground && !zBefore) openUnderground();
        renderBar();
        render();
        if (window.peRender) window.peRender();
      }).catch(() => {});
    }
    renderBar();
    renderLegend();
    if (typeof BORDERS === 'undefined' || !Object.keys(BORDERS).length) return;
    const player = STATE.player;
    let paths = '', labels = '', assumedPaths = '';
    for (const code of surfaceBorderCodes()) {
      const d = BORDERS[code];
      if (!d) continue;
      const v = valueFor(code);
      const isP = code === player;
      const fill = scoreColor(v.value);
      const stroke = isP ? '#7fc0ff' : '#1c314f';
      const sw = isP ? 2.2 : 0.7;
      paths += `<path class="pe-country" data-code="${code}" d="${d}" fill="${fill}" fill-opacity="${isP ? 1 : 0.88}"
        stroke="${stroke}" stroke-width="${sw}" vector-effect="non-scaling-stroke" shape-rendering="geometricPrecision"/>`;
      if (v.assumed) assumedPaths += `<path d="${d}" fill="url(#pe-assumed)" pointer-events="none"/>`;
      const row = observed(STATE.countries, code);
      const center = typeof CENTROIDS !== 'undefined' ? CENTROIDS[code] : null;
      if (row && center) {
        const [lat, lon] = center;
        const x = (lon + 180) / 360 * W, y = (90 - lat) / 180 * H;
        labels += `<text class="pe-code" x="${x.toFixed(1)}" y="${y.toFixed(1)}">${code}</text>`
          + `<text class="pe-name" x="${x.toFixed(1)}" y="${(y + 13).toFixed(1)}">${countryName(code).replace(/[<>&]/g, '')}</text>`;
      }
    }
    const map = document.getElementById('map');
    if (!map) return;
    map.innerHTML = `<svg id="svgmap" viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg" style="cursor:grab;touch-action:none">
      <defs>
        <pattern id="pe-unknown" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="8" height="8" fill="#182b45"/><line x1="0" y1="0" x2="0" y2="8" stroke="#2e4668" stroke-width="2"/>
        </pattern>
        <pattern id="pe-assumed" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
          <line x1="0" y1="0" x2="0" y2="10" stroke="rgba(255,255,255,.35)" stroke-width="1.5"/>
        </pattern>
      </defs>
      <g id="viewport" transform="translate(${Z.x} ${Z.y}) scale(${Z.scale})">
        <rect x="-2000" y="-2000" width="6000" height="5000" fill="#0a1426"/>
        ${Array.from({ length: 5 }, (_, i) => {
          const yy = (90 - (-60 + i * 30)) / 180 * H;
          return `<line x1="-2000" y1="${yy}" x2="4000" y2="${yy}" stroke="#16243d" stroke-width="0.6" vector-effect="non-scaling-stroke"/>`;
        }).join('')}
        ${Array.from({ length: 11 }, (_, i) => {
          const xx = (-150 + i * 30 + 180) / 360 * W;
          return `<line x1="${xx}" y1="-2000" x2="${xx}" y2="3000" stroke="#16243d" stroke-width="0.6" vector-effect="non-scaling-stroke"/>`;
        }).join('')}
        <g id="pe-countries">${paths}${assumedPaths}</g>
        <g id="pe-underground" style="display:${underground ? '' : 'none'}">${footprintMarkup()}${undergroundMarkup()}</g>
        <g id="pe-labels" class="pe-label">${labels}</g>
      </g>
      <g id="dimensions"></g>
    </svg>`;
    fitLayout();
    attachInput(document.getElementById('svgmap'));
    applyTransform();
    if (!firstFit) { firstFit = true; focusPlayer(); }
  }
  window.render = render;
  // A language change repaints the map, the bars and the legend in the new language.
  window.addEventListener('pe:lang', () => render());
  if (window.PE_I18N) window.PE_I18N.onReady(() => render());

  let mousePan = null;
  window.addEventListener('mousemove', e => {
    if (!mousePan) return;
    const g = geom();
    if (!g) return;
    Z.x = mousePan.x + (e.clientX - mousePan.px) / g.base;
    Z.y = mousePan.y + (e.clientY - mousePan.py) / g.base;
    applyTransform();
  });
  window.addEventListener('mouseup', () => {
    if (!mousePan) return;
    mousePan = null;
    const s = document.getElementById('svgmap');
    if (s) s.style.cursor = 'grab';
  });

  function attachInput(svg) {
    if (!svg) return;
    const pointers = new Map();
    let pan = null, pinch = null, tap = null, lastTap = 0;

    function pair() {
      const a = [...pointsValues()];
      if (a.length < 2) return null;
      return {
        dist: Math.hypot(a[0].x - a[1].x, a[0].y - a[1].y),
        mx: (a[0].x + a[1].x) / 2, my: (a[0].y + a[1].y) / 2,
        scale: Z.scale, x: Z.x, y: Z.y,
      };
    }
    function pointsValues() { return pointers.values(); }

    svg.addEventListener('wheel', e => {
      e.preventDefault();
      zoomAt(e.deltaY < 0 ? 1.16 : 0.86, e.clientX, e.clientY);
    }, { passive: false });

    svg.addEventListener('mousedown', e => {
      if (e.button !== 0) return;
      mousePan = { px: e.clientX, py: e.clientY, x: Z.x, y: Z.y };
      svg.style.cursor = 'grabbing';
    });
    svg.addEventListener('dblclick', e => { zoomAt(1.6, e.clientX, e.clientY); });

    svg.addEventListener('pointerdown', e => {
      if (e.pointerType === 'mouse') return;   // mouse is handled above
      e.preventDefault();
      svg.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 1) {
        pan = { px: e.clientX, py: e.clientY, x: Z.x, y: Z.y };
        tap = { x: e.clientX, y: e.clientY, code: e.target.closest?.('[data-code]')?.dataset.code || null };
        pinch = null;
      } else if (pointers.size === 2) {
        pan = null; tap = null;
        pinch = pair();
      }
    });
    svg.addEventListener('pointermove', e => {
      if (!pointers.has(e.pointerId)) return;
      e.preventDefault();
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      const g = geom();
      if (!g) return;
      if (pointers.size === 1 && pan) {
        Z.x = pan.x + (e.clientX - pan.px) / g.base;
        Z.y = pan.y + (e.clientY - pan.py) / g.base;
        applyTransform();
      }
      if (pointers.size >= 2 && pinch) {
        const p = pair();
        if (!p || pinch.dist <= 0 || p.dist <= 0) return;
        const g0 = geom();
        const [vx0, vy0] = clientToView(g0, pinch.mx, pinch.my);
        const [vx1, vy1] = clientToView(g0, p.mx, p.my);
        const ns = clamp(pinch.scale * p.dist / pinch.dist, 0.5, 400);
        const wx = (vx0 - pinch.x) / pinch.scale, wy = (vy0 - pinch.y) / pinch.scale;
        Z.scale = ns;
        Z.x = vx1 - wx * ns;
        Z.y = vy1 - wy * ns;
        applyTransform();
      }
    });
    function endPointer(e) {
      if (!pointers.has(e.pointerId)) return;
      pointers.delete(e.pointerId);
      if (pointers.size < 2) pinch = null;
      if (pointsLeft() === 0 && tap && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) < 10) {
        const now = Date.now();
        if (now - lastTap < 320) {
          zoomAt(1.8, e.clientX, e.clientY);
          lastTap = 0;
        } else {
          lastTap = now;
          let code = tap.code;
          if (!code) {
            const g = geom();
            if (g) {
              const [vx, vy] = clientToView(g, e.clientX, e.clientY);
              const lon = ((vx - Z.x) / Z.scale) / W * 360 - 180;
              const lat = 90 - ((vy - Z.y) / Z.scale) / H * 180;
              let bd = Infinity;
              for (const [k, [cla, clo]] of Object.entries(CENTROIDS || {})) {
                const d = (cla - lat) ** 2 + (clo - lon) ** 2;
                if (d < bd) { bd = d; code = k; }
              }
            }
          }
          if (code && window.peInspect) window.peInspect(code);
          if (code) showTip(code);
        }
        tap = null;
      }
    }
    function pointsLeft() { return pointers.size; }
    svg.addEventListener('pointerup', endPointer);
    svg.addEventListener('pointercancel', endPointer);
  }

  document.addEventListener('click', e => {
    const sym = e.target.closest && e.target.closest('.pe-symbol');
    if (!sym) return;
    const u = LAYERS && LAYERS.underground;
    const terms = (u && u.dictionary && u.dictionary.terms) || [];
    const term = terms.find(t => t.id === sym.dataset.term);
    if (term) showTermTip(term);
  });

  bar.addEventListener('click', e => {
    const u = e.target.closest('[data-underground]');
    if (u) { toggleUnderground(); return; }
    const b = e.target.closest('[data-layer]');
    if (!b) return;
    active = b.dataset.layer === 'sat' ? null : b.dataset.layer;
    render();
  });
  legend.addEventListener('click', e => {
    if (e.target.closest('[data-legend-toggle]')) { legendOpen = !legendOpen; renderLegend(); return; }
    if (e.target.closest('[data-layer="sat"]')) { active = null; render(); }
  });
  zoom.addEventListener('click', e => {
    const b = e.target.closest('[data-zoom]');
    const g = geom();
    if (!b || !g) return;
    const cx = g.r.left + g.r.width / 2, cy = g.r.top + g.r.height / 2;
    if (b.dataset.zoom === 'in') zoomAt(1.35, cx, cy);
    else if (b.dataset.zoom === 'out') zoomAt(1 / 1.35, cx, cy);
    else if (b.dataset.zoom === 'focus') focusPlayer();
    else worldView();
  });
  window.addEventListener('resize', fitLayout);

  if (typeof load === 'function') load();
})();
