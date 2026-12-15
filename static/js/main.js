/* JanAawaz — shared UI behaviour: theme, navbar, reveal, counters, ripple, parallax, gallery, compare. */
(function () {
  'use strict';
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  document.documentElement.classList.remove('no-js');

  // theme toggle
  document.querySelectorAll('[data-theme-toggle]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try { localStorage.setItem('jn-theme', next); } catch (e) {}
      document.dispatchEvent(new CustomEvent('themechange'));
    });
  });

  // navbar shadow on scroll
  const nav = document.querySelector('.navbar');
  if (nav) {
    const onScroll = () => nav.classList.toggle('scrolled', window.scrollY > 8);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  // scroll reveal
  const reveals = document.querySelectorAll('.reveal, .timeline');
  if ('IntersectionObserver' in window && !reduce) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => {
        if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    reveals.forEach((el) => io.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add('in'));
  }

  // count-up numbers
  const toDevanagari = (s) => s.replace(/\d/g, (d) => '०१२३४५६७८९'[d]);
  const lang = document.documentElement.lang;
  const fmt = (n, decimals) => {
    const t = decimals ? n.toFixed(decimals) : String(Math.round(n));
    return lang === 'ne' ? toDevanagari(t) : t;
  };
  const counters = document.querySelectorAll('[data-count]');
  const runCounter = (el) => {
    const target = parseFloat(el.dataset.count) || 0;
    const decimals = parseInt(el.dataset.decimals || '0', 10);
    if (reduce || target === 0) { el.textContent = fmt(target, decimals); return; }
    const start = performance.now(), dur = 1200;
    const tick = (now) => {
      const p = Math.min((now - start) / dur, 1);
      el.textContent = fmt(target * (1 - Math.pow(1 - p, 3)), decimals);
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  };
  if ('IntersectionObserver' in window) {
    const co = new IntersectionObserver((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) { runCounter(e.target); co.unobserve(e.target); } });
    }, { threshold: 0.4 });
    counters.forEach((c) => co.observe(c));
  } else { counters.forEach(runCounter); }

  // button ripple
  document.addEventListener('click', (ev) => {
    const btn = ev.target.closest('.btn');
    if (!btn || reduce) return;
    const rect = btn.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const r = document.createElement('span');
    r.className = 'ripple';
    r.style.cssText = `width:${size}px;height:${size}px;left:${ev.clientX - rect.left - size / 2}px;top:${ev.clientY - rect.top - size / 2}px`;
    btn.appendChild(r);
    setTimeout(() => r.remove(), 650);
  });

  // gentle parallax for hero layers
  const layers = document.querySelectorAll('[data-parallax]');
  if (layers.length && !reduce) {
    let ticking = false;
    window.addEventListener('scroll', () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        const y = Math.min(window.scrollY, 700);
        layers.forEach((l) => { l.style.transform = `translate3d(0, ${y * parseFloat(l.dataset.parallax)}px, 0)`; });
        ticking = false;
      });
    }, { passive: true });
  }

  // auto-dismiss messages
  document.querySelectorAll('.msg').forEach((m) => {
    const close = () => { m.classList.add('out'); setTimeout(() => m.remove(), 320); };
    m.querySelector('.msg-close')?.addEventListener('click', close);
    setTimeout(close, 7000);
  });

  // lazy images fade in
  document.querySelectorAll('.img-wrap img').forEach((img) => {
    if (img.complete) img.classList.add('loaded');
    else img.addEventListener('load', () => img.classList.add('loaded'));
  });

  // copy buttons
  document.querySelectorAll('[data-copy]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(btn.dataset.copy); } catch (e) {
        const ta = document.createElement('textarea'); ta.value = btn.dataset.copy; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove();
      }
      const label = btn.querySelector('.copy-label');
      const old = label ? label.textContent : '';
      if (label) { label.textContent = btn.dataset.done || 'Copied'; setTimeout(() => (label.textContent = old), 1800); }
    });
  });

  // gallery + lightbox
  const gallery = document.querySelector('[data-gallery]');
  if (gallery) {
    const main = gallery.querySelector('.gallery-main');
    const thumbs = gallery.querySelectorAll('.gallery-thumbs button');
    const show = (btn) => {
      thumbs.forEach((b) => b.setAttribute('aria-current', b === btn ? 'true' : 'false'));
      const type = btn.dataset.type, src = btn.dataset.src;
      main.innerHTML = '';
      main.dataset.type = type;
      if (type === 'VIDEO') {
        const v = document.createElement('video'); v.src = src; v.controls = true; v.playsInline = true; v.preload = 'metadata';
        main.appendChild(v);
      } else {
        const i = document.createElement('img'); i.src = src; i.alt = btn.dataset.alt || ''; main.appendChild(i);
      }
    };
    thumbs.forEach((b) => b.addEventListener('click', () => show(b)));
    if (thumbs[0]) show(thumbs[0]);
    main.addEventListener('click', (e) => { if (e.target.tagName === 'IMG') openLightbox(e.target.src); });
  }
  function openLightbox(src) {
    const box = document.createElement('div');
    box.className = 'lightbox'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true');
    box.innerHTML = '<button class="icon-btn" aria-label="Close"><i class="ti ti-x"></i></button><img alt="">';
    box.querySelector('img').src = src;
    const close = () => { box.remove(); document.removeEventListener('keydown', esc); };
    const esc = (e) => { if (e.key === 'Escape') close(); };
    box.addEventListener('click', (e) => { if (e.target !== box.querySelector('img')) close(); });
    document.addEventListener('keydown', esc);
    document.body.appendChild(box);
    box.querySelector('button').focus();
  }
  document.querySelectorAll('[data-lightbox]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); openLightbox(a.href); }));
  document.querySelectorAll('.tl-media img').forEach((i) => i.addEventListener('click', () => openLightbox(i.dataset.full || i.src)));

  // before / after slider
  document.querySelectorAll('.compare').forEach((c) => {
    const range = c.querySelector('input[type=range]');
    const set = (v) => c.style.setProperty('--pos', v + '%');
    range.addEventListener('input', () => set(range.value));
    set(range.value);
  });

  // stepper for staff action tabs
  document.querySelectorAll('[data-action-tabs]').forEach((wrap) => {
    const input = wrap.querySelector('input[name=action]');
    const buttons = wrap.querySelectorAll('.action-tabs button');
    const panels = wrap.querySelectorAll('[data-panel]');
    const activate = (name) => {
      input.value = name;
      buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.action === name)));
      panels.forEach((p) => { p.hidden = !p.dataset.panel.split(' ').includes(name); });
    };
    buttons.forEach((b) => b.addEventListener('click', () => activate(b.dataset.action)));
    activate(input.value || buttons[0].dataset.action);
  });

  // disable submit buttons to prevent double submits
  document.querySelectorAll('form[data-once]').forEach((f) => {
    f.addEventListener('submit', () => {
      const b = f.querySelector('button[type=submit]');
      if (b) { b.classList.add('is-loading'); }
    });
  });

  // drone video: respect reduced motion; open the "watch with sound" dialog (iframe loads only when opened)
  // background drone video: muted, always try to play; retry when data arrives, the tab returns, or on first touch
  document.querySelectorAll('[data-hero-video]').forEach((v) => {
    v.muted = true; v.defaultMuted = true; v.playsInline = true;
    const play = () => { if (!v.paused) return; const p = v.play(); if (p && p.catch) p.catch(() => {}); };
    play();
    ['loadeddata', 'canplay'].forEach((e) => v.addEventListener(e, play));
    document.addEventListener('visibilitychange', () => { if (!document.hidden) play(); });
    ['pointerdown', 'touchstart', 'scroll', 'keydown'].forEach((e) =>
      window.addEventListener(e, play, { once: true, passive: true }));
  });
  document.querySelectorAll('[data-open-dialog]').forEach((btn) => {
    const dlg = document.getElementById(btn.dataset.openDialog);
    if (!dlg || typeof dlg.showModal !== 'function') { btn.hidden = true; return; }
    const frame = dlg.querySelector('iframe[data-src]');
    const film = dlg.querySelector('video[data-film]');
    btn.addEventListener('click', () => {
      if (frame) frame.src = frame.dataset.src;
      dlg.showModal();
      if (film) { const p = film.play(); if (p && p.catch) p.catch(() => {}); }
    });
    dlg.addEventListener('close', () => { if (frame) frame.src = 'about:blank'; if (film) film.pause(); });
    dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); });
    dlg.querySelectorAll('[data-close-dialog]').forEach((c) => c.addEventListener('click', () => dlg.close()));
  });

  // copy a phone number
  document.querySelectorAll('[data-copy]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(btn.dataset.copy); } catch (e) { return; }
      const old = btn.innerHTML;
      btn.innerHTML = '<i class="ti ti-check" aria-hidden="true"></i>' + (lang === 'en' ? 'Copied' : 'कपी भयो');
      setTimeout(() => { btn.innerHTML = old; }, 1600);
    });
  });

  // close the menu when clicking elsewhere or pressing Escape
  const more = document.querySelector('.nav-more');
  if (more) {
    document.addEventListener('click', (e) => { if (more.open && !more.contains(e.target)) more.open = false; });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') more.open = false; });
  }
})();
