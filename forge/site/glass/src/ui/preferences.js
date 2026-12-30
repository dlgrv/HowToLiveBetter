import { useEffect, useLayoutEffect, useState } from 'react';
import { createColorScheme, createLocalStorage } from '@ui-sdk/core';
import { usePreference } from '@ui-sdk/react/preferences';

const theme = createColorScheme({ storage: createLocalStorage('theme') });

export function useTheme() {
  const { value, resolved } = usePreference(theme);
  // Keep the pre-paint palette and Liquid Glass in sync, including OS changes.
  useLayoutEffect(() => {
    const root = document.documentElement;
    root.dataset.preference = value;
    root.classList.toggle('dark', resolved === 'dark');
  }, [value, resolved]);
  return [value, theme.set];
}

export const phone = matchMedia('(max-width:560px)');
export const desktop = matchMedia('(min-width:1100px)');
export const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

export function useMedia(query) {
  const [matches, setMatches] = useState(query.matches);
  useEffect(() => {
    const update = () => setMatches(query.matches);
    query.addEventListener('change', update);
    update();
    return () => query.removeEventListener('change', update);
  }, [query]);
  return matches;
}

export function savePreference(key, value) {
  try { localStorage.setItem(key, value); } catch { /* Preferences are optional. */ }
}

// Return a layout-effect cleanup so reversing an exit cannot unmount a reopened
// control. No animation (including reduced motion) means no waiting frame.
export function afterMotion(animations, finish, timeout) {
  if (!animations.length) {
    finish();
    return;
  }
  let done = false;
  const timer = timeout && setTimeout(complete, timeout);
  function complete() {
    if (done) return;
    cancel();
    finish();
  }
  function cancel() {
    done = true;
    clearTimeout(timer);
  }
  Promise.allSettled(animations.map(a => a.finished)).then(complete);
  return cancel;
}
