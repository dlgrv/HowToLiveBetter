import { createRoot } from 'react-dom/client';
import { flushSync } from 'react-dom';
import { GlassProvider, Toaster } from './ui/index.js';
import Index from './index.jsx';
import Account from './account.jsx';

// The root language selector redirects before rendering; leave its static
// navigation intact if the browser delays or prevents that redirect.
const hub = window.__HTLB_LANG__ && document.getElementById('book');
const Page = hub ? Index : document.querySelector('.login-page') ? Account : null;
if (Page) {
  const root = createRoot(hub || document.createDocumentFragment());
  const fallback = hub && [...hub.querySelectorAll('#f-sec a')].map(link => ({
    n: link.dataset.v, title: link.lastElementChild.textContent, href: link.getAttribute('href'), entries: null,
  }));
  if (hub) {
    document.documentElement.classList.toggle('votes-disabled', !window.HTLBInteractive?.enabled);
    window.HTLBInteractive?.init();
  }
  flushSync(() => root.render(<GlassProvider>
    <Page fallback={fallback} />
    {hub && window.HTLBInteractive?.enabled && <Toaster />}
  </GlassProvider>));
}
