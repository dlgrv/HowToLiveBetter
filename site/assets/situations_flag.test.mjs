/** Situation-chip contracts for the shared catalog model and sidebar. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

globalThis.window = { __HTLB_LANG__: 'en', I18N: { en: { cap: true } } };
const { initialState, matchedIds, parseReadme, sitMatch } = await import('../../forge/site/glass/src/model.js');

const ch16 = { id: '16-1', sec: '16', money: '多', time: '中', will: '些' };
const ch17 = { id: '17-1', sec: '17', money: '0', time: '少', will: '否' };
const ch01 = { id: '01-1', sec: '01', money: '0', time: '少', will: '否' };

test('sitMatch: age tags and derived tags', () => {
  assert.equal(sitMatch(ch16, new Set(['60'])), true);
  assert.equal(sitMatch(ch16, new Set(['35'])), true);
  assert.equal(sitMatch(ch17, new Set(['35'])), false);
  assert.equal(sitMatch(ch01, new Set(['35', '60'])), false);
  assert.equal(sitMatch(ch01, new Set(['free'])), true);
  assert.equal(sitMatch(ch01, new Set(['d30'])), true);
  assert.equal(sitMatch({ sec: '01', money: '少' }, new Set(['free'])), false);
  assert.equal(sitMatch({ sec: '01', time: '少', will: '是' }, new Set(['d30'])), false);
  assert.equal(sitMatch(ch16, new Set()), false);
});

test('URL situations combine with OR, other dimensions with AND', () => {
  const sections = [{entries: [ch16, ch17, ch01]}];
  const ids = query => [...matchedIds(sections, initialState(query))];
  assert.deepEqual(ids('?sit=60'), ['16-1', '17-1']);
  assert.deepEqual(ids('?sit=35,d30'), ['16-1', '17-1', '01-1']);
  assert.deepEqual(ids('?sit=60&money=0'), ['17-1']);
  assert.deepEqual(ids('?sit=free&sec=01,16'), ['01-1']);
});

test('ratio tiers, flags, and multi-term search use parsed entry fields', () => {
  const sections = parseReadme(`# 01. Chapter
### 1. Wear a belt
<!-- 成本标签: 钱=0 时间=少 毅力=否 收益=大 口径=死亡率 -->
- Evidence grade: A
- Notes: contested. TODO
- Sources: safety report
### 2. Another belt
<!-- 成本标签: 钱=多 时间=少 毅力=否 收益=大 口径=金钱 -->
- Evidence grade: B
### 3. Third
<!-- 成本标签: 钱=多 时间=中 毅力=否 收益=大 口径=金钱 -->`);
  assert.deepEqual(sections[0].entries.map(e => [e.cs, e.ratio]), [[0, '极高'], [2, '高'], [3, '一般']]);
  const ids = query => [...matchedIds(sections, initialState(query))];
  assert.deepEqual(ids('?q=Belt++safety'), ['01-1']);
  assert.deepEqual(ids('?q=belt&grade=A,B'), ['01-1', '01-2']);
  assert.deepEqual(ids('?todo=1&dispute=1'), ['01-1']);
  assert.deepEqual(ids('?todo=1&grade=B'), []);
  assert.deepEqual(ids('?lens=金钱&ratio=高&will=否&time=少'), ['01-2']);
});

test('sidebar exposes all localized situation chips', () => {
  const sidebar = readFileSync(new URL('../../forge/site/glass/src/sidebar.jsx', import.meta.url), 'utf8');
  assert.match(sidebar, /id="sit-h">\{t\.sitH\}/);
  assert.match(sidebar, /data-dim=\{dim\}/);
  assert.match(sidebar, /data-v=\{value\}/);
  for (const [id, label] of [['free', 'sitFree'], ['d30', 'sitD30'], ['35', 'sit35'], ['60', 'sit60']]) {
    assert.ok(sidebar.includes(`['${id}', t.${label}]`), `chip ${id}`);
  }
});

test('every locale page carries situation strings', () => {
  for (const dir of ['', 'en/', 'ru/', 'zh/', 'es/', 'pt/', 'ar/', 'id/']) {
    const html = readFileSync(new URL(`../${dir}index.html`, import.meta.url), 'utf8');
    for (const key of ['sitH:', 'sitFree:', 'sitD30:', 'sit35:', 'sit60:', 'sitS:']) {
      const n = (html.match(new RegExp(`\\b${key}`, 'g')) || []).length;
      assert.equal(n, 7, `${dir}index.html: ${key} in 7 I18N blocks (got ${n})`);
    }
  }
});
