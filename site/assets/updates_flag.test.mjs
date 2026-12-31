/** Freshness predicates, filter URL round trips, and React wiring. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

globalThis.window = { __HTLB_LANG__: 'en' };
const { initialState, matchedIds, updMatch, writeUrl } = await import('../../forge/site/glass/src/model.js');

test('updMatch window arithmetic', () => {
  const now = Date.parse('2026-10-26');
  const e = { upd: { added: '2026-10-20', changed: '2026-10-25' } };
  assert.equal(updMatch(e, new Set(['changed']), 7, now), true);
  assert.equal(updMatch(e, new Set(['changed']), 1, now), true); // inclusive boundary
  assert.equal(updMatch(e, new Set(['changed']), 0, now), false);
  assert.equal(updMatch(e, new Set(['added']), 6, now), true);
  assert.equal(updMatch(e, new Set(['added']), 5, now), false);
  assert.equal(updMatch(e, new Set(['added', 'changed']), 5, now), true);
  assert.equal(updMatch(e, new Set(), 30, now), false);
  assert.equal(updMatch({}, new Set(['changed']), 30, now), false);
  assert.equal(updMatch({ upd: {} }, new Set(['changed']), 30, now), false);
});

test('fresh chips use selected days and update kinds to filter IDs', t => {
  t.mock.method(Date, 'now', () => Date.parse('2026-10-26'));
  const sections = [{entries: [{ id: '1-1' }, { id: '1-2' }, { id: '1-3' }]}];
  const updates = {
    '1-1': { added: '2026-10-14', changed: '2026-10-25' },
    '1-2': { added: '2026-10-20' },
  };
  const ids = query => [...matchedIds(sections, initialState(query), updates)];
  assert.deepEqual(ids('?upd=added'), ['1-1', '1-2']);
  assert.deepEqual(ids('?upd=added&days=7'), ['1-2']);
  assert.deepEqual(ids('?upd=changed&days=7'), ['1-1']);
  assert.deepEqual(ids('?upd=added,changed&days=7'), ['1-1', '1-2']);
  assert.deepEqual(ids(''), ['1-1', '1-2', '1-3']);
});

test('filter URL round trips, retaining hash and perf, omitting redundant days', () => {
  globalThis.location = new URL('https://example.org/en/?perf=1#e-2-1');
  globalThis.history = { replaceState(_, title, href) { globalThis.location = new URL(href, location); } };
  const state = initialState('?q=a+b&sec=2,3&lens=时间&dispute=1&todo=1&upd=added,changed&sit=free&days=7&mode=selfcheck');
  writeUrl(state);
  assert.deepEqual(initialState(), state);
  assert.equal(location.hash, '#e-2-1');
  assert.equal(location.searchParams.get('perf'), '1');
  assert.equal(location.searchParams.get('days'), '7');
  writeUrl({ ...state, days: 30 });
  assert.equal(location.searchParams.has('days'), false);
  location.search = '';
  writeUrl(initialState('?days=7&mode=unknown'));
  assert.equal(location.href, 'https://example.org/en/#e-2-1');
});

test('fresh chips, update feed, and card badges are wired', () => {
  const source = name => readFileSync(new URL(`../../forge/site/glass/src/${name}.jsx`, import.meta.url), 'utf8');
  const sidebar = source('sidebar');
  assert.ok(sidebar.includes("['added', t.updAdded]"));
  assert.ok(sidebar.includes("['changed', t.updChanged]"));
  assert.match(sidebar, /id="upd-days"/);
  assert.match(sidebar, /id="upd-s">\{t\.updS\}/);
  assert.match(source('index'), /fetch\([^)]*['"]updates\.json['"]/);
  assert.match(source('cards'), /\bupdb\b/);
  assert.match(source('cards'), /\bupdBadge\b/);
});

test('every locale page carries fresh strings', () => {
  for (const dir of ['', 'en/', 'ru/', 'zh/', 'es/', 'pt/', 'ar/', 'id/']) {
    const html = readFileSync(new URL(`../${dir}index.html`, import.meta.url), 'utf8');
    for (const key of ['updH:', 'updS:', 'updAdded:', 'updChanged:', 'updDaysAria:', 'updBadge:']) {
      const n = (html.match(new RegExp(`\\b${key}`, 'g')) || []).length;
      assert.equal(n, 7, `${dir}index.html: ${key} in 7 I18N blocks (got ${n})`);
    }
  }
});
