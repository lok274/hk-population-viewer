import {records} from './population-data.js';
import {economy} from './economic-data.js';
import {getIndicator} from './indicator-data.js';
import {getTopic} from './us-economy-data.js?v=20261127-fiscal';

const preview = document.querySelector('[data-region-preview]');
const metrics = document.querySelector('#preview-metrics');
const enter = document.querySelector('#preview-enter');
const number = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});
const rate = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const exactNumber = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 6});
function quantity(value, unit) {
  if (value === null || !Number.isFinite(value)) return {number: '—', unit: '', exact: ''};
  let shown = value, shownUnit = unit, digits = unit === '%' ? 2 : 1;
  if (unit === '人' && Math.abs(value) >= 100_000_000) {
    shown = value / 100_000_000; shownUnit = '億人'; digits = 2;
  } else if (unit === '人' && Math.abs(value) >= 10_000) {
    shown = value / 10_000; shownUnit = '萬人';
  } else if (unit === '萬人' && Math.abs(value) >= 10_000) {
    shown = value / 10_000; shownUnit = '億人'; digits = 2;
  } else if (unit === '百萬歐元' && Math.abs(value) >= 1_000_000) {
    shown = value / 1_000_000; shownUnit = '萬億歐元'; digits = 2;
  }
  return {
    number: new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: digits}).format(shown),
    unit: shownUnit,
    exact: `${exactNumber.format(value)} ${unit}`,
  };
}
function sourceLabel(source) {
  const url = new URL(source);
  const host = url.hostname;
  if (host.endsWith('censtatd.gov.hk')) return '政府統計處表 ' + (url.searchParams.get('id') || '');
  if (host.endsWith('stats.gov.cn')) return '中國國家統計局';
  if (host.endsWith('eurostat.ec.europa.eu') || host === 'ec.europa.eu') return 'Eurostat';
  if (host.endsWith('stat.go.jp')) return '日本統計局';
  if (host.endsWith('e-stat.go.jp')) return '日本統計 Dashboard';
  if (host.endsWith('esri.cao.go.jp')) return '日本內閣府';
  if (host.endsWith('mhlw.go.jp')) return '日本厚生勞動省';
  if (host.endsWith('bea.gov')) return '美國經濟分析局';
  if (host.endsWith('bls.gov')) return '美國勞工統計局';
  if (host.endsWith('federalreserve.gov')) return '美國聯儲局';
  return host.replace(/^www\./, '');
}
function metric(label, value, period, source, change = '') {
  const card = document.createElement('div');
  card.className = 'preview-metric';
  const title = document.createElement('span'); title.textContent = label;
  const amount = document.createElement('strong');
  const figure = document.createElement('span'); figure.textContent = value.number;
  figure.className = 'preview-number';
  const unit = document.createElement('span'); unit.textContent = value.unit;
  unit.className = 'preview-unit';
  amount.append(figure, unit);
  if (value.exact && value.exact !== `${value.number} ${value.unit}`) {
    amount.title = '原值：' + value.exact;
    amount.setAttribute('aria-label', `${value.number} ${value.unit}；原值 ${value.exact}`);
  }
  const detail = document.createElement('small'); detail.textContent = period;
  const link = document.createElement('a'); link.href = source; link.textContent = '來源：' + sourceLabel(source) + ' ↗';
  card.append(title, detail, amount);
  if (change) {
    const delta = document.createElement('em');
    delta.className = 'preview-change';
    delta.textContent = change;
    card.append(delta);
  }
  card.append(link);
  return card;
}
function hkMetrics() {
  const pop = records.at(-1), gdp = economy.latestQuarter, jobs = getIndicator('unemployment').rolling.at(-1);
  const prior = records.at(-2);
  const populationChange = (pop.total.thousands / prior.total.thousands - 1) * 100;
  return [
    metric('年中人口', quantity(pop.total.thousands * 1000, '人'), `${pop.year} 年中 · ${pop.total.status}`, pop.total.source.url,
      `較 ${prior.year} 年中${populationChange >= 0 ? '增加' : '減少'}約 ${number.format(Math.abs(populationChange))}%`),
    metric('實質 GDP 按年增長', quantity(gdp.yearOnYear.percent, '%'), `${gdp.year} 年第 ${gdp.quarter} 季 · ${gdp.yearOnYear.status}`, gdp.yearOnYear.source.url),
    metric('經季調失業率', quantity(jobs.value, '%'), `${jobs.period.startYear && jobs.period.startYear !== jobs.period.year ? `${jobs.period.startYear} 年 ${jobs.period.startMonth} 月至 ${jobs.period.year} 年 ${jobs.period.endMonth} 月` : `${jobs.period.year} 年 ${jobs.period.startMonth}–${jobs.period.endMonth} 月`} · ${jobs.status}`, jobs.source.url),
  ];
}
function usMetrics() {
  const gdp = getTopic('output').series.gdpQuarter, jobs = getTopic('labour').series.unemployment, rates = getTopic('rates').series;
  const g = gdp.observations.at(-1), j = jobs.observations.at(-1), lo = rates.targetLow.observations.at(-1), hi = rates.targetHigh.observations.at(-1);
  const statuses = {published:'官方表列', revised:'修訂數字', estimate:'估算', preliminary:'初步數字', advance:'初值', effective:'政策生效'};
  const month = period => `${period.slice(0,4)} 年 ${Number(period.slice(5))} 月`;
  return [
    metric('實質 GDP 按季增長', quantity(g.value, '%'), `${g.period.slice(0,4)} 年第 ${g.period.at(-1)} 季 · 年率化 · ${statuses[g.status] || g.status}`, g.sourceUrl),
    metric('失業率 U-3', quantity(j.value, '%'), `${month(j.period)} · ${j.value === null ? '缺數' : (statuses[j.status] || j.status)}`, j.sourceUrl),
    metric('聯邦基金目標區間', {number: rate.format(lo.value) + '–' + rate.format(hi.value), unit: '%', exact: ''}, `${lo.period} 生效`, lo.sourceUrl),
  ];
}
function chinaMetrics(chinaSnapshot, chinaPopulation) {
  const labels = {population: '年末人口', gdpGrowth: '實質 GDP 增長', cpi: '居民消費價格變動'};
  return Object.entries(labels).map(([key, label]) => {
    const item = key === 'population' ? {...chinaPopulation.population.at(-1), unit: '萬人'} : chinaSnapshot.highlights[key];
    return metric(label, quantity(item.value, item.unit), `${item.period} · ${item.status}`, item.sourceUrl);
  });
}
function japanMetrics(snapshot) {
  return ['population', 'economy', 'living'].flatMap(id => {
    const item = snapshot.topics.find(topic => topic.id === id)?.items.find(entry => entry.value != null);
    if (!item) return [];
    return [metric(item.label, quantity(item.value, item.unit), `${item.period} · ${item.status}`, item.sourceUrl)];
  });
}
let selectionVersion = 0;
async function selectRegion(id) {
  const region = window.siteRegions.find(item => item.id === id);
  if (!region) return;
  const selectedVersion = ++selectionVersion;
  preview.dataset.selectedRegion = id;
  document.querySelector('#preview-title').textContent = `${region.label} ${region.english}`;
  document.querySelector('#preview-description').textContent = region.summary;
  enter.href = region.href;
  enter.textContent = `進入${region.label}完整數據 →`;
  document.querySelectorAll('[data-map-region]').forEach(link => {
    const item = window.siteRegions.find(entry => entry.id === link.dataset.mapRegion);
    link.classList.toggle('is-selected', link.dataset.mapRegion === id);
    link.setAttribute('aria-label', `選取${item.label}，查看摘要；雙擊進入資料頁`);
    link.title = item.label;
  });
  document.querySelectorAll('[data-quick-region]').forEach(button => {
    button.setAttribute('aria-pressed', String(button.dataset.quickRegion === id));
  });
  try {
    if (id === 'sea') {
      const message = document.createElement('p');
      message.textContent = '東南亞各國資料按各自的期間及統計口徑顯示。';
      metrics.replaceChildren(message);
      return;
    }
    if (id === 'eu') {
      const loading = document.createElement('p');
      loading.textContent = '正在載入歐盟摘要…';
      metrics.replaceChildren(loading);
      const {euCore} = await import('./eu-core-snapshot.js');
      if (selectedVersion !== selectionVersion) return;
      const items = euCore.topics.flatMap(topic => topic.items);
      const cards = ['population', 'gdp', 'unemployment'].map(key => items.find(item => item.id === key)).filter(item => item && item.value !== null).map(item => metric(item.label, quantity(item.value, item.unit), `${item.period} · ${item.status}`, item.sourceUrl));
      if (!cards.length) throw new Error('EU summary unavailable');
      metrics.replaceChildren(...cards);
      return;
    }
    if (id === 'jp') {
      const loading = document.createElement('p');
      loading.textContent = '正在載入日本摘要…';
      metrics.replaceChildren(loading);
      const {japanSnapshot} = await import('./japan-snapshot.js');
      if (selectedVersion !== selectionVersion) return;
      const cards = japanMetrics(japanSnapshot);
      if (!cards.length) throw new Error('Japan summary unavailable');
      metrics.replaceChildren(...cards);
      return;
    }
    if (id === 'cn') {
      const loading = document.createElement('p');
      loading.textContent = '正在載入中國內地摘要…';
      metrics.replaceChildren(loading);
      const [snapshot, population] = await Promise.all([
        import('./china-snapshot.js?v=20261130-china'),
        import('./china-population-snapshot.js')
      ]);
      if (selectedVersion !== selectionVersion) return;
      metrics.replaceChildren(...chinaMetrics(snapshot.chinaSnapshot, population.chinaPopulation));
      return;
    }
    metrics.replaceChildren(...(id === 'hk' ? hkMetrics() : id === 'us' ? usMetrics() : []));
  } catch {
    if (selectedVersion !== selectionVersion) return;
    const p = document.createElement('p'); p.textContent = '摘要暫未能載入，可進入資料頁查看。'; metrics.replaceChildren(p);
  }
}
const quickLinks = document.querySelector('[data-map-quick-links]');
for (const region of window.siteRegions.filter(item => item.map)) {
  const button = document.createElement('button');
  button.type = 'button';
  button.dataset.quickRegion = region.id;
  button.textContent = region.label;
  button.addEventListener('click', () => selectRegion(region.id));
  quickLinks.append(button);
}
selectRegion('hk');
document.querySelector('[data-world-map]').addEventListener('map-ready', () => selectRegion(preview.dataset.selectedRegion));
document.querySelector('[data-world-map]').addEventListener('click', event => {
  const link = event.target.closest('[data-map-region]');
  if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  selectRegion(link.dataset.mapRegion);
});
document.querySelector('[data-world-map]').addEventListener('dblclick', event => {
  const link = event.target.closest('[data-map-region]');
  if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  window.location.assign(new URL(link.getAttribute('href'), location.href).href);
});

const mapViewport = document.querySelector('[data-world-map]');
const mapControls = document.querySelector('[data-map-controls]');
const mapScaleLabel = document.querySelector('[data-map-scale]');
const mapPanControls = document.querySelector('[data-map-pan-controls]');
const zoomLevels = [1, 1.5, 2, 3];
let zoomIndex = 0, mapX = 0, mapY = 0;
let drag = null, suppressMapClick = false;
function paintMap() {
  const content = mapViewport.querySelector('.world-map-content');
  if (!content) return;
  const scale = zoomLevels[zoomIndex], width = mapViewport.clientWidth, height = mapViewport.clientHeight;
  mapX = Math.max(width * (1 - scale), Math.min(0, mapX));
  mapY = Math.max(height * (1 - scale), Math.min(0, mapY));
  content.style.transform = `translate(${mapX}px, ${mapY}px) scale(${scale})`;
  content.style.setProperty('--marker-scale', String(1 / scale));
  mapScaleLabel.textContent = `${Math.round(scale * 100)}%`;
  mapControls.querySelector('[data-map-zoom="out"]').disabled = zoomIndex === 0;
  mapControls.querySelector('[data-map-zoom="in"]').disabled = zoomIndex === zoomLevels.length - 1;
  mapControls.querySelector('[data-map-zoom="reset"]').disabled = zoomIndex === 0;
  mapPanControls.hidden = zoomIndex === 0;
  if (zoomIndex === 0) mapPanControls.open = false;
  document.querySelector('[data-map-hint]').hidden = zoomIndex === 0;
  mapViewport.classList.toggle('is-zoomed', zoomIndex > 0);
}
function centerRegion(id) {
  const region = window.siteRegions.find(item => item.id === id);
  if (!region?.map) return;
  const scale = zoomLevels[zoomIndex];
  mapX = mapViewport.clientWidth * (0.5 - (region.map.longitude + 180) / 360 * scale);
  mapY = mapViewport.clientHeight * (0.5 - (90 - region.map.latitude) / 180 * scale);
  paintMap();
}
function initializeMapControls() { mapControls.hidden = false; paintMap(); }
mapViewport.addEventListener('map-ready', initializeMapControls);
if (!mapViewport.hidden) initializeMapControls();
mapControls.addEventListener('click', event => {
  const zoom = event.target.closest('[data-map-zoom]')?.dataset.mapZoom;
  const pan = event.target.closest('[data-map-pan]')?.dataset.mapPan;
  if (zoom) {
    zoomIndex = zoom === 'reset' ? 0 : Math.max(0, Math.min(zoomLevels.length - 1, zoomIndex + (zoom === 'in' ? 1 : -1)));
    centerRegion(preview.dataset.selectedRegion);
  } else if (pan) {
    const step = mapViewport.clientWidth * 0.25;
    if (pan === 'left') mapX += step;
    if (pan === 'right') mapX -= step;
    if (pan === 'up') mapY += step;
    if (pan === 'down') mapY -= step;
    paintMap();
  }
});
mapViewport.addEventListener('focusin', event => {
  const region = event.target.closest('[data-map-region]');
  if (region && zoomIndex) centerRegion(region.dataset.mapRegion);
});
mapViewport.addEventListener('pointerdown', event => {
  suppressMapClick = false;
  if (!zoomIndex || event.button !== 0) return;
  drag = {id: event.pointerId, x: event.clientX, y: event.clientY, mapX, mapY, moved: false};
});
mapViewport.addEventListener('pointermove', event => {
  if (!drag || drag.id !== event.pointerId) return;
  const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
  if (!drag.moved && Math.hypot(dx, dy) > 6) {
    drag.moved = true;
    mapViewport.setPointerCapture(event.pointerId);
  }
  if (drag.moved) { mapX = drag.mapX + dx; mapY = drag.mapY + dy; paintMap(); }
});
mapViewport.addEventListener('pointerup', event => {
  if (drag?.id !== event.pointerId) return;
  suppressMapClick = drag.moved;
  drag = null;
});
mapViewport.addEventListener('pointercancel', () => { drag = null; });
mapViewport.addEventListener('click', event => {
  if (suppressMapClick) { event.preventDefault(); event.stopImmediatePropagation(); suppressMapClick = false; }
}, true);
window.addEventListener('resize', paintMap);
