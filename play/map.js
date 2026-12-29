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
    #pe-map-zoom{position:fixed;z-index:18;right:8px;top:calc(var(--pe-top-h,46px) + var(--pe-layers-h,46px) + 8px);display:flex;flex-direction:column;gap:5px}
    #pe-map-zoom button{width:34px;height:34px;border-radius:9px;background:rgba(16,34,58,.92);color:#e8f1ff;border:1px solid #3b567b;font:15px/1 system-ui,sans-serif;cursor:pointer;touch-action:manipulation}
    #pe-map-tip{position:fixed;z-index:19;left:50%;top:calc(var(--pe-top-h,46px) + var(--pe-layers-h,46px) + 8px);transform:translateX(-50%);max-width:88vw;background:rgba(8,16,29,.94);border:1px solid #3b567b;border-radius:10px;padding:6px 10px;color:#e8f1ff;font:12px/1.4 system-ui,Tahoma,Arial,sans-serif;display:none;text-align:center}
    .pe-label{font-family:system-ui,Tahoma,Arial,sans-serif;fill:#e8f1ff;paint-order:stroke;stroke:rgba(8,16,29,.9);text-anchor:middle;pointer-events:none;font-weight:600}
    .pe-country{transition:fill-opacity .12s ease}
    .pe-country:hover{fill-opacity:1;stroke:#a9d4ff}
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
  zoom.innerHTML = '<button data-zoom="in" aria-label="تكبير">+</button><button data-zoom="out" aria-label="تصغير">−</button><button data-zoom="focus" aria-label="تركيز على اللاعب">⌂</button><button data-zoom="world" aria-label="العالم كله">◌</button>';
  document.body.appendChild(zoom);

  const tip = document.createElement('div');
  tip.id = 'pe-map-tip';
  document.body.appendChild(tip);

  let LAYERS = null;      // /api/layers payload
  let layersTick = null;  // tick the payload was read at
  let active = null;      // null = composite satisfaction, else component key
  let tipTimer = null;
  let firstFit = false;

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
  function observed(countries, code) {
    return (countries || []).find(c => c.code === code) || null;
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
    let sum = 0, count = 0;
    for (const code of Object.keys(BORDERS || {})) {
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
    bar.innerHTML = LAYERS.components.map(c => {
      const vals = Object.values(LAYERS.countries || {}).map(x => x.parts[c.key]).filter(v => v !== null && v !== undefined);
      const avg = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
      const on = active === c.key ? ' pe-on' : '';
      return `<button class="pe-layer${on}" data-layer="${c.key}" title="${c.label} — وزن ${Math.round(c.weight * 100)}%">
        <span class="pe-cube"><i style="background:${scoreColor(avg)}"></i></span>
        <span class="pe-name">${c.label}</span><span class="pe-w">${Math.round(c.weight * 100)}%</span>
      </button>`;
    }).join('');
    fitLayout();
  }
  function renderLegend() {
    const meta = activeMeta();
    const avg = meanScore();
    legend.innerHTML = `<div class="pe-lt">${active ? 'طبقة ' : ''}${meta ? meta.label : 'الرضا'} ${active ? '(' + Math.round(meta.weight * 100) + '% من الرضا)' : ''}</div>
      <div class="pe-ls">متوسط الخريطة: ${avg === null ? 'مش مقاسة' : n(avg, 1)}</div>
      <div class="pe-ramp"></div>
      <div class="pe-keys"><span>0</span><span>100</span><span><i class="pe-swatch"></i>مش مقاسة</span></div>
      ${(STATE?.dummy !== false) ? '<div class="pe-dummy">عالم تجريبي (DUMMY): الأرقام تركيبية</div>' : ''}
      ${active ? '<button data-layer="sat">العودة للرضا المركّب</button>' : ''}`;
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
    const label = active ? meta.label : 'الرضا';
    const value = v.value === null || v.value === undefined ? 'مش مقاسة' : n(v.value, 1);
    const tag = v.assumed ? ' · مفترض' : '';
    const cov = v.coverage === null || v.coverage === undefined ? '' : ` · تغطية ${n(v.coverage, 0)}%`;
    tip.textContent = `${row.name_ar || code} (${code}) — ${label}: ${value}${tag}${cov}`;
    tip.style.display = 'block';
    clearTimeout(tipTimer);
    tipTimer = setTimeout(() => { tip.style.display = 'none'; }, 3500);
  }

  function render() {
    if (typeof STATE === 'undefined' || !STATE) return;
    fitLayout();
    if (!LAYERS || layersTick !== STATE.tick) {
      layersTick = STATE.tick;
      fetch('/api/layers').then(r => r.json()).then(d => {
        LAYERS = d;
        window.PE_LAYERS = d;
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
    for (const [code, d] of Object.entries(BORDERS)) {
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

  bar.addEventListener('click', e => {
    const b = e.target.closest('[data-layer]');
    if (!b) return;
    active = b.dataset.layer === 'sat' ? null : b.dataset.layer;
    render();
  });
  legend.addEventListener('click', e => {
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
