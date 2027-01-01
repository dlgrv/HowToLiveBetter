// Every locale uses the same React text renderer and link helpers.
import assert from 'node:assert/strict';
import { test } from 'node:test';

globalThis.window = { __HTLB_LANG__: 'en' };
const { hrefOf, linkProps, trimUrl, LINK_RE, splitSources } = await import('../../forge/site/glass/src/model.js');

test('chapter links become same-page anchors', () => {
  assert.equal(hrefOf('../04-Do-Not-Waste-Time.md'), '#sec-4');
  assert.equal(hrefOf('13-Emergencies.md'), '#sec-13');
  assert.equal(hrefOf('../28-Оформление-внешности.md'), '#sec-28');
});

test('other relative links stay on GitHub blob', () => {
  assert.equal(
    hrefOf('../../docs/research/ru/Выгоден-ли-брак.md'),
    'https://github.com/dlgrv/HowToLiveBetter/blob/main/docs/research/ru/%D0%92%D1%8B%D0%B3%D0%BE%D0%B4%D0%B5%D0%BD-%D0%BB%D0%B8-%D0%B1%D1%80%D0%B0%D0%BA.md',
  );
});

test('research links preserve fragments, query strings and existing escapes', () => {
  const guide = new URL(hrefOf('../../docs/research/id/Panduan-Untuk-Indonesia.md#bab-12'));
  assert.equal(guide.pathname, '/dlgrv/HowToLiveBetter/blob/main/docs/research/id/Panduan-Untuk-Indonesia.md');
  assert.equal(guide.hash, '#bab-12');
  const paper = new URL(hrefOf('../docs/研究%20notes.md?raw=1#part-2'));
  assert.equal(decodeURIComponent(paper.pathname), '/dlgrv/HowToLiveBetter/blob/main/docs/研究 notes.md');
  assert.equal(paper.search, '?raw=1');
  assert.equal(paper.hash, '#part-2');
});

test('absolute and hash hrefs pass through', () => {
  for (const href of ['https://example.com/x', '#sec-10', 'mailto:a@b.c']) {
    assert.equal(hrefOf(href), href);
  }
});

test('only hash links stay in the same tab', () => {
  assert.deepEqual(linkProps('#sec-10'), { href: '#sec-10' });
  assert.deepEqual(linkProps('https://x/'), { href: 'https://x/', target: '_blank', rel: 'noopener' });
});

test('mixed markdown and bare links retain labels and balanced parentheses', () => {
  const text = '[Study](https://x.org) (https://example.org/article(1)), <https://example.org/2>';
  const [md, bare, wrapped] = [...text.matchAll(LINK_RE)];
  assert.deepEqual(md.slice(1, 3), ['Study', 'https://x.org']);
  assert.deepEqual(trimUrl(bare[3]), ['https://example.org/article(1)', '),']);
  assert.equal(wrapped[3], 'https://example.org/2');
});

test('citation rows retain author semicolons and split per URL', () => {
  assert.deepEqual(splitSources('A; B <https://a.org>；C https://c.org; note'),
    ['A; B <https://a.org>', 'C https://c.org', 'note']);
  assert.deepEqual(splitSources('A; B；C'), ['A; B', 'C']);
  assert.deepEqual(splitSources(''), []);
});
