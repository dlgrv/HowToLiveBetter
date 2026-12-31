import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { GlassCard } from '../vendor/liquid-glass/glass-card';
import { afterMotion } from './preferences.js';

export function useTooltip() {
  const [tip, setTip] = useState(null);
  const hoverTimer = useRef(null);
  const cancelHover = useCallback(() => {
    clearTimeout(hoverTimer.current);
    hoverTimer.current = null;
    window.removeEventListener('scroll', cancelHover, true);
    window.removeEventListener('resize', cancelHover);
  }, []);
  useEffect(() => cancelHover, [cancelHover]);
  const hideTip = useCallback(() => {
    cancelHover();
    setTip(null);
  }, [cancelHover]);
  function showTip(anchor, title, summary, { side = false, cx } = {}) {
    cancelHover();
    const next = { anchor, title, summary, cx, side };
    // Keyboard focus is immediate. Don't capture a backdrop for each row the pointer crosses.
    if (cx == null) return setTip(next);
    window.addEventListener('scroll', cancelHover, true);
    window.addEventListener('resize', cancelHover);
    hoverTimer.current = setTimeout(() => {
      cancelHover();
      if (anchor.isConnected) setTip(next);
    }, 120);
  }
  return { tip, showTip, hideTip };
}

function placeTip(pop, { anchor, side, cx }) {
  const r = anchor.getBoundingClientRect();
  const html = document.documentElement;
  const vw = html.clientWidth, vh = html.clientHeight;
  const clamp = (n, min, max) => Math.max(min, Math.min(n, max));
  // Measure the CSS-capped box, not the animated transform or the glass shadow.
  pop.style.width = `${Math.min(360, vw - 24)}px`;
  const width = pop.offsetWidth, height = pop.offsetHeight;
  const right = cx == null ? r.right - 6 : cx + 14;
  const left = cx == null ? r.left + 6 : cx - 14;
  const flip = right + width > vw - 12 && left > vw - right;
  const above = r.bottom + height + 16 > vh && r.top > vh - r.bottom;
  const center = r.left + r.width / 2;
  const x = clamp(side ? (flip ? left - width : right) : center - width / 2, 12, vw - width - 12);
  const y = clamp(side ? r.top : above ? r.top - height - 8 : r.bottom + 8, 8, vh - height - 8);
  const originX = side ? (flip ? width : 0) : clamp(center - x, 0, width);
  const originY = side ? clamp(r.top + r.height / 2 - y, 0, height) : above ? height : 0;
  pop.style.left = `${x + scrollX}px`;
  pop.style.top = `${y + scrollY}px`;
  pop.style.transformOrigin = `${originX}px ${originY}px`;
}

export function Tooltip({ id, tip, onDismiss }) {
  const ref = useRef(null);
  const [shown, setShown] = useState(tip);
  // Release the description and listeners immediately, the glass after its exit.
  useLayoutEffect(() => {
    if (tip) return setShown(tip);
    const exit = ref.current?.getAnimations().find(a => a.animationName === 'tip-out');
    return afterMotion(exit ? [exit] : [], () => setShown(null));
  }, [tip]);
  useLayoutEffect(() => {
    if (!tip) return;
    const pop = ref.current;
    const { anchor } = tip;
    placeTip(pop, tip);
    // Two terms can share a lens and dimensions but sit over different text.
    pop.dispatchEvent(new Event('glass-measure'));
    const previous = anchor.getAttribute('aria-describedby');
    anchor.setAttribute('aria-describedby', previous ? `${previous} ${id}` : id);
    function outside(e) {
      if (!pop.contains(e.target) && !anchor.contains(e.target)) onDismiss();
    }
    // Focusing a term can scroll it into view before Enter, but deliver the
    // scroll event after positioning. Only dismiss if the page actually moved.
    const x = scrollX, y = scrollY;
    function scroll(e) {
      if (e.target === document && x === scrollX && y === scrollY) return;
      if (!e.composedPath().includes(pop)) onDismiss();
    }
    document.addEventListener('click', outside, true);
    document.addEventListener('focusin', outside, true);
    window.addEventListener('scroll', scroll, true);
    window.addEventListener('resize', onDismiss);
    return () => {
      if (previous == null) anchor.removeAttribute('aria-describedby');
      else anchor.setAttribute('aria-describedby', previous);
      document.removeEventListener('click', outside, true);
      document.removeEventListener('focusin', outside, true);
      window.removeEventListener('scroll', scroll, true);
      window.removeEventListener('resize', onDismiss);
    };
  }, [id, tip, onDismiss]);
  const content = tip || shown;
  if (!content) return null;
  // A non-interactive description must not turn its link or abbreviation into a popover button.
  return <GlassCard ref={ref} className={content.side ? 'pop sec-tip' : 'pop'} id={id} role="tooltip" inert={!tip}
    data-glass-skip="" onAnimationEnd={e => e.currentTarget.dispatchEvent(new Event('glass-measure'))}>
    <div className="pop-text"><b>{content.title}</b><span>{content.summary}</span></div>
  </GlassCard>;
}
