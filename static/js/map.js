/* Leaflet map for issues. Markers are coloured AND shaped by status (icon inside), never colour alone. */
(function () {
  'use strict';
  const STATUS = {
    VERIFIED: { c: '#2F6FD0', i: 'ti-rosette-discount-check', ne: 'प्रमाणित', en: 'Verified' },
    ACKNOWLEDGED: { c: '#7A55D6', i: 'ti-message-circle', ne: 'प्रतिक्रिया प्राप्त', en: 'Acknowledged' },
    IN_PROGRESS: { c: '#E08A00', i: 'ti-tools', ne: 'काम भइरहेको', en: 'In progress' },
    RESOLVED: { c: '#1B8F62', i: 'ti-circle-check', ne: 'समाधान भयो', en: 'Resolved' },
    CLOSED: { c: '#1B8F62', i: 'ti-lock', ne: 'बन्द', en: 'Closed' },
  };
  const lang = document.documentElement.lang === 'en' ? 'en' : 'ne';
  let CFG = {};
  try { CFG = JSON.parse(document.getElementById('map-config').textContent) || {}; } catch (e) { /* use defaults */ }
  const TILE = CFG.tileUrl || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
  const ATTR = CFG.attribution || '&copy; OpenStreetMap contributors';
  window.JN = window.JN || {};
  window.JN.STATUS = STATUS;

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  function baseMap(el, center, zoom) {
    // zoom buttons bottom-right so they never sit under the search bar
    const map = L.map(el, { scrollWheelZoom: false, zoomControl: false }).setView(center, zoom);
    L.control.zoom({ position: 'bottomright' }).addTo(map);
    const layer = L.tileLayer(TILE, { maxZoom: 19, attribution: ATTR }).addTo(map);
    let errors = 0, loaded = 0;
    layer.on('tileload', () => { loaded++; });
    layer.on('tileerror', () => {
      // If tiles never load (blocked / offline), show one clear message instead of a wall of error images.
      if (++errors >= 4 && loaded === 0 && !el.querySelector('.tile-fail')) {
        const box = document.createElement('div');
        box.className = 'tile-fail';
        box.setAttribute('role', 'alert');
        box.textContent = lang === 'en' ? 'Map tiles could not be loaded. Check your internet connection and try again.' : 'नक्सा लोड हुन सकेन। इन्टरनेट जडान जाँचेर फेरि प्रयास गर्नुहोस्।';
        el.appendChild(box);
        layer.setOpacity(0);
      }
    });
    map.on('focus', () => map.scrollWheelZoom.enable());
    map.on('blur', () => map.scrollWheelZoom.disable());
    return map;
  }
  window.JN.baseMap = baseMap;

  function iconFor(status) {
    const s = STATUS[status] || STATUS.VERIFIED;
    return L.divIcon({
      className: '', iconSize: [34, 34], iconAnchor: [17, 34], popupAnchor: [0, -32],
      html: `<div class="jn-marker ${status === 'IN_PROGRESS' ? 'pulse' : ''}" style="--m:${s.c}"><i class="ti ${s.i}" aria-hidden="true"></i></div>`,
    });
  }

  function popupHtml(it) {
    const s = STATUS[it.status] || {};
    const cat = lang === 'en' ? it.category.name_en : it.category.name_ne;
    const view = lang === 'en' ? 'View issue' : 'समस्या हेर्नुहोस्';
    return `<div class="pop"><strong>${esc(it.title)}</strong><small>${esc(cat)} · ${esc(it.tole || '')}<br>${esc(s[lang] || it.status)}</small>` +
           `<a class="btn btn-primary" href="${esc(it.url)}">${view}</a></div>`;
  }

  window.JN.initIssueMap = function (opts) {
    const el = document.getElementById(opts.id);
    if (!el || !window.L) return null;
    const map = baseMap(el, [opts.lat, opts.lng], opts.zoom || 13);
    const cluster = L.markerClusterGroup ? L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 48 }) : L.layerGroup();
    map.addLayer(cluster);

    async function load(params) {
      const url = opts.api + (params ? '?' + params : '');
      try {
        const res = await fetch(url, { headers: { Accept: 'application/json' } });
        const data = await res.json();
        cluster.clearLayers();
        const pts = [];
        data.results.forEach((it) => {
          if (it.lat == null) return;
          const m = L.marker([it.lat, it.lng], { icon: iconFor(it.status), title: it.title, alt: it.title });
          m.bindPopup(popupHtml(it));
          cluster.addLayer(m);
          pts.push([it.lat, it.lng]);
        });
        if (pts.length && opts.fit !== false) map.fitBounds(pts, { padding: [40, 40], maxZoom: 15 });
        const counter = document.getElementById('map-count');
        if (counter) counter.textContent = data.results.length;
        const empty = document.getElementById('map-empty');
        if (empty) empty.hidden = data.results.length > 0;
      } catch (e) { /* network error: leave the map as it is */ }
    }
    load(opts.params || '');

    const form = document.getElementById(opts.filterForm || '');
    if (form) {
      const run = () => load(new URLSearchParams(new FormData(form)).toString().replace(/[^&=]+=(&|$)/g, ''));
      form.addEventListener('change', run);
      form.addEventListener('submit', (e) => { e.preventDefault(); run(); });
      form.addEventListener('reset', () => setTimeout(run, 0));
    }

    const search = document.getElementById('map-search');
    if (search) {
      search.closest('form')?.addEventListener('submit', async (e) => {
        e.preventDefault();
        const q = search.value.trim();
        if (!q) return;
        try {
          const r = await fetch('https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=np&q=' + encodeURIComponent(q));
          const j = await r.json();
          if (j[0]) map.flyTo([parseFloat(j[0].lat), parseFloat(j[0].lon)], 15);
        } catch (err) { /* offline */ }
      });
    }
    setTimeout(() => map.invalidateSize(), 250);
    return map;
  };

  // small static map on the issue detail page
  window.JN.initPinMap = function (id, lat, lng, status) {
    const el = document.getElementById(id);
    if (!el || !window.L) return;
    const map = baseMap(el, [lat, lng], 16);
    L.marker([lat, lng], { icon: iconFor(status) }).addTo(map);
  };
})();
