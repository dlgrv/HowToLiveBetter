import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const script = readFileSync(new URL('./interactive.js', import.meta.url), 'utf8');

// The service must run without a DOM, global card registry or page events.
function load({ hostname = 'localhost', initial = {}, fetch, ...window } = {}) {
  const storage = new Map(Object.entries(initial));
  const localStorage = {
    getItem: key => storage.get(key),
    setItem: (key, value) => storage.set(key, value),
    removeItem: key => storage.delete(key),
  };
  runInNewContext(script, {
    window, location: { hostname }, localStorage, fetch, queueMicrotask, TextEncoder,
    screen: { width: 1200, height: 900 }, setTimeout, clearTimeout,
  });
  return { service: window.HTLBInteractive, storage };
}

const reader = { htlb_auth_token: 'reader', htlb_sync_token: 'guest' };

test('only book hosts and local previews enable the API', async () => {
  for (const hostname of ['book.dlgrv.com', 'preview.book.dlgrv.com', 'localhost', '127.0.0.1']) {
    assert.equal(load({ hostname }).service.enabled, true);
  }
  for (const hostname of ['dlgrv.github.io', 'fakebook.dlgrv.com', 'book.dlgrv.com.org']) {
    const { service } = load({ hostname, initial: reader });
    assert.equal(service.enabled, false);
    assert.equal(service.signedIn(), false);
    assert.equal(await service.ensureGuest(), null);
    await assert.rejects(service.api('/useful'), /interactive disabled/);
  }
});

test('refresh is shared; signed-in votes never send guest credentials or retry as guests', async () => {
  const calls = [];
  const { service } = load({ initial: reader, fetch(url, options) {
    calls.push({ url, ...options });
    if (url.endsWith('/auth-refresh')) return Response.json({ token: 'fresh', record: { name: 'A. Reader' } });
    return Response.json({}, { status: 401 });
  } });
  await Promise.all([service.init(), service.init()]);
  assert.equal(service.account().name, 'A. Reader');
  await assert.rejects(service.vote('2-4', 'like'), { status: 401 });
  assert.equal(calls.length, 2);
  assert.equal(calls[1].url, 'http://127.0.0.1:8090/api/htlb/v1/useful');
  assert.equal(calls[1].method, 'POST');
  assert.deepEqual(JSON.parse(calls[1].body), { entryId: '2-4', vote: 'like' });
  assert.equal(calls[1].headers.Authorization, 'Bearer fresh');
  assert.equal(calls[1].headers['X-HTLB-Sync'], undefined);
});

test('a stale guest vote refreshes the guest session and retries exactly once', async () => {
  const calls = [];
  const { service } = load({ initial: { htlb_sync_token: 'old' }, fetch(url, options) {
    calls.push({ url, ...options });
    if (url.endsWith('/guest/challenge')) return Response.json({});
    if (url.endsWith('/guest/session')) return Response.json({ token: 'new' });
    return Response.json({}, { status: 401 });
  } });
  await assert.rejects(service.vote('1-1', ''), { status: 401 });
  assert.equal(calls.length, 4);
  assert.equal(calls[0].headers['X-HTLB-Sync'], 'old');
  assert.equal(calls[3].headers['X-HTLB-Sync'], 'new');
  assert.equal(calls[0].body, calls[3].body);
});

test('guest session minting is shared and a rate-limited challenge stops the request', async () => {
  const urls = [];
  const { service } = load({ fetch(url) {
    urls.push(url);
    return Response.json({}, { status: 429 });
  } });
  await assert.rejects(Promise.all([service.vote('1-2', 'like'), service.ensureGuest()]), { status: 429 });
  assert.equal(urls.length, 1);
  assert.match(urls[0], /\/guest\/challenge$/);
});

test('nearby tallies are batched in groups of at most 50 and routed by ID', async () => {
  const batches = [];
  const { service } = load({ fetch(url) {
    const ids = new URL(url).searchParams.get('entryIds').split(',');
    batches.push(ids.length);
    return Response.json({ items: ids.reverse().map(entryId => ({ entryId })) });
  } });
  const ids = Array.from({ length: 103 }, (_, n) => `1-${n + 1}`);
  const result = await Promise.all(ids.map(service.tally));
  assert.deepEqual(result.map(item => item.entryId), ids);
  assert.deepEqual(batches, [50, 50, 3]);
});

test('blocked or cancelled OAuth leaves no session, even if a late result arrives', async () => {
  const blocked = load({ open: () => null });
  await assert.rejects(blocked.service.loginOAuth('google'), { code: 'blocked' });
  const controller = new AbortController();
  let finish;
  let closed = 0;
  const { service } = load({
    open: () => ({ close() { closed++; } }),
    PocketBase: class {
      collection() { return this; }
      authWithOAuth2() { return new Promise(resolve => { finish = resolve; }); }
      cancelRequest(key) { assert.equal(key, 'sign-in'); }
    },
  });
  const result = service.loginOAuth('github', { signal: controller.signal });
  controller.abort();
  finish({ token: 'late' });
  assert.equal(await result, false);
  assert.equal(closed, 1);
  assert.equal(service.signedIn(), false);
});

test('expired personal ratings session clears both local and SDK tokens', async () => {
  const { service, storage } = load({
    initial: { ...reader, pocketbase_auth: '{}' },
    fetch: () => Response.json({}, { status: 401 }),
  });
  await assert.rejects(service.loadUseful('en', {}), { status: 401 });
  assert.equal(service.signedIn(), false);
  assert.equal(storage.has('pocketbase_auth'), false);
});
