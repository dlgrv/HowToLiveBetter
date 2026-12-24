
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '../..');
const JS = readFileSync(join(ROOT, 'site/assets/interactive.js'), 'utf8');
const INDEX = readFileSync(join(ROOT, 'site/index.html'), 'utf8');

test('index exposes window.CARDS before htlb:ready', () => {
  assert.match(
    INDEX,
    /window\.CARDS\s*=\s*CARDS\s*;\s*try\s*\{\s*dispatchEvent\(\s*new Event\('htlb:ready'\)/,
  );
});

test('enhanceCards uses window.CARDS local, not bare CARDS', () => {
  assert.match(JS, /function enhanceCards\(\)\s*\{\s*var cards = window\.CARDS;/);
  assert.equal(/!window\.CARDS\s*\|\|\s*!CARDS\.length/.test(JS), false);
});

test('host gate allows book.dlgrv.com and local preview', () => {
  assert.match(JS, /h === 'book\.dlgrv\.com'/);
  assert.match(JS, /h === '127\.0\.0\.1'/);
  assert.match(JS, /h === 'localhost'/);
});

test('off-host stub hides account and rejects api', () => {
  assert.match(JS, /acc\.hidden = true/);
  assert.match(JS, /interactive disabled/);
});

test('vote posts via usefulApi with guest sync fallback', () => {
  assert.match(JS, /usefulApi\('\/useful',\s*\{/);
  assert.match(JS, /function usefulHeaders\(\)/);
  assert.match(JS, /body:\s*\{\s*entryId:\s*entryId,\s*vote:\s*vote,?\s*\}/);

  assert.match(JS, /if \(!a && s\) h\['X-HTLB-Sync'\] = s;/);
});

test('guest votes mint a session with PoW on first click', () => {
  assert.match(JS, /function solvePow\(/);
  assert.match(JS, /ensureGuest\(\)/);
  assert.match(JS, /guest\/challenge/);

  assert.equal(/if \(!authToken\(\)\) \{\s*showRateLimitToast/.test(JS), false);
  assert.equal(/if \(!authToken\(\)\) \{\s*return/.test(JS), false);
});

test('like/dislike pill is placed after Sources, not under title', () => {
  assert.match(JS, /details\.src/);
  assert.match(JS, /htlb-vote/);
  assert.match(JS, /htlb-vote-dislike/);
  assert.equal(/htlb-useful/.test(JS), false);
  assert.equal(/insertBefore\(bar,\s*title\.nextSibling\)/.test(JS), false);
});

test('card UI has no Bookmark button yet', () => {
  assert.equal(/textContent = ['"]Bookmark['"]/.test(JS), false);
  assert.equal(/toggleBookmark/.test(JS), false);
});

test('rate-limit hint uses auto-dismiss toast', () => {
  assert.match(JS, /function showRateLimitToast\(/);
  assert.match(JS, /htlb-signin-toast/);
  assert.match(INDEX, /voteRateLimited:'Too many votes — try again later\.'/);
  assert.equal(/usefulNeedSignIn/.test(INDEX), false);
  assert.equal(/usefulNeedSignIn/.test(JS), false);
});
