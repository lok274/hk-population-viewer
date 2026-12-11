import {records} from './population-data.js';
import {economy} from './economic-data.js';
import {getIndicator} from './indicator-data.js';
import {getTopic} from './us-economy-data.js?v=20261127-fiscal';
import {loadMapMode} from './home-map-data.js?v=20261207-visual';
import {compareEconomies, continentName, economies, economyHref, economyName, incomeName, localDetail} from './world/catalog.js?v=20261211-phase3-format';

const preview = document.querySelector('[data-region-preview]');
const metrics = document.querySelector('#preview-metrics');
const enter = document.querySelector('#preview-enter');
const officialLink = document.querySelector('#preview-official');
const economySearch = document.querySelector('#economy-preview-search');
const economySearchStatus = document.querySelector('[data-economy-search-status]');
const economyActions = document.querySelector('[data-economy-actions]');
const economyActionsLabel = document.querySelector('[data-economy-actions-label]');
/* 全頁只保留一個經濟體搜尋入口；揀咗經濟體之後，用下面三個動作
   分別去預覽、自選對照同目錄，唔再喺各面板重複搜尋框。 */
const regionEconomyCodes = {hk: 'HKG', cn: 'CHN', us: 'USA', jp: 'JPN'};
function updateEconomyActions(code, name) {
  if (!economyActions) return;
  economyActions.hidden = !code;
  if (!code) return;
  economyActions.dataset.code = code;
  economyActionsLabel.textContent = `已選：${name}（${code}）`;
}
const number = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});
const rate = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const exactNumber = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 6});
function quantity(value, unit) {
  if (value === null || !Number.isFinite(value)) return {number: '缺數', unit: '', exact: ''};
  let shown = value, shownUnit = unit, digits = unit === '%' ? 2 : 1;
  if (unit === '人' && Math.abs(value) >= 100_000_000) {
    shown = value / 100_000_000; shownUnit = '億人'; digits = 1;
  } else if (unit === '人' && Math.abs(value) >= 10_000) {
    shown = value / 10_000; shownUnit = '萬人';
  } else if (unit === '萬人' && Math.abs(value) >= 10_000) {
    shown = value / 10_000; shownUnit = '億人'; digits = 1;
  } else if (unit === '百萬歐元' && Math.abs(value) >= 1_000_000) {
    shown = value / 1_000_000; shownUnit = '萬億歐元'; digits = 1;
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
function miniChart(values, kind, label) {
  const shown = values.slice(-8);
  const points = shown.filter(Number.isFinite);
  if (!points.length) return null;
  const visual = document.createElement('span');
  visual.className = 'preview-visual';
  const low = Math.min(...points), high = Math.max(...points);
  const range = Math.max(high - low, Math.abs(high) * .15, 1);
  if (kind === 'bar') {
    visual.classList.add('preview-mini-bars');
    for (const value of points.slice(-6)) {
      const bar = document.createElement('i');
      bar.style.height = `${Math.max(8, (value - Math.min(0, low)) / Math.max(high - Math.min(0, low), 1) * 100)}%`;
      visual.append(bar);
    }
  } else if (kind === 'point') {
    visual.classList.add('preview-range', 'preview-point');
    visual.style.setProperty('--marker-position', `${Math.max(0, Math.min(100, (points[0] + 10) / 20 * 100))}%`);
    visual.title = '固定刻度：−10% 至 +10%；中間為 0%';
  } else if (kind === 'range') {
    visual.classList.add('preview-range');
    const position = (points.at(-1) - low) / range * 100;
    visual.style.setProperty('--marker-position', `${Math.max(0, Math.min(100, position))}%`);
  } else {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 120 38');
    svg.setAttribute('aria-hidden', 'true');
    let run = [];
    const flush = () => {
      if (run.length < 2) return;
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'polyline');
      line.setAttribute('points', run.map(([i, v]) => `${4 + i * 112 / Math.max(1, shown.length - 1)},${34 - (v - low) / range * 30}`).join(' '));
      svg.append(line);
    };
    shown.forEach((v, i) => { if (Number.isFinite(v)) run.push([i, v]); else { flush(); run = []; } });
    flush(); visual.append(svg);
  }
  visual.setAttribute('role', 'img');
  visual.setAttribute('aria-label', kind === 'point' ? `${label}：${points[0]}%，標於負 10% 至正 10% 刻度` : `${label}：${points.length} 個已發布數值的${kind === 'range' ? '相對位置' : '走勢'}；缺數不連線`);
  return visual;
}
function metric(label, value, period, source, change = '', visual = null) {
  const card = document.createElement('div');
  card.className = 'preview-metric';
  card.dataset.label = label;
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
  card.dataset.source = source;
  card.append(title, detail, amount);
  if (change) {
    const delta = document.createElement('em');
    delta.className = 'preview-change';
    delta.textContent = change;
    card.append(delta);
  }
  if (visual) {
    const chart = miniChart(visual.values, visual.kind, label);
    if (chart) card.append(chart);
  }
  return card;
}
function setMetrics(cards) {
  metrics.classList.toggle('is-world-economy', Boolean(preview.dataset.selectedEconomy));
  metrics.replaceChildren(...cards);
  const sources = document.querySelector('#preview-sources');
  sources.replaceChildren();
  const distinct = [...new Set(cards.map(card => card.dataset.source).filter(Boolean))];
  for (const source of distinct) {
    const link = document.createElement('a');
    link.href = source;
    const label = cards.find(card => card.dataset.source === source)?.dataset.label;
    link.textContent = (preview.dataset.selectedEconomy ? `${label} · 世界銀行 WDI` : sourceLabel(source)) + ' ↗';
    sources.append(link);
  }
}
function hkMetrics() {
  const pop = records.at(-1), gdp = economy.latestQuarter, jobs = getIndicator('unemployment').rolling.at(-1);
  const prior = records.at(-2);
  const populationChange = (pop.total.thousands / prior.total.thousands - 1) * 100;
  return [
    metric('年中人口', quantity(pop.total.thousands * 1000, '人'), `${pop.year} 年中 · ${pop.total.status}`, pop.total.source.url,
      `較 ${prior.year} 年中${populationChange >= 0 ? '增加' : '減少'}約 ${number.format(Math.abs(populationChange))}%`, {kind:'line', values:records.slice(-8).map(row => row.total.thousands)}),
    metric('實質 GDP 按年增長', quantity(gdp.yearOnYear.percent, '%'), `${gdp.year} 年第 ${gdp.quarter} 季 · ${gdp.yearOnYear.status}`, gdp.yearOnYear.source.url, '', {kind:'point', values:[gdp.yearOnYear.percent]}),
    metric('經季調失業率', quantity(jobs.value, '%'), `${jobs.period.startYear && jobs.period.startYear !== jobs.period.year ? `${jobs.period.startYear} 年 ${jobs.period.startMonth} 月至 ${jobs.period.year} 年 ${jobs.period.endMonth} 月` : `${jobs.period.year} 年 ${jobs.period.startMonth}–${jobs.period.endMonth} 月`} · ${jobs.status}`, jobs.source.url, '', {kind:'range', values:getIndicator('unemployment').rolling.map(row => row.value)}),
  ];
}
async function usMetrics() {
  const gdp = getTopic('output').series.gdpQuarter, jobs = getTopic('labour').series.unemployment;
  const g = gdp.observations.at(-1), j = jobs.observations.at(-1);
  const statuses = {published:'官方表列', revised:'修訂數字', estimate:'估算', preliminary:'初步數字', advance:'初值', effective:'政策生效'};
  const month = period => `${period.slice(0,4)} 年 ${Number(period.slice(5))} 月`;
  const cards = [
    metric('實質 GDP 按季增長', quantity(g.value, '%'), `${g.period.slice(0,4)} 年第 ${g.period.at(-1)} 季 · 年率化 · ${statuses[g.status] || g.status}`, g.sourceUrl, '', {kind:'bar', values:gdp.observations.slice(-6).map(row => row.value)}),
    metric('失業率 U-3', quantity(j.value, '%'), `${month(j.period)} · ${j.value === null ? '缺數' : (statuses[j.status] || j.status)}`, j.sourceUrl, '', {kind:'line', values:jobs.observations.slice(-8).map(row => row.value)}),
  ];
  try {
    const {worldEconomyHighlights} = await import('./world-economy-highlights.js?v=20261211-phase3-format');
    const popCard = worldEconomyHighlights.USA?.find(card => card.topic === 'population');
    if (popCard) {
      const latest = [...popCard.rows].reverse().find(row => Number.isFinite(row[1]));
      const period = latest ? `${latest[0]} 年 · WDI · 核對 ${popCard.checkedAt}` : `所列期間缺數 · 核對 ${popCard.checkedAt}`;
      cards.unshift(metric(popCard.label, quantity(latest?.[1] ?? null, popCard.unit), period, popCard.source, '', {kind: 'line', values: popCard.rows.slice(-8).map(row => row[1])}));
    } else {
      cards.unshift(metric('年中人口', quantity(null, '人'), 'WDI 暫無已公布數字', 'https://data.worldbank.org/indicator/SP.POP.TOTL'));
    }
  } catch (error) {
    console.error('US population highlight unavailable', error);
    cards.unshift(metric('年中人口', quantity(null, '人'), 'WDI 暫無已公布數字', 'https://data.worldbank.org/indicator/SP.POP.TOTL'));
  }
  return cards;
}
function chinaMetrics(chinaSnapshot, chinaPopulation) {
  const pop = {...chinaPopulation.population.at(-1), unit: '萬人'};
  const gdp = chinaSnapshot.highlights.gdpGrowth;
  const jobs = chinaSnapshot.topics.flatMap(topic => topic.series).find(entry => entry.id === 'urban-unemployment');
  return [
    metric('年末人口', quantity(pop.value, pop.unit), `${pop.period} · ${pop.status}`, pop.sourceUrl),
    metric('實質 GDP 增長', quantity(gdp.value, gdp.unit), `${gdp.period} · ${gdp.status}`, gdp.sourceUrl),
    jobs
      ? metric(jobs.label, quantity(jobs.value, jobs.unit), `${jobs.period} · ${jobs.status}`, jobs.sourceUrl)
      : metric('城鎮調查失業率', quantity(null, '%'), '暫無已公布數字', ''),
  ];
}
function japanMetrics(snapshot) {
  const find = id => snapshot.topics.flatMap(topic => topic.items).find(entry => entry.id === id && entry.value != null);
  return ['population', 'gdp-growth', 'unemployment'].map(id => find(id)).filter(Boolean)
    .map(item => metric(item.label, quantity(item.value, item.unit), `${item.period} · ${item.status}`, item.sourceUrl));
}
let selectionVersion = 0;
async function selectRegion(id) {
  const region = window.siteRegions.find(item => item.id === id);
  if (!region) return;
  const selectedVersion = ++selectionVersion;
  preview.dataset.selectedRegion = id;
  delete preview.dataset.selectedEconomy;
  updateEconomyActions(regionEconomyCodes[id], region.label);
  economySearch.value = '';
  economySearchStatus.textContent = '';
  document.querySelector('#preview-title').textContent = `${region.label} ${region.english}`;
  document.querySelector('#preview-description').textContent = region.summary;
  enter.href = region.href;
  enter.textContent = `進入${region.label}完整數據 →`;
  officialLink.hidden = true;
  document.querySelectorAll('[data-map-region]').forEach(link => {
    const item = window.siteRegions.find(entry => entry.id === link.dataset.mapRegion);
    link.classList.toggle('is-selected', link.dataset.mapRegion === id);
    link.setAttribute('aria-label', `選取${item.label}，查看摘要；再按摘要下方按鈕進入資料頁${link.dataset.mapDescription ? '；' + link.dataset.mapDescription : ''}`);
    if (!link.dataset.mapLevel) link.setAttribute('title', item.label);
  });
  document.querySelectorAll('[data-map-economy]:not([data-map-region])').forEach(link => link.classList.remove('is-selected'));
  try {
    if (id === 'sea') {
      const message = document.createElement('p');
      message.textContent = '東南亞各國資料按各自的期間及統計口徑顯示。';
      setMetrics([message]);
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
      setMetrics(cards);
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
      setMetrics(cards);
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
      setMetrics(chinaMetrics(snapshot.chinaSnapshot, population.chinaPopulation));
      return;
    }
    setMetrics(id === 'hk' ? hkMetrics() : id === 'us' ? await usMetrics() : []);
  } catch {
    if (selectedVersion !== selectionVersion) return;
    const p = document.createElement('p'); p.textContent = '摘要暫未能載入，可進入資料頁查看。'; metrics.replaceChildren(p);
  }
}
async function selectEconomy(code) {
  const country = economies.find(item => item.code === code);
  if (!country) return;
  const selectedVersion = ++selectionVersion;
  const name = economyName(code);
  delete preview.dataset.selectedRegion;
  preview.dataset.selectedEconomy = code;
  updateEconomyActions(code, name);
  economySearch.value = `${name}（${code}）`;
  economySearchStatus.textContent = '';
  document.querySelector('#preview-title').textContent = name === country.name ? name : `${name} ${country.name}`;
  document.querySelector('#preview-description').textContent = `${continentName(country.continent)} · ${incomeName(country.income)} · 世界銀行 WDI 可比數據`;
  enter.href = economyHref(code);
  enter.textContent = `查看${name}完整數據 →`;
  const detail = localDetail(code);
  if (detail) {
    officialLink.href = detail[0];
    officialLink.textContent = detail[1] + ' ↗';
  }
  officialLink.hidden = !detail;
  document.querySelectorAll('[data-map-region]').forEach(link => link.classList.remove('is-selected'));
  document.querySelectorAll('[data-map-economy]').forEach(link => link.classList.toggle('is-selected', link.dataset.mapEconomy === code));
  metrics.replaceChildren(document.createTextNode('正在載入世界銀行數據…'));
  try {
    const {worldEconomyHighlights} = await import('./world-economy-highlights.js?v=20261211-phase3-format');
    if (selectedVersion !== selectionVersion) return;
    const highlights = worldEconomyHighlights[code];
    if (!Array.isArray(highlights)) throw new Error('Economy highlights unavailable');
    const coreHighlights = ['population', 'economy', 'labour'].flatMap(topic => highlights.filter(card => card.topic === topic));
    setMetrics(coreHighlights.map(card => {
      const latest = [...card.rows].reverse().find(row => Number.isFinite(row[1]));
      const period = latest ? `${latest[0]} 年 · WDI · 核對 ${card.checkedAt}` : `所列期間缺數 · 核對 ${card.checkedAt}`;
      return metric(card.label, quantity(latest?.[1] ?? null, card.unit), period, card.source, '', {kind: 'line', values: card.rows.slice(-8).map(row => row[1])});
    }));
  } catch {
    if (selectedVersion !== selectionVersion) return;
    metrics.replaceChildren(document.createTextNode('摘要暫未能載入，可進入完整數據頁查看。'));
  }
}
const economyOptions = document.querySelector('#economy-preview-options');
for (const country of [...economies].sort(compareEconomies)) {
  const option = document.createElement('option');
  option.value = `${economyName(country.code)}（${country.code}）`;
  option.label = country.name;
  economyOptions.append(option);
}
function selectSearchedEconomy() {
  const query = economySearch.value.trim().toLocaleLowerCase();
  if (!query) return;
  const matches = economies.filter(country =>
    [`${economyName(country.code)}（${country.code}）`, economyName(country.code), country.name, country.code, country.iso2]
      .some(value => value?.toLocaleLowerCase() === query));
  if (matches.length === 1) selectEconomy(matches[0].code);
  else economySearchStatus.textContent = '請從建議中選擇經濟體，或輸入完整名稱或代碼。';
}
economySearch.addEventListener('change', selectSearchedEconomy);
economySearch.addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); selectSearchedEconomy(); } });
economySearch.addEventListener('input', () => { economySearchStatus.textContent = ''; });
economyActions?.addEventListener('click', event => {
  const action = event.target.closest('[data-economy-action]')?.dataset.economyAction;
  const code = economyActions.dataset.code;
  if (!action || !code) return;
  if (action === 'preview') {
    preview.scrollIntoView({block: 'start'});
    preview.focus({preventScroll: true});
  } else if (action === 'compare') {
    window.dispatchEvent(new CustomEvent('economy-add-compare', {detail: {code}}));
    if (location.hash !== '#comparison') location.hash = '#comparison';
    else document.querySelector('#comparison')?.scrollIntoView({block: 'start'});
  } else if (action === 'directory') {
    window.dispatchEvent(new CustomEvent('economy-show-directory', {detail: {code}}));
    if (location.hash !== '#countries') location.hash = '#countries';
    else document.querySelector('#countries')?.scrollIntoView({block: 'start'});
  }
});
document.querySelectorAll('[data-goto-economy-search]').forEach(button => {
  button.addEventListener('click', () => {
    economySearch.scrollIntoView({block: 'center'});
    economySearch.focus();
    economySearch.select();
  });
});
/* 重點經濟體掣由 site-navigation.js 動態建立，容器本身喺 HTML 固定存在，
   用委派直接選取地區。唔好再代理 click 地圖元素：中國／美國／日本
   嘅地圖目標係 SVG <g>，SVGElement 無 HTMLElement.click()，
   target.click() 會拋錯，令掣㩒完無反應（既有問題，非第二期回歸）。 */
document.querySelector('[data-map-highlights]')?.addEventListener('click', event => {
  const item = event.target.closest('.map-highlight[data-map-region]');
  if (item) selectRegion(item.dataset.mapRegion);
});
selectRegion('hk');
document.querySelector('[data-world-map]').addEventListener('map-ready', () => {
  if (preview.dataset.selectedEconomy) selectEconomy(preview.dataset.selectedEconomy);
  else selectRegion(preview.dataset.selectedRegion);
});
const mapCaption = document.querySelector('[data-map-data-caption]');
const mapLegend = document.querySelector('[data-map-data-legend]');
let mapModeVersion = 0;
async function showMapMode(mode) {
  const version = ++mapModeVersion;
  document.querySelectorAll('[data-map-mode]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mapMode === mode)));
  mapCaption.textContent = '正在載入世界銀行數據…';
  try {
    const {item, year, values, levels} = await loadMapMode(mode);
    if (version !== mapModeVersion) return;
    const show = () => {
      document.querySelectorAll('[data-map-region]').forEach(link => {
        const id = link.dataset.mapRegion;
        const value = values[id];
        if (Number.isFinite(value)) {
          link.dataset.mapLevel = String(levels[id]);
          link.dataset.mapDescription = `${year} 年${item.label} ${quantity(value, item.unit).number} ${quantity(value, item.unit).unit}`;
          link.setAttribute('title', `${window.siteRegions.find(region => region.id === id).label}：${quantity(value, item.unit).number} ${quantity(value, item.unit).unit}（${year}）`);
        } else {
          delete link.dataset.mapLevel;
          link.dataset.mapDescription = '此指標缺可比數據';
          link.setAttribute('title', `${window.siteRegions.find(region => region.id === id).label}：此指標沒有可比較的區域匯總`);
        }
        const valueEl = link.querySelector('[data-map-highlight-value]');
        if (valueEl) valueEl.textContent = Number.isFinite(value)
          ? `${quantity(value, item.unit).number} ${quantity(value, item.unit).unit}（${year}）`
          : '此指標缺可比數據';
        const region = window.siteRegions.find(region => region.id === id);
        link.setAttribute('aria-label', `選取${region.label}，查看摘要；再按摘要下方按鈕進入資料頁；${link.dataset.mapDescription}`);
      });
    };
    show();
    document.querySelector('[data-world-map]').addEventListener('map-ready', show, {once:true});
    /* 來源與 WDI 版本日期統一在頁底 #sources 說明，地圖下不再重複顯示，
       避免與頁頂「快照核對」日期並列造成混淆。 */
    mapCaption.textContent = `${item.label} · ${year} 年 · ${item.unit}（五個重點地區色階）`;
    mapLegend.hidden = false;
  } catch (error) {
    if (version !== mapModeVersion) return;
    mapCaption.textContent = '地圖數據暫時未能載入；仍可點選地區進入數據頁。';
    mapLegend.hidden = true;
    console.error(error);
  }
}
document.querySelector('.map-mode').addEventListener('click', event => {
  const mode = event.target.closest('[data-map-mode]')?.dataset.mapMode;
  if (mode) showMapMode(mode);
});
showMapMode('population');
document.querySelector('[data-world-map]').addEventListener('click', event => {
  const link = event.target.closest('[data-map-region], [data-map-economy]');
  if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  if (link.dataset.mapRegion) selectRegion(link.dataset.mapRegion);
  else selectEconomy(link.dataset.mapEconomy);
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
