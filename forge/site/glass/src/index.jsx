import { memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import {
  ActionButton, Panel, Tooltip, afterMotion, desktop, reducedMotion, savePreference, useMedia, useTooltip,
} from './ui/index.js';
import { Diagnostics } from './diagnostics.jsx';
import { Toolbar } from './toolbar.jsx';
import { Sidebar } from './sidebar.jsx';
import { Book, Updates } from './cards.jsx';
import { SelfCheck } from './selfcheck.jsx';
import { usePosition } from './position.js';
import { initialState, matchedIds, parseGlossary, parseReadme, writeUrl } from './model.js';

const languages = window.__HTLB_LANGS__;
const lang = window.__HTLB_LANG__;
const t = window.I18N?.[lang];
const base = window.__HTLB_BASE__;
const html = document.documentElement;
const Cards = memo(Book);
const diagnostics = new URLSearchParams(location.search).get('perf') === '1';

async function loadBook(controller, readme) {
  const options = { cache: 'no-cache', signal: controller.signal };
  async function text(file, request = fetch(base + file, options)) {
    const response = await request;
    if (!response.ok) throw new Error(`HTTP ${response.status}: ${file}`, { cause: response });
    return response.text();
  }
  const timeout = setTimeout(() => controller.abort(), 30000);
  const md = await text(languages.readmes[lang], readme).finally(() => clearTimeout(timeout));
  const files = [...new Set(Array.from(md.matchAll(/\]\((book\/[^)]+\.md)\)/g), m => m[1]))].sort();
  if (!files.length) throw new Error('empty');
  // Parse each chapter as it arrives. Promise.all preserves the sorted file order.
  let parseMs = 0;
  const chapters = await Promise.all(files.map(async file => {
    const chapter = await text(file).catch(error => {
      if (!(error instanceof TypeError) || controller.signal.aborted) throw error;
      return text(file);
    }).catch(error => {
      // Only missing chapters are optional, including after a network retry.
      if (error.cause?.status === 404) return null;
      throw error;
    });
    if (chapter === null) return null;
    const start = diagnostics && performance.now();
    const parsed = parseReadme(chapter);
    if (!parsed.length) throw new Error(`empty: ${file}`);
    if (diagnostics) parseMs += performance.now() - start;
    return parsed;
  }));
  const start = diagnostics && performance.now();
  const loaded = chapters.filter(chapter => chapter !== null);
  if (!loaded.length) throw new Error(`HTTP 404: ${files[0]}`);
  const sections = loaded.flat();
  const glossary = parseGlossary(md);
  if (diagnostics) parseMs += performance.now() - start;
  return { sections, fileCount: loaded.length, partial: loaded.length < files.length, glossary, parseMs };
}

function useUpdates() {
  const [items, setItems] = useState(null);
  useEffect(() => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    let active = true;
    fetch(base + 'updates.json', { cache: 'no-cache', signal: controller.signal })
      .then(res => res.ok ? res.json() : null).catch(() => null)
      .then(feed => {
        if (!active) return;
        const entries = Object.entries(feed?.items || {});
        setItems(Object.fromEntries(entries.map(([id, item]) => [id.replace(/^0/, ''), item])));
      })
      .finally(() => clearTimeout(timeout));
    return () => { active = false; clearTimeout(timeout); controller.abort(); };
  }, []);
  return items;
}

function useBook() {
  const [book, setBook] = useState({ sections: [], loading: true, fileCount: 0 });
  useEffect(() => {
    // The response body is single-use. A later mount must start its own request.
    const early = window.__HTLB_README__;
    delete window.__HTLB_README__;
    const controller = early?.controller ?? new AbortController();
    let active = true;
    loadBook(controller, early?.response).then(data => {
      if (active) setBook({ ...data, entering: !reducedMotion.matches });
    }, error => {
      if (active) setBook({ sections: [], error, fileCount: 0 });
      controller.abort();
    });
    return () => { active = false; controller.abort(); };
  }, []);
  useLayoutEffect(() => {
    if (book.loading) return;
    html.classList.remove('resuming');
    if (!book.entering) return;
    const effects = [...document.querySelectorAll('.book-enter,.skel-exit')].flatMap(el => el.getAnimations());
    return afterMotion(effects, () => {
      setBook(prev => ({ ...prev, entering: false }));
    });
  }, [book.loading, book.entering]);
  return book;
}

function Skeleton({ entering }) {
  const widths = [72, 64, 68, 58, 75, 61, 70, 66, 77];
  return <div className={entering ? 'skel skel-exit' : 'skel'} id="skel" aria-hidden="true">
    {[42, 48, 36, 55, 40, 50].map((width, i) => <div className="skel-sec" key={width}>
      <div className="skel-h"><i className="skel-bar" style={{ width: `${width}%` }} /><i className="skel-bar skel-bar-sm" style={{ width: '3.5rem' }} /></div>
      {[0, 1, 2].map(j => <div className="skel-card" key={j}>
        <i className="skel-bar" style={{ width: `${widths[(i * 3 + j) % widths.length]}%` }} />
        <i className="skel-bar skel-bar-body" /><i className="skel-bar skel-bar-body" style={{ width: '88%' }} />
        {['92%', '78%'].map(w => <div key={w}>
          <i className="skel-bar skel-bar-sm" style={{ width: '5rem', marginBlock: 'var(--sp-3) var(--sp-2)' }} />
          <i className="skel-bar skel-bar-body" style={{ width: w }} />
        </div>)}
      </div>)}
    </div>)}
  </div>;
}

function Introduction({ total, count, loading, error }) {
  const repo = 'https://github.com/dlgrv/HowToLiveBetter';
  const placeholder = loading ? <i className="skel-bar skel-stat" aria-hidden="true" /> : '–';
  const note = t.forkNote + (t.snapshotNote ? ` ${t.snapshotNote}` : '');
  return <div className="doc-head">
    <h1>{t.title}</h1><p>{t.docHead}</p><p>{t.docHead2}</p>
    {window.HTLBInteractive?.enabled && <p className="meta-line" data-nosnippet="">
      <span aria-hidden="true">💡</span> {t.fbUseful}
    </p>}
    <p className="meta-line" data-nosnippet=""><span aria-hidden="true">⭐</span> {t.fbStarT}{' '}
      <a id="fb-star" href={repo} target="_blank" rel="noopener">{t.fbStar}</a>{t.fbStarWhy}</p>
    <p className="meta-line" data-nosnippet="">{t.fbDlT}{' '}
      <a id="fb-dl" href={`${repo}/releases/tag/ebooks-latest`} target="_blank" rel="noopener">{t.fbDl}</a></p>
    <p className="meta-line fork-note" id="fork-note" dangerouslySetInnerHTML={{ __html: note }} />
    <div className="stat" aria-live="polite">{t.shown}{' '}
      <span id="cnt">{loading || error ? placeholder : <span key={count}>{count}</span>}</span> {t.of}{' '}
      <span id="tot">{loading || error ? placeholder : total}</span>
    </div>
  </div>;
}

function SidebarPanel({ open, drawer, children }) {
  // Keep the lens until the slide out finishes, including mid-slide reversals.
  const [closing, setClosing] = useState(open);
  useLayoutEffect(() => {
    if (open) return setClosing(true);
    const slide = document.getElementById('sidebar').getAnimations().find(a => a.transitionProperty === 'transform');
    return afterMotion(slide ? [slide] : [], () => setClosing(false));
  }, [open]);
  return <Panel role="complementary" active={open || closing} className={drawer ? 'sidebar open' : 'sidebar'}
    surface="liquid" tint={0.85} blur={12} id="sidebar" data-nosnippet="" inert={!open}>{children}</Panel>;
}

export default function Index({ fallback }) {
  const book = useBook();
  const { sections, loading, entering, error, glossary, fileCount } = book;
  const [resuming] = useState(() => html.classList.contains('resuming'));
  const [state, setState] = useState(initialState);
  const [resetKey, setResetKey] = useState(0);
  const [compact, setCompact] = useState(() => html.classList.contains('compact'));
  const [collapsed, setCollapsed] = useState(() => html.classList.contains('side-collapsed'));
  const [drawer, setDrawer] = useState(false);
  const { tip, showTip, hideTip } = useTooltip();
  const wide = useMedia(desktop);
  const open = wide ? !collapsed : drawer;
  const started = diagnostics && performance.now();
  const updates = useUpdates();
  const freshness = state.upd.size ? updates : undefined;
  const matching = useMemo(() => matchedIds(sections, state, freshness), [sections, state, freshness]);
  const waiting = !!sections.length && freshness === null;
  const position = usePosition({ sections, state, matching, lang, compact, waiting, partial: book.partial });
  const total = sections.reduce((n, section) => n + section.entries.length, 0);
  const checking = state.mode === 'selfcheck' && total > 0;
  const pendingJump = useRef(null);
  useLayoutEffect(() => {
    writeUrl(state);
    if (pendingJump.current) {
      position.scrollToEl(document.getElementById(pendingJump.current));
      pendingJump.current = null;
    }
  }, [state]);
  useLayoutEffect(() => { setDrawer(false); hideTip(); }, [wide, hideTip]);
  useEffect(() => {
    function escape(e) {
      if (e.key !== 'Escape' || e.defaultPrevented) return;
      hideTip();
      if (drawer) { setDrawer(false); document.getElementById('menu').focus(); }
      else if (checking) setState(prev => ({ ...prev, mode: '' }));
    }
    document.addEventListener('keydown', escape);
    return () => document.removeEventListener('keydown', escape);
  }, [checking, drawer, hideTip]);

  function toggleSidebar() {
    hideTip();
    if (!wide) {
      html.classList.remove('nav-hidden');
      setDrawer(!drawer);
    } else {
      html.classList.toggle('side-collapsed', !collapsed);
      savePreference('htlb-side', collapsed ? 'open' : 'collapsed');
      setCollapsed(!collapsed);
    }
  }
  const toggleCompact = useCallback(() => {
    savePreference('htlb-compact', compact ? '0' : '1');
    setCompact(!compact);
  }, [compact]);
  const toTop = useCallback(() => {
    hideTip();
    setDrawer(false);
    position.toTop();
  }, [hideTip, position.toTop]);
  function reset() {
    setResetKey(key => key + 1);
    setState({ ...initialState(''), days: state.days, mode: state.mode });
    toTop();
  }
  function onNavigate(n) {
    hideTip();
    setDrawer(false);
    if (!n) position.toTop();
    pendingJump.current = n ? `sec-${n}` : null;
    if (n) history.replaceState(null, '', `#sec-${n}`);
    const section = sections.find(s => s.n === n);
    // A section excluded by search or filters must still be reachable.
    if (section && !section.entries.some(e => matching.has(e.id))) {
      setResetKey(key => key + 1);
      setState(initialState(''));
    } else setState({ ...state, sec: new Set(), mode: '' });
  }
  function onSelfCheck() {
    if (!total) return;
    setDrawer(false);
    html.classList.remove('nav-hidden');
    pendingJump.current = 'sc';
    setState({ ...state, mode: 'selfcheck' });
  }
  function onExit(entry) {
    if (entry) pendingJump.current = `e-${entry.id}`;
    if (entry && !matching.has(entry.id)) {
      setResetKey(key => key + 1);
      setState(initialState(''));
    } else setState({ ...state, mode: '' });
  }
  function showTerm(e) {
    const anchor = e.target.closest('abbr.term');
    if (!anchor) return;
    showTip(anchor, anchor.dataset.term, anchor.title);
  }
  const bars = (loading || entering) && <Skeleton entering={entering} />;
  return <>
    <header className="nav" data-nosnippet="">
      <Toolbar {...{ t, lang, state, setState, resetKey, open, toggleSidebar, compact, toggleCompact, languages }} />
    </header>
    <div className={drawer ? 'backdrop on' : 'backdrop'} id="backdrop" onClick={() => setDrawer(false)} />
    <Tooltip id="pop" tip={tip} onDismiss={hideTip} />
    <SidebarPanel open={open} drawer={drawer}>
      <Sidebar sections={error ? fallback : sections} currentSection={position.currentSection}
        {...{ state, setState, t, lang, onNavigate, reset, toTop, onSelfCheck, fileCount, loading, entering, open, showTip, hideTip }} />
    </SidebarPanel>
    <main className="content">
      <div className="doc">
        {resuming && bars}
        <Introduction total={total} count={matching.size} loading={loading || waiting} error={error} />
        {book.partial && <div className="status" id="status" role="alert" data-nosnippet="">{t.partialLoad}</div>}
        <div className="load-slot">
          {!resuming && bars}
          <div id="list" hidden={checking} aria-busy={loading || waiting} className={entering ? 'book-enter' : undefined}
            onClick={showTerm} onKeyDown={e => { if (e.key === 'Enter') showTerm(e); }}>
            {error && <div className="status" id="status" role="alert">{t.errLoad(error.message)}</div>}
            {!!total && !matching.size && <div className="empty" id={waiting ? 'pending-updates' : 'empty'}>
              {waiting ? t.loading : t.empty}
              <div><ActionButton id="reset2" onClick={reset}>{t.reset}</ActionButton></div>
            </div>}
            {!!sections.length && !waiting && <Updates value={updates}>
              <Cards query={state.q} {...{ sections, t, matching, compact, glossary, lang }} />
            </Updates>}
          </div>
        </div>
        {checking && <SelfCheck sections={sections} t={t} lang={lang} onExit={onExit} />}
        <div className="foot" data-nosnippet="" dangerouslySetInnerHTML={{ __html: t.foot }} />
        <p className="foot-legal"><a id="privacy-link" href={`${base}privacy/?lang=${lang}`}>{t.privacyLink}</a></p>
      </div>
    </main>
    {diagnostics && <Diagnostics book={book} matching={matching} started={started} />}
  </>;
}
