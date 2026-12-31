import { memo, useEffect, useRef, useState } from 'react';
import {
  ButtonGroup, ButtonGroupItem, ChoiceMenu, Icon, IconButton, Menu, MenuLink, ProviderIcon, Search,
  desktop, phone, savePreference, useMedia, useMenus, useTheme,
} from './ui/index.js';
import { plainClick } from './model.js';
import { AccountMenu, useAccount } from './votes.jsx';

function changeLanguage(e) {
  if (!plainClick(e)) return;
  e.preventDefault();
  const link = e.currentTarget;
  savePreference('htlb-lang', link.hreflang);
  // Read at activation: filters and reading position can both change via history.replaceState.
  location.href = link.href + location.search + location.hash;
}

// A reset cancels any pending query. Keep trailing spaces in the draft.
function BookSearch({ t, q, setState, input }) {
  const [draft, setDraft] = useState(q);
  useEffect(() => {
    const value = draft.trim();
    if (value === q) return;
    const timer = setTimeout(() => setState(prev => ({ ...prev, q: value })), 120);
    return () => clearTimeout(timer);
  }, [draft, q, setState]);

  return <Search ref={input} id="q" aria-label={t.search} clearLabel={`${t.reset}: ${t.search}`}
    placeholder={t.searchShort || t.search} value={draft} onValueChange={setDraft} />;
}

function ThemeMenu({ menus, t }) {
  const [value, setTheme] = useTheme();
  return <ChoiceMenu menus={menus} id="theme" label={t.themeAria} value={value} onChange={setTheme}
    options={[
      { value: 'light', label: t.themeLight, icon: 'sun' },
      { value: 'dark', label: t.themeDark, icon: 'moon' },
      { value: 'system', label: t.themeSystem, icon: 'monitor' },
    ]} />;
}

const Actions = memo(function Actions({ t, lang, languages, compact, toggleCompact, input }) {
  const { signedIn } = useAccount();
  const accountLabel = signedIn ? t.accountAria : t.accountSignIn;
  const compactLabel = compact ? t.compactAriaOn || t.compactAria : t.compactAria;
  const menus = useMenus();
  const { close } = menus;
  useEffect(() => {
    function blurSearch(e) {
      const group = input.current.parentElement;
      if (phone.matches && group.contains(document.activeElement) && !group.contains(e.target)) {
        document.activeElement.blur();
      }
    }
    function shortcut(e) {
      if (e.defaultPrevented || e.isComposing) return;
      const target = document.activeElement;
      if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !target.isContentEditable &&
          !target.matches('input, textarea, select')) {
        e.preventDefault();
        close();
        input.current.focus();
      }
      if (e.key === 'Escape' && input.current.parentElement.contains(target)) {
        e.preventDefault();
        target.blur();
      }
    }
    document.addEventListener('pointerdown', blurSearch);
    document.addEventListener('keydown', shortcut, true);
    return () => {
      document.removeEventListener('pointerdown', blurSearch);
      document.removeEventListener('keydown', shortcut, true);
    };
  }, [close, input]);

  return (
    <ButtonGroup className="nav-r" aria-label={t.title}>
      <Menu menus={menus} className="lang-dd" id="lang" label={t.ddTitle}
        listProps={{ className: 'editions', dir: 'ltr' }} trigger={<>
          <span id="lang-label">{languages.shortLabels[lang] || lang.toUpperCase()}</span>
          <Icon name="chevron" />
        </>}>
        {languages.codes.map((code, i) => (
          <MenuLink key={code} index={i} lang={languages.inLanguages[code] || code} hrefLang={code}
            href={`/${code}/`} aria-current={code === lang ? 'page' : undefined} onClick={changeLanguage}>
            {languages.menuLabels[code]}
          </MenuLink>
        ))}
      </Menu>
      <ButtonGroupItem className="icon-btn compact-btn" id="compact" aria-pressed={compact}
        title={compactLabel} aria-label={compactLabel} onClick={toggleCompact}>
        <Icon className="ico-compact" name="compact" />
        <Icon className="ico-full" name="full" />
      </ButtonGroupItem>
      <ThemeMenu menus={menus} t={t} />
      <ButtonGroupItem asChild>
        <a className="icon-btn ic-gh" href="https://github.com/dlgrv/HowToLiveBetter" target="_blank"
           rel="noopener" title={t.ghTitle} aria-label="GitHub">
          <ProviderIcon name="github" />
        </a>
      </ButtonGroupItem>
      <Menu menus={menus} actions id="account" className="account-dd" label={accountLabel}
        panelClass="account-menu" listProps={{ className: 'account-actions' }} trigger={<Icon name="account" />}
        data-signed-in={signedIn ? '1' : '0'} hidden={!window.HTLBInteractive?.enabled}>
        <AccountMenu t={t} />
      </Menu>
    </ButtonGroup>
  );
});

export function Toolbar({ t, lang, state, setState, resetKey, open, toggleSidebar, compact, toggleCompact,
  languages }) {
  const input = useRef(null);
  const wide = useMedia(desktop);
  const menuLabel = open ? t.sideCollapse : wide ? t.sideExpand : t.menuAria;
  return (
    <div className="nav-in">
      <IconButton className="menu-btn" id="menu" aria-controls="sidebar" glass pull={false}
        label={menuLabel} aria-expanded={open} onClick={toggleSidebar}>
        <Icon name="sidebar" />
      </IconButton>
      <BookSearch key={resetKey} t={t} q={state.q} setState={setState} input={input} />
      <Actions {...{ t, lang, languages, compact, toggleCompact, input }} />
    </div>
  );
}
