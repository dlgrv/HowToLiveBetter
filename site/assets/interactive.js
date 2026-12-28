
(function () {
  'use strict';

  function interactiveHostOk() {
    var h = (typeof location !== 'undefined' && location.hostname) || '';
    return (
      h === 'book.dlgrv.com' ||
      h === '127.0.0.1' ||
      h === 'localhost' ||
      h.endsWith('.book.dlgrv.com')
    );
  }

  if (!interactiveHostOk()) {
    document.documentElement.classList.add('votes-disabled');
    function hideAccount() {
      var acc = document.getElementById('account');
      if (acc) acc.hidden = true;
    }
    window.HTLBInteractive = {
      init: hideAccount,
      ensureGuest: function () { return Promise.resolve(null); },
      loginOAuth: function () {},
      logout: function () {},
      loginHref: function () { return '#'; },
      initLoginPage: function () {
        hideAccount();
        location.replace('../en/');
      },
      initUsefulPage: function () { location.replace('../en/'); },
      api: function () { return Promise.reject(new Error('interactive disabled')); },
    };
    addEventListener('htlb:ready', hideAccount);
    if (document.readyState !== 'loading') hideAccount();
    else document.addEventListener('DOMContentLoaded', hideAccount);
    return;
  }

  var _host = (typeof location !== 'undefined' && location.hostname) || '';
  var _local = _host === '127.0.0.1' || _host === 'localhost';
  var API =
    (_local && !(typeof window !== 'undefined' && window.__HTLB_API_FORCE__)
      ? 'http://127.0.0.1:8090/api/htlb/v1'
      : null) ||
    (typeof window !== 'undefined' && window.__HTLB_API__) ||
    'https://api.dlgrv.com/api/htlb/v1';
  var PB =
    (_local && !(typeof window !== 'undefined' && window.__HTLB_API_FORCE__)
      ? 'http://127.0.0.1:8090'
      : null) ||
    (typeof window !== 'undefined' && window.__HTLB_PB__) ||
    'https://api.dlgrv.com';
  var SYNC_KEY = 'htlb_sync_token';
  var AUTH_KEY = 'htlb_auth_token';
  var AUTH_USER_KEY = 'htlb_auth_user';
  var pendingTallies = new Map();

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
    pendingTallies.clear();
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

  function renderVoteButton(btn, state) {
    var n = Number(state && state.count) || 0;
    var num = btn.querySelector('.htlb-vote-n');
    if (num) num.textContent = String(n);
    btn.setAttribute('aria-pressed', state && state.on ? 'true' : 'false');
  }

  function cardEl(entryId, root) {
    return (
      root ||
      document.getElementById('e-' + entryId) ||
      document.getElementById(entryId)
    );
  }

  function renderVotes(entryId, state, root) {
    var card = cardEl(entryId, root);
    if (!card) return;
    card.querySelectorAll('.htlb-vote').forEach(function (btn) {
      var kind = btn.getAttribute('data-vote');
      renderVoteButton(btn, { on: state.vote === kind, count: kind === 'like' ? state.likes : state.dislikes });
    });
  }

  function showVoteToast(text) {
    var prev = document.getElementById('htlb-signin-toast');
    if (prev) prev.remove();
    var toast = document.createElement('div');
    toast.id = 'htlb-signin-toast';
    toast.className = 'htlb-signin-toast';
    toast.setAttribute('role', 'status');
    toast.setAttribute('aria-live', 'polite');
    toast.textContent = text;
    document.body.appendChild(toast);
    window.setTimeout(function () {
      if (toast.parentNode) toast.remove();
    }, 3000);
  }

  function showRateLimitToast() {
    var L = labels();
    showVoteToast(L.voteRateLimited || 'Too many votes — try again later.');
  }

  async function setVote(entryId, vote) {
    return usefulApi('/useful', {
      method: 'POST',
      body: { entryId: entryId, vote: vote },
    });
  }

  async function fetchTallies(ids) {
    var states = [];
    var chunk = 50;
    for (var i = 0; i < ids.length; i += chunk) {
      var part = ids.slice(i, i + chunk);
      var data = await usefulApi('/useful?entryIds=' + encodeURIComponent(part.join(',')));
      states = states.concat((data && data.items) || []);
    }
    return states;
  }

  function renderVoteState(it) {
    renderVotes(it.entryId, { vote: it.vote || '', likes: it.likes || 0, dislikes: it.dislikes || 0 });
  }

  async function hydrateUseful(ids) {
    if (!ids) {
      ids = Array.from(document.querySelectorAll('.htlb-vote[data-vote="like"]'), function (btn) {
        return btn.dataset.entry;
      });
    }
    ids.forEach(function (id) { pendingTallies.set(id, ids); });
    try {
      var states = await fetchTallies(ids);
      states.forEach(function (it) {
        if (pendingTallies.get(it.entryId) === ids) renderVoteState(it);
      });
    } catch (e) {
      console.warn('vote hydrate', e);
    } finally {
      ids.forEach(function (id) {
        if (pendingTallies.get(id) === ids) pendingTallies.delete(id);
      });
    }
  }

  function currentVote(card) {
    var likeBtn = card.querySelector('.htlb-vote[data-vote="like"]');
    if (likeBtn && likeBtn.getAttribute('aria-pressed') === 'true') return 'like';
    var disBtn = card.querySelector('.htlb-vote[data-vote="dislike"]');
    if (disBtn && disBtn.getAttribute('aria-pressed') === 'true') return 'dislike';
    return '';
  }

  function voteCount(card, kind) {
    var el = card.querySelector('.htlb-vote[data-vote="' + kind + '"] .htlb-vote-n');
    return Number(el && el.textContent) || 0;
  }

  async function onVoteClick(entryId, kind, root) {
    var card = cardEl(entryId, root);
    if (!card) return null;
    var cur = currentVote(card);
    var next = cur === kind ? '' : kind;
    var previousLikes = voteCount(card, 'like');
    var previousDislikes = voteCount(card, 'dislike');
    var likes = previousLikes + (next === 'like' ? 1 : 0) - (cur === 'like' ? 1 : 0);
    var dislikes = previousDislikes + (next === 'dislike' ? 1 : 0) - (cur === 'dislike' ? 1 : 0);
    var user = authToken();
    pendingTallies.delete(entryId);
    renderVotes(entryId, { vote: next, likes: likes, dislikes: dislikes });
    try {
      var result = await setVote(entryId, next);
      return user === authToken() ? result : null;
    } catch (err) {
      if (user !== authToken()) return null;
      renderVotes(entryId, { vote: cur, likes: previousLikes, dislikes: previousDislikes });
      if (err.status !== 401) hydrateUseful([entryId]);
      throw err;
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

  var scRemote = null;
  var scTimer = null;

  async function scLoad() {
    if (scRemote) return scRemote;
    try {
      await ensureGuest();
      var data = await api('/selfcheck');
      scRemote = (data && data.answers) || {};
    } catch (err) {
      scRemote = {};
    }
    return scRemote;
  }

  function scSave(answers) {
    if (scTimer) clearTimeout(scTimer);
    scTimer = setTimeout(async function () {
      try {
        await ensureGuest();
        await api('/selfcheck', { method: 'PUT', body: { answers: answers } });
      } catch (err) {

      }
    }, 1200);
  }

  function loginState(provider, message, cancel) {
    var status = document.getElementById('login-status');
    if (!status) return;
    status.textContent = message || '';
    status.dataset.tone = provider ? 'busy' : message ? 'error' : 'idle';
    document.querySelectorAll('.login-actions button').forEach(function (button) {
      button.disabled = !!provider;
      button.setAttribute('aria-busy', String(button.id === 'login-' + provider));
    });
    var stop = document.getElementById('login-cancel');
    stop.hidden = !cancel;
    stop.onclick = cancel || null;
    if (cancel) stop.focus({ preventScroll: true });
  }

  function loadPocketBase() {
    if (window.PocketBase) return Promise.resolve(window.PocketBase);
    return new Promise(function (resolve, reject) {
      var script = document.createElement('script');
      script.src = siteBase() + 'assets/pocketbase.umd.js';
      script.onload = function () { resolve(window.PocketBase); };
      script.onerror = reject;
      document.head.appendChild(script);
    });
  }

  async function loginOAuth(provider, t) {
    if (provider !== 'google' && provider !== 'github') throw new Error('unsupported provider');
    t = t || LOGIN_I18N[window.__HTLB_LANG__];
    var popup = window.open('about:blank', 'htlb_oauth',
      'width=600,height=700,left=' + (screen.width - 600) / 2 + ',top=' + (screen.height - 700) / 2);
    if (!popup) {
      loginState(null, t.blocked);
      return;
    }

    var pb;
    var cancelled = false;
    var button = document.getElementById('login-' + provider);
    function cancel() {
      cancelled = true;
      if (pb) pb.cancelRequest('sign-in');
      popup.close();
      loginState(null);
      button.focus({ preventScroll: true });
    }
    loginState(provider, t.working, cancel);
    try {
      var PocketBase = await loadPocketBase();
      if (cancelled) return;
      pb = new PocketBase(PB);
      var auth = await pb.collection('users').authWithOAuth2({
        provider: provider,
        requestKey: 'sign-in',
        urlCallback: function (url) { if (!cancelled) popup.location = url; },
      });
      if (cancelled) return;
      popup.close();
      loginState(provider, t.working);
      setAuthToken(auth.token);
      if (auth.record) setAuthUser(auth.record);
      await mergeGuest().catch(function (err) { console.warn('merge after sign-in', err); });
      await refreshAuthUser();
      if (!authToken()) throw new Error('session unavailable');
      dispatchEvent(new CustomEvent('htlb:auth', { detail: { ok: true } }));
      renderAccountMenu();
    } catch (err) {
      if (cancelled) return;
      popup.close();
      loginState(null, t.error);
      button.focus({ preventScroll: true });
      dispatchEvent(new CustomEvent('htlb:auth', { detail: { ok: false, error: String(err) } }));
    }
  }

  function logout() {
    setAuthToken('');
    renderAccountMenu();

    refreshGuest()
      .catch(function (e) {
        console.warn('guest refresh after logout', e);
      })
      .finally(function () {
        hydrateUseful().catch(function () {});
      });
  }

  async function loginDev() {
    var data = await api('/dev/login', { method: 'POST', body: {} });
    if (!data || !data.token) throw new Error('dev login: no token');
    setAuthToken(data.token);
    if (data.email) setAuthUser({ email: data.email, name: '', username: '' });
    try {
      await mergeGuest();
    } catch (e) {
      console.warn('merge after dev login', e);
    }
    await refreshAuthUser();
    dispatchEvent(new CustomEvent('htlb:auth', { detail: { ok: true, dev: true } }));
    renderAccountMenu();
    await hydrateUseful().catch(function () {});
  }

  function isLocalPreview() {
    return _local;
  }

  function labels() {
    var t = typeof T === 'function' ? T() : {};
    return {
      aria: t.accountAria || 'Account',
      signIn: t.accountSignIn || 'Sign in',
      logout: t.accountLogout || 'Log out',
      signedIn: t.accountSignedIn || 'Signed in',
      hint: t.accountHint || 'Sign in to keep your ratings and find them on any device.',
      likeLabel: t.likeLabel || 'Like',
      dislikeLabel: t.dislikeLabel || 'Dislike',
      ratings: t.accountRatings || 'My ratings',
      voteRateLimited: t.voteRateLimited || 'Too many votes — try again later.',
    };
  }

  function siteBase() {
    return (typeof window !== 'undefined' && window.__HTLB_BASE__) || '';
  }

  function usefulHref() {
    return siteBase() + 'useful/?lang=' + document.documentElement.lang.split('-')[0];
  }

  function loginHref() {
    return siteBase() + 'login/?next=' + encodeURIComponent(location.href);
  }

  function menuButton(text, icon, onClick) {
    var paths = {
      enter: 'M14 4h5a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-5M3 12h12m-5-5 5 5-5 5',
      exit: 'M10 4H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h5M9 12h12m-5-5 5 5-5 5',
      ratings: 'M7 10v11M14 10h5.8a2 2 0 0 1 2 2.5l-2.3 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2a2 2 0 0 0 2-1L12 2c2 0 3.6 1.8 3 4Z',
    };
    var b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('role', 'menuitem');
    b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + paths[icon] + '"/></svg>';
    b.append(text);
    b.addEventListener('click', function () {
      var trigger = document.getElementById('account-btn');
      trigger.click();
      trigger.focus({ preventScroll: true });
      onClick();
    });
    return b;
  }

  function safeNextUrl() {
    var next = new URLSearchParams(location.search).get('next');
    if (!next) return null;
    try {
      var url = new URL(next, location.origin);
      if (url.origin === location.origin && url.protocol === location.protocol &&
          url.pathname !== location.pathname) return url;
    } catch (e) {}
    return null;
  }

  function accountLanguage(strings, next) {
    var saved;
    try { saved = localStorage.getItem('htlb-lang'); } catch (e) {}
    var candidates = [
      next && next.pathname.split('/')[1], next && next.searchParams.get('lang'),
      new URLSearchParams(location.search).get('lang'), saved, navigator.language.slice(0, 2),
    ];
    var lang = candidates.map(function (l) { return (l || '').toLowerCase(); })
      .find(function (l) { return Object.hasOwn(strings, l); }) || 'en';
    window.__HTLB_LANG__ = lang;
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
    var t = strings[lang];
    document.title = t.title + ' · HowToLiveBetter';
    document.querySelector('h1').textContent = t.title;
    var back = document.querySelector('.login-back');
    back.textContent = t.back;
    back.href = next && next.pathname.split('/')[1] === lang ? next.href : siteBase() + lang + '/';
    var privacy = document.getElementById('privacy-link');
    privacy.textContent = t.privacyLink;
    privacy.href = siteBase() + 'privacy/?lang=' + lang;
    return t;
  }

  function initLoginPage(strings) {
    var next = safeNextUrl();
    var t = accountLanguage(strings, next);
    function redirect() {
      location.replace(next ? next.href : document.getElementById('login-back').href);
    }
    if (authToken()) {
      redirect();
      return;
    }
    document.getElementById('login-hint').textContent = t.hint;
    document.getElementById('login-cancel').textContent = t.cancel;
    ['google', 'github'].forEach(function (provider) {
      document.getElementById('login-' + provider + '-label').textContent = t[provider];
      document.getElementById('login-' + provider).onclick = function () { loginOAuth(provider, t); };
    });
    ensureGuest().catch(function (e) { console.warn('htlb login init', e); });
    if (isLocalPreview()) ensureDevLoginButton();
    addEventListener('htlb:auth', function (ev) {
      if (ev.detail.ok) redirect();
    });
  }

  function ensureDevLoginButton() {
    var actions = document.querySelector('.login-actions');
    api('/dev/status').then(function (st) {
      if (!st || !st.enabled) return;
      var b = document.createElement('button');
      b.type = 'button';
      b.id = 'login-dev';
      b.className = 'login-provider';
      b.textContent = 'Dev sign-in';
      b.disabled = !!actions.querySelector(':disabled');
      b.onclick = function () {
        loginState('dev', 'Dev sign-in…');
        loginDev().catch(function () { loginState(null, 'Dev sign-in failed'); });
      };
      actions.appendChild(b);
    }).catch(function () {});
  }

  function entryId(e) {
    return e.id || String(e.sec) + '-' + String(e.n);
  }

  function enhanceCards() {
    var cards = window.CARDS;
    if (!cards || !cards.length) return;
    window.HTLBInteractive.enhanceNearby = enhanceNearby;
    enhanceNearby(cards.filter(function (card) { return card.vis; }));
  }

  function enhanceNearby(cards) {
    var ids = [];
    cards.forEach(function (card) {
      var e = card.e;
      var el = card.el;
      if (!el || el.querySelector('.htlb-actions')) return;
      var id = entryId(e);
      e.id = id;
      var bar = document.createElement('div');
      bar.className = 'htlb-actions';
      var L = labels();
      var votes = document.createElement('div');
      votes.className = 'htlb-votes';
      votes.setAttribute('role', 'group');
      votes.setAttribute('aria-label', (L.likeLabel || 'Like') + ' / ' + (L.dislikeLabel || 'Dislike'));
      [['like', L.likeLabel || 'Like'], ['dislike', L.dislikeLabel || 'Dislike']].forEach(function (pair) {
        var kind = pair[0];
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'htlb-vote' + (kind === 'dislike' ? ' htlb-vote-dislike' : '');
        btn.dataset.entry = id;
        btn.dataset.vote = kind;
        btn.setAttribute('aria-pressed', 'false');
        if (pair[1]) btn.setAttribute('aria-label', pair[1]);
        var num = document.createElement('span');
        num.className = 'htlb-vote-n';
        num.setAttribute('aria-hidden', 'true');
        btn.appendChild(num);
        renderVoteButton(btn, { on: false, count: 0 });
        btn.addEventListener('click', function () {

          if (votes.dataset.busy === '1') return;
          votes.dataset.busy = '1';
          votes.querySelectorAll('.htlb-vote').forEach(function (b) { b.disabled = true; });

          var attempt = function () {
            var ready = authToken() ? Promise.resolve() : ensureGuest();
            return ready.then(function () { return onVoteClick(id, kind, el); });
          };
          attempt()
            .catch(function (err) {
              // stale/merged guest token: drop it, mint a fresh one, retry once
              if (err && err.status === 401 && !authToken()) {
                setSyncToken('');
                return attempt();
              }
              throw err;
            })
            .then(function (r) {
              if (r) renderVotes(id, { vote: r.vote || '', likes: r.likes || 0, dislikes: r.dislikes || 0 });
            })
            .catch(function (err) {
              if (err && err.status === 429) {
                showRateLimitToast();
                return;
              }
              console.warn(err);
            })
            .finally(function () {
              votes.dataset.busy = '';
              votes.querySelectorAll('.htlb-vote').forEach(function (b) { b.disabled = false; });
            });
        });
        votes.appendChild(btn);
      });
      bar.appendChild(votes);

      var src = el.querySelector('details.src') || el.querySelector('.src');
      if (src && src.parentNode) src.parentNode.insertBefore(bar, src.nextSibling);
      else el.appendChild(bar);
      ids.push(id);
    });
    if (ids.length) hydrateUseful(ids);
  }

  function updateAccountName(note) {
    var name = authDisplayName(authUser());
    note.textContent = name || labels().signedIn;
    if (name) note.dataset.initial = name.split(/\s+/).slice(0, 2).map(function (word) {
      return Array.from(word)[0];
    }).join('');
    else delete note.dataset.initial;
  }

  function renderAccountMenu() {
    var acc = document.getElementById('account');
    var menu = document.getElementById('account-menu');
    var btn = document.getElementById('account-btn');
    if (!acc || !menu) return;

    var L = labels();
    var signedIn = !!authToken();
    acc.dataset.signedIn = signedIn ? '1' : '0';
    if (btn) {
      var label = signedIn ? L.aria : L.signIn;
      btn.setAttribute('aria-label', label);
      btn.setAttribute('title', label);
      btn.setAttribute('aria-haspopup', 'menu');
    }

    menu.innerHTML = '';
    if (signedIn) {
      var note = document.createElement('span');
      note.className = 'account-note';
      note.id = 'htlb-account-who';
      updateAccountName(note);
      menu.appendChild(note);
      menu.appendChild(
        menuButton(L.ratings, 'ratings', function () {
          location.assign(usefulHref());
        })
      );
      menu.appendChild(menuButton(L.logout, 'exit', logout));
      return;
    }

    if (L.hint) {
      var hint = document.createElement('span');
      hint.className = 'account-note';
      hint.textContent = L.hint;
      menu.appendChild(hint);
    }
    menu.appendChild(
      menuButton(L.signIn, 'enter', function () {
        location.assign(loginHref());
      })
    );
    if (isLocalPreview()) {
      api('/dev/status')
        .then(function (st) {
          if (!st || !st.enabled) return;
          if (authToken() || !menu.isConnected) return;
          menu.appendChild(
            menuButton('Dev sign-in', 'enter', function () {
              loginDev().catch(function (err) {
                console.warn('dev login', err);
              });
            })
          );
        })
        .catch(function () {});
    }
  }

  async function init() {
    renderAccountMenu();
    if (authToken()) {
      await refreshAuthUser();
      if (authToken()) updateAccountName(document.getElementById('htlb-account-who'));
      else if (document.getElementById('htlb-account-who')) renderAccountMenu();
    }
    if (!authToken()) {
      await ensureGuest().catch(function (e) { console.warn('htlb interactive init', e); });
    }
    enhanceCards();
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

  function initUsefulPage(strings, readmes) {
    var t = accountLanguage(strings);
    if (!authToken()) {
      location.replace(loginHref());
      return;
    }
    var lang = document.documentElement.lang;
    var status = document.getElementById('useful-status');
    var list = document.getElementById('useful-list');
    var empty = document.getElementById('useful-empty');
    var retry = document.getElementById('useful-retry');
    var filters = document.querySelector('.useful-filters');
    var buttons = filters.querySelectorAll('button');
    retry.textContent = t.retry;
    retry.onclick = load;

    function filter(vote) {
      buttons.forEach(function (button) {
        button.setAttribute('aria-pressed', String(button.dataset.filter === vote));
      });
      var visible = 0;
      for (var row of list.children) {
        row.hidden = vote !== 'all' && row.dataset.vote !== vote;
        if (!row.hidden) visible++;
      }
      list.hidden = !visible;
      empty.textContent = list.children.length ? t.none : t.empty;
      empty.hidden = !!visible;
    }

    function render(items, titles) {
      var counts = { all: items.length, like: 0, dislike: 0 };
      var rows = document.createDocumentFragment();
      items.forEach(function (item) {
        var id = item.entryId;
        var vote = item.vote;
        counts[vote]++;
        var row = document.createElement('li');
        row.dataset.vote = vote;
        var mark = document.createElement('span');
        mark.className = 'useful-mark';
        mark.dataset.vote = vote;
        mark.setAttribute('role', 'img');
        mark.setAttribute('aria-label', t[vote]);
        var link = document.createElement('a');
        link.href = siteBase() + lang + '/#e-' + id;
        link.textContent = titles[id] || id;
        row.append(mark, link);
        rows.appendChild(row);
      });
      list.replaceChildren(rows);
      filters.hidden = !items.length;
      buttons.forEach(function (button) {
        var vote = button.dataset.filter;
        button.textContent = t[vote];
        var count = document.createElement('span');
        count.id = 'count-' + vote;
        count.textContent = counts[vote];
        button.setAttribute('aria-label', t[vote]);
        button.setAttribute('aria-describedby', count.id);
        button.appendChild(count);
        button.onclick = function () { filter(vote); };
      });
      filter('all');
    }

    async function load() {
      retry.hidden = true;
      list.hidden = false;
      list.setAttribute('aria-busy', 'true');
      status.textContent = t.loading;
      try {
        var data = await usefulApi('/useful/mine');
        var ids = data.items.map(function (item) { return item.entryId; });
        var titles = await resolveUsefulTitles(ids, lang, readmes);
        render(data.items, titles);
        status.textContent = '';
      } catch (err) {
        if (err.status === 401) {
          setAuthToken('');
          location.replace(loginHref());
          return;
        }
        list.hidden = true;
        status.textContent = t.error;
        retry.hidden = false;
      } finally {
        list.setAttribute('aria-busy', 'false');
      }
    }
    load();
  }

  window.HTLBInteractive = {
    init: init,
    ensureGuest: ensureGuest,
    loginOAuth: loginOAuth,
    loginDev: loginDev,
    logout: logout,
    loginHref: loginHref,
    usefulHref: usefulHref,
    initLoginPage: initLoginPage,
    initUsefulPage: initUsefulPage,
    api: api,
    selfcheck: { load: scLoad, save: scSave },
  };

  addEventListener('htlb:ready', function () {
    init();
  });

  if (window.CARDS && window.CARDS.length) {
    init();
  }
})();
