/* What the page reports about itself, for the acceptance pack (PE-ACCEPT-1).
 *
 * The page draws; it does not measure. This file adds no drawing and no number: it reads
 * what is already on the screen — the tick the panel shows, the countries the map actually
 * drew — and hands it back, so the capture can compare it with the payload the engine
 * served. A page that drew something the engine did not state shows up here as a
 * difference, not as a convincing picture.
 *
 * Loaded by play_game.py after index.html, map.js and panel.js. It replaces nothing.
 */
(() => {
  'use strict';

  function drawn() {
    const paths = Array.from(document.querySelectorAll('#svgmap path.pe-country'));
    const codes = paths.map(p => p.getAttribute('data-code')).filter(Boolean).sort();
    const tickEl = document.querySelector('#pe-tick');
    const tickText = (tickEl && tickEl.textContent) || '';
    const m = tickText.match(/(\d+)/);
    return {
      tick: m ? Number(m[1]) : null,
      tick_text: tickText.trim(),
      codes,
      paths: paths.length,
      viewport: {
        width: window.innerWidth,
        height: window.innerHeight,
        device_pixel_ratio: window.devicePixelRatio || 1
      },
      user_agent: navigator.userAgent,
      ready: !!document.querySelector('#svgmap')
    };
  }

  async function digestOfState() {
    // The payload the map rendered, as the page holds it. Read only: nothing is written back.
    const text = (typeof STATE !== 'undefined' && STATE) ? JSON.stringify(STATE) : '';
    if (!text || !window.crypto || !window.crypto.subtle) return null;
    const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
    return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('');
  }

  window.PE_CAPTURE = { drawn, digestOfState };
})();
