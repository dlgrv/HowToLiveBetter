import { Component, createContext, memo, use, useCallback, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { LINK_RE, hrefOf, linkProps, searchTerms, splitSources, trimUrl } from './model.js';
import { keepAnchor, navOffset } from './position.js';
import { Votes } from './votes.jsx';
import { Button, afterMotion, reducedMotion } from './ui/index.js';

const noTerms = [];

// Inspect the original neighbours even at a mark boundary: searching for HR
// must not turn the end of xHR (or the start of HR2) into a glossary term.
function termify(text, start, end, glossary) {
  const part = text.slice(start, end);
  if (!glossary?.re) return part;
  const result = [];
  let last = 0;
  for (const match of part.matchAll(glossary.re)) {
    const { term, meaning, latin } = glossary.by[match[0]];
    const i = start + match.index;
    if (latin && /[A-Za-z0-9]/.test((text[i - 1] || '') + (text[i + term.length] || ''))) continue;
    result.push(part.slice(last, match.index),
      <abbr className="term" key={i} title={meaning} data-term={term} tabIndex={0}>{term}</abbr>);
    last = match.index + term.length;
  }
  if (!last) return part;
  result.push(part.slice(last));
  return result;
}

function highlight(text, terms, glossary) {
  const part = (start, end) => termify(text, start, end, glossary);
  if (!terms.length) return part(0, text.length);
  const lower = text.toLowerCase();
  const result = [];
  let start = 0;
  while (start < text.length) {
    let next = text.length, length = 0;
    for (const term of terms) {
      const i = lower.indexOf(term, start);
      if (i >= 0 && i < next) {
        next = i;
        length = term.length;
      }
    }
    if (next > start) result.push(part(start, next));
    if (!length) break;
    result.push(<mark key={next}>{part(next, next + length)}</mark>);
    start = next + length;
  }
  return result;
}

// Neither search nor the glossary should alter labels or URLs inside links.
function richText(text, terms = noTerms, glossary) {
  const result = [];
  let last = 0;
  for (const match of text.matchAll(LINK_RE)) {
    if (match.index > last) result.push(highlight(text.slice(last, match.index), terms, glossary));
    const [, label, path, url] = match;
    const [href, tail] = url ? trimUrl(url) : [hrefOf(path), ''];
    result.push(<a key={match.index} {...linkProps(href)}>{label || href}</a>);
    if (tail) result.push(tail);
    last = match.index + match[0].length;
  }
  if (!last) return highlight(text, terms, glossary);
  if (last < text.length) result.push(highlight(text.slice(last), terms, glossary));
  return result;
}

export const Updates = createContext(null);

function Badges({ e, t }) {
  const changed = use(Updates)?.[e.id]?.changed;
  const ratio = { '极高': 3, '高': 2, '一般': 1 }[e.ratio];
  const lens = t.lens[e.lens] || e.lens;
  return <div className="badges">
    {ratio && <span className={`badge r${ratio}`} title={`${t.ratioTitle} (${e.level}) — ${lens}`}>
      {t.ratioFull}{t.ratio[e.ratio] || e.ratio}
    </span>}
    <span className={`badge ${e.grade}`}>{t.gradeFull}{e.grade}</span>
    {lens && <span className="badge plain">{lens}</span>}
    {['money', 'time', 'will'].map(d => e[d] &&
      <span key={d} className="badge plain">{t[d + 'L2'][e[d]] || e[d]}</span>)}
    {e.dispute && <span className="badge danger">{t.dispute}</span>}
    {e.todo && <span className="badge warn">{t.todo}</span>}
    {changed && <span className="badge updb">{t.updBadge}</span>}
  </div>;
}

// During a closing transition the panel stays in layout but immediately stops
// accepting focus. A second click can reverse it before the transition ends.
function useClosing(closing, finish) {
  const panel = useRef(null);
  useLayoutEffect(() => {
    if (!closing) return;
    return afterMotion(panel.current.getAnimations(), () => finish(false));
  }, [closing, finish]);
  return panel;
}

function Sources({ e, t, terms, glossary }) {
  const parts = useMemo(() => splitSources(e.src), [e.src]);
  const [manual, setManual] = useState(false);
  const [closedFor, setClosedFor] = useState(null);
  const [closing, setClosing] = useState(false);
  const panel = useClosing(closing, setClosing);
  const sourceMatch = terms.some(term => e.src.toLowerCase().includes(term));
  const body = sourceMatch && [e.title, e.human, e.cost, e.gain, e.note].join('\n').toLowerCase();
  const auto = sourceMatch && !terms.some(term => body.includes(term)) && closedFor !== terms;
  const open = manual || auto;
  // Keep the original links mounted once read, including across unrelated searches.
  const [loaded, setLoaded] = useState(open);
  if (open && !loaded) setLoaded(true);

  function toggle(event) {
    event.preventDefault();
    setManual(!open);
    setClosedFor(open ? terms : null);
    setClosing(open && !reducedMotion.matches);
  }
  return <details className="src" open={open || closing}>
    <summary onClick={toggle} aria-expanded={closing ? false : undefined}>{t.src} ({parts.length})</summary>
    <div className="reveal" ref={panel} inert={closing}>
      <div className="body">
        {loaded && parts.length > 0 && <ul>{parts.map((part, index) =>
          <li key={index}>{richText(part, terms, glossary)}</li>)}</ul>}
      </div>
    </div>
  </details>;
}

const CardContent = memo(function CardContent({ e, t, terms, glossary, visited, expanded, setExpanded }) {
  const id = `e-${e.id}`;
  const [closing, setClosing] = useState(false);
  const panel = useClosing(closing, setClosing);
  function toggle() {
    setClosing(expanded && !reducedMotion.matches);
    setExpanded(!expanded);
  }
  const text = value => richText(value, terms, glossary);
  const note = text(e.note);
  return <>
    <div className="card-h">
      <span className="idx">{e.n}</span>
      <h3 className="t">{text(e.title)}</h3>
      <a className="anchor" href={`#${id}`} aria-label={t.anchor}>#</a>
    </div>
    <Badges e={e} t={t} />
    <Button className="card-expand" aria-controls={`${id}-body`}
      aria-expanded={expanded} onClick={toggle}>
      {expanded ? (t.cardCollapse || 'Collapse') : (t.cardExpand || 'More')}
    </Button>
    <div className="reveal" id={`${id}-body`} ref={panel} inert={closing}>
      <div className="card-body">
        <p className="human" hidden={!e.human}>{text(e.human)}</p>
        <div className="rows">
          {['cost', 'gain', 'note'].map((key, i) =>
            <p key={key} className="row" hidden={key === 'note' && !e.note}>
              <strong className="k" data-k={key}>{[t.kCost, t.kGain, t.kNote][i]}</strong>
              <span className={`v ${key}`}>{key === 'note' ? note : text(e[key])}</span>
            </p>)}
        </div>
      </div>
    </div>
    <Sources e={e} t={t} terms={terms} glossary={glossary} />
    {visited && <Votes t={t} id={e.id} />}
    <aside className="marg" hidden={!e.note}>
      <strong className="k">{t.kNote}</strong><span className="mt">{note}</span>
    </aside>
  </>;
});

const SearchTerms = createContext(noTerms);

const Card = memo(function Card({ e, visible, observe, ...props }) {
  const [expanded, setExpanded] = useState(false);
  // undefined = never visited. Leave vote controls mounted once requested.
  const [near, setNear] = useState(undefined);
  // Only nearby results subscribe to the query. Keep their last marks and
  // source disclosures while offscreen, including during an exit animation.
  const [renderedTerms, setRenderedTerms] = useState(noTerms);
  if (visible && near) {
    const terms = use(SearchTerms);
    if (renderedTerms !== terms) setRenderedTerms(terms);
  }
  const ref = useCallback(node => observe(node, setNear), [observe]);
  return <article id={`e-${e.id}`} ref={ref} hidden={!visible}
    className={`card${near ? ' in-range' : ''}${expanded ? ' expanded' : ''}`}>
    <CardContent {...props} e={e} visited={near !== undefined} terms={renderedTerms}
      expanded={expanded} setExpanded={setExpanded} />
  </article>;
});

function switchView(list, compact) {
  const offset = navOffset();
  const cards = [...list.querySelectorAll('.card.in-range:not([hidden])')].filter(el => {
    const { top, bottom } = el.getBoundingClientRect();
    return bottom > offset + 48 && top < innerHeight;
  });
  const anchor = cards[0];
  const top = anchor?.getBoundingClientRect().top;
  document.documentElement.classList.toggle('compact', compact);
  if (!reducedMotion.matches) {
    for (const el of cards) {
      const more = el.querySelector('.card-expand');
      el.classList.add('switching-view');
      more.inert = !compact;
      more.nextElementSibling.inert = compact && !el.classList.contains('expanded');
    }
    for (const el of cards) {
      const more = el.querySelector('.card-expand');
      const panel = more.nextElementSibling;
      const transitions = [...more.getAnimations(), ...panel.getAnimations()];
      afterMotion(transitions, () => {
        if (more.inert === compact) return;
        el.classList.remove('switching-view');
        more.inert = panel.inert = false;
      });
    }
  }
  if (anchor) keepAnchor(anchor, compact && top < 0 && !anchor.classList.contains('expanded') ? offset : top);
}

function resultFrame(el) {
  const { top, bottom, height } = el.getBoundingClientRect();
  if (!height || bottom <= 0 || top >= innerHeight) return null;
  const style = getComputedStyle(el);
  return { height: `${height}px`, paddingBlock: style.paddingTop, opacity: +style.opacity };
}

// The snapshot lifecycle reads old geometry *before* React commits hidden
// attributes. Only cards intersecting the viewport need a transition.
class ResultMotion extends Component {
  animations = new Map();
  componentDidMount() {
    this.list = document.getElementById('list');
    document.documentElement.classList.toggle('compact', this.props.compact);
    reducedMotion.addEventListener('change', this.stop);
  }
  componentWillUnmount() {
    reducedMotion.removeEventListener('change', this.stop);
    this.stop();
  }
  stop = () => {
    for (const finish of this.animations.values()) finish();
  };
  getSnapshotBeforeUpdate(prev) {
    if (prev.matching === this.props.matching || reducedMotion.matches || this.list.hidden) return null;
    const before = new Map();
    // A leaving row can drop out of the observer range before its fade ends.
    const nearby = new Set(this.list.getElementsByClassName('in-range'));
    for (const el of this.animations.keys()) nearby.add(el);
    for (const el of nearby) {
      const frame = resultFrame(el);
      if (frame) before.set(el, frame);
    }
    this.stop();
    return before;
  }
  componentDidUpdate(prev, state, before) {
    if (prev.compact !== this.props.compact) switchView(this.list, this.props.compact);
    if (!before) return;
    const collapsed = { height: '0px', paddingBlock: '0px', opacity: 0 };
    const frames = new Map(), interrupted = new Set();
    for (const [el, from] of before) {
      if (el.hidden && !el.parentElement.hidden) frames.set(el, [from, collapsed]);
      if (from.opacity < 1) interrupted.add(el.id.slice(2));
    }
    // matchedIds preserves book order. Include interrupted fades as well as
    // new matches, without querying every descendant of the list.
    const entering = [];
    for (const id of this.props.matching) {
      if (!prev.matching.has(id) || interrupted.has(id)) entering.push(document.getElementById(`e-${id}`));
    }
    let lo = 0, hi = entering.length;
    while (lo < hi) {
      const mid = (lo + hi) >> 1;
      if (entering[mid].getBoundingClientRect().bottom <= 0) lo = mid + 1;
      else hi = mid;
    }
    for (let i = lo; i < entering.length; i++) {
      const el = entering[i], to = resultFrame(el);
      if (!to) break;
      frames.set(el, [before.get(el) || collapsed, to]);
    }
    if (!frames.size) return;
    this.list.classList.add('filtering');
    const easing = getComputedStyle(this.list).getPropertyValue('--ease') || 'ease';
    for (const [el, [from, to]] of frames) {
      el.inert = el.hidden;
      el.classList.add('filter-row');
      const fade = el.hidden ? { opacity: 0, offset: .85 } : { opacity: from.opacity, offset: .2 };
      const animation = el.animate([from, fade, to], { duration: 300, easing, fill: 'both' });
      const finish = () => {
        if (this.animations.get(el) !== finish) return;
        this.animations.delete(el);
        animation.cancel();
        el.classList.remove('filter-row');
        el.inert = false;
        if (!this.animations.size) this.list.classList.remove('filtering');
      };
      this.animations.set(el, finish);
      animation.onfinish = animation.oncancel = finish;
    }
  }
  render() { return this.props.children; }
}

export function Book({ sections, t, query, matching, compact, glossary, lang }) {
  const terms = useMemo(() => searchTerms(query), [query]);
  const observe = useMemo(() => {
    const callbacks = new WeakMap();
    const observer = new IntersectionObserver(entries => {
      for (const {target, isIntersecting} of entries) {
        if (isIntersecting || target.classList.contains('in-range')) callbacks.get(target)?.(isIntersecting);
      }
    }, { rootMargin: '600px 0px' });
    return (node, setNear) => {
      callbacks.set(node, setNear);
      observer.observe(node);
      return () => {
        observer.unobserve(node);
        callbacks.delete(node);
      };
    };
  }, []);
  return <SearchTerms value={terms}>
    <ResultMotion matching={matching} compact={compact}>
      {sections.map(s => <section className="sec-block" data-sec={s.n} id={`sec-${s.n}`}
        key={`${lang}-${s.n}`} hidden={!s.entries.some(e => matching.has(e.id))}>
        <div className="sec-h"><h2>{s.n}. {s.title}</h2></div>
        <p className="intro">{richText(s.intro)}</p>
        {s.entries.map(e => <Card key={e.id} e={e} t={t} glossary={glossary} observe={observe}
          visible={matching.has(e.id)} />)}
      </section>)}
    </ResultMotion>
  </SearchTerms>;
}
