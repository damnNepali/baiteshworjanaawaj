/* Public debate: instant poll votes and likes, comment toggles, share, mobile side tabs. Works without JS too. */
(() => {
  const isNe = (document.documentElement.lang || 'ne') !== 'en';
  const ne = (n) => (isNe ? String(n).replace(/[0-9]/g, (d) => '०१२३४५६७८९'[d]) : String(n));
  const post = (form) => fetch(form.action, {
    method: 'POST', body: new FormData(form), credentials: 'same-origin',
    headers: { 'X-Requested-With': 'XMLHttpRequest' },
  }).then((r) => (r.ok ? r.json() : Promise.reject(r)));

  // poll
  const poll = document.querySelector('[data-poll]');
  if (poll) {
    poll.querySelectorAll('[data-vote-form]').forEach((form) => form.addEventListener('submit', (e) => {
      e.preventDefault();
      post(form).then((d) => {
        const map = { FOR: 'for', AGAINST: 'against', NEUTRAL: 'neutral' };
        poll.querySelectorAll('.db-option').forEach((b) => {
          const key = map[b.dataset.choice];
          const mine = b.dataset.choice === d.mine;
          b.classList.toggle('is-mine', mine);
          b.setAttribute('aria-pressed', mine);
          b.querySelector('.db-bar').style.width = d.poll[key + '_pct'] + '%';
          b.querySelector('[data-pct]').textContent = ne(d.poll[key + '_pct']) + '%';
          b.querySelector('[data-count]').textContent = ne(d.poll[key]);
          const icon = b.querySelector('.db-opt-label i');
          icon.className = 'ti ' + (mine ? 'ti-circle-check-filled' : 'ti-circle');
        });
        poll.querySelector('[data-total]').textContent = ne(d.poll.total);
        poll.querySelector('[data-hint]').textContent = isNe
          ? 'तपाईंको मत दर्ता भयो। विचार बदलियो भने अर्को विकल्प थिच्नुहोस्।'
          : 'Your vote is saved. Changed your mind? Tap another option.';
      }).catch(() => form.submit());
    }));
  }

  // likes
  document.querySelectorAll('[data-like-form]').forEach((form) => form.addEventListener('submit', (e) => {
    e.preventDefault();
    const btn = form.querySelector('button');
    post(form).then((d) => {
      btn.classList.toggle('is-on', d.liked);
      btn.setAttribute('aria-pressed', d.liked);
      btn.querySelector('i').className = 'ti ' + (d.liked ? 'ti-heart-filled' : 'ti-heart');
      btn.querySelector('[data-likes]').textContent = ne(d.likes);
    }).catch(() => form.submit());
  }));

  // comments open/close
  document.querySelectorAll('[data-toggle-comments]').forEach((btn) => {
    const box = document.getElementById(btn.dataset.toggleComments);
    btn.addEventListener('click', () => {
      box.hidden = !box.hidden;
      btn.setAttribute('aria-expanded', !box.hidden);
      if (!box.hidden) { const f = box.querySelector('input[name=body]'); if (f) f.focus(); }
    });
  });

  // confirm before report / delete
  document.querySelectorAll('form[data-confirm]').forEach((f) => f.addEventListener('submit', (e) => {
    if (!window.confirm(f.dataset.confirm)) e.preventDefault();
  }));

  // share and copy
  const flash = (el, text) => {
    const span = el.querySelector('span') || el; const old = span.textContent;
    span.textContent = text; setTimeout(() => { span.textContent = old; }, 1800);
  };
  const copy = (url, el) => {
    const done = () => flash(el, isNe ? 'कपी भयो ✓' : 'Copied ✓');
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(done, () => window.prompt('', url));
    else window.prompt('', url);
  };
  document.querySelectorAll('[data-copy]').forEach((b) => b.addEventListener('click', () => copy(b.dataset.copy, b)));
  document.querySelectorAll('[data-share]').forEach((b) => b.addEventListener('click', () => {
    const url = b.dataset.share;
    if (navigator.share) navigator.share({ title: document.title, text: b.dataset.shareText, url }).catch(() => {});
    else copy(url, b.querySelector('.db-act-txt') ? b : b);
  }));

  // side tabs (mobile)
  const sides = document.querySelector('.db-sides');
  document.querySelectorAll('[data-tab]').forEach((t) => t.addEventListener('click', () => {
    sides.dataset.active = t.dataset.tab;
    document.querySelectorAll('[data-tab]').forEach((x) => x.setAttribute('aria-selected', x === t));
  }));
  // open the right tab when arriving at a linked post
  const target = location.hash && document.querySelector(location.hash);
  if (target && sides && sides.contains(target)) {
    const side = target.closest('[data-side]').dataset.side;
    const tab = document.querySelector(`[data-tab="${side}"]`);
    if (tab) tab.click();
    target.classList.add('is-target');
    setTimeout(() => target.scrollIntoView({ block: 'center' }), 50);
  }
})();
