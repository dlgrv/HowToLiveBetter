import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { Button, MenuItem, MenuNote, toast } from './ui/index.js';

const service = window.HTLBInteractive;
const disabled = { signedIn: false, ready: false, name: '' };
const getDisabled = () => disabled;
const noSubscription = () => () => {};

export function useAccount() {
  return useSyncExternalStore(service?.subscribe ?? noSubscription, service?.account ?? getDisabled);
}

export function AccountMenu({ t }) {
  const { signedIn, name } = useAccount();
  const [dev, setDev] = useState(false);
  useEffect(() => {
    if (!service?.enabled || signedIn) return;
    let active = true;
    service.devEnabled().then(enabled => { if (active) setDev(enabled); });
    return () => { active = false; };
  }, [signedIn]);

  if (!service?.enabled) return null;
  if (signedIn) {
    const initials = name.split(/\s+/).slice(0, 2).map(word => Array.from(word)[0]).join('');
    return <>
      <MenuNote className="account-note" id="htlb-account-who" data-initial={initials || undefined}>
        {name || t.accountSignedIn}
      </MenuNote>
      <MenuItem icon="ratings" onClick={() => location.assign(service.usefulHref())}>
        {t.accountRatings}
      </MenuItem>
      <MenuItem icon="exit" onClick={service.logout}>{t.accountLogout}</MenuItem>
    </>;
  }
  return <>
    <MenuNote className="account-note">{t.accountHint}</MenuNote>
    <MenuItem icon="enter" onClick={() => location.assign(service.loginHref())}>
      {t.accountSignIn}
    </MenuItem>
    {dev && <MenuItem icon="enter"
      onClick={() => service.loginDev().catch(err => console.warn('dev login', err))}>
      {t.accountDev}
    </MenuItem>}
  </>;
}

const empty = { vote: '', likes: 0, dislikes: 0 };

function tally(item) {
  return { vote: item.vote || '', likes: Number(item.likes) || 0, dislikes: Number(item.dislikes) || 0 };
}

function optimistic(previous, vote) {
  function adjust(kind, count) {
    return count + Number(vote === kind) - Number(previous.vote === kind);
  }
  return { vote, likes: adjust('like', previous.likes), dislikes: adjust('dislike', previous.dislikes) };
}

// Cards mount this once they first approach the viewport. The CSS placeholder
// reserves its height while session initialization is still in progress.
export function Votes({ id, t }) {
  const { ready, signedIn } = useAccount();
  useEffect(() => { service?.init(); }, []);
  return ready && <VoteButtons key={`${id}:${signedIn}`} id={id} t={t} />;
}

function VoteButtons({ id, t }) {
  const [state, setState] = useState(empty);
  const [busy, setBusy] = useState(false);
  const [tapped, setTapped] = useState('');
  // Ignore tallies that were requested before a click or a session change.
  const revision = useRef(0);
  function hydrate() {
    const request = ++revision.current;
    service.tally(id).then(item => {
      if (item && request === revision.current) setState(tally(item));
    }).catch(err => console.warn('vote hydrate', err));
  }
  useEffect(() => {
    hydrate();
    return () => { revision.current++; };
  }, [id]);

  async function choose(kind) {
    if (busy) return;
    const request = ++revision.current;
    const vote = state.vote === kind ? '' : kind;
    setBusy(true);
    setTapped(kind);
    setState(optimistic(state, vote));
    try {
      const result = await service.vote(id, vote);
      if (result && request === revision.current) setState(tally(result));
    } catch (err) {
      if (request !== revision.current) return;
      setState(state);
      if (err.status !== 401) hydrate();
      if (err.status === 429) toast.warning(t.voteRateLimited, { id: 'vote-rate-limit', duration: 3000 });
      else console.warn('vote', err);
    } finally {
      setBusy(false);
    }
  }

  return <div className="htlb-actions">
    <div className="htlb-votes" role="group" aria-label={`${t.likeLabel} / ${t.dislikeLabel}`}>
      {['like', 'dislike'].map(kind => <Button key={kind} disabled={busy}
        className={`htlb-vote${kind === 'dislike' ? ' htlb-vote-dislike' : ''}${tapped === kind ? ' tapped' : ''}`}
        data-entry={id} data-vote={kind} aria-pressed={state.vote === kind} aria-label={t[`${kind}Label`]}
        onClick={() => choose(kind)} onAnimationEnd={() => setTapped('')}>
        <span className="htlb-vote-n" aria-hidden="true">{state[`${kind}s`]}</span>
      </Button>)}
    </div>
  </div>;
}
