import { GlassButton } from '../vendor/liquid-glass/glass-button';
import { GlassSelect } from '../vendor/liquid-glass/glass-select';
import { Checkbox as GlassCheckbox } from '../vendor/liquid-glass/controls/Checkbox';
import { Glass } from './Glass.jsx';

// A shared lens for the whole toolbar or sidebar, not one per list item.
export function Surface({ as: Host = 'div', glass, children, ...props }) {
  return <Host {...props} data-glass-host="">
    {glass && <Glass {...glass} />}
    {children}
  </Host>;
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
