/* Overlay control panel for the playable prototype.
 * Loaded by play_game.py after play/index.html so the map, deep zoom and
 * phase-1 scaffold stay byte-for-byte untouched.
 */
(() => {
  'use strict';

  const css = `
    :root{--pe-bg:rgba(8,16,29,.92);--pe-line:#243b5c;--pe-ink:#e8f1ff;--pe-mut:#93aac8;--pe-acc:#4ea1ff;--pe-good:#3ddc97;--pe-warn:#ffcc66;--pe-bad:#ff6b6b}
    #pe-top,#pe-sheet{box-sizing:border-box;color:var(--pe-ink);font:14px/1.4 system-ui,'Segoe UI',Tahoma,Arial,sans-serif;background:var(--pe-bg);backdrop-filter:blur(8px);border-color:var(--pe-line)}
    #pe-top{position:fixed;top:0;left:0;right:0;z-index:20;display:flex;align-items:center;gap:8px;padding:8px 12px;border-bottom:1px solid var(--pe-line);flex-wrap:wrap}
    #pe-top .pe-title{font-weight:700;font-size:15px;margin-left:auto;white-space:nowrap}
    #pe-top .pe-tick{color:var(--pe-mut);font-size:12px;white-space:nowrap}
    #pe-top button{background:#162b49;color:var(--pe-ink);border:1px solid var(--pe-line);border-radius:8px;padding:6px 11px;font:inherit;cursor:pointer;white-space:nowrap}
    #pe-top button:hover{border-color:var(--pe-acc)}
    #pe-top button:disabled{opacity:.45;cursor:default}
    #pe-top button.pe-primary{background:#1c548f;border-color:#397ec4}
    #pe-top .pe-dummy{order:9;width:100%;text-align:center;background:#4a3212;border:1px solid #9a6b25;color:#ffdda1;border-radius:7px;padding:3px 8px;font-size:11px}
    #pe-top .pe-dummy[hidden]{display:none}
    #pe-sheet{position:fixed;bottom:0;left:0;right:0;z-index:20;border-top:1px solid var(--pe-line);border-radius:14px 14px 0 0;max-height:62vh;display:flex;flex-direction:column;transition:transform .2s ease}
    #pe-sheet.pe-collapsed{transform:translateY(calc(100% - 40px))}
    #pe-tabs{display:flex;align-items:center;gap:4px;padding:6px 10px;border-bottom:1px solid var(--pe-line);flex:0 0 auto}
    #pe-tabs button{background:none;border:0;color:var(--pe-mut);font:inherit;padding:6px 12px;border-radius:8px;cursor:pointer}
    #pe-tabs button.pe-on{background:#1b375c;color:var(--pe-ink)}
    #pe-tabs .pe-toggle{margin-right:auto;color:var(--pe-mut);font-size:12px;background:none;border:0;cursor:pointer}
    #pe-body{overflow:auto;padding:10px 12px 14px;flex:1 1 auto}
    .pe-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(128px,1fr));gap:8px}
    .pe-stat{background:#0e1e34;border:1px solid var(--pe-line);border-radius:10px;padding:7px 9px}
    .pe-stat .k{color:var(--pe-mut);font-size:11px}
    .pe-stat .v{font-size:16px;font-weight:600;direction:ltr;text-align:right;unicode-bidi:isolate}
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
    #pe-worlds button.pe-row{width:100%;font:inherit;text-align:inherit;color:inherit;box-sizing:border-box}
    #pe-worlds button.pe-row[aria-disabled="true"]{cursor:default;opacity:.9}
    #pe-worlds button.pe-row:focus-visible{outline:2px solid var(--pe-acc);outline-offset:2px}
    .pe-row .n{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
    .pe-row .v{direction:ltr;unicode-bidi:isolate;color:var(--pe-mut);font-size:12px}
    #pe-search{width:100%;box-sizing:border-box;background:#0e1e34;color:var(--pe-ink);border:1px solid var(--pe-line);border-radius:8px;padding:8px 10px;font:inherit}
    #pe-env{font-size:10px;color:var(--pe-mut);padding:2px 10px 6px;border-top:1px solid #16243d;direction:ltr;text-align:right}
    .pe-note{color:var(--pe-warn);font-size:11px;margin-top:8px}
    .pe-llist{display:flex;flex-direction:column;gap:3px}
    .pe-ll{display:flex;align-items:center;gap:8px;padding:4px 8px;border:1px solid var(--pe-line);border-radius:7px;background:#0e1e34;font-size:12px}
    .pe-ll .k{flex:1;color:var(--pe-mut)}
    .pe-ll .k small{color:#6f89aa;font-size:10px;margin-left:4px;direction:ltr;unicode-bidi:isolate}
    .pe-ll .v{font-weight:600;direction:ltr;unicode-bidi:isolate}
    .pe-ll .v.pe-u{font-weight:400;color:var(--pe-mut);direction:rtl;unicode-bidi:isolate}
    .pe-ll .a{color:var(--pe-warn);font-size:10px}
  `;
  const st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

  const top = document.createElement('div');
  top.id = 'pe-top';
  top.innerHTML = `
    <div class="pe-title">شعوب وإمبراطوريات</div>
    <div class="pe-tick" id="pe-tick">تكة 0</div>
    <button class="pe-primary" id="pe-step1">تكة واحدة</button>
    <button id="pe-step12">+12 تكة</button>
    <button id="pe-new">لعبة جديدة</button>
    <div class="pe-dummy" id="pe-dummy">عالم تجريبي (DUMMY) — الأرقام تركيبية، مش قياسات حقيقية</div>
  `;
  document.body.appendChild(top);

  const sheet = document.createElement('section');
  sheet.id = 'pe-sheet';
  sheet.innerHTML = `
    <div id="pe-tabs">
      <button data-tab="player" class="pe-on">اللاعب</button>
      <button data-tab="world">العالم</button>
      <button data-tab="country">دولة</button>
      <button class="pe-toggle" id="pe-toggle">إخفاء ▾</button>
    </div>
    <div id="pe-body"></div>
    <div id="pe-env"></div>
  `;
  document.body.appendChild(sheet);

  const body = sheet.querySelector('#pe-body');
  const envEl = sheet.querySelector('#pe-env');
  const tickEl = top.querySelector('#pe-tick');

  let STATE = null;
  let ENV = null;
  let tab = 'player';
  let inspected = null;
  let busy = false;
  let WORLDS = null;          // GET /api/worlds: every world the file holds
  let WORLDS_ERROR = null;    // why the last read of that inventory failed
  let WORLD_NOTICE = null;    // the last open that failed, with its reason

  function n(v, d = 1) {
    if (v === null || v === undefined || Number.isNaN(v)) return '—';
    return Number(v).toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d });
  }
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
  // Interface text comes from the payload's one label map, never from a copy here.
  function label(key, vars) {
    const text = (window.PE_LAYERS && window.PE_LAYERS.labels && window.PE_LAYERS.labels[key]) || '';
    if (!text) return '';
    return String(text).replace(/\{(\w+)\}/g, (m, k) => (vars && k in vars ? String(vars[k]) : m));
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
    const name = isSubsurface(c) ? esc(label('underground.entity')) : esc(c.name_ar || c.code);
    return `<span class="n">${name} <small style="color:var(--pe-mut)" dir="ltr">${esc(c.code)}</small></span>`;
  }
  function dictionaryLine(c) {
    const L = window.PE_LAYERS;
    if (!isSubsurface(c) || !L || !L.underground || !L.underground.dictionary) return '';
    const cov = L.underground.dictionary.coverage;
    if (!cov) return '';
    return `<div class="pe-sub">${esc(label('underground.dictionary', {
      layer: label('underground.layer'), known: n(cov.known, 1), deciphered: cov.deciphered,
      terms: cov.terms, not_deciphered: L.underground.not_deciphered }))}</div>`;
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
      return `<div class="pe-sub">\u062a\u063a\u0637\u064a\u0629 \u0627\u0644\u0631\u0636\u0627: \u0645\u0634 \u0645\u0642\u0627\u0633\u0629</div>`;
    }
    if (typeof cov === 'number') {
      const k = Math.max(0, Math.min(100, cov)), m = 100 - k;
      return `<div class="pe-sub">\u062a\u063a\u0637\u064a\u0629 \u0627\u0644\u0631\u0636\u0627: <b>${n(k, 1)}%</b> \u0645\u0639\u0631\u0648\u0641\u0629\u060c \u0648\u0627\u0644\u0628\u0627\u0642\u064a (${n(m, 1)}%) \u0646\u0627\u0642\u0635</div>
        <div class="pe-bar"><i style="width:${k}%;background:#3ddc97"></i><i style="width:${m}%;background:#6b7a90"></i></div>
        <div class="pe-legend"><span>\u0645\u0639\u0631\u0648\u0641 <b>${n(k, 1)}%</b></span><span>\u0646\u0627\u0642\u0635 <b>${n(m, 1)}%</b></span></div>`;
    }
    const k = pick(cov, 'known', 'known_mean');
    const a = pick(cov, 'assumed', 'assumed_mean');
    const m = pick(cov, 'missing', 'missing_mean');
    if (k === null || a === null || m === null) {
      // A shape this bar does not know is a schema change, not a missing value.
      // Saying "not measured" on the page is honest; saying nothing in the log
      // would leave the change to be discovered by eye.
      console.warn('coverage: unrecognised sat_coverage shape', Object.keys(cov));
      return `<div class="pe-sub">\u062a\u063a\u0637\u064a\u0629 \u0627\u0644\u0631\u0636\u0627: \u0645\u0634 \u0645\u0642\u0627\u0633\u0629</div>`;
    }
    return `<div class="pe-sub">\u0645\u0639\u0631\u0648\u0641 + \u0645\u0641\u062a\u0631\u0636 + \u0646\u0627\u0642\u0635 = 100</div>
      <div class="pe-bar"><i style="width:${k}%;background:#3ddc97"></i><i style="width:${a}%;background:#ffcc66"></i><i style="width:${m}%;background:#6b7a90"></i></div>
      <div class="pe-legend"><span>\u0645\u0639\u0631\u0648\u0641 <b>${n(k, 1)}%</b></span><span>\u0645\u0641\u062a\u0631\u0636 <b>${n(a, 1)}%</b></span><span>\u0646\u0627\u0642\u0635 <b>${n(m, 1)}%</b></span></div>`;
  }
  function lifeLayers(c) {
    const L = window.PE_LAYERS;
    if (!c || !L || !L.components || !L.countries?.[c.code]) return '';
    const info = L.countries[c.code];
    return `<div class="pe-sub">طبقات الحياة السبع (أوزان ${esc(L.version)})</div>
      <div class="pe-llist">${L.components.map(comp => {
        const v = info.parts[comp.key];
        const missing = v === null || v === undefined;
        const assumed = info.assumed.includes(comp.key);
        return `<div class="pe-ll"><span class="k">${esc(comp.label)}<small>${Math.round(comp.weight * 100)}%</small></span>
          <span class="v ${missing ? 'pe-u' : ''}">${missing ? 'مش مقاسة' : n(v, 1)}</span>
          ${assumed ? '<span class="a">مفترض</span>' : ''}</div>`;
      }).join('')}</div>`;
  }
  function countryCards(c) {
    if (!c) return '<div class="pe-sub">لا توجد دولة.</div>';
    return `<div class="pe-h">${isSubsurface(c)
        ? entityName(c)
        : `${esc(c.name_ar)} <span style="color:var(--pe-mut);font-size:12px" dir="ltr">${esc(c.code)}</span>`}
      <span style="font-size:11px;color:var(--pe-mut)">${c.tier === 'full' ? 'محاكاة كاملة' : 'محاكاة أخف'}</span></div>
      <div class="pe-grid">
        ${stat('الرضا', n(c.sat, 1))}
        ${stat('السكان', fmtPop(c.pop))}
        ${stat('الناتج', fmtMoney(c.gdp))}
        ${stat('نصيب الفرد', fmtMoney(c.gdppc))}
        ${stat('الدين / الناتج', n(c.debt, 1))}
        ${stat('التضخم', n(c.infl, 1))}
        ${stat('الشرعية', n(c.legit, 1))}
        ${stat('الاستقرار', n(c.stab, 1))}
        ${stat('المعارضة', n(c.opp, 1))}
        ${stat('حقول ناقصة', n(c.unknown_count, 0))}
      </div>${coverage(c)}${dictionaryLine(c)}${lifeLayers(c)}`;
  }
  function policies(c) {
    if (!c) return '';
    const rows = [
      ['tax', 'الضريبة', '%', c.tax ?? 0, 0, 60, 0.5],
      ['mil_share', 'الإنفاق العسكري', '%', c.mil_share ?? 0, 0, 30, 0.5],
      ['service_pct', 'الخدمات', '%', (c.service_pct ?? 0) * 100, 0, 60, 1],
    ];
    return `<div class="pe-sub">سياسات اللاعب (تُطبّق فوراً وتُحفظ)</div>` + rows.map(([key, label, unit, val, lo, hi, step]) => `
      <div class="pe-policy">
        <label for="pe-${key}">${label}<span id="pe-${key}-v">${n(Number(val), step < 1 ? 1 : 0)}${unit}</span></label>
        <input type="range" id="pe-${key}" data-key="${key}" min="${lo}" max="${hi}" step="${step}" value="${val}">
      </div>`).join('');
  }
  // A saved world is a row you can open, not a number to remember. The list is the
  // server's own inventory (GET /api/worlds); the page keeps no copy of it, and the
  // row that is open says so. Nothing here starts a world: that is the top bar's
  // button, and it adds a world rather than replacing one.
  function fmtWhen(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    const p = v => String(v).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
  }
  // A read that fails is not silence: the reason is kept and shown, and a list that is
  // still on screen is marked as the last good read rather than passed off as current.
  // Two reads can be out at once, and the order they come back in is not the page's to
  // choose: the newest read is the one that speaks. A response that was already out of
  // date when it landed is dropped, so a slow success cannot clear a failure that came
  // after it, and a slow failure cannot mark a newer list stale.
  let worldsSeq = 0;
  function refreshWorlds() {
    const seq = ++worldsSeq;
    return call('/api/worlds').then(w => {
      if (seq !== worldsSeq) return w;          // an answer already out of date
      if (!w || !Array.isArray(w.worlds)) {
        WORLDS_ERROR = 'الرد مالوش جرد عوالم';
      } else {
        WORLDS = w;
        WORLDS_ERROR = null;
      }
      if (tab === 'world') render();
      return w;
    }).catch(e => {
      if (seq !== worldsSeq) return null;       // an answer already out of date
      WORLDS_ERROR = (e && e.message) ? e.message : 'الطلب فشل';
      if (tab === 'world') render();
      return null;
    });
  }
  function openWorld(id) {
    if (!id || busy || id === STATE?.world_id) return Promise.resolve();
    return act('/api/open', { world: id }).then(data => {
      // Every failed open says something: the server's reason when it named one, and
      // the fact that the reply carried no world when it did not.
      if (data && data.error) WORLD_NOTICE = { id: id, reason: data.error };
      else if (!data || !data.countries) WORLD_NOTICE = { id: id, reason: 'الرد مافيهوش حالة عالم' };
      else WORLD_NOTICE = null;
      return refreshWorlds();
    });
  }
  function worldsSection() {
    const stale = WORLDS_ERROR
      ? `<div class="pe-note" id="pe-worlds-stale">جرد العوالم ما اتقراش: ${esc(WORLDS_ERROR)}${
          WORLDS ? ' — اللي تحت آخر جرد ناجح، وممكن يكون قديم' : ''}</div>`
      : '';
    if (!WORLDS) {
      return `<div class="pe-h">العوالم المحفوظة</div>${stale}${
        WORLDS_ERROR ? '' : '<div class="pe-sub">بتُقرأ…</div>'}`;
    }
    const list = WORLDS.worlds || [];
    if (!list.length) return `<div class="pe-h">العوالم المحفوظة</div>${stale}<div class="pe-sub">مفيش عالم محفوظ لسة.</div>`;
    return `<div class="pe-h">العوالم المحفوظة <span style="font-size:11px;color:var(--pe-mut)">${list.length} في الملف</span></div>
      ${stale}
      <div class="pe-list" id="pe-worlds">${list.map(w => `
        <button type="button" class="pe-row" data-world="${esc(w.world_id)}"${
          w.current ? ' aria-current="true" aria-disabled="true"' : ''}>
          <span class="n" dir="ltr">${esc(w.world_id)}${w.current ? ' · الحالي' : ''}</span>
          <span class="v">${esc(w.player || '—')} · تكة ${n(w.last_tick, 0)}<br>${esc(fmtWhen(w.created_at))}</span>
          ${w.current ? '' : '<span class="a">افتح</span>'}
        </button>`).join('')}</div>
      ${WORLD_NOTICE ? `<div class="pe-note" id="pe-worlds-error">تعذر فتح «${esc(WORLD_NOTICE.id)}»: ${esc(WORLD_NOTICE.reason)}</div>` : ''}
      <div class="pe-sub">اضغط على عالم لفتحه. «لعبة جديدة» بتضيف عالم، مش بتمسح اللي موجود.</div>`;
  }
  function renderWorld() {
    const s = STATE.summary || {};
    const cov = s.satisfaction_coverage || {};
    const rows = (STATE.countries || []).slice().sort((a, b) => (b.sat ?? -1) - (a.sat ?? -1)).slice(0, 12);
    return `${worldsSection()}<div class="pe-h">ملخص العالم</div>
      <div class="pe-grid">
        ${stat('السكان', n(s.pop_bn, 2) + 'B')}
        ${stat('الناتج', n(s.gdp_tn, 1) + 'T')}
        ${stat('متوسط الرضا', n(s.sat_mean, 2))}
        ${stat('دول في أزمة', n(s.crisis, 0))}
        ${stat('رضا ناقص', n(s.unknown_sat, 0))}
        ${stat('معروف بالكامل', n(cov.full_known, 0))}
      </div>
      ${coverage({ sat_coverage: cov })}
      <div class="pe-sub">أعلى الرضا (اضغط لعرض الدولة)</div>
      <div class="pe-list">${rows.map(c => `<div class="pe-row" data-inspect="${esc(c.code)}">${rowName(c)}<span class="v">${n(c.sat, 1)}</span></div>`).join('')}</div>`;
  }
  function renderCountry() {
    const q = (document.querySelector('#pe-search')?.value || '').trim().toLowerCase();
    const list = (STATE?.countries || []).filter(c => !q || c.code.toLowerCase().includes(q)
      || (c.name_ar || '').includes(q) || (c.name_en || '').toLowerCase().includes(q))
      .sort((a, b) => a.name_ar.localeCompare(b.name_ar, 'ar')).slice(0, 25);
    const c = inspected ? (STATE?.countries || []).find(x => x.code === inspected) : null;
    return `<input id="pe-search" placeholder="ابحث بالاسم العربي أو الإنجليزي أو الكود…" value="${esc(q)}">
      ${c ? `<div style="margin-top:10px">${countryCards(c)}</div>` : '<div class="pe-sub">اضغط على دولة من الخريطة أو القائمة لعرض تفاصيلها.</div>'}
      <div class="pe-list">${list.map(x => `<div class="pe-row" data-inspect="${esc(x.code)}">${rowName(x)}<span class="v">${n(x.sat, 1)}</span></div>`).join('')}</div>`;
  }
  // What the body is drawn from, and nothing else: the tick bar, the environment line and
  // the dummy notice are drawn outside it. A poll that carries the same state must leave
  // the body alone: rebuilding it replaces every row and every slider, and takes the
  // keyboard user's focus with it.
  let drawnFrom = null;
  function drawnInputs() {
    return JSON.stringify([tab, inspected, STATE, WORLDS, WORLD_NOTICE, WORLDS_ERROR]);
  }
  // The world row the focus is on, when the focus is inside the panel body at all.
  function focusedWorld() {
    const active = document.activeElement;
    if (!active || !body.contains(active) || !active.closest) return null;
    const row = active.closest('[data-world]');
    return row ? row.dataset.world : null;
  }
  function render() {
    if (!STATE) return;
    tickEl.textContent = 'تكة ' + STATE.tick + ' · ' + (STATE.player || '—') + (STATE.world_id ? ' · ' + STATE.world_id : '');
    // the bar carries the world it is showing, so the page never has to parse its own text
    tickEl.dataset.world = STATE.world_id || '';
    tickEl.dataset.tick = String(STATE.tick);
    const dummyEl = top.querySelector('#pe-dummy');
    if (dummyEl) dummyEl.hidden = STATE.dummy === false;
    if (ENV) envEl.textContent = `البيئة: Python ${ENV.python} · ${ENV.machine} · ${ENV.libc} · قيم ${ENV.values_version}`;
    const inputs = drawnInputs();
    if (inputs === drawnFrom) return;        // the same state, already on screen
    const keep = focusedWorld();             // the row to put the focus back on
    if (tab === 'player') body.innerHTML = countryCards(STATE.player_country) + policies(STATE.player_country);
    else if (tab === 'world') body.innerHTML = renderWorld();
    else body.innerHTML = renderCountry();
    drawnFrom = inputs;
    if (keep) {
      // Only a row of the panel body is restored, and only if the same world is still
      // drawn: the panel never takes the focus from anywhere else on the page.
      const again = body.querySelector('[data-world="' + keep.replace(/["\\]/g, '\\$&') + '"]');
      if (again) again.focus();
    }
  }
  function setState(s) {
    const data = s?.state || s;
    if (!data || !data.countries) return;
    STATE = data;
    render();
  }
  window.peRender = render;
  window.peSetState = setState;    // the poll's own door, so a test can redraw without waiting 15s
  async function act(path, payload) {
    if (busy) return;
    busy = true;
    top.querySelectorAll('button').forEach(b => b.disabled = true);
    try {
      const data = await call(path, { method: 'POST', body: JSON.stringify(payload || {}) });
      // The open world's row carries the tick the server just returned, so a step taken
      // while the list is on screen does not leave the row a tick behind.
      if (data && data.world_id && WORLDS && Array.isArray(WORLDS.worlds)) {
        const row = WORLDS.worlds.find(w => w.world_id === data.world_id);
        if (row) {
          if (typeof data.tick === 'number') row.last_tick = data.tick;
          if (data.player) row.player = data.player;
        }
      }
      setState(data);
      if (window.load) window.load();   // refresh the map from the server too
      return data;
    } catch (e) {
      console.error('[panel]', e);
      return { error: (e && e.message) ? e.message : 'الطلب فشل' };
    } finally {
      busy = false;
      top.querySelectorAll('button').forEach(b => b.disabled = false);
    }
  }

  top.querySelector('#pe-step1').onclick = () => act('/api/tick', { n: 1 });
  top.querySelector('#pe-step12').onclick = () => act('/api/tick', { n: 12 });
  top.querySelector('#pe-new').onclick = () => act('/api/new', { player: STATE?.player || 'EGY' }).then(data => { if (data && !data.error) WORLD_NOTICE = null; return refreshWorlds(); });
  sheet.querySelector('#pe-toggle').onclick = (e) => {
    const c = sheet.classList.toggle('pe-collapsed');
    e.target.textContent = c ? 'إظهار ▴' : 'إخفاء ▾';
  };
  sheet.querySelector('#pe-tabs').addEventListener('click', (e) => {
    const t = e.target.closest('button[data-tab]');
    if (!t) return;
    tab = t.dataset.tab;
    sheet.querySelectorAll('button[data-tab]').forEach(b => b.classList.toggle('pe-on', b === t));
    sheet.classList.remove('pe-collapsed');
    sheet.querySelector('#pe-toggle').textContent = 'إخفاء ▾';
    render();
    if (tab === 'world') refreshWorlds();
  });
  function inspect(code) {
    inspected = code;
    tab = 'country';
    sheet.classList.remove('pe-collapsed');
    sheet.querySelectorAll('button[data-tab]').forEach(b => b.classList.toggle('pe-on', b.dataset.tab === 'country'));
    render();
  }
  window.peInspect = inspect;
  body.addEventListener('click', (e) => {
    const world = e.target.closest('[data-world]');
    if (world) { openWorld(world.dataset.world); return; }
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

  // Click on the map selects the nearest country into the "دولة" tab.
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

  call('/api/state').then(setState).catch(() => {});
  refreshWorlds();
  call('/api/env').then(e => { ENV = e; render(); }).catch(() => {});
  setInterval(() => call('/api/state').then(setState).catch(() => {}), 15000);
})();
