import { useCallback, useLayoutEffect, useState } from 'react';
import { afterMotion, reducedMotion } from './ui/index.js';

// Resume reading position (sessionStorage). Twin of forge/site/reading_pos.py.
export function navOffset() {
  const height = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--nav-h'));
  return (Number.isFinite(height) ? height : 56) + 24;
}

// Visible DOM nodes in reading order. Don't measure the whole book on scroll.
function lastAtTop(items, limit) {
  let lo = 0, hi = items.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (items[mid].getBoundingClientRect().top <= limit) lo = mid + 1;
    else hi = mid;
  }
  return items[lo - 1];
}

function visible(el) {
  return el?.isConnected && !el.closest('[hidden]');
}

// A jump and a compact-view change both need to survive content-visibility
// estimates settling. Only the most recent jump may correct the viewport,
// and any intervening manual scroll wins immediately.
let cancelAnchor;
export function keepAnchor(el, target) {
  cancelAnchor?.();
  if (!visible(el)) return;
  let y = scrollY, frame;
  function align() {
    if (scrollY !== y || !visible(el)) return cancel();
    if (target == null) el.scrollIntoView();
    else scrollBy(0, el.getBoundingClientRect().top - target);
    y = scrollY;
  }
  const observer = new ResizeObserver(align);
  function cancel() {
    observer.disconnect();
    cancelAnimationFrame(frame);
    cancelAnchor = null;
  }
  cancelAnchor = cancel;
  align();
  observer.observe(document.getElementById('list'));
  frame = requestAnimationFrame(() => {
    frame = requestAnimationFrame(() => {
      observer.disconnect();
      align();
      if (cancelAnchor === cancel) frame = requestAnimationFrame(cancel);
    });
  });
}

function scrollToEl(el) {
  keepAnchor(el);
}

function followHash() {
  const el = document.getElementById(location.hash.slice(1));
  if (!visible(el)) return false;
  scrollToEl(el);
  if (el.matches('.card') && !reducedMotion.matches) {
    const heading = el.querySelector('.card-h');
    heading.classList.add('linked');
    const effects = heading.getAnimations({ subtree: true });
    afterMotion(effects, () => heading.classList.remove('linked'));
  }
  return true;
}

function useChapterMarker(currentSection, loaded) {
  useLayoutEffect(() => {
    const rail = document.getElementById('f-sec');
    if (!loaded || !rail) return;
    function highlight() {
      const link = rail.querySelector(':focus-visible') || rail.querySelector('.spy-on') || rail.firstElementChild;
      if (!link) return;
      const { offsetTop, offsetHeight } = link;
      rail.style.setProperty('--chapter-y', `${offsetTop}px`);
      rail.style.setProperty('--chapter-scale', offsetHeight / 40);
    }
    const observer = new ResizeObserver(highlight);
    observer.observe(rail);
    highlight();
    rail.addEventListener('focusin', highlight);
    rail.addEventListener('focusout', highlight);
    return () => {
      observer.disconnect();
      rail.removeEventListener('focusin', highlight);
      rail.removeEventListener('focusout', highlight);
    };
  }, [currentSection, loaded]);
}

export function usePosition({ sections, matching, lang, state, compact, waiting, partial }) {
  const [currentSection, setCurrentSection] = useState('');
  const loaded = sections.length > 0 && !waiting;
  const key = `htlb-pos:${lang}`;
  const selfcheck = state.mode === 'selfcheck';

  const toTop = useCallback(() => {
    cancelAnchor?.();
    try { sessionStorage.removeItem(key); } catch {}
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
    const reduce = reducedMotion.matches;
    scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
  }, [key]);

  useLayoutEffect(() => {
    const previous = history.scrollRestoration;
    history.scrollRestoration = 'manual';
    return () => { history.scrollRestoration = previous; };
  }, []);

  // Restore only when the book arrives, not on subsequent filter changes.
  useLayoutEffect(() => {
    if (!loaded) return;
    function navigate() {
      if (followHash()) return true;
      if (!partial || !/^#(?:sec-\d+|e-\d+-\d+)$/.test(location.hash)) return false;
      // A missing bookmark should reveal the warning, not an unrelated saved card.
      scrollToEl(document.getElementById('status'));
      return true;
    }
    if (!navigate()) {
      try {
        const id = sessionStorage.getItem(key);
        if (id) scrollToEl(document.getElementById(id));
      } catch {}
    }
    window.addEventListener('hashchange', navigate);
    return () => {
      cancelAnchor?.();
      window.removeEventListener('hashchange', navigate);
    };
  }, [loaded, key, partial]);

  useLayoutEffect(() => {
    if (!loaded || selfcheck) return;
    const cards = [], blocks = [];
    for (const section of sections) {
      const before = cards.length;
      for (const entry of section.entries) {
        if (matching.has(entry.id)) cards.push(document.getElementById(`e-${entry.id}`));
      }
      if (before !== cards.length) blocks.push(document.getElementById(`sec-${section.n}`));
    }
    const mobile = matchMedia('(max-width:1099px)');
    const root = document.documentElement;
    let lastY = scrollY, frame;
    function spy(offset) {
      // The rail previews the chapter 120px below the nav, while a reading
      // position tracks the last card reaching the nav's 24px gutter.
      const block = lastAtTop(blocks, offset + (120 - 24));
      setCurrentSection(block?.id.slice(4) || '');
    }
    function update() {
      frame = null;
      const offset = navOffset();
      spy(offset);
      const y = scrollY;
      const card = y < 12 ? null : lastAtTop(cards, offset);
      try {
        if (!card) sessionStorage.removeItem(key);
        else if (sessionStorage.getItem(key) !== card.id) sessionStorage.setItem(key, card.id);
      } catch {}
      if (!mobile.matches || reducedMotion.matches || cancelAnchor || y < 12 || document.querySelector('#sidebar.open')) {
        root.classList.remove('nav-hidden');
      } else if (Math.abs(y - lastY) > 6) {
        root.classList.toggle('nav-hidden', y > lastY);
      }
      lastY = y;
    }
    function schedule() {
      if (frame == null) frame = requestAnimationFrame(update);
    }
    spy(navOffset());
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    reducedMotion.addEventListener('change', schedule);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('scroll', schedule);
      window.removeEventListener('resize', schedule);
      reducedMotion.removeEventListener('change', schedule);
    };
  }, [loaded, sections, matching, selfcheck, key, compact]);

  useChapterMarker(currentSection, loaded);
  return { toTop, scrollToEl, currentSection };
}
