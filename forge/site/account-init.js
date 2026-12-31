{
  const link = document.currentScript.previousElementSibling;
  const strings = window.LOGIN_I18N || window.USEFUL_I18N || window.PRIVACY_I18N;
  const query = new URLSearchParams(location.search);
  const target = window.LOGIN_I18N && query.get('next');
  let next, saved;
  if (target) {
    try {
      const url = new URL(target, location.origin);
      if (url.origin === location.origin && url.protocol === location.protocol &&
          url.pathname !== location.pathname) next = url;
    } catch {}
  }
  try { saved = localStorage.getItem('htlb-lang'); } catch {}
  const pathLang = next?.pathname.split('/')[1];
  const candidates = [pathLang, next?.searchParams.get('lang'), query.get('lang'), saved, navigator.language.slice(0, 2)];
  const lang = candidates.map(code => code?.toLowerCase()).find(code => Object.hasOwn(strings, code)) || 'en';
  const dir = lang === 'ar' ? 'rtl' : 'ltr';
  const back = pathLang === lang ? next.href : `../${lang}/`;
  const t = strings[lang];
  Object.assign(link, { lang, dir, href: back, textContent: t.back });
  if (!window.PRIVACY_I18N) {
    window.__HTLB_LANG__ = lang;
    document.documentElement.lang = lang;
    document.documentElement.dir = dir;
    document.title = `${t.title} · HowToLiveBetter`;
  }
  const page = window.LOGIN_I18N ? 'login' : window.USEFUL_I18N ? 'useful' : 'privacy';
  window.__HTLB_ACCOUNT__ = { page, lang, dir, back, t, destination: next?.href || back };
}
