import { createContext, useContext, useEffect, useState } from 'react';
import { GlassLayer, followGlass } from '../vendor/liquid-glass/glass-layer';
import { setRenderer } from './engine.js';
import { reducedMotion } from './preferences.js';

export const GraphicsContext = createContext(false);

const preference = `${reducedMotion.media}, (prefers-reduced-transparency: reduce), (forced-colors: active)`;

// Software WebGL can block a search for seconds while compiling a new shader.
// Ask the browser before downloading the engine, then release the probe context.
function canAccelerate() {
  const canvas = document.createElement('canvas');
  const gl = canvas.getContext('webgl2', { failIfMajorPerformanceCaveat: true });
  if (!gl) return false;
  gl.getExtension('WEBGL_lose_context')?.loseContext();
  return true;
}

// The toolbar shares one glass surface. Light the individual control, not that
// surface, and listen for movement only while the mouse is over the control.
function buttonLight() {
  // Track the host while WebGL loads. CSS only paints the glint once the lens is ready.
  const selector = ':is(button,a)[data-glass-host], .nav-r .icon-btn';
  let button;
  function move(event) {
    if (event.pointerType !== 'mouse' || event.buttons) return;
    const { left, top, width, height } = button.getBoundingClientRect();
    if (!width || !height) return;
    const x = (event.clientX - left) / width;
    const y = (event.clientY - top) / height;
    button.style.setProperty('--glint-at', `${x * 100}% ${y * 100}%`);
  }
  function leave() {
    if (!button) return;
    button.removeEventListener('pointermove', move);
    button.removeEventListener('pointerleave', leave);
    button.removeEventListener('pointercancel', leave);
    button.removeAttribute('data-glint');
    button = null;
  }
  function light(next, event) {
    if (!next || next === button || next.matches(':disabled, [aria-disabled=true]')) return;
    leave();
    button = next;
    if (event) move(event);
    button.setAttribute('data-glint', '');
    button.addEventListener('pointermove', move);
    button.addEventListener('pointerleave', leave);
    button.addEventListener('pointercancel', leave);
  }
  function enter(event) {
    if (event.pointerType !== 'mouse' || event.buttons) return;
    light(event.target.closest(selector), event);
  }
  // A stationary pointer does not fire pointerover on focus or renderer changes.
  function resume() {
    if (document.hasFocus() && matchMedia('(any-hover: hover)').matches) {
      light(document.querySelector(`:is(${selector}):hover:not(:active)`));
    }
  }
  resume();
  document.addEventListener('pointerover', enter);
  document.addEventListener('pointerup', enter, true);
  window.addEventListener('focus', resume);
  window.addEventListener('blur', leave);
  return () => {
    leave();
    document.removeEventListener('pointerover', enter);
    document.removeEventListener('pointerup', enter, true);
    window.removeEventListener('focus', resume);
    window.removeEventListener('blur', leave);
  };
}

// The graphics chunk is not required to read,
// search, vote or sign in. Don't request it at all in fallback modes.
export function GlassProvider({ children }) {
  const [graphics, setGraphics] = useState(false);
  useEffect(() => {
    if (!window.WebGL2RenderingContext) return;
    const fallback = matchMedia(preference);
    let disposed = false, accelerated, stopLight;
    const blocked = () => fallback.matches || navigator.connection?.saveData;
    function activate(module) {
      if (!module) {
        stopLight?.();
        stopLight = null;
      }
      setRenderer(module);
      setGraphics(!!module);
    }
    async function update() {
      if (blocked()) return activate(null);
      try {
        accelerated ??= canAccelerate();
        if (!accelerated) return;
        stopLight ??= buttonLight();
        const module = await import('./glass-layer.jsx');
        if (!disposed && !blocked()) activate(module.getGlassEngine() ? module : null);
      } catch (error) {
        if (!disposed) activate(null);
        console.warn('Using CSS controls:', error);
      }
    }
    fallback.addEventListener('change', update);
    navigator.connection?.addEventListener?.('change', update);
    update();
    return () => {
      disposed = true;
      fallback.removeEventListener('change', update);
      navigator.connection?.removeEventListener?.('change', update);
      stopLight?.();
      setRenderer(null);
    };
  }, []);

  useEffect(() => {
    if (!graphics) return;
    function followSearch(event) {
      if ((event.propertyName === 'width' || event.propertyName === 'translate') &&
          event.target.matches('.search, .search-lens')) {
        followGlass(event.target);
      }
    }
    document.addEventListener('transitionrun', followSearch);
    // Refresh once the body has reached its final theme colour.
    function themeEnd(event) {
      if (event.target !== document.body || event.propertyName !== 'background-color') return;
      for (const host of document.querySelectorAll('[data-glass-host]')) {
        host.dispatchEvent(new Event('glass-measure'));
      }
    }
    document.body.addEventListener('transitionend', themeEnd);
    return () => {
      document.removeEventListener('transitionrun', followSearch);
      document.body.removeEventListener('transitionend', themeEnd);
    };
  }, [graphics]);
  return <GraphicsContext value={graphics}>{children}</GraphicsContext>;
}

export function Glass({ bar, ...props }) {
  if (!useContext(GraphicsContext)) return null;
  return bar
    ? <GlassLayer except=".nav" blur={7} tint={0.56} pull={false} swell={false} flash={0.7} {...props} />
    : <GlassLayer surface="hybrid" {...props} />;
}
