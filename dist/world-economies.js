import {dataCheckedAt, economies} from './world/catalog.js?v=20261210-world-five';
import {mountWorldDirectory} from './world/directory.js?v=20261211-phase2-maps-sources';
import {mountWorldIndicators} from './world/indicators.js?v=20261211-phase2-maps-sources';
import {mountEthnicityCoverage} from './world/ethnicity.js?v=20261211-phase2-maps-sources';

const main = document.querySelector('#main');
const snapshotDate = main.querySelector('#snapshot-date');
snapshotDate.textContent = dataCheckedAt
  ? `快照核對：${dataCheckedAt} · ${economies.length} 個經濟體 · 各指標期間各自不同`
  : '各指標按 WDI 實際發布期間顯示';

/* The shared topic navigation selects one global data view by URL hash. */
const panels = {
  comparison: main.querySelector('#comparison'),
  countries: main.querySelector('#countries'),
  aggregates: main.querySelector('#aggregates')
};

function resolveTabFromUrl() {
  const hash = location.hash;
  if (hash === '#countries' || hash === '#continents' || hash === '#ethnicity-coverage') return 'countries';
  if (hash === '#aggregates') return 'aggregates';
  if (hash === '#comparison') return 'comparison';
  const params = new URLSearchParams(location.search);
  if (params.has('indicator') || params.has('category')) return 'comparison';
  if (params.has('continent')) return 'countries';
  return 'comparison';
}

function activateTab(tabId) {
  const valid = Object.hasOwn(panels, tabId) ? tabId : 'comparison';
  for (const [id, panel] of Object.entries(panels)) {
    panel.hidden = id !== valid;
  }
  window.dispatchEvent(new CustomEvent('world-tab-change', {detail: {tab: valid}}));
}

const panelHashes = ['#comparison', '#countries', '#continents', '#ethnicity-coverage', '#aggregates'];
window.addEventListener('hashchange', () => {
  if (!panelHashes.includes(location.hash)) return;
  const active = resolveTabFromUrl();
  activateTab(active);
  const target = location.hash === '#ethnicity-coverage' ? main.querySelector('#ethnicity-coverage') : panels[active];
  requestAnimationFrame(() => {
    target.scrollIntoView({block: 'start'});
    target.focus({preventScroll: true});
  });
});
activateTab(resolveTabFromUrl());
/* 合併頁頂部是地圖；只帶 ?continent=／?indicator= 而無 hash 時，捲到對應面板。 */
if (!location.hash) {
  const params = new URLSearchParams(location.search);
  const initialPanel = params.has('continent') ? panels.countries : (params.has('indicator') || params.has('category')) ? panels.comparison : null;
  if (initialPanel) requestAnimationFrame(() => initialPanel.scrollIntoView({block: 'start'}));
}

const selectComparisonContinent = mountWorldIndicators(main);
mountWorldDirectory(main, selectComparisonContinent);
mountEthnicityCoverage(main);
