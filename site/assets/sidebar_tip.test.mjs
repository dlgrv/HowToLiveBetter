/** Sidebar summary logic (issue #127). The shipped hover/focus and cleanup
 * behavior is exercised by forge/site/tests/test_sidebar_browser.py. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const sidebar = readFileSync(new URL('../../forge/site/glass/src/sidebar.jsx', import.meta.url), 'utf8');

// Run the component's helpers directly without a JSX compiler or DOM dependency.
function extractFn(name, deps = {}) {
  const start = sidebar.indexOf(`function ${name}(`);
  const end = sidebar.indexOf('\n}', start);
  assert.ok(start >= 0 && end > start, `missing helper: ${name}`);
  return new Function(...Object.keys(deps), `return ${sidebar.slice(start, end + 2)}`)(...Object.values(deps));
}

const tipClamp = extractFn('tipClamp');

test('tipClamp keeps short intros and cuts long ones at word boundaries', () => {
  assert.equal(tipClamp(' Короткое интро ', 220), 'Короткое интро');
  assert.equal(tipClamp('', 220), '');
  assert.equal(tipClamp(null, 220), '');
  assert.equal(tipClamp('слово '.repeat(100), 220), 'слово '.repeat(36).trimEnd() + '…');
  assert.equal(tipClamp('书'.repeat(300), 220), '书'.repeat(220) + '…');
});

test('chapter summary needs an intro and a fine hover-capable pointer', () => {
  let matches = false;
  const matchMedia = query => {
    assert.equal(query, '(hover: hover) and (pointer: fine)');
    return { matches };
  };
  const showSecTip = extractFn('showSecTip', { tipClamp, matchMedia });
  const calls = [];
  const show = (...args) => calls.push(args);
  const link = {};
  const chapter = { n: '1', title: 'First', intro: 'A'.repeat(300) };
  showSecTip(link, chapter, show, 25);
  matches = true;
  showSecTip(link, { ...chapter, intro: '' }, show, 25);
  assert.deepEqual(calls, []);
  showSecTip(link, chapter, show, 25);
  showSecTip(link, chapter, show);
  const summary = 'A'.repeat(220) + '…';
  assert.deepEqual(calls, [
    [link, '1. First', summary, { side: true, cx: 25 }],
    [link, '1. First', summary, { side: true, cx: undefined }],
  ]);
});
