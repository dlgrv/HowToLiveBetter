// The language and translations are initialized by the locale page before React loads.
const LANG = window.__HTLB_LANG__;
const T = () => window.I18N[LANG];

export function fileCountPhrase(n){
  if (!n) return '…';
  if (LANG === 'zh') return n + ' 个文件';
  if (LANG === 'en') return n + (n === 1 ? ' file' : ' files');
  if (LANG === 'pt') return n + (n === 1 ? ' arquivo' : ' arquivos');
  if (LANG === 'es') return n + (n === 1 ? ' archivo' : ' archivos');
  if (LANG === 'id') return n + ' berkas';
  if (LANG === 'ar') return n + ' ملفًا';
  const m10 = n % 10, m100 = n % 100;
  if (m10 === 1 && m100 !== 11) return n + ' файл';
  if (m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20)) return n + ' файла';
  return n + ' файлов';
}

export function plainClick(e){
  return !e.defaultPrevented && e.button === 0 && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey;
}

const COST_W = { money:{'0':0,'少':1,'多':2}, time:{'少':0,'中':1,'多':2}, will:{'否':0,'些':1,'是':2} };

export function parseReadme(md){
  const lines = md.split(/\r?\n/);
  const sections = [];
  let sec = null, entry = null;
  const flush = () => { if (entry && sec) { sec.entries.push(entry); } entry = null; };
  for (const raw of lines){
    const line = raw.trimEnd();
    let m;
    if ((m = /^#{1,2} (\d+)\. (.+)$/.exec(line))) { flush(); sec = {n:m[1], title:m[2].trim(), intro:'', entries:[]}; sections.push(sec); continue; }
    if (/^#{1,2} /.test(line)) { flush(); sec = null; continue; }
    if (!sec) continue;
    if ((m = /^### (\d+)\. (.+)$/.exec(line))) { flush(); entry = {sec:sec.n, n:m[1], id:sec.n+'-'+m[1], title:m[2].trim(), cost:'', human:'', gain:'', grade:'', src:'', note:'', money:'', time:'', will:'', level:'', lens:''}; continue; }
    if ((m = /^<!--\s*成本标签:\s*(.*?)\s*-->/.exec(line)) && entry){
      for (const kv of m[1].split(/\s+/)){ const [k,v] = kv.split('='); if(k==='钱') entry.money=v; if(k==='时间') entry.time=v; if(k==='毅力') entry.will=v; if(k==='收益') entry.level=v; if(k==='口径') entry.lens=v; }
      continue;
    }
    if (entry){
      if ((m = /^- (?:成本|Стоимость|Costo|Custo|Cost|التكلفة|Biaya)[：:](.*)$/.exec(line))) entry.cost = m[1];
      else if ((m = /^- (?:说人话|Простыми словами|En términos sencillos|Em linguagem simples|In plain terms|بعبارة بسيطة|Singkatnya)[：:](.*)$/.exec(line))) { entry.human = m[1]; if (T().cap) entry.human = entry.human.replace(/^\s*(.)/, (c)=>c.toUpperCase()); }
      else if ((m = /^- (?:收益|Эффект|Beneficio|Benefício|Benefit|الفائدة|Manfaat)[：:](.*)$/.exec(line))) { entry.gain = m[1]; if (T().cap) entry.gain = entry.gain.replace(/^\s*(.)/, (c)=>c.toUpperCase()); }
      else if ((m = /^- (?:证据等级|Уровень доказательности|Nivel de evidencia|Nível de evidência|Evidence grade|مستوى الدليل|Tingkat bukti)[：:]\s*([ABC])/.exec(line))) entry.grade = m[1];
      else if ((m = /^- (?:来源|Источники|Fuentes|Fontes|Sources|المصادر|Sumber)[：:]?(.*)$/.exec(line))) entry.src = m[1];
      else if ((m = /^- (?:备注|Примечания|Notas|Notes|ملاحظات|Catatan)[：:](.*)$/.exec(line))) { entry.note = m[1]; if (T().cap) entry.note = entry.note.replace(/^\s*(.)/, (c)=>c.toUpperCase()); }
      continue;
    }
    if (line && !sec.intro && !line.startsWith('>')) sec.intro = line;
  }
  flush();
  for (const s of sections) for (const e of s.entries){
    e.dispute = LANG==='en' ? /^\s*(Contested|Disputed|Controvers)/.test(e.note)
              : LANG==='es' ? /^\s*(En disputa|Controvers)/.test(e.note)
              : LANG==='pt' ? /^\s*(Em disputa|Controvers)/.test(e.note)
              : LANG==='ar' ? /^\s*(متنازع|خلاف)/.test(e.note)
              : LANG==='id' ? /^\s*Kontroversi/.test(e.note)
              : /^\s*(争议|[Сс]порно|[Сс]порный)/.test(e.note);
    e.todo = /\bTODO\b|待核实|[Tt]o be verified/.test(e.src + e.gain + e.note + e.cost);
    e.cs = (COST_W.money[e.money] ?? 0) + (COST_W.time[e.time] ?? 0) + (COST_W.will[e.will] ?? 0);
    e.ratio = e.level === '大' ? (e.cs === 0 ? '极高' : (e.cs <= 2 ? '高' : '一般'))
            : e.level === '中' ? (e.cs === 0 ? '高' : '一般') : '一般';
    e.hay = [e.title, e.human, e.cost, e.gain, e.note, e.src, e.grade].join('\n').toLowerCase();
  }
  return sections;
}

export function parseGlossary(md){
  const glossHeading =
    LANG==='ru' ? /^## Как читать цифры[^\n]*\n([\s\S]*?)(?=^## )/m :
    LANG==='en' || LANG==='es' ? /^## Reading the numbers[^\n]*\n([\s\S]*?)(?=^## )/m :
    LANG==='pt' ? /^## Como ler os números[^\n]*\n([\s\S]*?)(?=^## )/m :
    LANG==='ar' ? /^## قراءة الأرقام[^\n]*\n([\s\S]*?)(?=^## )/m :
    LANG==='id' ? /^## Cara membaca angka[^\n]*\n([\s\S]*?)(?=^## )/m :
    /^## 读懂数字[^\n]*\n([\s\S]*?)(?=^## )/m;
  const m = glossHeading.exec(md);
  if (!m) return {rows: [], re: null, by: {}};
  const rows = [];
  for (const line of m[1].split(/\r?\n/)){
    const c = /^\|\s*(.+?)\s*\|\s*(.+?)\s*\|$/.exec(line);
    if (!c || /^(?:термин|Term|Termo|Término|术语|المصطلح|Istilah|:?-+:?)$/i.test(c[1].trim())) continue;
    for (const t of c[1].split('、')){
      const term = t.trim(); if (!term) continue;
      rows.push({term, meaning: c[2], latin: /^[A-Za-z0-9%. ]+$/.test(term)});
    }
  }
  rows.sort((a,b) => b.term.length - a.term.length);
  // 合并成一条正则：长词在前保证最长匹配，拉丁术语要求前后不是字母数字
  // Empty alt → RegExp('') matches every offset and freezes termify on large pages (PT README had no glossary table).
  const escRe = (t) => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const alt = (list) => list.map(g => escRe(g.term)).join('|');
  const parts = [];
  const latin = rows.filter(g => g.latin), cjk = rows.filter(g => !g.latin);
  if (latin.length) parts.push(`(?:${alt(latin)})(?![A-Za-z0-9])`);
  if (cjk.length) parts.push(`(?:${alt(cjk)})`);
  const GLOSS_RE = parts.length ? new RegExp(parts.join('|'), 'g') : null;
  const GLOSS_BY = Object.fromEntries(rows.map(g => [g.term, g]));
  return {rows, re: GLOSS_RE, by: GLOSS_BY};
}

const URL_RE = /<?(https?:\/\/[A-Za-z0-9\-._~:\/?#\[\]@!$&'()*+,=%]+)>?/g;
export function trimUrl(u){
  let t = '';
  for (;;){
    const ch = u.slice(-1);
    const unbalanced = ch === ')' && (u.split('(').length < u.split(')').length);
    if (!/[）。,，]/.test(ch) && !unbalanced) break;
    t = ch + t; u = u.slice(0, -1);
  }
  return [u, t];
}
// Markdown 链接 [文字](地址) 或裸 URL；仓库内的相对路径指向 GitHub 上的源文件
const REPO_BLOB = 'https://github.com/dlgrv/HowToLiveBetter/blob/main/';
const MD_LINK_RE = /\[([^\]\n]+)\]\(([^)\s]+)\)/;
export const LINK_RE = new RegExp(MD_LINK_RE.source + '|' + URL_RE.source, 'g');
export function hrefOf(p){
  if (/^(https?:|mailto:|#)/.test(p)) return p;
  // ссылки на главы книги — переход к разделу на той же странице, а не уход на GitHub
  const ch = /^(?:\.\.\/)*(\d{2})-[^/]+\.md$/.exec(p);
  if (ch) return '#sec-' + Number(ch[1]);
  // Encode Unicode paths without turning query strings or fragments into filenames.
  return new URL(REPO_BLOB + p.replace(/^(\.\.?\/)+/, '')).href;
}

export function linkProps(href){
  return href.startsWith('#') ? {href} : {href, target: '_blank', rel: 'noopener'};
}

// Twin of forge/site/sources.py — keep splitSources/srcCount in sync.
export function srcCount(s){
  return splitSources(s).length;
}
export function splitSources(s){
  s = s || '';
  // Prefer markdown <https://…> and bare URLs; one list item per URL.
  const re = /<https?:\/\/[^>\s]+>|https?:\/\/[^\s；;>]+/g;
  const matches = [...s.matchAll(re)];
  if (matches.length){
    const parts = [];
    let start = 0;
    for (const m of matches){
      const end = m.index + m[0].length;
      let chunk = s.slice(start, end).trim().replace(/^[；;]\s*/, '');
      if (chunk) parts.push(chunk);
      start = end;
    }
    const trail = s.slice(start).trim().replace(/^[；;]\s*/, '');
    if (trail) parts.push(trail);
    return parts;
  }
  // No URLs: split only on fullwidth ； (ASCII ; is common inside citations).
  return s.split(/\s*；\s*/).map(x => x.trim()).filter(Boolean);
}

/* Twin of forge/site/upd_match.py — keep updMatch in sync. */
const UPD_DAY_MS = 86400000;
export function updMatch(e, kinds, days, now){
  if (!e.upd || !kinds || !kinds.size) return false;
  now = (now === undefined) ? Date.now() : now;
  let hit = false;
  for (const k of kinds){ const d = e.upd[k]; if (d && (now - Date.parse(d)) <= days * UPD_DAY_MS) hit = true; }
  return hit;
}
/* Twin of forge/site/sit_match.py — keep SITUATIONS/sitMatch in sync. */
/* TUNE: age chapter lists are a first draft — adjust after reader feedback. */
const SITUATIONS = {
  age: {
    '35': ['05','15','16','18','19','24','26','32'],
    '60': ['16','17','24','25','33'],
  },
};
export function sitMatch(e, tags){
  for (const t of tags){
    if (t === 'free' && e.money === '0') return true;
    if (t === 'd30' && e.time === '少' && e.will === '否') return true;
    if ((t === '35' || t === '60') && SITUATIONS.age[t].indexOf(e.sec) >= 0) return true;
  }
  return false;
}

const ENTRY_DIMS = ['sec','ratio','lens','grade','money','time','will'];
export const DIMS = [...ENTRY_DIMS, 'upd', 'sit'];

export function initialState(search = location.search){
  const p = new URLSearchParams(search);
  const state = {};
  state.q = p.get('q') || '';
  for (const d of DIMS) state[d] = new Set((p.get(d)||'').split(',').filter(Boolean));
  state.dispute = p.get('dispute') === '1'; state.todo = p.get('todo') === '1';
  state.days = parseInt(p.get('days'),10) || 30;
  state.mode = p.get('mode') === 'selfcheck' ? 'selfcheck' : '';
  return state;
}

export function writeUrl(state){
  const p = new URLSearchParams();
  if (state.q) p.set('q', state.q);
  for (const d of DIMS) if (state[d].size) p.set(d, [...state[d]].join(','));
  if (state.dispute) p.set('dispute','1'); if (state.todo) p.set('todo','1');
  if (state.upd.size && state.days !== 30) p.set('days', String(state.days));
  if (state.mode) p.set('mode', state.mode);
  if (new URLSearchParams(location.search).get('perf') === '1') p.set('perf','1');
  const qs = p.toString(); history.replaceState(null, '', (qs ? '?'+qs : location.pathname) + location.hash);
}

export function searchTerms(q){
  return q.toLowerCase().split(/\s+/).filter(Boolean);
}

export function matchedIds(sections, state, updates){
  const terms = searchTerms(state.q);
  const active = ENTRY_DIMS.filter(d => state[d].size);
  const ids = new Set();
  for (const section of sections) for (const e of section.entries){
    if (active.some(d => !state[d].has(e[d]))) continue;
    if (state.dispute && !e.dispute) continue;
    if (state.todo && !e.todo) continue;
    if (state.upd.size && !updMatch({ upd: updates?.[e.id] }, state.upd, state.days)) continue;
    if (state.sit.size && !sitMatch(e, state.sit)) continue;
    if (!terms.every(t => e.hay.includes(t))) continue;
    ids.add(e.id);
  }
  return ids;
}
