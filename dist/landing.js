import {records} from './population-data.js';
import {economy} from './economic-data.js';
import {getIndicator} from './indicator-data.js';
import {getTopic} from './us-economy-data.js?v=20261127-fiscal';

const preview = document.querySelector('[data-region-preview]');
const metrics = document.querySelector('#preview-metrics');
const enter = document.querySelector('#preview-enter');
const number = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});
const rate = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 2, maximumFractionDigits: 2});
function metric(label, value, period, source) {
  const card = document.createElement('div');
  card.className = 'preview-metric';
  const title = document.createElement('span'); title.textContent = label;
  const amount = document.createElement('strong'); amount.textContent = value;
  const detail = document.createElement('small'); detail.textContent = period;
  const link = document.createElement('a'); link.href = source; link.textContent = '官方來源 ↗';
  card.append(title, amount, detail, link);
  return card;
}
function hkMetrics() {
  const pop = records.at(-1), gdp = economy.latestQuarter, jobs = getIndicator('unemployment').rolling.at(-1);
  return [
    metric('年中人口', new Intl.NumberFormat('zh-Hant-HK').format(pop.total.thousands * 1000) + ' 人', `${pop.year} 年中 · ${pop.total.status}`, pop.total.source.url),
    metric('實質 GDP 按年增長', number.format(gdp.yearOnYear.percent) + '%', `${gdp.year} 年第 ${gdp.quarter} 季 · ${gdp.yearOnYear.status}`, gdp.yearOnYear.source.url),
    metric('經季調失業率', number.format(jobs.value) + '%', `${jobs.period.startYear && jobs.period.startYear !== jobs.period.year ? `${jobs.period.startYear} 年 ${jobs.period.startMonth} 月至 ${jobs.period.year} 年 ${jobs.period.endMonth} 月` : `${jobs.period.year} 年 ${jobs.period.startMonth}–${jobs.period.endMonth} 月`} · ${jobs.status}`, jobs.source.url),
  ];
}
function usMetrics() {
  const gdp = getTopic('output').series.gdpQuarter, jobs = getTopic('labour').series.unemployment, rates = getTopic('rates').series;
  const g = gdp.observations.at(-1), j = jobs.observations.at(-1), lo = rates.targetLow.observations.at(-1), hi = rates.targetHigh.observations.at(-1);
  const statuses = {published:'官方表列', revised:'修訂數字', estimate:'估算', preliminary:'初步數字', advance:'初值', effective:'政策生效'};
  const month = period => `${period.slice(0,4)} 年 ${Number(period.slice(5))} 月`;
  return [
    metric('實質 GDP 按季增長', number.format(g.value) + '%', `${g.period.slice(0,4)} 年第 ${g.period.at(-1)} 季 · 年率化 · ${statuses[g.status] || g.status}`, g.sourceUrl),
    metric('失業率 U-3', j.value === null ? '—' : number.format(j.value) + '%', `${month(j.period)} · ${j.value === null ? '缺數' : (statuses[j.status] || j.status)}`, j.sourceUrl),
    metric('聯邦基金目標區間', rate.format(lo.value) + '–' + rate.format(hi.value) + '%', `${lo.period} 生效`, lo.sourceUrl),
  ];
}
function chinaMetrics(chinaSnapshot, chinaPopulation) {
  const labels = {population: '年末人口', gdpGrowth: '實質 GDP 增長', cpi: '居民消費價格變動'};
  const formatter = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 6});
  return Object.entries(labels).map(([key, label]) => {
    const item = key === 'population' ? {...chinaPopulation.population.at(-1), unit: '萬人'} : chinaSnapshot.highlights[key];
    const value = item.value === null ? '未有數據' : formatter.format(item.value) + ' ' + item.unit;
    return metric(label, value, `${item.period} · ${item.status}`, item.sourceUrl);
  });
}
function japanMetrics(snapshot) {
  return ['population', 'economy', 'living'].flatMap(id => {
    const item = snapshot.topics.find(topic => topic.id === id)?.items.find(entry => entry.value != null);
    if (!item) return [];
    return [metric(item.label, `${number.format(item.value)} ${item.unit}`, `${item.period} · ${item.status}`, item.sourceUrl)];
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
  document.querySelector('#preview-code').textContent = region.id.toUpperCase();
  enter.href = region.href;
  enter.textContent = `進入${region.label}完整數據 →`;
  document.querySelectorAll('[data-map-region]').forEach(link => {
    const item = window.siteRegions.find(entry => entry.id === link.dataset.mapRegion);
    link.classList.toggle('is-selected', link.dataset.mapRegion === id);
    link.setAttribute('aria-label', `選取${item.label}，查看摘要；雙擊進入資料頁`);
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
      const cards = ['population', 'gdp', 'unemployment'].map(key => items.find(item => item.id === key)).filter(item => item && item.value !== null).map(item => metric(item.label, `${number.format(item.value)} ${item.unit}`, `${item.period} · ${item.status}`, item.sourceUrl));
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
