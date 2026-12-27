(() => {
  const root = document.documentElement;
  const appearance = document.querySelector('#appearance');
  const papers = appearance.querySelectorAll('[data-paper]');
  const steps = appearance.querySelectorAll('[data-step]');
  const sizeLabel = appearance.querySelector('output');
  const folio = document.querySelector('.folio');
  const percent = folio.querySelector('bdi');
  const bar = document.querySelector('.reader-bar');
  const outline = document.querySelector('#outline');
  const links = [...outline.querySelectorAll('a')];
  const sections = links.map(link => document.getElementById(link.hash.slice(1)));
  let size = Math.round((Number(root.style.getPropertyValue('--scale')) || 1) * 10);
  let current;

  function save(key, value) {
    try { localStorage.setItem(key, value); } catch {}
  }

  function sync() {
    for (const button of papers) {
      button.setAttribute('aria-pressed', String(button.dataset.paper === (root.dataset.paper || 'auto')));
    }
    sizeLabel.value = `${size * 10}%`;
    for (const button of steps) {
      button.disabled = button.dataset.step === '-1' ? size <= 8 : size >= 15;
    }
  }

  function update() {
    const limit = bar.offsetHeight + 16;
    const index = sections.findLastIndex(section => section.getBoundingClientRect().top <= limit);
    const active = links[Math.max(index, 0)];
    const range = root.scrollHeight - innerHeight;
    const progress = range > 0 ? Math.max(0, Math.min(1, scrollY / range)) : 0;
    const label = `${Math.round(progress * 100)}%`;
    if (percent.textContent !== label) percent.textContent = label;
    if (current === active) return;
    current?.removeAttribute('aria-current');
    current = active;
    current.setAttribute('aria-current', 'location');
  }

  for (const button of papers) {
    button.addEventListener('click', () => {
      const paper = button.dataset.paper;
      if (paper === 'auto') delete root.dataset.paper;
      else root.dataset.paper = paper;
      save('readerPaper', paper);
      sync();
    });
  }
  for (const button of steps) {
    button.addEventListener('click', () => {
      const top = bar.offsetHeight + 16;
      const passage = [...document.querySelectorAll('article :is(p,li,h2)')].find(el => el.getBoundingClientRect().bottom > top);
      const before = passage?.getBoundingClientRect();
      size += Number(button.dataset.step);
      root.style.setProperty('--scale', size / 10);
      if (before && before.top <= top) {
        const after = passage.getBoundingClientRect();
        scrollBy(0, after.top - top + (top - before.top) * after.height / before.height);
      }
      save('readerSize', size);
      sync();
      update();
    });
  }
  for (const panel of [document.querySelector('#chapters'), outline]) {
    panel.addEventListener('toggle', event => {
      if (event.newState !== 'open') return;
      const item = panel.querySelector('[aria-current]');
      const list = panel.querySelector('ol');
      list.scrollTop += item.getBoundingClientRect().top - list.getBoundingClientRect().top - list.clientHeight / 3;
    });
    panel.addEventListener('click', event => {
      if (event.target.closest('a') && panel.hidePopover) panel.hidePopover();
    });
  }
  sync();
  document.querySelector('[popovertarget=appearance]').hidden = false;
  folio.hidden = false;
  addEventListener('scroll', update, { passive: true });
  addEventListener('resize', update);
  addEventListener('pageshow', update);
  update();
})();
