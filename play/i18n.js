/* The interface's language, in one place.
 *
 * Loaded before play/panel.js and play/map.js, so both read their text from here and
 * neither holds a sentence of its own. What this script owns:
 *
 *   - the catalog: six languages, keyed the same way in each, served by /api/i18n from
 *     engine/labels.py. A key missing from a language falls back to English and is
 *     logged; it never renders as an empty string.
 *   - the direction: Arabic is right to left, the other five are left to right, and
 *     switching language switches <html dir> with it.
 *   - the numbers: Intl.NumberFormat in the reader's language. Arabic keeps Latin
 *     digits (the "-u-nu-latn" extension) because the map's numbers have always been
 *     Latin and a mixed set of digits in one grid reads worse than either.
 *   - the country names: Intl.DisplayNames, by code, in the reader's language. The
 *     catalogue's codes are alpha-3 and that API only takes alpha-2, so
 *     play/country-codes.json translates the code; no name is written down anywhere.
 *   - the choice: kept in localStorage, so a reload opens in the same language.
 */
(() => {
  'use strict';

  const STORAGE_KEY = 'pe.lang';
  const NUMBER_LOCALES = { ar: 'ar-EG-u-nu-latn', en: 'en', fr: 'fr', es: 'es', ru: 'ru', zh: 'zh' };
  const NAME_LOCALES = { ar: 'ar-EG', en: 'en', fr: 'fr', es: 'es', ru: 'ru', zh: 'zh' };

  const state = {
    languages: [],
    default: 'ar',
    fallback: 'en',
    rtlLanguages: [],
    catalog: {},
    lang: null,
  };
  const regionCodes = {};
  const numberFormats = {};
  const displayNames = {};
  const readyCallbacks = [];
  let ready = false;

  function warn(message) {
    if (window.console && console.warn) console.warn('[i18n] ' + message);
  }

  function storedLanguage() {
    try {
      return window.localStorage ? localStorage.getItem(STORAGE_KEY) : null;
    } catch (e) {
      return null;                    // a browser with storage off still plays the game
    }
  }

  function remember(language) {
    try {
      if (window.localStorage) localStorage.setItem(STORAGE_KEY, language);
    } catch (e) {
      // nothing to do: the choice lasts the session instead of the reload
    }
  }

  function known(language) {
    return !!(language && state.catalog[language]);
  }

  function dir(language) {
    return state.rtlLanguages.includes(language || state.lang) ? 'rtl' : 'ltr';
  }

  function isRtl(language) {
    return dir(language) === 'rtl';
  }

  // The catalog's text for a key in the current language, with English as the safety
  // net and the key itself as the last resort. Never an empty string: a blank button is
  // worse than a visible key, because nothing on the page says what went wrong.
  function t(key, vars) {
    const language = state.lang || state.default;
    const row = state.catalog[language] || {};
    let text = row[key];
    if (text === undefined) {
      const fallback = state.catalog[state.fallback] || {};
      text = fallback[key];
      if (text === undefined) {
        warn('missing key ' + key + ' in ' + language + ' and in ' + state.fallback);
        return key;
      }
      warn('missing key ' + key + ' in ' + language + ': fell back to ' + state.fallback);
    }
    return String(text).replace(/\{(\w+)\}/g, (m, name) => (
      vars && vars[name] !== undefined ? String(vars[name]) : m
    ));
  }

  function formatter(digits) {
    const language = state.lang || state.default;
    const cacheKey = language + ':' + digits;
    if (!numberFormats[cacheKey]) {
      const locale = NUMBER_LOCALES[language] || language;
      numberFormats[cacheKey] = new Intl.NumberFormat(locale, {
        maximumFractionDigits: digits,
        minimumFractionDigits: digits,
      });
    }
    return numberFormats[cacheKey];
  }

  // A number in the reader's language. A missing value is a dash, never a zero.
  function num(value, digits = 1) {
    if (value === null || value === undefined || Number.isNaN(Number(value))) return '—';
    const d = Math.max(0, Math.min(6, Math.trunc(digits)));
    return formatter(d).format(Number(value));
  }

  function names() {
    const language = state.lang || state.default;
    if (!displayNames[language] && typeof Intl.DisplayNames === 'function') {
      try {
        displayNames[language] = new Intl.DisplayNames([NAME_LOCALES[language] || language], { type: 'region' });
      } catch (e) {
        displayNames[language] = null;
      }
    }
    return displayNames[language] || null;
  }

  // A country's name in the reader's language, from its code. The code table is the only
  // thing kept here; the name is the browser's, so no language's names are typed by hand.
  // A code the table does not hold, or a browser without Intl.DisplayNames, shows the code.
  function regionName(code) {
    if (!code) return '';
    const alpha2 = regionCodes[code];
    const dn = names();
    if (!alpha2 || !dn) return code;
    try {
      return dn.of(alpha2) || code;
    } catch (e) {
      return code;
    }
  }

  function apply(language) {
    state.lang = language;
    const root = document.documentElement;
    if (root) {
      root.setAttribute('lang', language);
      root.setAttribute('dir', dir(language));
    }
    document.title = t('ui.title');
  }

  function setLang(language) {
    if (!known(language)) {
      warn('unknown language: ' + language);
      return false;
    }
    apply(language);
    remember(language);
    window.dispatchEvent(new CustomEvent('pe:lang', { detail: { lang: language } }));
    return true;
  }

  function onReady(callback) {
    if (ready) callback();
    else readyCallbacks.push(callback);
  }

  function load() {
    const catalog = fetch('/api/i18n')
      .then(r => r.json())
      .then(d => {
        state.languages = d.languages || [];
        state.default = d.default || state.default;
        state.fallback = d.fallback || state.fallback;
        state.rtlLanguages = d.rtl || state.rtlLanguages;
        state.catalog = d.catalog || {};
      });
    const codes = fetch('/country-codes.json')
      .then(r => r.json())
      .then(d => { Object.assign(regionCodes, d || {}); })
      .catch(() => { /* the codes are an optimisation: without them a country shows its code */ });
    return Promise.all([catalog, codes]);
  }

  function boot() {
    load().then(() => {
      const wanted = storedLanguage();
      apply(known(wanted) ? wanted : state.default);
      ready = true;
      readyCallbacks.splice(0).forEach(callback => callback());
      window.dispatchEvent(new CustomEvent('pe:i18n-ready', { detail: { lang: state.lang } }));
    }).catch(e => {
      warn('the catalog did not load: ' + e);
      ready = true;
      readyCallbacks.splice(0).forEach(callback => callback());
    });
  }

  window.PE_I18N = {
    t: t,
    num: num,
    regionName: regionName,
    lang: () => state.lang,
    languages: () => state.languages.slice(),
    defaultLanguage: () => state.default,
    dir: dir,
    isRtl: isRtl,
    setLang: setLang,
    onReady: onReady,
    ready: () => ready,
  };

  boot();
})();
