/* Mobile-first report wizard (4 steps): category, details & place, photos, contact. No map step. */
(function () {
  'use strict';
  const form = document.getElementById('report-form');
  if (!form) return;

  const lang = document.documentElement.lang === 'en' ? 'en' : 'ne';
  const t = (ne, en) => (lang === 'en' ? en : ne);
  const cfg = form.dataset;
  const MAX_IMG = parseInt(cfg.maxImage, 10) * 1024 * 1024;
  const MAX_VID = parseInt(cfg.maxVideo, 10) * 1024 * 1024;
  const MAX_FILES = parseInt(cfg.maxFiles, 10);
  const steps = Array.from(form.querySelectorAll('.wizard-step'));
  const dots = Array.from(document.querySelectorAll('.wizard-dots span'));
  const barFill = document.querySelector('.wizard-bar span');
  const btnNext = document.getElementById('btn-next');
  const btnBack = document.getElementById('btn-back');
  const btnSubmit = document.getElementById('btn-submit');
  const el = (name) => form.elements[name];
  let idx = 0;
  let dupAck = false;
  const files = []; // {file, url, kind}
  document.querySelectorAll('.js-only').forEach((n) => { n.hidden = false; });
  document.querySelectorAll('.file-native').forEach((n) => { n.hidden = true; });
  document.querySelectorAll('[data-pick]').forEach((b) => b.addEventListener('click', () => document.getElementById(b.dataset.pick).click()));

  /* ---------- errors ---------- */
  function setError(name, msg) {
    const box = form.querySelector(`[data-error-for="${name}"]`);
    if (box) box.innerHTML = msg ? `<li>${msg}</li>` : '';
    const field = box && box.closest('.field');
    if (field) field.classList.toggle('has-error', !!msg);
    return !msg;
  }
  function clearErrors() { form.querySelectorAll('[data-error-for]').forEach((b) => { b.innerHTML = ''; b.closest('.field')?.classList.remove('has-error'); }); }

  /* ---------- steps ---------- */
  function show(i, back) {
    idx = Math.max(0, Math.min(i, steps.length - 1));
    steps.forEach((s, n) => {
      s.classList.toggle('active', n === idx);
      s.classList.toggle('back', !!back);
    });
    dots.forEach((d, n) => d.classList.toggle('on', n <= idx));
    barFill.style.width = ((idx + 1) / steps.length) * 100 + '%';
    btnBack.style.visibility = idx === 0 ? 'hidden' : 'visible';
    btnNext.hidden = idx === steps.length - 1;
    btnSubmit.hidden = idx !== steps.length - 1;
    if (idx === steps.length - 1) fillSummary();
    window.scrollTo({ top: form.offsetTop - 120, behavior: 'smooth' });
    steps[idx].querySelector('input:not([type=hidden]):not([type=radio]), textarea, select')?.focus({ preventScroll: true });
  }

  function validate(i) {
    let ok = true;
    if (i === 0) {
      if (!form.querySelector('input[name=category]:checked')) ok = setError('category', t('वर्ग छान्नुहोस्।', 'Choose a category.')) && ok;
      else setError('category', '');
      if (el('title').value.trim().length < 6) ok = setError('title', t('समस्याको शीर्षक लेख्नुहोस् (कम्तीमा ६ अक्षर)।', 'Write a short title (at least 6 characters).')) && ok;
      else setError('title', '');
    }
    if (i === 1) {
      if (el('description').value.trim().length < 20) ok = setError('description', t('समस्या बुझ्ने गरी कम्तीमा २० अक्षर लेख्नुहोस्।', 'Describe the problem in at least 20 characters.')) && ok;
      else setError('description', '');
    }
    if (i === 3) {
      if (!el('reporter_name').value.trim()) ok = setError('reporter_name', t('तपाईंको नाम लेख्नुहोस्।', 'Enter your name.')) && ok;
      else setError('reporter_name', '');
      if (!/^\+?\d[\d\s-]{6,17}$/.test(el('reporter_phone').value.trim())) ok = setError('reporter_phone', t('मान्य फोन नम्बर लेख्नुहोस्।', 'Enter a valid phone number.')) && ok;
      else setError('reporter_phone', '');
      if (!el('consent').checked) ok = setError('consent', t('सहमति जनाउनुहोस्।', 'Please accept to continue.')) && ok;
      else setError('consent', '');
    }
    return ok;
  }

  async function next() {
    if (!validate(idx)) return;
    if (idx === 1 && !dupAck) {
      const found = await checkDuplicates();
      if (found) return;
    }
    show(idx + 1);
  }
  btnNext.addEventListener('click', next);
  btnBack.addEventListener('click', () => show(idx - 1, true));
  form.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && e.target.tagName === 'INPUT' && e.target.type !== 'submit') { e.preventDefault(); if (idx < steps.length - 1) next(); }
  });

  /* ---------- duplicate detection ---------- */
  const dupPanel = document.getElementById('dup-panel');
  async function checkDuplicates() {
    const cat = form.querySelector('input[name=category]:checked')?.value;
    const q = new URLSearchParams({ category: cat, title: el('title').value, tole: toleSelect.value, tole_text: toleText.value });
    try {
      const res = await fetch(cfg.dupUrl + '?' + q.toString(), { headers: { Accept: 'application/json' } });
      const data = await res.json();
      if (!data.results.length) return false;
      dupPanel.querySelector('.dup-list').innerHTML = data.results.map((r) => {
        const link = r.url ? `<a class="btn btn-sm btn-primary" href="${r.url}" target="_blank" rel="noopener">${t('हेर्नुहोस्', 'View')}</a>` : `<span class="badge">${t('समीक्षामा', 'Under review')}</span>`;
        const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
        return `<div class="dup-item"><div><strong>${esc(r.title)}</strong><br><small class="muted">${esc(r.tole)} · ${esc(r.code)}</small></div>${link}</div>`;
      }).join('');
      dupPanel.classList.add('on');
      dupPanel.scrollIntoView({ behavior: 'smooth', block: 'center' });
      return true;
    } catch (e) { return false; }
  }
  document.getElementById('dup-continue')?.addEventListener('click', () => { dupAck = true; dupPanel.classList.remove('on'); show(idx + 1); });
  function resetDup() { dupAck = false; dupPanel.classList.remove('on'); }
  form.querySelectorAll('input[name=category]').forEach((r) => r.addEventListener('change', resetDup));
  el('title').addEventListener('input', resetDup);

  /* ---------- tole: typing your own is only needed when the list does not have it ---------- */
  const toleSelect = el('tole'), toleText = el('tole_text');
  const syncTole = () => {
    toleText.disabled = !!toleSelect.value;
    if (toleSelect.value) toleText.value = '';
  };
  toleSelect.addEventListener('change', () => { syncTole(); resetDup(); });
  toleText.addEventListener('input', resetDup);
  syncTole();

  /* ---------- media ---------- */
  const previews = document.getElementById('previews');
  const mediaMsg = document.getElementById('media-msg');
  const say = (m) => { mediaMsg.textContent = m; mediaMsg.hidden = !m; };

  async function compress(file) {
    if (!/^image\/(jpeg|png|webp)$/.test(file.type) || !window.createImageBitmap) return file;
    try {
      const bmp = await createImageBitmap(file, { imageOrientation: 'from-image' });
      const scale = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
      const cv = document.createElement('canvas');
      cv.width = Math.round(bmp.width * scale); cv.height = Math.round(bmp.height * scale);
      const ctx = cv.getContext('2d');
      ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, cv.width, cv.height);
      ctx.drawImage(bmp, 0, 0, cv.width, cv.height);
      const blob = await new Promise((res) => cv.toBlob(res, 'image/jpeg', 0.82));
      if (!blob) return file;
      return new File([blob], file.name.replace(/\.\w+$/, '') + '.jpg', { type: 'image/jpeg' });
    } catch (e) { return file; }
  }
  function videoDuration(file) {
    return new Promise((resolve) => {
      const v = document.createElement('video');
      const url = URL.createObjectURL(file);
      const done = (d) => { URL.revokeObjectURL(url); resolve(d); };
      v.preload = 'metadata'; v.onloadedmetadata = () => done(v.duration); v.onerror = () => done(0);
      setTimeout(() => done(0), 4000);
      v.src = url;
    });
  }
  async function addFiles(list) {
    say('');
    for (const original of Array.from(list)) {
      if (files.length >= MAX_FILES) { say(t(`अधिकतम ${MAX_FILES} फाइल मात्र।`, `Maximum ${MAX_FILES} files.`)); break; }
      const isVideo = original.type.startsWith('video/') || /\.(mp4|mov|webm)$/i.test(original.name);
      const isImage = original.type.startsWith('image/') || /\.(jpe?g|png|webp)$/i.test(original.name);
      if (!isVideo && !isImage) { say(t(`${original.name}: यो फाइल प्रकार मिलेन।`, `${original.name}: unsupported file type.`)); continue; }
      let file = original;
      if (isImage) file = await compress(original);
      const limit = isVideo ? MAX_VID : MAX_IMG;
      if (file.size > limit) { say(t(`${original.name} ${limit / 1048576} MB भन्दा ठूलो छ।`, `${original.name} is larger than ${limit / 1048576} MB.`)); continue; }
      if (isVideo) {
        const d = await videoDuration(file);
        if (d > 61) { say(t(`${original.name}: भिडियो ६० सेकेन्डभन्दा छोटो हुनुपर्छ।`, `${original.name}: video must be 60 seconds or shorter.`)); continue; }
      }
      const item = { file, url: URL.createObjectURL(file), kind: isVideo ? 'VIDEO' : 'IMAGE' };
      files.push(item);
      renderPreview(item);
    }
    document.getElementById('gallery-input').value = '';
    document.getElementById('camera-input').value = '';
  }
  function renderPreview(item) {
    const box = document.createElement('div');
    box.className = 'preview';
    box.innerHTML = item.kind === 'VIDEO'
      ? `<video src="${item.url}" muted playsinline preload="metadata"></video><span class="tag"><i class="ti ti-player-play"></i> ${t('भिडियो', 'Video')}</span>`
      : `<img src="${item.url}" alt="${t('अपलोड गर्न लागेको फोटो', 'Photo to upload')}"><span class="tag">${(item.file.size / 1024).toFixed(0)} KB</span>`;
    const rm = document.createElement('button');
    rm.type = 'button'; rm.className = 'rm'; rm.setAttribute('aria-label', t('हटाउनुहोस्', 'Remove'));
    rm.innerHTML = '<i class="ti ti-x"></i>';
    rm.addEventListener('click', () => { files.splice(files.indexOf(item), 1); URL.revokeObjectURL(item.url); box.remove(); });
    box.appendChild(rm);
    previews.appendChild(box);
  }
  document.getElementById('gallery-input').addEventListener('change', (e) => addFiles(e.target.files));
  document.getElementById('camera-input').addEventListener('change', (e) => addFiles(e.target.files));
  const dz = document.getElementById('dropzone');
  ['dragenter', 'dragover'].forEach((ev) => dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.add('drag'); }));
  ['dragleave', 'drop'].forEach((ev) => dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.remove('drag'); }));
  dz.addEventListener('drop', (e) => addFiles(e.dataTransfer.files));

  /* ---------- summary ---------- */
  function fillSummary() {
    const cat = form.querySelector('input[name=category]:checked');
    const place = toleSelect.value ? toleSelect.options[toleSelect.selectedIndex].text : (toleText.value.trim() || el('address').value.trim() || '—');
    const rows = [
      [t('वर्ग', 'Category'), cat ? cat.closest('label').querySelector('.opt-name').textContent : '—'],
      [t('शीर्षक', 'Title'), el('title').value || '—'],
      [t('ठाउँ', 'Place'), place],
      [t('फोटो/भिडियो', 'Photos/videos'), String(files.length)],
    ];
    const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
    document.getElementById('summary').innerHTML = rows.map((r) => `<div><dt>${r[0]}</dt><dd>${esc(r[1])}</dd></div>`).join('');
  }

  /* ---------- submit (XHR for upload progress; plain POST still works without JS) ---------- */
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    for (const i of [0, 1, 3]) { if (!validate(i)) { show(i, true); return; } }
    const fd = new FormData(form);
    fd.delete('media');
    files.forEach((f) => fd.append('media', f.file, f.file.name));

    const prog = document.getElementById('upload-progress');
    const bar = prog.querySelector('.progress span');
    const pct = prog.querySelector('.pct');
    prog.classList.add('on');
    btnSubmit.classList.add('is-loading');
    btnSubmit.querySelector('.lbl').textContent = t('पठाइँदै…', 'Sending…');

    const xhr = new XMLHttpRequest();
    xhr.open('POST', form.action || window.location.href);
    xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest');
    xhr.upload.onprogress = (ev) => {
      if (!ev.lengthComputable) return;
      const p = Math.round((ev.loaded / ev.total) * 100);
      bar.style.width = p + '%'; pct.textContent = p + '%';
    };
    const fail = (errors) => {
      prog.classList.remove('on');
      btnSubmit.classList.remove('is-loading');
      btnSubmit.querySelector('.lbl').textContent = t('रिपोर्ट पठाउनुहोस्', 'Submit report');
      clearErrors();
      let firstStep = null;
      Object.entries(errors || {}).forEach(([name, msgs]) => {
        const target = name === 'media' ? 'media' : name;
        const box = form.querySelector(`[data-error-for="${target}"]`) || form.querySelector('[data-error-for="__all__"]');
        if (box) { box.innerHTML = msgs.map((m) => `<li>${m}</li>`).join(''); box.closest('.field')?.classList.add('has-error'); }
        const step = (box || form).closest('.wizard-step');
        const n = step ? steps.indexOf(step) : -1;
        if (n >= 0 && (firstStep === null || n < firstStep)) firstStep = n;
      });
      show(firstStep === null ? steps.length - 1 : firstStep, true);
    };
    xhr.onload = () => {
      let data = {};
      try { data = JSON.parse(xhr.responseText); } catch (err) { /* not json */ }
      if (xhr.status === 200 && data.ok) { bar.style.width = '100%'; window.location.href = data.redirect; }
      else fail(data.errors || { __all__: [t('कुनै समस्या भयो। फेरि प्रयास गर्नुहोस्।', 'Something went wrong. Please try again.')] });
    };
    xhr.onerror = () => fail({ __all__: [t('इन्टरनेट जडान जाँच गर्नुहोस्।', 'Check your internet connection.')] });
    xhr.send(fd);
  });

  // start on the step with a server-side error (no-JS fallback re-render), else step 1
  const firstServerError = steps.findIndex((s) => s.querySelector('.errorlist li'));
  show(firstServerError >= 0 ? firstServerError : 0);
})();
