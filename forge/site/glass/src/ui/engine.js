// Shared by the kit's synchronous engine imports and its lazy checkbox renderer.
// Only these math helpers and design tokens survive tree shaking, not createEngine.
export {
  BUD, DESIGN_HEIGHT, GLOW, GLOW_SMALL, GOOEY, MENU, MORPH, MORPH_GLOW, MORPH_GLOW_SMALL,
  PULL, QUICK, SPRINGS, TEMPO_CSS, clamp, cohesionSoftness, lerp, mixRgb, onGlassTempo,
  rgbCss, smooth, stepSpring, surfaceColorOf, tempoOf,
} from '../vendor/liquid-glass/engine';

// Toast notifications use gather={false}: never load the optional full-page ripple.
export { GATHER } from '../vendor/liquid-glass/glass-gather';
export const canGather = () => false;
export function gatherPage() {}
export function warmGather() {}

let graphics = null;
export let HANDED_ON = new WeakSet();
export let canRead = null;
const controls = new Set();

export function setRenderer(module) {
  if (graphics === module) return;
  graphics = module;
  HANDED_ON = module?.HANDED_ON ?? new WeakSet();
  canRead = module?.canRead ?? null;
  for (const refresh of controls) refresh();
}

export function getGlassEngine() {
  const engine = graphics?.getGlassEngine() ?? null;
  canRead = graphics?.canRead ?? null;
  return engine;
}

export function announceGlass(...parts) {
  graphics?.announceGlass(...parts);
}

// The kit registers a control just once. Follow the provider without replacing
// its button, label or hidden form input when graphics arrive or are turned off.
export function getGlassRuntime() {
  return { createView(canvas, spec, onGone) {
    let view, revision = 0;
    async function refresh() {
      const current = ++revision;
      view?.dispose();
      view = null;
      if (!graphics) return onGone(true);
      try {
        const runtime = await graphics.getGlassRuntime(spec());
        if (current !== revision) return;
        onGone(false);
        const next = await runtime.createView(canvas, spec, onGone);
        if (current === revision) view = next;
        else next.dispose();
      } catch (error) {
        if (current !== revision) return;
        console.warn('Using CSS checkbox:', error);
        onGone(true);
      }
    }
    controls.add(refresh);
    refresh();
    return {
      invalidate: () => view?.invalidate(),
      dispose() { revision++; controls.delete(refresh); view?.dispose(); },
    };
  } };
}
