import {createLineChart} from './world/line-chart.js?v=20261203-resource-data';

function renderChart(card) {
  const plot = card.querySelector('[data-world-trend-plot]');
  if (!plot.hidden) return;
  const rows = [...card.querySelectorAll('tr[data-year]')].map(({dataset}) => [
    dataset.year, dataset.value === '' ? null : Number(dataset.value), dataset.break === 'true' ? 'B' : ''
  ]);
  const title = card.dataset.worldTrend;
  const chart = createLineChart({label: title}, rows);
  if (chart) {
    plot.replaceChildren(chart);
    plot.hidden = false;
  }
}

for (const card of document.querySelectorAll('[data-world-trend]')) {
  const history = card.closest('.world-study-history');
  if (history) {
    history.addEventListener('toggle', () => {
      if (history.open) renderChart(card);
    });
  }
  if (!history || history.open) renderChart(card);
}

function openLinkedHistory() {
  const target = document.getElementById(location.hash.slice(1));
  if (target?.matches('details.world-study-history')) target.open = true;
}

openLinkedHistory();
window.addEventListener('hashchange', openLinkedHistory);
