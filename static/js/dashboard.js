/* Charts (Chart.js) for the public statistics page and the staff dashboard. */
(function () {
  'use strict';
  if (!window.Chart) return;
  const lang = document.documentElement.lang === 'en' ? 'en' : 'ne';
  const cssVar = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const readData = (id) => { const el = document.getElementById(id); return el ? JSON.parse(el.textContent) : null; };
  const PALETTE = ['#1E2A5A', '#F4A300', '#2F6FD0', '#1B8F62', '#7A55D6', '#E9704A', '#0F8B8D', '#B5446E', '#8A6D3B', '#5D6486'];
  const charts = [];

  function applyDefaults() {
    Chart.defaults.color = cssVar('--muted');
    Chart.defaults.borderColor = cssVar('--line');
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    Chart.defaults.font.size = 13;
  }
  const digits = (n) => (lang === 'ne' ? String(n).replace(/\d/g, (d) => '०१२३४५६७८९'[d]) : n);
  const noData = (canvas) => {
    const wrap = canvas.parentElement;
    wrap.innerHTML = `<div class="empty"><i class="ti ti-chart-bar"></i>${lang === 'ne' ? 'देखाउन डाटा छैन।' : 'No data to show yet.'}</div>`;
  };

  function build() {
    charts.forEach((c) => c.destroy());
    charts.length = 0;
    applyDefaults();
    const chart = readData('chart-data');
    if (!chart) return;

    const cat = document.getElementById('chart-category');
    if (cat && chart.categories) {
      if (!chart.categories.values.length) noData(cat);
      else charts.push(new Chart(cat, {
        type: 'doughnut',
        data: { labels: chart.categories[lang], datasets: [{ data: chart.categories.values, backgroundColor: chart.categories.colors.map((c, i) => c || PALETTE[i % PALETTE.length]), borderColor: cssVar('--surface'), borderWidth: 3, hoverOffset: 10 }] },
        options: { cutout: '62%', plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, padding: 14 } } }, animation: { animateRotate: true, duration: 1100 } },
      }));
    }

    const tole = document.getElementById('chart-tole');
    if (tole && chart.toles) {
      if (!chart.toles.values.length) noData(tole);
      else charts.push(new Chart(tole, {
        type: 'bar',
        data: { labels: chart.toles[lang], datasets: [{ data: chart.toles.values, backgroundColor: '#1E2A5A', hoverBackgroundColor: '#F4A300', borderRadius: 8, maxBarThickness: 44 }] },
        options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0, callback: digits } }, x: { grid: { display: false } } }, animation: { duration: 1000 } },
      }));
    }

    const monthly = document.getElementById('chart-monthly');
    if (monthly && chart.monthly) {
      if (!chart.monthly.values.length) noData(monthly);
      else charts.push(new Chart(monthly, {
        type: 'line',
        data: { labels: chart.monthly.labels, datasets: [{ data: chart.monthly.values, borderColor: '#F4A300', backgroundColor: 'rgba(244,163,0,.18)', fill: true, tension: .38, pointRadius: 4, pointBackgroundColor: '#1E2A5A', borderWidth: 3 }] },
        options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0, callback: digits } }, x: { grid: { display: false } } }, animation: { duration: 1200 } },
      }));
    }

    const status = document.getElementById('chart-status');
    if (status && chart.status) {
      if (!chart.status.values.length) noData(status);
      else charts.push(new Chart(status, {
        type: 'doughnut',
        data: { labels: chart.status['labels_' + lang], datasets: [{ data: chart.status.values, backgroundColor: PALETTE, borderColor: cssVar('--surface'), borderWidth: 3 }] },
        options: { cutout: '62%', plugins: { legend: { position: 'bottom', labels: { boxWidth: 12 } } } },
      }));
    }
  }
  build();
  document.addEventListener('themechange', build);
})();
