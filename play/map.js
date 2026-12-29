/* Filled-country map layer over the shipped page.
 *
 * play/index.html stays byte-for-byte untouched. This script runs after it and
 * replaces window.render, so the map keeps using index.html's state loader, Z
 * transform and 15-second refresh while gaining filled country polygons, crisp
 * non-scaling strokes, touch pan/pinch, and the seven satisfaction layers that
 * engine/derive.py computes from config/values/v0.4.json.
 */
(() => {
  'use strict';

  const W = 1920, H = 960;
  const css = `
    #dimensions{display:none}
    #pe-map-layers{position:fixed;top:46px;left:0;right:0;z-index:18;display:flex;align-items:flex-start;justify-content:center;gap:5px;row-gap:2px;flex-wrap:wrap;padding:6px 8px;background:rgba(8,16,29,.78);border-bottom:1px solid #243b5c;box-sizing:border-box}
    .pe-layer{display:flex;flex-direction:column;align-items:center;gap:2px;min-width:40px;background:none;border:0;color:#93aac8;font:10px/1.2 system-ui,Tahoma,Arial,sans-serif;cursor:pointer;padding:2px}
    .pe-layer.pe-on{color:#e8f1ff}
    .pe-layer .pe-cube{width:26px;height:26px;box-sizing:border-box;border:2px solid #3b567b;border-radius:6px;display:flex;align-items:center;justify-content:center;background:#0e1e34}
    .pe-layer.pe-on .pe-cube{border-color:#7fc0ff;box-shadow:0 0 0 2px rgba(79,161,255,.25)}
    .pe-layer .pe-cube i{display:block;width:15px;height:15px;border-radius:3px}
    .pe-layer .pe-w{font-size:9px;color:#6f89aa;direction:ltr;unicode-bidi:isolate}
    #pe-map-legend{position:fixed;z-index:18;left:8px;top:108px;max-width:210px;background:rgba(8,16,29,.84);border:1px solid #243b5c;border-radius:10px;padding:6px 8px;color:#e8f1ff;font:11px/1.4 system-ui,Tahoma,Arial,sans-serif}
    #pe-map-legend .pe-lt{font-weight:700;font-size:12px;margin-bottom:3px}
    #pe-map-legend .pe-ls{color:#93aac8;font-size:10px}
    #pe-map-legend .pe-ramp{height:6px;border-radius:4px;margin:5px 0 3px;background:linear-gradient(90deg,#ff6b6b,#ffcc66,#3ddc97)}
    #pe-map-legend .pe-keys{display:flex;gap:8px;flex-wrap:wrap;color:#93aac8;font-size:10px}
    #pe-map-legend .pe-swatch{display:inline-block;width:9px;height:9px;border-radius:2px;vertical-align:middle;margin-left:3px;border:1px solid #3b567b;background:repeating-linear-gradient(45deg,#243952,#243952 2px,#0e1e34 2px,#0e1e34 4px)}
    #pe-map-legend button{background:#162b49;color:#e8f1ff;border:1px solid #3b567b;border-radius:6px;padding:2px 6px;font:inherit;margin-top:5px;cursor:pointer}
    #pe-map-zoom{position:fixed;z-index:18;right:8px;top:45%;display:flex;flex-direction:column;gap:6px}
    #pe-map-zoom button{width:36px;height:36px;border-radius:9px;background:rgba(16,34,58,.92);color:#e8f1ff;border:1px solid #3b567b;font:18px/1 system-ui,sans-serif;cursor:pointer;touch-action:manipulation}
    #pe-map-tip{position:fixed;z-index:19;left:50%;top:156px;transform:translateX(-50%);max-width:88vw;background:rgba(8,16,29,.94);border:1px solid #3b567b;border-radius:10px;padding:6px 10px;color:#e8f1ff;font:12px/1.4 system-ui,Tahoma,Arial,sans-serif;display:none;text-align:center}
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
  bar.setAttribute('aria-label', 'طبقات الحياة السبع');
  document.body.appendChild(bar);

  const legend = document.createElement('div');
  legend.id = 'pe-map-legend';
  document.body.appendChild(legend);

  const zoom = document.createElement('div');
  zoom.id = 'pe-map-zoom';
  zoom.innerHTML = '<button data-zoom="in" aria-label="تكبير">+</button><button data-zoom="out" aria-label="تصغير">−</button><button data-zoom="reset" aria-label="إعادة الضبط">⌂</button>';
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
  let tipTimer = null;
  let tipCode = null;

  function n(v, d = 1) {
    if (v === null || v === undefined || Number.isNaN(v)) return '—';
    return Number(v).toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d });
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
  // Every text label the underground layer uses comes from the payload's `labels` map, which
  // the server builds from engine/labels.py. The view holds no copy: the translation pull
  // request will change that one map, not this script.
  function label(key, vars) {
    const map = (LAYERS && LAYERS.labels) || {};
    const text = map[key];
    if (text === undefined) return '';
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
    if (active) return LAYERS?.components?.find(c => c.key === active) || null;
    return { key: 'sat', label: 'الرضا المركّب', weight: 1 };
  }
  function meanScore() {
    const codes = surfaceBorderCodes();
    let sum = 0, count = 0;
    for (const code of codes) {
      const v = valueFor(code).value;
      if (v !== null && v !== undefined) { sum += v; count += 1; }
    }
    return count ? sum / count : null;
  }

  function renderBar() {
    if (!LAYERS?.components) return;
    const comps = LAYERS.components;
    const u = LAYERS.underground;
    const underBtn = u ? `<span class="pe-sep" aria-hidden="true"></span>
      <button class="pe-layer pe-under${underground ? ' pe-on' : ''}" data-underground="1"
        aria-pressed="${underground ? 'true' : 'false'}" title="${u.label} — ${u.depth_unit}">
        <span class="pe-cube"><i></i></span>
        <span>${u.label}</span><span class="pe-w">عرض</span>
      </button>` : '';
    bar.innerHTML = comps.map(c => {
      const vals = Object.values(LAYERS.countries || {}).map(x => x.parts[c.key]).filter(v => v !== null && v !== undefined);
      const avg = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
      const on = active === c.key ? ' pe-on' : '';
      return `<button class="pe-layer${on}" data-layer="${c.key}" title="${c.label} — وزن ${Math.round(c.weight * 100)}%">
        <span class="pe-cube"><i style="background:${scoreColor(avg)}"></i></span>
        <span>${c.label}</span><span class="pe-w">${Math.round(c.weight * 100)}%</span>
      </button>`;
    }).join('') + underBtn;
    placeBar();
  }
  // The layer bar sits under the top panel, and the legend under the bar: at 390px the
  // panel wraps to two rows and the eight layer buttons wrap too, so fixed offsets collide.
  function placeBar() {
    const top = document.getElementById('pe-top');
    if (top) bar.style.top = (top.getBoundingClientRect().bottom + 2) + 'px';
    legend.style.top = (bar.getBoundingClientRect().bottom + 6) + 'px';
    tip.style.top = (legend.getBoundingClientRect().bottom + 6) + 'px';
  }
  window.addEventListener('resize', () => placeBar());
  function renderLegend() {
    const meta = activeMeta();
    const avg = meanScore();
    const u = LAYERS?.underground;
    const cov = u && u.dictionary && u.dictionary.coverage;
    const dictLine = cov ? label('underground.dictionary', {
      layer: u.label, known: n(cov.known, 1), deciphered: cov.deciphered,
      terms: cov.terms, not_deciphered: u.not_deciphered,
    }) : '';
    const underLine = underground && u ? `<div class="pe-ls" style="margin-top:4px;color:#bfe9d6">${label('underground.legend', {
      layer: u.label, entities: Object.keys(u.entities || {}).join('، '),
      depth_unit: u.depth_unit_label || u.depth_unit,
    })}<br>${dictLine}</div>` : '';
    legend.innerHTML = `<div class="pe-lt">${active ? 'طبقة ' : ''}${meta ? meta.label : 'الرضا'} ${active ? '(' + Math.round(meta.weight * 100) + '% من الرضا)' : ''}</div>
      <div class="pe-ls">متوسط الخريطة: ${avg === null ? 'مش مقاسة' : n(avg, 1)}</div>
      <div class="pe-ramp"></div>
      <div class="pe-keys"><span>0</span><span>100</span><span><i class="pe-swatch"></i>مش مقاسة</span></div>
      ${underLine}
      ${active ? '<button data-layer="sat">العودة للرضا المركّب</button>' : ''}`;
  }

  function updateDimensions() {
    const svg = document.getElementById('svgmap');
    const g = document.getElementById('pe-labels');
    if (!svg || !g) return;
    const r = svg.getBoundingClientRect();
    if (!r.width) return;
    const screen = Z.scale * r.width / W;   // CSS px per viewBox unit
    const unit = 11 / screen;               // keep labels ~11 CSS px at every zoom
    g.setAttribute('font-size', unit.toFixed(3));
    g.setAttribute('stroke-width', (2.6 / screen).toFixed(3));
    g.querySelectorAll('.pe-code').forEach(el => { el.style.display = screen >= 1.5 ? '' : 'none'; });
    g.querySelectorAll('.pe-name').forEach(el => { el.style.display = screen >= 3.0 ? '' : 'none'; });
    // The underground cubes keep a constant screen size: they are drawn in screen units
    // inside a group that undoes the map scale, so a 13px cube is 13px at every zoom.
    const k = screen > 0 ? 1 / screen : 1;
    svg.querySelectorAll('.pe-under-entity').forEach(el => {
      el.setAttribute('transform', `translate(${el.dataset.ax} ${el.dataset.ay}) scale(${k.toFixed(4)})`);
    });
    window.__Z = Z;
  }
  // index.html's wheel, drag, double-click and resize handlers all call the
  // global updateDimensions(); taking it over keeps our label scaling in sync.
  window.updateDimensions = updateDimensions;

  function applyTransform() {
    const vp = document.getElementById('viewport');
    if (vp) vp.setAttribute('transform', `translate(${Z.x} ${Z.y}) scale(${Z.scale})`);
    updateDimensions();
  }
  function zoomAround(factor, mx, my) {
    const ns = clamp(Z.scale * factor, 0.5, 400);
    const wx = (mx - Z.x) / Z.scale, wy = (my - Z.y) / Z.scale;
    Z.scale = ns;
    Z.x = mx - wx * ns;
    Z.y = my - wy * ns;
    applyTransform();
  }

  function showTip(code) {
    const row = observed(STATE?.countries, code);
    if (!row) return;
    const v = valueFor(code);
    const meta = activeMeta();
    const label = active ? meta.label : 'الرضا';
    const value = v.value === null || v.value === undefined ? 'مش مقاسة' : n(v.value, 1);
    const tag = v.assumed ? ' · مفترض' : '';
    const cov = v.coverage === null || v.coverage === undefined ? '' : ` · تغطية ${n(v.coverage, 0)}%`;
    const where = isSubsurface(code) ? label('underground.layer') + ' · ' : '';
    tip.textContent = `${where}${row.name_ar || code} (${code}) — ${label}: ${value}${tag}${cov}`;
    tip.style.display = 'block';
    tipCode = code;
    clearTimeout(tipTimer);
    tipTimer = setTimeout(() => { tip.style.display = 'none'; tipCode = null; }, 3500);
  }

  // --- the underground layer -----------------------------------------
  // Cubes under the region. Nothing here is measured: the footprint is the bounding box
  // of the region's ring in play/borders.json, the depth is a display level that the
  // server declares, and the grid is chosen for legibility.
  const UNDER = { cube: 13, half: 7.15, side: 7.8, gap: 2.6, top: 26, shift: 5.5 };
  const UNDER_SHADE = [
    ['#5fd6a8', '#2f7f66', '#256353'],
    ['#49b58c', '#256b56', '#1b5245'],
    ['#37956f', '#1c5545', '#154237'],
  ];

  function cubeFaces(c, cols) {
    const w = UNDER.cube, h = UNDER.half, v = UNDER.side;
    const cx = (c.col - (cols - 1) / 2) * (w + UNDER.gap) + c.level * UNDER.shift;
    const cy = UNDER.top + h + c.level * (h + v + UNDER.gap);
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
    Z.scale = clamp((W / 7) / span, 4, 60);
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
      id: term.id, not_deciphered: u.not_deciphered, depth: term.depth,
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
      const row = observed(STATE?.countries, e.code);
      const cols = (e.grid && e.grid.cols) || 1;
      const name = row && row.name_ar ? ` · ${row.name_ar}` : '';
      const levels = [...new Set(e.cubes.map(c => c.level))].sort((a, b) => a - b);
      // A component is shown as the symbol it was drawn with, never as letters: no Arabic
      // and no Latin name, because none of these terms has been deciphered.
      const edge = -(cols / 2) * (UNDER.cube + UNDER.gap);   // the stack's left edge
      const depthLabels = levels.map(level => {
        const cy = UNDER.top + UNDER.half + level * (UNDER.half + UNDER.side + UNDER.gap);
        const term = termAtLevel(u, e.code, level + 1);
        const mark = term ? `<g class="pe-symbol" data-term="${term.id}" transform="translate(${(edge - 15).toFixed(1)},${(cy - 6).toFixed(1)})">`
          + `<title>${label('underground.term_title', { not_deciphered: u.not_deciphered, depth: term.depth })}</title>`
          + `<path d="${term.symbol}" fill="none" stroke="#bfe9d6" stroke-width="1.6"/></g>` : '';
        const depth = `<text class="pe-depth" x="${(edge - 19).toFixed(1)}" y="${(cy + UNDER.half / 2).toFixed(1)}">−${level + 1}</text>`;
        return mark + depth;
      }).join('');
      out += `<g class="pe-under-entity" data-code="${e.code}" data-ax="${((f.x0 + f.x1) / 2).toFixed(2)}" data-ay="${f.y1.toFixed(2)}">`
        + `<text class="pe-ut" x="0" y="12">${e.code}${name} · ${u.label}</text>`
        + e.cubes.map(c => cubeFaces(c, cols)).join('')
        + depthLabels
        + `</g>`;
    }
    return out;
  }

  function render() {
    if (typeof STATE === 'undefined' || !STATE) return;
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
      if (v.assumed) {
        assumedPaths += `<path d="${d}" fill="url(#pe-assumed)" pointer-events="none"/>`;
      }
      const row = observed(STATE.countries, code);
      const center = typeof CENTROIDS !== 'undefined' ? CENTROIDS[code] : null;
      if (row && center) {
        const [lat, lon] = center;
        const x = (lon + 180) / 360 * W, y = (90 - lat) / 180 * H;
        labels += `<text class="pe-code" x="${x.toFixed(1)}" y="${y.toFixed(1)}">${code}</text>`
          + `<text class="pe-name" x="${x.toFixed(1)}" y="${(y + 13).toFixed(1)}">${(row.name_ar || code).replace(/[<>&]/g, '')}</text>`;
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
        <rect x="0" y="0" width="${W}" height="${H}" fill="#0a1426"/>
        ${Array.from({ length: 5 }, (_, i) => {
          const yy = (90 - (-60 + i * 30)) / 180 * H;
          return `<line x1="0" y1="${yy}" x2="${W}" y2="${yy}" stroke="#16243d" stroke-width="0.6" vector-effect="non-scaling-stroke"/>`;
        }).join('')}
        ${Array.from({ length: 11 }, (_, i) => {
          const xx = (-150 + i * 30 + 180) / 360 * W;
          return `<line x1="${xx}" y1="0" x2="${xx}" y2="${H}" stroke="#16243d" stroke-width="0.6" vector-effect="non-scaling-stroke"/>`;
        }).join('')}
        <g id="pe-countries">${paths}${assumedPaths}</g>
        <g id="pe-underground" style="display:${underground ? '' : 'none'}">${footprintMarkup()}${undergroundMarkup()}</g>
        <g id="pe-labels" class="pe-label">${labels}</g>
      </g>
      <g id="dimensions"></g>
    </svg>`;
    attachTouch(document.getElementById('svgmap'));
    updateDimensions();
  }
  window.render = render;

  function attachTouch(svg) {
    if (!svg) return;
    const points = new Map();
    let pan = null, pinch = null, tap = null, lastTap = 0;

    function pair() {
      const a = [...points.values()];
      if (a.length < 2) return null;
      return {
        dist: Math.hypot(a[0].x - a[1].x, a[0].y - a[1].y),
        mx: (a[0].x + a[1].x) / 2, my: (a[0].y + a[1].y) / 2,
        scale: Z.scale, x: Z.x, y: Z.y,
      };
    }
    function toMap(cx, cy) {
      const r = svg.getBoundingClientRect();
      return [(cx - r.left) / r.width * W, (cy - r.top) / r.height * H];
    }
    svg.addEventListener('pointerdown', e => {
      if (e.pointerType === 'mouse') return;   // index.html handles the mouse
      e.preventDefault();
      svg.setPointerCapture(e.pointerId);
      points.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (points.size === 1) {
        pan = { px: e.clientX, py: e.clientY, x: Z.x, y: Z.y };
        tap = { x: e.clientX, y: e.clientY, code: e.target.closest?.('[data-code]')?.dataset.code || null };
        pinch = null;
      } else if (points.size === 2) {
        pan = null; tap = null;
        pinch = pair();
      }
    });
    svg.addEventListener('pointermove', e => {
      if (!points.has(e.pointerId)) return;
      e.preventDefault();
      points.set(e.pointerId, { x: e.clientX, y: e.clientY });
      const r = svg.getBoundingClientRect();
      if (points.size === 1 && pan) {
        Z.x = pan.x + (e.clientX - pan.px) / r.width * W;
        Z.y = pan.y + (e.clientY - pan.py) / r.height * H;
        applyTransform();
      } else if (points.size >= 2 && pinch) {
        const p = pair();
        if (!p || pinch.dist <= 0 || p.dist <= 0) return;
        const [mx0, my0] = toMap(pinch.mx, pinch.my);
        const [mx1, my1] = toMap(p.mx, p.my);
        const ns = clamp(pinch.scale * p.dist / pinch.dist, 0.5, 400);
        Z.scale = ns;
        Z.x = mx0 - (mx0 - pinch.x) * ns / pinch.scale + (mx1 - mx0);
        Z.y = my0 - (my0 - pinch.y) * ns / pinch.scale + (my1 - my0);
        applyTransform();
      }
    });
    function endPointer(e) {
      if (!points.has(e.pointerId)) return;
      points.delete(e.pointerId);
      if (points.size < 2) pinch = null;
      if (points.size === 0 && tap && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) < 10) {
        const now = Date.now();
        if (now - lastTap < 320) {
          const [mx, my] = toMap(e.clientX, e.clientY);
          zoomAround(1.8, mx, my);
          lastTap = 0;
        } else {
          lastTap = now;
          let code = tap.code;
          if (!code && typeof CENTROIDS !== 'undefined') {
            const [mx, my] = toMap(e.clientX, e.clientY);
            const lon = mx / W * 360 - 180, lat = 90 - my / H * 180;
            let bd = Infinity;
            for (const [k, [cla, clo]] of Object.entries(CENTROIDS)) {
              const d = (cla - lat) ** 2 + (clo - lon) ** 2;
              if (d < bd) { bd = d; code = k; }
            }
          }
          if (code && window.peInspect) window.peInspect(code);
          if (code) showTip(code);
        }
        tap = null; pan = null;
      }
    }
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
    const b = e.target.closest('[data-layer="sat"]');
    if (b) { active = null; render(); }
  });
  zoom.addEventListener('click', e => {
    const b = e.target.closest('[data-zoom]');
    const svg = document.getElementById('svgmap');
    if (!b || !svg) return;
    const r = svg.getBoundingClientRect();
    const mx = r.width / 2, my = r.height / 2;
    if (b.dataset.zoom === 'in') zoomAround(1.35, mx, my);
    else if (b.dataset.zoom === 'out') zoomAround(1 / 1.35, mx, my);
    else { Z.scale = 1; Z.x = 0; Z.y = 0; applyTransform(); }
  });

  if (typeof load === 'function') load();
})();
