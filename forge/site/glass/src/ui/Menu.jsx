import { useCallback, useState } from 'react';
import {
  GlassDropdownMenu, GlassDropdownMenuContent, GlassDropdownMenuItem, GlassDropdownMenuTrigger,
} from '../vendor/liquid-glass/glass-dropdown-menu';
import { GlassPopover, GlassPopoverContent, GlassPopoverTrigger } from '../vendor/liquid-glass/glass-popover';
import { GlassButtonGroupItem } from '../vendor/liquid-glass/glass-button-group';
import { Icon } from './Icon.jsx';
import { PopupOpening } from './layers.jsx';

// The toolbar's search shortcut can dismiss any open popup.
export function useMenus() {
  const [active, setActive] = useState(null);
  const close = useCallback(() => setActive(null), []);
  return { active, setActive, close };
}

// Commands and choices use menus. Language links use a popover for native Tab navigation.
export function Menu({ menus, id, label, title = label, trigger, actions, panelClass, listProps, children, ...props }) {
  const Root = actions ? GlassDropdownMenu : GlassPopover;
  const Trigger = actions ? GlassDropdownMenuTrigger : GlassPopoverTrigger;
  const Content = actions ? GlassDropdownMenuContent : GlassPopoverContent;
  // Both panels sit below the toolbar. Stretch from the button rather than
  // morphing it into the panel, which would hide the current language.
  return <PopupOpening value="stretch">
    <div {...props} id={id}>
      <Root modal={false} tempo="quick" from="top" open={menus.active === id}
        onOpenChange={open => menus.setActive(current => open ? id : current === id ? null : current)}>
        <GlassButtonGroupItem asChild>
          <Trigger id={`${id}-btn`} className="icon-btn" title={title} aria-label={label}>
            {trigger}
          </Trigger>
        </GlassButtonGroupItem>
        <Content id={`${id}-menu`} className={`toolbar-popup ${panelClass || 'language-menu'}`}
          aria-label={label} sideOffset={8} align={actions ? 'end' : 'start'}>
          <div {...listProps}>{children}</div>
        </Content>
      </Root>
    </div>
  </PopupOpening>;
}

export function ChoiceMenu({ menus, id, label, options, value, onChange }) {
  const selected = options.find(option => option.value === value) ?? options[0];
  if (!selected) return null;
  return <Menu menus={menus} id={id} actions label={label} title={`${label}: ${selected.label}`}
    trigger={<Icon name={selected.icon} />} panelClass="choice-menu" listProps={{ className: 'choices' }}>
    {options.map((option, index) => <GlassDropdownMenuItem key={option.value} value={option.value}
      style={{ '--glass-i': index }} aria-current={option === selected}
      onSelect={() => { if (option !== selected) onChange(option.value); }}>
      <Icon name={option.icon} />{option.label}<Icon name="check" className="choice-check" />
    </GlassDropdownMenuItem>)}
  </Menu>;
}

export function MenuLink({ index, ...props }) {
  return <a {...props} data-glass-item="" style={{ '--glass-i': index }} />;
}

export function MenuNote(props) {
  return <span data-glass-item="" {...props} />;
}

export function MenuItem({ icon, onClick, children }) {
  return <GlassDropdownMenuItem onSelect={onClick}>
    {icon && <Icon name={icon} strokeWidth={1.75} />}{children}
  </GlassDropdownMenuItem>;
}
