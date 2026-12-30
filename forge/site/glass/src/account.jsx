import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { ActionButton, Button, ProviderIcon, useTheme } from './ui/index.js';

function Login({ api, t, destination }) {
  const [dev, setDev] = useState(false);
  const [pending, setPending] = useState(null);
  const [error, setError] = useState('');
  const trigger = useRef(null);
  const cancel = useRef(null);
  const request = useRef(null);

  useEffect(() => {
    if (api.signedIn()) {
      location.replace(destination);
      return;
    }
    api.ensureGuest().catch(err => console.warn('guest session', err));
    api.devEnabled().then(setDev);
    return () => request.current?.abort();
  }, [api, destination]);

  useLayoutEffect(() => {
    if (pending?.cancellable) cancel.current.focus({ preventScroll: true });
    if (!pending) trigger.current?.focus({ preventScroll: true });
  }, [pending, error]);

  async function signIn(provider, button) {
    trigger.current = button;
    const controller = new AbortController();
    request.current = controller;
    setError('');
    setPending({ provider, cancellable: provider !== 'dev' });
    try {
      if (provider === 'dev') {
        await api.loginDev();
      } else {
        // Open the popup in the click handler, before yielding user activation.
        const ok = await api.loginOAuth(provider, {
          signal: controller.signal,
          onFinishing: () => setPending({ provider, cancellable: false }),
        });
        if (!ok) return;
      }
      if (!controller.signal.aborted) location.replace(destination);
    } catch (err) {
      if (controller.signal.aborted) return;
      setPending(null);
      setError(err.code === 'blocked' ? t.blocked : t.error);
    }
  }

  function stop() {
    request.current.abort();
    setPending(null);
  }

  const providers = dev ? ['google', 'github', 'dev'] : ['google', 'github'];
  return <>
    <span className="login-book" aria-hidden="true" />
    <h1 id="login-title">{t.title}</h1>
    <p className="login-hint" id="login-hint">{t.hint}</p>
    <div className="login-actions" role="group" aria-labelledby="login-title">
      {providers.map(provider => (
        <ActionButton key={provider} primary={provider === 'github'} id={`login-${provider}`} className="login-provider"
          disabled={!!pending} aria-busy={pending?.provider === provider}
          onClick={event => { void signIn(provider, event.currentTarget); }}>
          {provider !== 'dev' && <span className="login-provider-icon" aria-hidden="true"><ProviderIcon name={provider} /></span>}
          <span className="login-provider-label" id={`login-${provider}-label`}>{t[provider]}</span>
        </ActionButton>
      ))}
    </div>
    <div className="login-feedback">
      <p className="login-status" id="login-status" role="status"
        data-tone={pending ? 'busy' : error ? 'error' : 'idle'}>{pending ? t.working : error}</p>
      {pending?.cancellable && <Button glass id="login-cancel" ref={cancel} onClick={stop}>{t.cancel}</Button>}
    </div>
  </>;
}

function Ratings({ api, lang, t }) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState(null);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    if (!api.signedIn()) {
      location.replace(api.loginHref());
      return;
    }
    let current = true;
    api.loadUseful(lang, window.USEFUL_READMES).then(data => {
      if (current) setResult(data);
    }, err => {
      if (!current) return;
      if (err.status === 401) location.replace(api.loginHref());
      else setResult({ error: true });
    });
    return () => { current = false; };
  }, [api, lang, attempt]);

  function retry() {
    setResult(null);
    setAttempt(n => n + 1);
  }

  const { items = [], titles, error } = result || {};
  const counts = { all: items.length, like: 0, dislike: 0 };
  for (const { vote } of items) counts[vote]++;
  const visible = filter === 'all' ? items : items.filter(item => item.vote === filter);
  return <>
    <h1 id="useful-title">{t.title}</h1>
    {items.length > 0 && <div className="useful-filters" role="group" aria-labelledby="useful-title">
      {Object.entries(counts).map(([vote, count]) => (
        <Button key={vote} glass data-filter={vote} aria-pressed={filter === vote}
          aria-label={t[vote]} aria-describedby={`count-${vote}`} onClick={() => setFilter(vote)}>
          {t[vote]}<span id={`count-${vote}`}>{count}</span>
        </Button>
      ))}
    </div>}
    <p id="useful-status" role="status">{!result ? t.loading : error ? t.error : ''}</p>
    {error && <Button glass id="useful-retry" onClick={retry}>{t.retry}</Button>}
    <ul className="useful-list" id="useful-list" aria-busy={!result} hidden={!!result && !visible.length}>
      {visible.map(({ entryId, vote }) => (
        <li key={entryId} data-vote={vote}>
          <span className="useful-mark" data-vote={vote} role="img" aria-label={t[vote]} />
          <a href={`../${lang}/#e-${entryId}`}>{titles[entryId] || entryId}</a>
        </li>
      ))}
    </ul>
    {result && !error && !visible.length && <p id="useful-empty" role="status">{items.length ? t.none : t.empty}</p>}
  </>;
}

function safeNext(value) {
  if (!value) return null;
  try {
    const url = new URL(value, location.origin);
    if (url.origin === location.origin && url.protocol === location.protocol &&
        url.pathname !== location.pathname) return url;
  } catch { /* Malformed next: use the public book instead. */ }
  return null;
}

function accountLanguage(strings, query, next) {
  let saved;
  try { saved = localStorage.getItem('htlb-lang'); } catch { /* Storage may be disabled. */ }
  const candidates = [next?.pathname.split('/')[1], next?.searchParams.get('lang'),
    query.get('lang'), saved, navigator.language.slice(0, 2)];
  return candidates.map(code => code?.toLowerCase()).find(code => Object.hasOwn(strings, code)) || 'en';
}

function AccountPage({ page, strings }) {
  const api = window.HTLBInteractive;
  const query = new URLSearchParams(location.search);
  const next = page === 'login' ? safeNext(query.get('next')) : null;
  const lang = accountLanguage(strings, query, next);
  const t = strings[lang];
  const back = next?.pathname.split('/')[1] === lang ? next.href : `../${lang}/`;
  const dir = lang === 'ar' ? 'rtl' : 'ltr';
  const disabled = page !== 'privacy' && !api?.enabled;
  useLayoutEffect(() => {
    if (disabled) location.replace('../en/');
    if (page === 'privacy') return; // The policy itself is in English.
    window.__HTLB_LANG__ = lang;
    document.documentElement.lang = lang;
    document.documentElement.dir = dir;
    document.title = `${t.title} · HowToLiveBetter`;
  }, [disabled, page, lang, dir, t]);
  if (disabled) return null;

  const header = createPortal(
    <Button glass asChild>
      <a id={`${page}-back`} className="login-back" href={back} lang={lang} dir={dir}>{t.back}</a>
    </Button>, document.querySelector('.account-header'));
  if (page === 'privacy') return header;
  return <>
    {header}
    {createPortal(page === 'login'
      ? <Login api={api} t={t} destination={next?.href || back} />
      : <Ratings api={api} lang={lang} t={t} />, document.querySelector('.login-main'))}
    {createPortal(<a id="privacy-link" href={`../privacy/?lang=${lang}`}>{t.privacyLink}</a>,
      document.querySelector('.foot-legal'))}
  </>;
}

export default function Account() {
  useTheme();
  if (window.LOGIN_I18N) return <AccountPage page="login" strings={window.LOGIN_I18N} />;
  if (window.USEFUL_I18N) return <AccountPage page="useful" strings={window.USEFUL_I18N} />;
  if (window.PRIVACY_I18N) return <AccountPage page="privacy" strings={window.PRIVACY_I18N} />;
  return null;
}
