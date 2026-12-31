import { useContext } from 'react';
import { GlassButton } from '../vendor/liquid-glass/glass-button';
import { GlassCard } from '../vendor/liquid-glass/glass-card';
import { GlassSelect } from '../vendor/liquid-glass/glass-select';
import { Checkbox as GlassCheckbox } from '../vendor/liquid-glass/controls/Checkbox';
import { GraphicsContext } from './Glass.jsx';

export function Panel({ active, ...props }) {
  const graphics = useContext(GraphicsContext);
  return <GraphicsContext value={active && graphics}>
    <GlassCard {...props} />
  </GraphicsContext>;
}

export function Button({ glass, ...props }) {
  return glass ? <GlassButton {...props} /> : <button type="button" {...props} />;
}

export function ActionButton({ primary = false, className = '', ...props }) {
  return <GlassButton {...props} className={`ui-action ${className}`.trimEnd()}
    data-primary={primary ? '' : undefined} material={primary ? 'tinted' : 'clear'} />;
}

export function IconButton({ label, className = '', ...props }) {
  return <Button title={label} aria-label={label} {...props} className={`icon-btn ${className}`.trimEnd()} />;
}

export function CompactSelect({ id, ...props }) {
  return <div id={id} className="compact-select">
    <GlassSelect tempo="quick" {...props} />
  </div>;
}

// The kit pairs its own control ID with the label and mirrors state to a native input.
export function Checkbox({ id, name = id, label, 'data-v': value, ...props }) {
  return <div className="toggle" id={id} data-v={value}>
    <GlassCheckbox size="sm" name={name} label={label} {...props} />
  </div>;
}
