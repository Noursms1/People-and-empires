/* Overlay control panel for the playable prototype.
 * Loaded by play_game.py after play/index.html so the map, deep zoom and
 * phase-1 scaffold stay byte-for-byte untouched.
 *
 * Every sentence on this panel comes from the payload's catalog by key (play/i18n.js,
 * built from engine/labels.py). Nothing here is written in a language: the words, the
 * numbers and the country names all follow the reader's choice.
 */
(() => {
  'use strict';

  const css = `
    :root{--pe-bg:rgba(8,16,29,.92);--pe-line:#243b5c;--pe-ink:#e8f1ff;--pe-mut:#93aac8;--pe-acc:#4ea1ff;--pe-good:#3ddc97;--pe-warn:#ffcc66;--pe-bad:#ff6b6b}
    #pe-top,#pe-sheet{box-sizing:border-box;color:var(--pe-ink);font:14px/1.4 system-ui,'Segoe UI',Tahoma,Arial,sans-serif;background:var(--pe-bg);backdrop-filter:blur(8px);border-color:var(--pe-line)}
    #pe-top{position:fixed;top:0;left:0;right:0;z-index:20;display:flex;align-items:center;gap:8px;padding:8px 12px;border-bottom:1px solid var(--pe-line);flex-wrap:wrap}
    #pe-top .pe-title{font-weight:700;font-size:15px;margin-inline-start:auto;white-space:nowrap}
    #pe-top .pe-tick{color:var(--pe-mut);font-size:12px;white-space:nowrap}
    #pe-top button{background:#162b49;color:var(--pe-ink);border:1px solid var(--pe-line);border-radius:8px;padding:6px 11px;font:inherit;cursor:pointer;white-space:nowrap}
    #pe-top button:hover{border-color:var(--pe-acc)}
    #pe-top button:disabled{opacity:.45;cursor:default}
    #pe-top button.pe-primary{background:#1c548f;border-color:#397ec4}
    #pe-top .pe-lang{display:flex;align-items:center;gap:5px;color:var(--pe-mut);font-size:12px;white-space:nowrap}
    #pe-top .pe-lang select{background:#162b49;color:var(--pe-ink);border:1px solid var(--pe-line);border-radius:8px;padding:5px 7px;font:inherit;font-size:12px;cursor:pointer}
    #pe-top .pe-dummy{order:9;width:100%;text-align:center;background:#4a3212;border:1px solid #9a6b25;color:#ffdda1;border-radius:7px;padding:3px 8px;font-size:11px}
    #pe-top .pe-dummy[hidden]{display:none}
    #pe-sheet{position:fixed;bottom:0;left:0;right:0;z-index:20;border-top:1px solid var(--pe-line);border-radius:14px 14px 0 0;max-height:62vh;display:flex;flex-direction:column;transition:transform .2s ease}
    #pe-sheet.pe-collapsed{transform:translateY(calc(100% - 40px))}
    #pe-tabs{display:flex;align-items:center;gap:4px;padding:6px 10px;border-bottom:1px solid var(--pe-line);flex:0 0 auto}
    #pe-tabs button{background:none;border:0;color:var(--pe-mut);font:inherit;padding:6px 12px;border-radius:8px;cursor:pointer}
    #pe-tabs button.pe-on{background:#1b375c;color:var(--pe-ink)}
    #pe-tabs .pe-toggle{margin-inline-start:auto;color:var(--pe-mut);font-size:12px;background:none;border:0;cursor:pointer}
    #pe-body{overflow:auto;padding:10px 12px 14px;flex:1 1 auto}
    .pe-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:8px}
    .pe-stat{background:#0e1e34;border:1px solid var(--pe-line);border-radius:10px;padding:7px 9px}
    .pe-stat .k{color:var(--pe-mut);font-size:11px}
    .pe-stat .v{font-size:16px;font-weight:600;direction:ltr;text-align:right;unicode-bidi:isolate}
    html[dir="ltr"] .pe-stat .v{text-align:left}
    .pe-h{font-weight:700;margin:2px 0 8px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
    .pe-sub{color:var(--pe-mut);font-size:12px;margin:10px 0 6px}
    .pe-bar{height:8px;border-radius:6px;overflow:hidden;display:flex;background:#16243d;margin:6px 0}
    .pe-bar i{display:block;height:100%}
    .pe-legend{display:flex;gap:12px;flex-wrap:wrap;font-size:11px;color:var(--pe-mut)}
    .pe-legend b{font-weight:600;direction:ltr;unicode-bidi:isolate}
    .pe-policy{margin:10px 0}
    .pe-policy label{display:flex;justify-content:space-between;font-size:12px;color:var(--pe-mut)}
    .pe-policy label span{direction:ltr;unicode-bidi:isolate;color:var(--pe-ink)}
    .pe-policy input{width:100%;accent-color:var(--pe-acc)}
    .pe-list{display:flex;flex-direction:column;gap:4px;margin-top:6px}
    .pe-row{display:flex;align-items:center;gap:8px;padding:6px 8px;border:1px solid var(--pe-line);border-radius:8px;background:#0e1e34;cursor:pointer}
    .pe-row:hover{border-color:var(--pe-acc)}
    .pe-row .n{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
    .pe-row .v{direction:ltr;unicode-bidi:isolate;color:var(--pe-mut);font-size:12px}
    #pe-search{width:100%;box-sizing:border-box;background:#0e1e34;color:var(--pe-ink);border:1px solid var(--pe-line);border-radius:8px;padding:8px 10px;font:inherit}
    #pe-env{font-size:10px;color:var(--pe-mut);padding:2px 10px 6px;border-top:1px solid #16243d;direction:ltr;text-align:right}
    .pe-note{color:var(--pe-warn);font-size:11px;margin-top:8px}
    .pe-llist{display:flex;flex-direction:column;gap:3px}
    .pe-ll{display:flex;align-items:center;gap:8px;padding:4px 8px;border:1px solid var(--pe-line);border-radius:7px;background:#0e1e34;font-size:12px}
    .pe-ll .k{flex:1;color:var(--pe-mut)}
    .pe-ll .k small{color:#6f89aa;font-size:10px;margin-inline-start:4px;direction:ltr;unicode-bidi:isolate}
    .pe-ll .v{font-weight:600;direction:ltr;unicode-bidi:isolate}
    .pe-ll .v.pe-u{font-weight:400;color:var(--pe-mut);direction:inherit;unicode-bidi:isolate}
    .pe-ll .a{color:var(--pe-warn);font-size:10px}
  `;
  const st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

  // Interface text comes from the catalog by key, never from a copy here.
  function label(key, vars) {
    if (window.PE_I18N) return window.PE_I18N.t(key, vars);
    return key;
  }
  function n(v, d = 1) {
    if (v === null || v === undefined || Number.isNaN(v)) return '—';
    if (window.PE_I18N) return window.PE_I18N.num(v, d);
    return String(v);
  }
  // A country's name in the reader's language, from the browser's own data by code.
  function nameOf(code) {
    if (window.PE_I18N) return window.PE_I18N.regionName(code);
    return code || '';
  }
  function currentLang() {
    return window.PE_I18N ? window.PE_I18N.lang() : '';
  }

  const top = document.createElement('div');
  top.id = 'pe-top';
  top.innerHTML = `
    <div class="pe-title" data-i18n="ui.title"></div>
    <div class="pe-tick" id="pe-tick"></div>
    <button class="pe-primary" id="pe-step1" data-i18n="panel.step_one"></button>
    <button id="pe-step12" data-i18n="panel.step_twelve"></button>
    <button id="pe-new" data-i18n="panel.new_game"></button>
    <label class="pe-lang"><span data-i18n="language.label"></span><select id="pe-lang"></select></label>
    <div data-i18n="panel.dummy_banner" class="pe-dummy" id="pe-dummy"></div>
  `;
  document.body.appendChild(top);

  const sheet = document.createElement('section');
  sheet.id = 'pe-sheet';
  sheet.innerHTML = `
    <div id="pe-tabs">
      <button data-tab="player" class="pe-on" data-i18n="tab.player"></button>
      <button data-tab="world" data-i18n="tab.world"></button>
      <button data-tab="country" data-i18n="tab.country"></button>
      <button class="pe-toggle" id="pe-toggle"></button>
    </div>
    <div id="pe-body"></div>
    <div id="pe-env"></div>
  `;
  document.body.appendChild(sheet);

  const body = sheet.querySelector('#pe-body');
  const envEl = sheet.querySelector('#pe-env');
  const tickEl = top.querySelector('#pe-tick');
  const langEl = top.querySelector('#pe-lang');

  let STATE = null;
  let ENV = null;
  let tab = 'player';
  let inspected = null;
  let busy = false;

  function fmtPop(v) {
    if (v === null || v === undefined) return '—';
    const a = Math.abs(v);
    if (a >= 1e9) return n(v / 1e9, 2) + 'B';
    if (a >= 1e6) return n(v / 1e6, 1) + 'M';
    if (a >= 1e3) return n(v / 1e3, 1) + 'K';
    return n(v, 0);
  }
  function fmtMoney(v) {
    if (v === null || v === undefined) return '—';
    const a = Math.abs(v);
    if (a >= 1e12) return n(v / 1e12, 2) + 'T';
    if (a >= 1e9) return n(v / 1e9, 2) + 'B';
    if (a >= 1e6) return n(v / 1e6, 2) + 'M';
    return n(v, 0);
  }
  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  // A buried entity has no surface name: the catalogue's name for its region is not its
  // name, so the card and the lists show its code and what it is instead.
  function isSubsurface(c) {
    return !!c && c.entity === 'subsurface';
  }
  function entityName(c) {
    return `<span dir="ltr">${esc(c.code)}</span> · ${esc(label('underground.entity'))}`;
  }
  function rowName(c) {
    const name = isSubsurface(c) ? esc(label('underground.entity')) : esc(nameOf(c.code));
    return `<span class="n">${name} <small style="color:var(--pe-mut)" dir="ltr">${esc(c.code)}</small></span>`;
  }
  function dictionaryLine(c) {
    const L = window.PE_LAYERS;
    if (!isSubsurface(c) || !L || !L.underground || !L.underground.dictionary) return '';
    const cov = L.underground.dictionary.coverage;
    if (!cov) return '';
    return `<div class="pe-sub">${esc(label('underground.dictionary', {
      layer: label('underground.layer'), known: n(cov.known, 1), deciphered: cov.deciphered,
      terms: cov.terms, not_deciphered: label('underground.not_deciphered') }))}</div>`;
  }
  function call(path, opts = {}) {
    return fetch(path, { headers: { 'Content-Type': 'application/json' }, ...opts }).then(r => r.json());
  }
  function stat(k, v) {
    return `<div class="pe-stat"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div></div>`;
  }
  function coverage(c) {
    if (!c) return '';
    const cov = c.sat_coverage;
    // Three shapes arrive here and only one of them is a three-way split:
    // a country reports coverage as a single number, the world summary reports
    // known_mean / assumed_mean / missing_mean, and an older shape used
    // known / assumed / missing. Anything else is not measured, and saying so
    // is better than printing zeros beside a line claiming they sum to 100.
    const pick = (o, ...keys) => {
      for (const key of keys) if (typeof o[key] === 'number') return o[key];
      return null;
    };
    if (cov === null || cov === undefined) {
      return `<div class="pe-sub">${esc(label('coverage.not_measured'))}</div>`;
    }
    if (typeof cov === 'number') {
      const k = Math.max(0, Math.min(100, cov)), m = 100 - k;
      return `<div class="pe-sub">${esc(label('coverage.known_and_missing', { known: n(k, 1), missing: n(m, 1) }))}</div>
        <div class="pe-bar"><i style="width:${k}%;background:#3ddc97"></i><i style="width:${m}%;background:#6b7a90"></i></div>
        <div class="pe-legend"><span>${esc(label('coverage.legend_known', { value: n(k, 1) }))}</span><span>${esc(label('coverage.legend_missing', { value: n(m, 1) }))}</span></div>`;
    }
    const k = pick(cov, 'known', 'known_mean');
    const a = pick(cov, 'assumed', 'assumed_mean');
    const m = pick(cov, 'missing', 'missing_mean');
    if (k === null || a === null || m === null) {
      // A shape this bar does not know is a schema change, not a missing value.
      // Saying "not measured" on the page is honest; saying nothing in the log
      // would leave the change to be discovered by eye.
      console.warn('coverage: unrecognised sat_coverage shape', Object.keys(cov));
      return `<div class="pe-sub">${esc(label('coverage.not_measured'))}</div>`;
    }
    return `<div class="pe-sub">${esc(label('coverage.split_rule'))}</div>
      <div class="pe-bar"><i style="width:${k}%;background:#3ddc97"></i><i style="width:${a}%;background:#ffcc66"></i><i style="width:${m}%;background:#6b7a90"></i></div>
      <div class="pe-legend"><span>${esc(label('coverage.legend_known', { value: n(k, 1) }))}</span><span>${esc(label('coverage.legend_assumed', { value: n(a, 1) }))}</span><span>${esc(label('coverage.legend_missing', { value: n(m, 1) }))}</span></div>`;
  }
  function lifeLayers(c) {
    const L = window.PE_LAYERS;
    if (!c || !L || !L.components || !L.countries?.[c.code]) return '';
    const info = L.countries[c.code];
    return `<div class="pe-sub">${esc(label('panel.layers_heading', { version: L.version }))}</div>
      <div class="pe-llist">${L.components.map(comp => {
        const v = info.parts[comp.key];
        const missing = v === null || v === undefined;
        const assumed = info.assumed.includes(comp.key);
        return `<div class="pe-ll"><span class="k">${esc(label(comp.label_key || 'layer.' + comp.key))}<small>${n(comp.weight * 100, 0)}%</small></span>
          <span class="v ${missing ? 'pe-u' : ''}">${missing ? esc(label('common.not_measured')) : n(v, 1)}</span>
          ${assumed ? `<span class="a">${esc(label('common.assumed'))}</span>` : ''}</div>`;
      }).join('')}</div>`;
  }
  function countryCards(c) {
    if (!c) return `<div class="pe-sub">${esc(label('country.none'))}</div>`;
    return `<div class="pe-h">${isSubsurface(c)
        ? entityName(c)
        : `${esc(nameOf(c.code))} <span style="color:var(--pe-mut);font-size:12px" dir="ltr">${esc(c.code)}</span>`}
      <span style="font-size:11px;color:var(--pe-mut)">${esc(label(c.tier === 'full' ? 'panel.tier_full' : 'panel.tier_light'))}</span></div>
      <div class="pe-grid">
        ${stat(label('stat.sat'), n(c.sat, 1))}
        ${stat(label('stat.pop'), fmtPop(c.pop))}
        ${stat(label('stat.gdp'), fmtMoney(c.gdp))}
        ${stat(label('stat.gdppc'), fmtMoney(c.gdppc))}
        ${stat(label('stat.debt'), n(c.debt, 1))}
        ${stat(label('stat.infl'), n(c.infl, 1))}
        ${stat(label('stat.legit'), n(c.legit, 1))}
        ${stat(label('stat.stab'), n(c.stab, 1))}
        ${stat(label('stat.opp'), n(c.opp, 1))}
        ${stat(label('stat.unknown'), n(c.unknown_count, 0))}
      </div>${coverage(c)}${dictionaryLine(c)}${lifeLayers(c)}`;
  }
  function policies(c) {
    if (!c) return '';
    const rows = [
      ['tax', 'policy.tax', '%', c.tax ?? 0, 0, 60, 0.5],
      ['mil_share', 'policy.mil', '%', c.mil_share ?? 0, 0, 30, 0.5],
      ['service_pct', 'layer.services', '%', (c.service_pct ?? 0) * 100, 0, 60, 1],
    ];
    return `<div class="pe-sub">${esc(label('policy.heading'))}</div>` + rows.map(([key, textKey, unit, val, lo, hi, step]) => `
      <div class="pe-policy">
        <label for="pe-${key}">${esc(label(textKey))}<span id="pe-${key}-v">${n(Number(val), step < 1 ? 1 : 0)}${unit}</span></label>
        <input type="range" id="pe-${key}" data-key="${key}" min="${lo}" max="${hi}" step="${step}" value="${val}">
      </div>`).join('');
  }
  function renderWorld() {
    const s = STATE.summary || {};
    const cov = s.satisfaction_coverage || {};
    const rows = (STATE.countries || []).slice().sort((a, b) => (b.sat ?? -1) - (a.sat ?? -1)).slice(0, 12);
    return `<div class="pe-h">${esc(label('world.summary'))}</div>
      <div class="pe-grid">
        ${stat(label('stat.pop'), n(s.pop_bn, 2) + 'B')}
        ${stat(label('stat.gdp'), n(s.gdp_tn, 1) + 'T')}
        ${stat(label('world.sat_mean'), n(s.sat_mean, 2))}
        ${stat(label('world.crisis'), n(s.crisis, 0))}
        ${stat(label('world.unknown_sat'), n(s.unknown_sat, 0))}
        ${stat(label('world.full_known'), n(cov.full_known, 0))}
      </div>
      ${coverage({ sat_coverage: cov })}
      <div class="pe-sub">${esc(label('world.top'))}</div>
      <div class="pe-list">${rows.map(c => `<div class="pe-row" data-inspect="${esc(c.code)}">${rowName(c)}<span class="v">${n(c.sat, 1)}</span></div>`).join('')}</div>`;
  }
  function renderCountry() {
    const q = (document.querySelector('#pe-search')?.value || '').trim().toLowerCase();
    const list = (STATE?.countries || []).filter(c => !q || c.code.toLowerCase().includes(q)
      || nameOf(c.code).toLowerCase().includes(q))
      .sort((a, b) => nameOf(a.code).localeCompare(nameOf(b.code), currentLang())).slice(0, 25);
    const c = inspected ? (STATE?.countries || []).find(x => x.code === inspected) : null;
    return `<input id="pe-search" placeholder="${esc(label('country.search'))}" value="${esc(q)}">
      ${c ? `<div style="margin-top:10px">${countryCards(c)}</div>` : `<div class="pe-sub">${esc(label('country.hint'))}</div>`}
      <div class="pe-list">${list.map(x => `<div class="pe-row" data-inspect="${esc(x.code)}">${rowName(x)}<span class="v">${n(x.sat, 1)}</span></div>`).join('')}</div>`;
  }
  function render() {
    if (!STATE) return;
    tickEl.textContent = label('panel.tick_line', { tick: n(STATE.tick, 0), player: STATE.player || '—' });
    const dummyEl = top.querySelector('#pe-dummy');
    if (dummyEl) dummyEl.hidden = STATE.dummy === false;
    if (tab === 'player') body.innerHTML = countryCards(STATE.player_country) + policies(STATE.player_country);
    else if (tab === 'world') body.innerHTML = renderWorld();
    else body.innerHTML = renderCountry();
    if (ENV) envEl.textContent = label('env.line', {
      python: ENV.python, machine: ENV.machine, libc: ENV.libc, values_version: ENV.values_version,
    });
  }
  function setState(s) {
    const data = s?.state || s;
    if (!data || !data.countries) return;
    STATE = data;
    render();
  }
  window.peRender = render;
  async function act(path, payload) {
    if (busy) return;
    busy = true;
    top.querySelectorAll('button').forEach(b => b.disabled = true);
    try {
      const data = await call(path, { method: 'POST', body: JSON.stringify(payload || {}) });
      setState(data);
      if (window.load) window.load();   // refresh the map from the server too
    } catch (e) {
      console.error('[panel]', e);
    } finally {
      busy = false;
      top.querySelectorAll('button').forEach(b => b.disabled = false);
    }
  }

  // The static chrome (the bar, the tabs, the fold) is written once and painted from the
  // catalog: a language change repaints it instead of rebuilding the page.
  function paint() {
    document.querySelectorAll('[data-i18n]').forEach(el => { el.textContent = label(el.dataset.i18n); });
    const collapsed = sheet.classList.contains('pe-collapsed');
    const toggle = sheet.querySelector('#pe-toggle');
    if (toggle) toggle.textContent = label(collapsed ? 'panel.expand' : 'panel.collapse');
    fillLanguages();
  }
  function fillLanguages() {
    if (!langEl || !window.PE_I18N) return;
    const languages = window.PE_I18N.languages();
    langEl.textContent = '';
    languages.forEach(code => {
      const option = document.createElement('option');
      option.value = code;
      option.textContent = label('language.' + code);
      langEl.appendChild(option);
    });
    langEl.value = currentLang();
    langEl.setAttribute('aria-label', label('language.label'));
  }

  top.querySelector('#pe-step1').onclick = () => act('/api/tick', { n: 1 });
  top.querySelector('#pe-step12').onclick = () => act('/api/tick', { n: 12 });
  top.querySelector('#pe-new').onclick = () => act('/api/new', { player: STATE?.player || 'EGY' });
  langEl.onchange = (e) => {
    if (window.PE_I18N) window.PE_I18N.setLang(e.target.value);
  };
  sheet.querySelector('#pe-toggle').onclick = () => {
    sheet.classList.toggle('pe-collapsed');
    paint();
  };
  sheet.querySelector('#pe-tabs').addEventListener('click', (e) => {
    const t = e.target.closest('button[data-tab]');
    if (!t) return;
    tab = t.dataset.tab;
    sheet.querySelectorAll('button[data-tab]').forEach(b => b.classList.toggle('pe-on', b === t));
    sheet.classList.remove('pe-collapsed');
    paint();
    render();
  });
  function inspect(code) {
    inspected = code;
    tab = 'country';
    sheet.classList.remove('pe-collapsed');
    sheet.querySelectorAll('button[data-tab]').forEach(b => b.classList.toggle('pe-on', b.dataset.tab === 'country'));
    paint();
    render();
  }
  window.peInspect = inspect;
  body.addEventListener('click', (e) => {
    const row = e.target.closest('[data-inspect]');
    if (row) inspect(row.dataset.inspect);
  });
  body.addEventListener('input', (e) => {
    if (e.target.id === 'pe-search') { const p = e.target.selectionStart; render(); const s = document.querySelector('#pe-search'); if (s) { s.focus(); s.setSelectionRange(p, p); } return; }
    const key = e.target.dataset?.key;
    if (!key) return;
    const unit = key === 'service_pct' ? '' : '%';
    const lab = document.querySelector('#pe-' + key + '-v');
    if (lab) lab.textContent = n(Number(e.target.value), 0) + unit;
  });
  body.addEventListener('change', (e) => {
    const key = e.target.dataset?.key;
    if (!key || !STATE?.player) return;
    const v = Number(e.target.value);
    act('/api/policy', { code: STATE.player, policy: { [key]: key === 'service_pct' ? v / 100 : v } });
  });

  // A language change repaints everything this panel owns, then the map, which listens
  // for the same event on its own.
  window.addEventListener('pe:lang', () => { paint(); render(); });

  // Click on the map selects the nearest country into the "country" tab.
  let down = null;
  document.addEventListener('mousedown', (e) => { down = { x: e.clientX, y: e.clientY }; });
  document.addEventListener('mouseup', (e) => {
    if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 5) return;
    down = null;
    if (!e.target.closest || !e.target.closest('#svgmap')) return;
    if (typeof CENTROIDS === 'undefined') return;
    const svg = document.querySelector('#svgmap');
    if (!svg) return;
    const r = svg.getBoundingClientRect();
    const z = typeof Z !== 'undefined' ? Z : { scale: 1, x: 0, y: 0 };
    // The SVG keeps its 1920x960 viewBox under the default "meet" fit, so a click has to
    // pass through the same letterbox the map draws with: one CSS pixel is `base` viewBox
    // units and the margins are ox, oy. Without them a click near an edge lands on a
    // country the player is not pointing at.
    const base = Math.min(r.width / 1920, r.height / 960);
    if (!base) return;
    const ox = (r.width - base * 1920) / 2;
    const oy = (r.height - base * 960) / 2;
    const mx = ((e.clientX - r.left - ox) / base - z.x) / z.scale;
    const my = ((e.clientY - r.top - oy) / base - z.y) / z.scale;
    const lon = mx / 1920 * 360 - 180;
    const lat = 90 - my / 960 * 180;
    let best = null, bd = Infinity;
    for (const [code, [cla, clo]] of Object.entries(CENTROIDS)) {
      const d = (cla - lat) ** 2 + (clo - lon) ** 2;
      if (d < bd) { bd = d; best = code; }
    }
    if (best) inspect(best);
  });

  paint();
  if (window.PE_I18N) window.PE_I18N.onReady(() => { paint(); render(); });
  call('/api/state').then(setState).catch(() => {});
  call('/api/env').then(e => { ENV = e; render(); }).catch(() => {});
  setInterval(() => call('/api/state').then(setState).catch(() => {}), 15000);
})();
