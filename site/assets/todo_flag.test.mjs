/** Test the shared parser, including language-dependent dispute markers. */
import assert from 'node:assert/strict';
import { test } from 'node:test';

// Each page initializes the model once, after selecting its own locale.
const parsers = {};
globalThis.window = { I18N: {} };
for (const lang of ['zh', 'en', 'ru', 'es', 'pt', 'ar', 'id']) {
  window.__HTLB_LANG__ = lang;
  window.I18N[lang] = { cap: !['zh', 'ar'].includes(lang) };
  parsers[lang] = await import(`../../forge/site/glass/src/model.js?lang=${lang}`);
}

function entry(lang, field) {
  return parsers[lang].parseReadme(`# 01. Chapter\n### 1. Entry\n- ${field}`)[0].entries[0];
}

const todoOf = field => entry('en', field).todo;
const disputeOf = (lang, note) => entry(lang, `Notes: ${note}`).dispute;

test(`todo flag ignores Spanish/Portuguese "todo/todos"`, () => {
  assert.equal(todoOf('Fontes: dado de 2025, vale em todo o país'), false);
  assert.equal(todoOf('Fuentes: registros de todo el país (828 casos)'), false);
  assert.equal(todoOf('Notas: todos los puntos se calculan por mortalidad'), false);
  assert.equal(todoOf('Notas: nem todo ferimento requer a vacina'), false);
});

test(`todo flag catches real unverified markers`, () => {
  assert.equal(todoOf('Notas: TODO (a verificar: não se encontrou o documento)'), true);
  assert.equal(todoOf('Notas: …没核到原文（TODO：待核实）'), true);
  assert.equal(todoOf('备注：联合调查组只说将及时公布。TODO（待核实：结论）'), true);
  assert.equal(todoOf('Notes: "will be announced in due course." TODO (to be verified)'), true);
});

test(`todo flag is case-sensitive for TODO and phrase-matched for "to be verified"`, () => {
  assert.equal(todoOf('Notes: To be verified by the ministry'), true);
  assert.equal(todoOf('Notes: todoing the checklist tomorrow'), false);
  assert.equal(todoOf('Notes: a methodology, not a TODOing list'), false);
});

// Every locale has its own dispute markers.
const disputeMarks = [
  ['zh', '争议：报警器那一半有反方数据'],
  ['en', 'Contested. The cost of staying up late'],
  ['en', 'Disputed. Results differ widely'],
  ['en', 'Controversy: Rogelberg’s 2006 research'],
  ['en', 'Controversial. A 2017 US study found'],
  ['ru', 'Спорно. Авторы сами сообщили'],
  ['ru', 'Спорный момент: одна статья перепроверила этот вывод'],
  ['es', 'En disputa: las mujeres del WHI'],
  ['es', 'Controversia. Los propios autores informan'],
  ['pt', 'Em disputa: o parecer de 2022'],
  ['pt', 'Controverso. Quase todos esses estudos'],
  ['ar', 'متنازع عليه. وجدت دراسة'],
  ['ar', 'خلاف. هذه الدراسات تقريبا'],
  ['id', 'Kontroversial. Biaya begadang'],
  ['id', 'Kontroversial: obat mana yang'],
];
const plainNotes = [
  ['zh', '受益人主要是你自己和家人'],
  ['en', 'The 2017 analysis split by hours of use'],
  ['ru', 'Уровень доказательности: B'],
  ['es', 'Los estudios no dan una cifra de todo esto'],
  ['pt', 'Os dados de todo o país abrangem quatro países'],
  ['ar', 'الفائدة الأساسية تعود عليك'],
  ['id', 'Penelitian ini melibatkan 100 pasien'],
];

test(`dispute flag catches all marker variants of 争议 in every LANG`, () => {
  for (const [lang, note] of disputeMarks) {
    assert.equal(disputeOf(lang, note), true, `LANG=${lang}: ${note}`);
  }
});

test(`dispute flag ignores ordinary notes in every LANG`, () => {
  for (const [lang, note] of plainNotes) {
    assert.equal(disputeOf(lang, note), false, `LANG=${lang}: ${note}`);
  }
});

test('empty or absent glossary cannot match every offset', () => {
  for (const md of ['', '## Como ler os números\nNo table\n## Next']) {
    assert.deepEqual(parsers.pt.parseGlossary(md), { rows: [], re: null, by: {} });
  }
});

test('all localized glossary table headers are skipped', () => {
  const headings = {
    en: ['Reading the numbers', 'Term'], ru: ['Как читать цифры', 'Термин'],
    zh: ['读懂数字', '术语'], es: ['Reading the numbers', 'Término'],
    ar: ['قراءة الأرقام', 'المصطلح'], id: ['Cara membaca angka', 'Istilah'],
    pt: ['Como ler os números', 'Termo'],
  };
  for (const [lang, [heading, header]] of Object.entries(headings)) {
    const md = `## ${heading}\n| ${header} | Meaning |\n| :--- | --- |\n| RR | ratio |\n## Next`;
    assert.deepEqual(Object.keys(parsers[lang].parseGlossary(md).by), ['RR'], lang);
  }
});

test('glossary indexes aliases and matches longest terms first', () => {
  const md = '## Reading the numbers\n| HR、RR | ratio |\n| HR % | percent |\n## Next';
  const {rows, re, by} = parsers.en.parseGlossary(md);
  assert.equal(rows.length, 3);
  assert.equal(by.RR.meaning, 'ratio');
  assert.deepEqual('HR % RR RR2'.match(re), ['HR %', 'RR']);
});
