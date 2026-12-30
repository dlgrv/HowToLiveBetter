// Session and ratings service shared by the book and account pages.
(function () {
  'use strict';

  const host = location.hostname;
  const local = host === '127.0.0.1' || host === 'localhost';
  if (!local && host !== 'book.dlgrv.com' && !host.endsWith('.book.dlgrv.com')) {
    window.HTLBInteractive = {
      enabled: false,
      init: async () => {},
      ensureGuest: async () => null,
      signedIn: () => false,
      loginHref: () => '#',
      api: async () => { throw new Error('interactive disabled'); },
    };
    return;
  }

  const preview = local && !window.__HTLB_API_FORCE__;
  const API = preview ? 'http://127.0.0.1:8090/api/htlb/v1'
    : window.__HTLB_API__ || 'https://api.dlgrv.com/api/htlb/v1';
  const PB = preview ? 'http://127.0.0.1:8090' : window.__HTLB_PB__ || 'https://api.dlgrv.com';
  var SYNC_KEY = 'htlb_sync_token';
  var AUTH_KEY = 'htlb_auth_token';
  var AUTH_USER_KEY = 'htlb_auth_user';

  function syncToken() {
    try {
      return localStorage.getItem(SYNC_KEY) || '';
    } catch (e) {
      return '';
    }
  }
  function setSyncToken(t) {
    try {
      if (t) localStorage.setItem(SYNC_KEY, t);
      else localStorage.removeItem(SYNC_KEY);
    } catch (e) {}
  }
  function authToken() {
    try {
      return localStorage.getItem(AUTH_KEY) || '';
    } catch (e) {
      return '';
    }
  }
  function setAuthToken(t) {
    try {
      if (t) localStorage.setItem(AUTH_KEY, t);
      else {
        localStorage.removeItem(AUTH_KEY);
        localStorage.removeItem('pocketbase_auth');
        setAuthUser(null);
      }
    } catch (e) {}
  }
  function setAuthUser(rec) {
    try {
      if (!rec) {
        localStorage.removeItem(AUTH_USER_KEY);
        return;
      }
      localStorage.setItem(
        AUTH_USER_KEY,
        JSON.stringify({
          name: rec.name || '',
          username: rec.username || '',
          email: rec.email || '',
        })
      );
    } catch (e) {}
  }
  function authUser() {
    try {
      return JSON.parse(localStorage.getItem(AUTH_USER_KEY) || 'null');
    } catch (e) {
      return null;
    }
  }

  function authDisplayName(u) {
    if (!u) return '';
    var name = String(u.name || '').trim();
    if (name) return name;
    var nick = String(u.username || '').trim();
    if (nick) return nick;
    return String(u.email || '').trim();
  }

  async function refreshAuthUser() {
    var tok = authToken();
    if (!tok) {
      setAuthUser(null);
      return null;
    }
    try {
      var res = await fetch(PB + '/api/collections/users/auth-refresh', {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          Authorization: 'Bearer ' + tok,
        },
        credentials: 'omit',
      });
      if (res.status === 401 && tok === authToken()) {
        setAuthToken('');
        return null;
      }
      if (!res.ok) return authUser();
      var data = await res.json();
      if (tok !== authToken()) return authUser();
      if (data.token) setAuthToken(data.token);
      if (data.record) {
        setAuthUser(data.record);
        return data.record;
      }
    } catch (e) {
      console.warn('auth refresh', e);
    }
    return authUser();
  }

  function headers(extra) {
    var h = Object.assign({ Accept: 'application/json', 'Content-Type': 'application/json' }, extra || {});
    var a = authToken();
    if (a) h.Authorization = 'Bearer ' + a;
    var s = syncToken();
    if (s) h['X-HTLB-Sync'] = s;
    return h;
  }

  function usefulHeaders() {
    var h = { Accept: 'application/json', 'Content-Type': 'application/json' };
    var a = authToken();
    if (a) h.Authorization = 'Bearer ' + a;
    var s = syncToken();
    if (!a && s) h['X-HTLB-Sync'] = s;
    return h;
  }

  async function api(path, opts) {
    opts = opts || {};
    var res = await fetch(API + path, {
      method: opts.method || 'GET',
      headers: opts.headers || headers(),
      body: opts.body ? JSON.stringify(opts.body) : undefined,
      credentials: 'omit',
    });
    if (!res.ok) {
      var err = new Error('api ' + res.status);
      err.status = res.status;
      throw err;
    }
    if (res.status === 204) return null;
    return res.json();
  }

  async function usefulApi(path, opts) {
    opts = opts || {};
    return api(path, {
      method: opts.method,
      body: opts.body,
      headers: usefulHeaders(),
    });
  }

  async function solvePow(id, bits) {
    var cryptoObj = window.crypto || window.msCrypto;
    if (!cryptoObj || !cryptoObj.subtle) return null;
    var enc = new TextEncoder();
    for (var n = 0; n < 8e6; n++) {
      var nonce = String(n);
      var buf = await cryptoObj.subtle.digest('SHA-256', enc.encode(id + '.' + nonce));
      if (hasLeadingZeroBits(new Uint8Array(buf), bits)) return nonce;
    }
    return null;
  }

  function hasLeadingZeroBits(bytes, bits) {
    var remaining = bits;
    for (var i = 0; i < bytes.length && remaining > 0; i++) {
      var b = bytes[i];
      if (remaining >= 8) {
        if (b !== 0) return false;
        remaining -= 8;
      } else {
        if (b >> (8 - remaining)) return false;
        remaining = 0;
      }
    }
    return true;
  }

  var guestMint = null;

  function ensureGuest() {
    if (syncToken()) return Promise.resolve(syncToken());
    if (guestMint) return guestMint;
    guestMint = (async function () {
      var body = {};
      try {
        var ch = await api('/guest/challenge');
        if (ch && ch.challenge) {
          var nonce = await solvePow(ch.challenge, ch.bits || 20);
          if (nonce) body = { challenge: ch.challenge, nonce: nonce };
        }
      } catch (e) {
        if (e && e.status === 429) throw e;
      }
      var data = await api('/guest/session', { method: 'POST', body: body });
      setSyncToken(data.token);
      return data.token;
    })().finally(function () { guestMint = null; });
    return guestMint;
  }

  async function refreshGuest() {
    setSyncToken('');
    return ensureGuest();
  }

  // A single render can mount several newly visible cards. Fetch their tallies
  // together (the API accepts up to 50 IDs), without waiting for a scroll timer.
  const pending = [];
  function tally(id) {
    return new Promise((resolve, reject) => {
      pending.push({ id, resolve, reject });
      if (pending.length === 1) queueMicrotask(fetchTallies);
    });
  }

  async function fetchTallies() {
    const batch = pending.splice(0, 50);
    if (pending.length) queueMicrotask(fetchTallies);
    const ids = batch.map(request => request.id);
    try {
      const data = await usefulApi('/useful?entryIds=' + encodeURIComponent(ids.join(',')));
      const items = new Map(data.items.map(item => [item.entryId, item]));
      for (const request of batch) request.resolve(items.get(request.id));
    } catch (err) {
      for (const request of batch) request.reject(err);
    }
  }

  async function vote(entryId, vote) {
    const submit = () => usefulApi('/useful', {
      method: 'POST', body: { entryId, vote },
    });
    if (authToken()) return submit();
    await ensureGuest();
    try {
      return await submit();
    } catch (err) {
      // A guest token may have expired or been merged. Retry only once and
      // never turn a signed-in reader's vote into a guest vote.
      if (err.status !== 401 || authToken()) throw err;
      await refreshGuest();
      return submit();
    }
  }

  async function mergeGuest() {
    if (!authToken() || !syncToken()) return null;
    try {
      return await api('/merge', { method: 'POST', body: {} });
    } catch (err) {

      if (err && err.status === 401) {
        console.warn('merge skipped (stale guest)', err);
        await refreshGuest();
        return null;
      }
      throw err;
    }
  }

  let scRemote = null;
  let scTimer = null;

  function scLoad() {
    if (scRemote) return scRemote;
    scRemote = ensureGuest().then(() => api('/selfcheck'))
      .then(data => data?.answers || {}).catch(() => ({}));
    return scRemote;
  }

  function scSave(answers) {
    scRemote = Promise.resolve(answers);
    clearTimeout(scTimer);
    scTimer = setTimeout(async () => {
      try {
        await ensureGuest();
        await api('/selfcheck', { method: 'PUT', body: { answers: answers } });
      } catch (err) {
        // Local answers stay available offline.
      }
    }, 1200);
  }

  const subscribers = new Set();
  let account = { signedIn: !!authToken(), name: authDisplayName(authUser()), ready: false };
  let initialization;

  function subscribe(listener) {
    subscribers.add(listener);
    return () => subscribers.delete(listener);
  }

  function publish(ready) {
    account = { signedIn: !!authToken(), name: authDisplayName(authUser()), ready };
    for (const listener of subscribers) listener();
  }

  function init() {
    // The menu can show cached details immediately. Votes wait for refresh,
    // but a failed guest session must still let the reader retry on click.
    if (!initialization) {
      initialization = (async () => {
        if (authToken()) await refreshAuthUser();
        if (!authToken()) await ensureGuest().catch(err => console.warn('guest session', err));
        publish(true);
      })();
    }
    return initialization;
  }

  async function logout() {
    setAuthToken('');
    scRemote = null;
    clearTimeout(scTimer);
    publish(false);
    await refreshGuest().catch(err => console.warn('guest refresh after logout', err));
    publish(true);
  }

  async function finishLogin(auth) {
    if (!auth?.token) throw new Error('session unavailable');
    setAuthToken(auth.token);
    setAuthUser(auth.record || (auth.email && { email: auth.email }));
    await mergeGuest().catch(err => console.warn('merge after sign-in', err));
    await refreshAuthUser();
    publish(true);
    if (!authToken()) throw new Error('session unavailable');
  }

  async function loginOAuth(provider, { signal, onFinishing } = {}) {
    if (provider !== 'google' && provider !== 'github') throw new Error('unsupported provider');
    if (signal?.aborted) return false;
    const popup = window.open('about:blank', 'htlb_oauth',
      'width=600,height=700,left=' + (screen.width - 600) / 2 + ',top=' + (screen.height - 700) / 2);
    if (!popup) throw Object.assign(new Error('popup blocked'), { code: 'blocked' });

    let pb;
    function cancel() {
      pb?.cancelRequest('sign-in');
      popup.close();
    }
    signal?.addEventListener('abort', cancel);
    let auth;
    try {
      if (!window.PocketBase) await import('./pocketbase.umd.js');
      if (signal?.aborted) return false;
      pb = new window.PocketBase(PB);
      auth = await pb.collection('users').authWithOAuth2({
        provider,
        requestKey: 'sign-in',
        urlCallback(url) { if (!signal?.aborted) popup.location = url; },
      });
    } catch (err) {
      if (signal?.aborted) return false;
      throw err;
    } finally {
      signal?.removeEventListener('abort', cancel);
      if (!signal?.aborted) popup.close();
    }
    if (signal?.aborted) return false;
    onFinishing?.();
    await finishLogin(auth);
    return true;
  }

  async function devEnabled() {
    if (!local) return false;
    return api('/dev/status').then(status => !!status?.enabled).catch(() => false);
  }

  async function loginDev() {
    const data = await api('/dev/login', { method: 'POST', body: {} });
    await finishLogin(data);
  }

  function siteBase() {
    return window.__HTLB_BASE__ || '';
  }

  function usefulHref() {
    const lang = (window.__HTLB_LANG__ || 'en').split('-')[0];
    return siteBase() + 'useful/?lang=' + lang;
  }

  function loginHref() {
    return siteBase() + 'login/?next=' + encodeURIComponent(location.href);
  }

  function padSec(sec) {
    var s = String(sec);
    return s.length >= 2 ? s : ('0' + s).slice(-2);
  }

  function entrySec(entryId) {
    var i = String(entryId).indexOf('-');
    return i > 0 ? String(entryId).slice(0, i) : '';
  }

  async function resolveUsefulTitles(entryIds, lang, readmes) {
    var titles = {};
    var secs = {};
    entryIds.forEach(function (id) {
      var sec = entrySec(id);
      if (sec) secs[sec] = true;
    });
    var secList = Object.keys(secs);
    if (!secList.length) return titles;

    var readmeName = (readmes && readmes[lang]) || 'README.md';
    var base = siteBase();
    var md = '';
    try {
      var rr = await fetch(base + readmeName, { cache: 'no-cache' });
      if (rr.ok) md = await rr.text();
    } catch (e) {
      console.warn('useful titles readme', e);
    }
    var files = [];
    if (md) {
      files = Array.from(md.matchAll(/\]\((book\/[^)]+\.md)\)/g), function (m) {
        return m[1];
      });
    }

    await Promise.all(
      secList.map(async function (sec) {
        var pad = padSec(sec);
        var re = new RegExp('(?:^|/)' + pad + '-');
        var file = files.find(function (f) {
          return re.test(f);
        });
        if (!file) {

          var guesses = [
            'book/' + lang + '/' + pad + '-',
            'book/' + pad + '-',
          ];
          file = files.find(function (f) {
            return guesses.some(function (g) {
              return f.indexOf(g) === 0 || f.indexOf('/' + pad + '-') !== -1;
            });
          });
        }
        if (!file) return;
        try {
          var res = await fetch(base + file, { cache: 'no-cache' });
          if (!res.ok) return;
          var text = await res.text();
          var reTitle = /^### (\d+)\. (.+)$/gm;
          var m;
          while ((m = reTitle.exec(text))) {
            titles[sec + '-' + m[1]] = m[2].trim();
          }
        } catch (e) {
          console.warn('useful title chapter', file, e);
        }
      })
    );
    return titles;
  }

  async function loadUseful(lang, readmes) {
    const token = authToken();
    try {
      const { items } = await usefulApi('/useful/mine');
      const titles = await resolveUsefulTitles(items.map(item => item.entryId), lang, readmes);
      return { items, titles };
    } catch (err) {
      if (err.status === 401 && token === authToken()) {
        setAuthToken('');
        publish(false);
      }
      throw err;
    }
  }

  window.HTLBInteractive = {
    enabled: true,
    init, api, ensureGuest, subscribe,
    account: () => account,
    signedIn: () => !!authToken(),
    loginOAuth, devEnabled, loginDev, logout, loginHref,
    tally, vote, usefulHref, loadUseful,
    selfcheck: { load: scLoad, save: scSave },
  };
})();
