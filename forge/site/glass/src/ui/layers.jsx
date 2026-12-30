// The kit mounts its canvases once. Subscribe at the layer boundary so that
// switching renderers never replaces the focused input, button or menu.
import { createContext, useContext, useMemo } from 'react';
import { GlassLayer as Layer, GlassStyles } from '../vendor/liquid-glass/glass-layer';
import { useGlassPopup as usePopup } from '../vendor/liquid-glass/glass-popup';
import { GraphicsContext } from './Glass.jsx';

export * from '../vendor/liquid-glass/glass-layer';
export * from '../vendor/liquid-glass/glass-popup';

export function GlassLayer(props) {
  return useContext(GraphicsContext) ? <Layer {...props} /> : <GlassStyles />;
}

export const PopupOpening = createContext(null);

export function useGlassPopup(options) {
  const enabled = useContext(GraphicsContext);
  const opening = useContext(PopupOpening);
  // The kit remembers its first draw even after detaching the canvas. Use a
  // distinct (unrendered) opening in CSS mode to reset that state on reattach
  // without remounting the trigger, an open menu or the focused item.
  const mode = opening ?? options?.opening ?? 'stretch';
  const fallback = mode === 'stretch' ? 'morph' : 'stretch';
  const popup = usePopup({ ...options, opening: enabled ? mode : fallback });
  // Clear the fallback flag if the menu was already open when WebGL arrived.
  return useMemo(() => ({
    ...popup,
    setPanel(canvas, ...rest) {
      if (enabled) canvas?.parentElement?.removeAttribute('data-glass-off');
      return popup.setPanel(canvas, ...rest);
    },
  }), [popup, enabled]);
}
