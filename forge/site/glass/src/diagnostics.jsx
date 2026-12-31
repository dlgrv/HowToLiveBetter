import { useEffect, useLayoutEffect, useState } from 'react';

// Opt-in diagnostics: observe the real commits, not a second rendering of the list.
export function Diagnostics({ book, matching, started }) {
  const [rows, setRows] = useState([]);
  function log(label, ms) {
    const line = `${ms >= 16 ? '⚠' : '·'} ${ms.toFixed(1)} ms  ${label}`;
    setRows(previous => [line, ...previous.slice(0, 59)]);
  }
  useLayoutEffect(() => {
    if (!book.glossary) return;
    log(`parse · ${book.fileCount} files · ${book.glossary.rows.length} terms`, book.parseMs);
    // Unlike LCP of the introduction, includes fetching chapters and committing the book.
    if (document.querySelector('#list .card')) log('first card · navigation to DOM', performance.now());
  }, [book.glossary]);
  useLayoutEffect(() => {
    if (book.glossary) log(`render · ${matching.size} matches · ${document.getElementsByTagName('*').length} nodes`, performance.now() - started);
  }, [matching]);
  useEffect(() => {
    let observer;
    if (window.PerformanceObserver?.supportedEntryTypes?.includes('longtask')) {
      observer = new PerformanceObserver(list => {
        for (const entry of list.getEntries()) log('long task', entry.duration);
      });
      observer.observe({ type: 'longtask' });
    }
    function toggle(event) {
      if (!event.target.matches('details')) return;
      const start = performance.now();
      void document.documentElement.scrollHeight;
      log(event.target.open ? 'open · layout' : 'close · layout', performance.now() - start);
    }
    let frame, last, since = performance.now(), worst = 0;
    function tick(now) {
      if (last) worst = Math.max(worst, now - last);
      last = now;
      if (now - since >= 1000) {
        if (worst > 32) log('slow frame', worst);
        since = now;
        worst = 0;
      }
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
    document.addEventListener('toggle', toggle, true);
    return () => {
      cancelAnimationFrame(frame);
      observer?.disconnect();
      document.removeEventListener('toggle', toggle, true);
    };
  }, []);
  return <pre id="perf" dir="ltr" style={{ position: 'fixed', right: 10, bottom: 10, zIndex: 99,
    width: 'min(340px, 90vw)', maxHeight: '40vh', overflow: 'auto', background: '#000d', color: '#8fe',
    font: '12px/1.5 ui-monospace, monospace', padding: 8, borderRadius: 8, whiteSpace: 'pre-wrap' }}>
    {rows.join('\n')}
  </pre>;
}
