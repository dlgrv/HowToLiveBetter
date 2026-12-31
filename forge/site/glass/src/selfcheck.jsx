import { useEffect, useMemo, useReducer } from 'react';
import { ActionButton, Button } from './ui/index.js';
import { scReducer, scScore, scTop } from './selfcheck-model.mjs';

const SC_KEY = 'htlb-sc';

function loadLocal() {
  try {
    const stored = JSON.parse(localStorage.getItem(SC_KEY));
    if (stored && typeof stored === 'object' && !Array.isArray(stored)) {
      const answers = Object.entries(stored).filter(([, value]) => value === 0 || value === 1);
      return { answers: Object.fromEntries(answers) };
    }
  } catch {}
  return { answers: {} };
}

function useAnswers() {
  const [{ answers, edited }, dispatch] = useReducer(scReducer, null, loadLocal);
  useEffect(() => {
    const sync = window.HTLBInteractive?.selfcheck;
    if (!sync) return;
    let active = true;
    sync.load().then(remote => {
      if (active && remote) dispatch({ type: 'load', answers: remote });
    }).catch(() => {});
    return () => { active = false; };
  }, []);
  useEffect(() => {
    try { localStorage.setItem(SC_KEY, JSON.stringify(answers)); } catch {}
    if (edited) window.HTLBInteractive?.selfcheck?.save(answers);
  }, [answers, edited]);
  return [answers, dispatch];
}

function Results({ entries, answers, sectionLabel, t, onExit, onRestart }) {
  return (
    <div className="sc-res" id="sc-res">
      <h3 id="sc-res-h">{t.scResultsH}</h3>
      <div id="sc-res-list">
        {scScore(entries, answers).map(({ sec, yes, total }) => (
          <div className="sc-row" key={sec}>
            <span className="sc-lbl">{sectionLabel(sec)}</span>
            <span className="sc-bar"><i style={{ width: `${Math.round(100 * yes / total)}%` }} /></span>
            <span className="sc-num">{yes} {t.scOf} {total}</span>
          </div>
        ))}
      </div>
      <h4 id="sc-top-h">{t.scTopH}</h4>
      <div id="sc-top-list">
        {scTop(entries, answers).map(entry => (
          <Button key={entry.id} className="sc-top" onClick={() => onExit(entry)}>
            <span>{entry.title}</span>
            <small>{entry.id} · {t.ratio[entry.ratio]} · {t.moneyL2[entry.money]}</small>
          </Button>
        ))}
      </div>
      <Button className="reset" id="sc-restart" onClick={onRestart}>{t.scRestart}</Button>
    </div>
  );
}

export function SelfCheck({ sections, t, lang, onExit }) {
  const entries = useMemo(() => sections.flatMap(section => section.entries), [sections]);
  const [answers, dispatch] = useAnswers();
  const index = entries.findIndex(entry => answers[entry.id] === undefined);
  const current = entries[index];
  function sectionLabel(n) {
    const section = sections.find(section => section.n === n);
    return section ? `${n}. ${section.title}` : n;
  }
  function answer(value) {
    dispatch({ type: 'answer', id: current.id, value });
  }
  function undo() {
    if (index > 0) dispatch({ type: 'answer', id: entries[index - 1].id, value: undefined });
  }

  return (
    <section className="sc" id="sc" lang={lang}>
      <div className="sc-head">
        <span id="sc-count" aria-live="polite">{current ? index + 1 : entries.length} / {entries.length}</span>
        <Button className="sc-exit" id="sc-exit" onClick={() => onExit()}>{t.scExit}</Button>
      </div>
      {current ? (
        <div className="sc-q" id="sc-q">
          <p className="sc-sec" id="sc-sec">{sectionLabel(current.sec)}</p>
          <h3 id="sc-title">{current.title}</h3>
          <p className="sc-meta" id="sc-meta">
            {[t.moneyL2[current.money], t.timeL2[current.time], t.willL2[current.will]].filter(Boolean).join(' · ')}
          </p>
          <div className="sc-btns">
            <ActionButton id="sc-yes" primary onClick={() => answer(1)}>{t.scYes}</ActionButton>
            <ActionButton id="sc-no" onClick={() => answer(0)}>{t.scNo}</ActionButton>
            <Button id="sc-back" onClick={undo} disabled={index === 0}>{t.scBack}</Button>
          </div>
          <p className="sc-note" id="sc-note">{t.scNote}</p>
        </div>
      ) : (
        <Results entries={entries} answers={answers} sectionLabel={sectionLabel} t={t} onExit={onExit}
                 onRestart={() => dispatch({ type: 'restart' })} />
      )}
    </section>
  );
}
