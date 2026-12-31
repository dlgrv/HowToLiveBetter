import { memo } from 'react';
import { Button, Checkbox, CompactSelect, Icon } from './ui/index.js';
import { fileCountPhrase, plainClick } from './model.js';

const skeletonWidths = [42, 88, 62, 74, 55, 70, 48, 81, 66, 58, 76, 44, 69, 83, 51, 72, 60,
  77, 53, 64, 79, 47, 71, 56, 85, 50, 68, 73, 59, 80, 46, 65, 78, 54];

function tipClamp(text, max) {
  const intro = String(text || '').trim();
  if (intro.length <= max) return intro;
  const cut = intro.slice(0, max);
  const space = cut.lastIndexOf(' ');
  return (space > max - 40 ? cut.slice(0, space) : cut).trimEnd() + '…';
}

function showSecTip(btn, section, showTip, cx) {
  if (!section.intro || !matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  showTip(btn, `${section.n}. ${section.title}`, tipClamp(section.intro, 220), { side: true, cx });
}

function Chapters({ sections, state, t, lang, currentSection, onNavigate, showTip, hideTip,
  loading, entering }) {
  const loaded = sections.length > 0 && !!sections[0].entries;
  return <div className="group load-slot">
    {(loading || entering) && <div className={entering ? 'skel-nav skel-exit' : 'skel-nav'} id="skel-nav" aria-hidden="true">
      {skeletonWidths.map((width, i) => <div className="skel-nav-row" key={i}>
        <i className="skel-bar" style={{ width: `${width}%` }} />
        <i className="skel-bar skel-bar-sm" style={{ width: '1.4rem' }} />
      </div>)}
    </div>}
    <nav className={entering ? 'sec-links book-enter' : 'sec-links'} id="f-sec" data-dim="sec"
      aria-label={t.sections} aria-busy={loading || undefined}>
      {loaded && <Button className="sec-link all" data-v="" aria-pressed={!state.sec.size}
        onClick={() => onNavigate('')}>
        <span>{t.allSections}</span><i>{sections.reduce((n, s) => n + s.entries.length, 0)}</i>
      </Button>}
      {sections.map(s => <a key={s.n} className={currentSection === s.n ? 'sec-link spy-on' : 'sec-link'}
        aria-current={currentSection === s.n ? 'location' : undefined} data-v={s.n}
        href={s.href || `/${lang}/#sec-${s.n}`}
        onClick={e => {
          if (!plainClick(e) || !document.getElementById(`sec-${s.n}`)) return;
          e.preventDefault();
          onNavigate(s.n);
        }}
        onPointerEnter={e => showSecTip(e.currentTarget, s, showTip, e.clientX)}
        onFocus={e => showSecTip(e.currentTarget, s, showTip)}
        onPointerLeave={hideTip} onBlur={hideTip}>
        <span className="sec-no">{s.n}.</span> <span>{s.title}</span>{s.entries && <i>{s.entries.length}</i>}
      </a>)}
    </nav>
  </div>;
}

function chipGroups(t) {
  return {
    ratio: [['极高', t.ratio['极高']], ['高', t.ratio['高']], ['一般', t.ratio['一般']]],
    lens: [['死亡率', t.lens['死亡率']], ['金钱', t.lens['金钱']], ['时间', t.lens['时间']], ['自由', t.lens['自由']]],
    grade: [['A', t.gradeA], ['B', t.gradeB], ['C', t.gradeC]],
    money: [['0', t.money0], ['少', t.moneyL], ['多', t.moneyM]],
    time: [['少', t.timeL], ['中', t.timeM], ['多', t.timeH2]],
    will: [['否', t.willN], ['些', t.willS], ['是', t.willB]],
    upd: [['added', t.updAdded], ['changed', t.updChanged]],
    sit: [['free', t.sitFree], ['d30', t.sitD30], ['35', t.sit35], ['60', t.sit60]],
  };
}

const periods = ['7', '30', '90'].map(value => ({ value, label: value }));

const GroupTitle = memo(function GroupTitle({ dim, t, days, setState }) {
  if (dim === 'upd') return <div className="gt">
    <span id="upd-h">{t.updH}</span>{' '}
    <CompactSelect id="upd-days" label={t.updDaysAria} options={periods} value={String(days)}
      onValueChange={value => {
        if (value != null) setState(prev => ({ ...prev, days: Number(value) }));
      }} />
    <small id="upd-s">{t.updS}</small>
  </div>;
  if (dim === 'sit') return <div className="gt">
    <span id="sit-h">{t.sitH}</span> <small id="sit-s">{t.sitS}</small>
  </div>;
  const hint = { ratio: t.ratioS, lens: t.lensS, grade: t.gradeS }[dim];
  return <div className="gt">{t[dim + 'H']}{hint && <> <small>{hint}</small></>}</div>;
});

// The glass checkbox invalidates its canvas on every render, even for an unchanged value.
const Filter = memo(function Filter({ dim, value, label, checked, setState, toTop }) {
  const id = value == null ? `f-${dim}` : `f-${dim}-${value}`;
  function change(next) {
    setState(prev => {
      if (value == null) return { ...prev, [dim]: next };
      const selected = new Set(prev[dim]);
      if (next) selected.add(value);
      else selected.delete(value);
      return { ...prev, [dim]: selected };
    });
    toTop();
  }
  return <Checkbox id={id} data-v={value} label={label} checked={checked} onChange={change} />;
});

export function Sidebar(props) {
  const { sections, state, setState, t, reset, toTop, onSelfCheck, fileCount = sections.length } = props;
  return <div className="side-scroll">
    <a className="title side-title" href="./" onClick={e => {
      if (!plainClick(e)) return;
      e.preventDefault();
      toTop();
    }}>
      <Icon name="logo" />
      <span>{t.title}</span>
    </a>
    <Chapters {...props} />
    {Object.entries(chipGroups(t)).map(([dim, choices]) => <div className="group" key={dim}>
      <GroupTitle dim={dim} t={t} days={state.days} setState={setState} />
      <div role="group" aria-label={t[dim + 'H']} data-dim={dim}>
        {choices.map(([value, label]) => <Filter key={value} checked={state[dim].has(value)}
          {...{ dim, value, label, setState, toTop }} />)}
      </div>
    </div>)}
    <div className="group">
      <Filter dim="dispute" label={t.fDispute} checked={state.dispute} {...{ setState, toTop }} />
      <Filter dim="todo" label={t.fTodo} checked={state.todo} {...{ setState, toTop }} />
      <Button className="reset" id="selfcheck-btn" onClick={onSelfCheck}>{t.scStart}</Button>
      <Button className="reset" id="reset" onClick={reset}>{t.resetF}</Button>
    </div>
    <div className="hint">
      <p>{t.hint1}</p>
      <p>{t.hint2}</p>
      <p dangerouslySetInnerHTML={{ __html: t.hint3.replace('{n}', fileCountPhrase(fileCount)) }} />
    </div>
  </div>;
}
