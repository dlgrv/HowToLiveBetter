/** React self-check model, mode wiring and shared locale contracts. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { scReducer, scScore, scTop } from '../../forge/site/glass/src/selfcheck-model.mjs';

globalThis.window = { __HTLB_LANG__: 'en' };
const { initialState, writeUrl } = await import('../../forge/site/glass/src/model.js');
const read = path => readFileSync(new URL(path, import.meta.url), 'utf8');
const ENTRIES = [
  { id: '1-1', sec: '1', n: '1', ratio: '极高', cs: 0 },
  { id: '1-2', sec: '1', n: '2', ratio: '高', cs: 2 },
  { id: '2-1', sec: '2', n: '1', ratio: '一般', cs: 1 },
  { id: '2-2', sec: '2', n: '2', ratio: '极高', cs: 4 },
];

test('scScore counts answered entries only, in numeric section order', () => {
  const answers = { '1-1': 1, '1-2': 0, '2-1': 0, '10-1': 1, 'missing': 1 };
  const entries = [{ id: '10-1', sec: '10' }, ...ENTRIES];
  assert.deepEqual(scScore(entries, answers), [
    { sec: '1', total: 2, yes: 1 },
    { sec: '2', total: 1, yes: 0 },
    { sec: '10', total: 1, yes: 1 },
  ]);
  assert.deepEqual(scScore(ENTRIES, {}), []);
});

test('scTop orders unmet entries by ratio then cost and ignores yes and unanswered', () => {
  const all = { '1-1': 0, '1-2': 0, '2-1': 0, '2-2': 0 };
  assert.deepEqual(scTop(ENTRIES, all).map(e => e.id), ['1-1', '2-2', '1-2', '2-1']);
  assert.deepEqual(scTop(ENTRIES, { '1-1': 1, '2-2': 0 }).map(e => e.id), ['2-2']);
  assert.equal(scTop(ENTRIES, all, 2).length, 2);
  assert.equal(scTop(ENTRIES, all, 0).length, 0);
});

test('scTop breaks ties by item number and caps the default list at eight', () => {
  const entries = Array.from({ length: 10 }, (_, i) => ({ ...ENTRIES[0], id: `1-${10 - i}`, n: `${10 - i}` }));
  const answers = Object.fromEntries(entries.map(e => [e.id, 0]));
  assert.deepEqual(scTop(entries, answers).map(e => e.n), ['1', '2', '3', '4', '5', '6', '7', '8']);
});

test('a late account response fills gaps but never reverses an answer, undo or restart', () => {
  const initial = { answers: { '1-1': 0, '1-2': 1 } };
  const load = { type: 'load', answers: { '1-1': 1, '1-2': 1, '2-1': 1, '2-2': 0 } };
  const answered = scReducer(initial, { type: 'answer', id: '2-1', value: 0 });
  const undone = scReducer(answered, { type: 'answer', id: '1-2', value: undefined });
  const merged = scReducer(undone, load);
  assert.deepEqual(JSON.parse(JSON.stringify(merged.answers)), { '1-1': 0, '2-1': 0, '2-2': 0 });
  assert.equal(merged.edited, true);
  assert.deepEqual(initial.answers, { '1-1': 0, '1-2': 1 });
  const restarted = scReducer(initial, { type: 'restart' });
  assert.deepEqual(scReducer(restarted, load).answers, {});
});

test('selfcheck URL round-trips alongside filters and clears on exit', () => {
  globalThis.location = new URL('https://example.test/en/?mode=selfcheck&q=cost#e-1-1');
  globalThis.history = { replaceState: (_, __, url) => { globalThis.location = new URL(url, location); } };
  const state = initialState();
  assert.equal(state.mode, 'selfcheck');
  writeUrl(state);
  assert.equal(location.searchParams.get('mode'), 'selfcheck');
  writeUrl({ ...state, mode: '' });
  assert.equal(location.search, '?q=cost');
  assert.equal(location.hash, '#e-1-1');
  assert.equal(initialState('?mode=unknown').mode, '');
});

test('React wires the sidebar, mode, exit and answer controls', () => {
  const sidebar = read('../../forge/site/glass/src/sidebar.jsx');
  const index = read('../../forge/site/glass/src/index.jsx');
  const check = read('../../forge/site/glass/src/selfcheck.jsx');
  assert.match(sidebar, /id="selfcheck-btn"[^>]*onClick=\{onSelfCheck\}/);
  assert.match(index, /state\.mode === 'selfcheck'/);
  assert.match(index, /<SelfCheck\b[^>]*onExit=/);
  assert.match(index, /'Escape'/);
  assert.match(check, /<section [^>]*id="sc"/);
  assert.match(check, /id="sc-exit".*onExit\(\)/);
  assert.match(check, /className="sc-top".*onExit\(entry\)/);
  assert.match(check, /<ActionButton id="sc-yes" primary .*answer\(1\)/);
  assert.match(check, /<ActionButton id="sc-no" onClick=.*answer\(0\)/);
  assert.match(check, /localStorage\.getItem\(SC_KEY\)/);
  assert.match(check, /localStorage\.setItem\(SC_KEY,/);
  assert.match(check, /sync\.load\(\)/);
  assert.match(check, /\.save\(answers\)/);
});

test('all locale pages carry all self-check strings', () => {
  const keys = ['scStart', 'scExit', 'scYes', 'scNo', 'scBack', 'scResultsH', 'scTopH', 'scRestart', 'scOf', 'scNote'];
  for (const dir of ['', 'en/', 'ru/', 'zh/', 'es/', 'pt/', 'ar/', 'id/']) {
    const html = read(`../${dir}index.html`);
    for (const key of keys) {
      assert.equal(html.match(new RegExp(`\\b${key}:`, 'g'))?.length, 7, `${dir}index.html: ${key}`);
    }
  }
});

test('interactive.js caches the self-check load and saves the full answer map', () => {
  const js = read('interactive.js');
  assert.match(js, /api\('\/selfcheck'/);
  assert.match(js, /method:\s*'PUT',\s*body:\s*\{\s*answers:\s*answers/);
  assert.match(js, /selfcheck: \{ load: scLoad, save: scSave \}/);
  assert.match(js, /if \(scRemote\) return scRemote/);
});
