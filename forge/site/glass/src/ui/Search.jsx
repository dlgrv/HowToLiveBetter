import { useState } from 'react';
import { GlassInput } from '../vendor/liquid-glass/glass-input';
import { Icon } from './Icon.jsx';
import { phone, useMedia } from './preferences.js';

// Results live on the page, not in GlassSearch's command palette. GlassInput
// uses the same field material and accepts a controlled query from the URL.
export function Search({ value, ...props }) {
  const small = useMedia(phone);
  const [focused, setFocused] = useState(false);
  // A collapsed phone lens can be narrower than the clear droplet itself.
  // On Safari a mouse press on the button would blur and unmount it before click.
  return <div className="search" onFocus={() => setFocused(true)}
    onMouseDown={e => { if (small && e.target.closest('button')) e.preventDefault(); }}
    onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setFocused(false); }}>
    <GlassInput {...props} type="search" autoComplete="off" aria-keyshortcuts="/"
      className="search-lens w-full" start={<Icon name="search" />} value={value}
      end={!small && !value && <kbd aria-hidden="true"><Icon name="slash" /></kbd>}
      clearable={!small || focused} shake={false} />
  </div>;
}
