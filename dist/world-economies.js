import {dataCheckedAt, economies} from './world/catalog.js?v=20261211-phase3-format';
import {mountWorldDirectory} from './world/directory.js?v=20261212-unified-globe';
import {mountWorldIndicators} from './world/indicators.js?v=20261212-reading-ui';
import {mountEthnicityCoverage} from './world/ethnicity.js?v=20261211-concise';

const main = document.querySelector('#main');
const snapshotDate = main.querySelector('#snapshot-date');
snapshotDate.textContent = dataCheckedAt
  ? `全球 WDI 共用快照最近更新：${dataCheckedAt} · ${economies.length} 個經濟體 · 各指標統計期間各自不同`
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
  if (hash === '#comparison' || hash === '#world-economies') return 'comparison';
  const params = new URLSearchParams(location.search);
  if (['indicator', 'category', 'year', 'compare', 'view'].some(key => params.has(key))) return 'comparison';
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

const panelHashes = ['#world-economies', '#comparison', '#countries', '#continents', '#ethnicity-coverage', '#aggregates'];
window.addEventListener('hashchange', () => {
  if (!location.hash) {
    activateTab(resolveTabFromUrl());
    return;
  }
  if (!panelHashes.includes(location.hash)) return;
  const active = resolveTabFromUrl();
  activateTab(active);
  const target = main.querySelector(location.hash === '#continents' ? '#countries' : location.hash);
  requestAnimationFrame(() => {
    target.scrollIntoView({block: 'start'});
    target.focus({preventScroll: true});
  });
});
activateTab(resolveTabFromUrl());
if (!location.hash) {
  const params = new URLSearchParams(location.search);
  const initialPanel = ['continent','indicator','category','year','compare','view'].some(key => params.has(key))
    ? panels[resolveTabFromUrl()] : null;
  if (initialPanel) requestAnimationFrame(() => initialPanel.scrollIntoView({block: 'start'}));
}

const selectComparisonContinent = mountWorldIndicators(main);
mountWorldDirectory(main, selectComparisonContinent);
mountEthnicityCoverage(main);
