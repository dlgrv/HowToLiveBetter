// Twin of forge/site/sc_model.py. Only answered entries count toward a score.
const ratioWeight = { '极高': 0, '高': 1, '一般': 2 };
const number = value => /^\d+$/.test(value) ? Number(value) : 0;

export function scScore(entries, answers) {
  const scores = new Map();
  for (const { id, sec } of entries) {
    const answer = answers[id];
    if (answer !== 0 && answer !== 1) continue;
    if (!scores.has(sec)) scores.set(sec, { sec, total: 0, yes: 0 });
    const row = scores.get(sec);
    row.total++;
    row.yes += answer;
  }
  return [...scores.values()].sort((a, b) => number(a.sec) - number(b.sec));
}

export function scTop(entries, answers, k = 8) {
  return entries.filter(entry => answers[entry.id] === 0)
    .sort((a, b) => (ratioWeight[a.ratio] ?? 2) - (ratioWeight[b.ratio] ?? 2)
      || (a.cs ?? 0) - (b.cs ?? 0) || number(a.n) - number(b.n))
    .slice(0, k);
}

export function scReducer(state, action) {
  switch (action.type) {
    case 'load':
      // Local changes win even if the account request finishes after an edit.
      if (state.restarted) return state;
      return { ...state, answers: { ...action.answers, ...state.answers } };
    case 'answer':
      // An undo leaves an undefined value until serialization: this masks any
      // stale account answer during the merge but omits it from the saved JSON.
      return { ...state, edited: true, answers: { ...state.answers, [action.id]: action.value } };
    case 'restart':
      return { answers: {}, edited: true, restarted: true };
    default:
      return state;
  }
}
