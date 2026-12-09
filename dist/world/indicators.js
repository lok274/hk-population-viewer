import {aggregateName, aggregates, compareEconomies, continentName, economies, economyHref, economyName, incomeName, indicators, indicatorTopics} from './catalog.js?v=20261203-development-depth';
import {loadIndicator} from './snapshots.js?v=20261203-development-depth';
import {createLineChart, createObservationTableElement, fillContinentSelect, formatNumber, observationNote, safeSourceUrl, sourceLinkText, statusLabel} from '../world-economy-ui.js?v=20261209-visual';

const wdiIndicators = indicators.filter(item => item.comparable !== false);
const comparisonWhole = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 0});
const comparisonDecimal = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});

function formatComparisonNumber(value, unit) {
  if (value === null || value === undefined) return '缺數';
  const whole = unit === '人' || unit === '美元';
  if (value !== 0 && Math.abs(value) < (whole ? 0.5 : 0.005)) return formatNumber(value);
  return (whole ? comparisonWhole : comparisonDecimal).format(value);
}

function fillIndicatorSelect(select, available) {
  select.replaceChildren();
  const topics = new Map([...indicatorTopics, ['development', '對外依賴與價值鏈']]);
  for (const label of ['企業存活與職位', '各部門債務壓力', '長期財富']) topics.set(label, label);
  for (const [topic, label] of topics) {
    const group = document.createElement('optgroup');
    group.label = label;
    for (const item of available.filter(indicator => (indicator.comparisonGroup ?? indicator.topic) === topic)) {
      group.append(new Option(item.label + '（' + item.unit + '）', item.id));
    }
    if (group.children.length) select.append(group);
  }
}

export function mountWorldIndicators(root) {
  const comparableIndicators = new Map(wdiIndicators.map(item => [item.id, item]));
  const comparisonIndicator = root.querySelector('#comparison-indicator');
  const comparisonPeriod = root.querySelector('#comparison-period');
  const comparisonContinent = root.querySelector('#comparison-continent');
  const comparisonTable = root.querySelector('#comparison-table');
  const comparisonVisual = root.querySelector('#comparison-visual');
  const comparisonMap = root.querySelector('[data-comparison-map]');
  const comparisonRanking = root.querySelector('[data-comparison-ranking]');
  const comparisonSummary = root.querySelector('[data-comparison-summary]');
  const comparisonDefinition = root.querySelector('[data-comparison-definition]');
  const aggregateIndicator = root.querySelector('#aggregate-indicator');
  const aggregateGroup = root.querySelector('#aggregate-group');
  const aggregateSummary = root.querySelector('[data-aggregate-summary]');
  const aggregateChart = root.querySelector('[data-aggregate-chart]');
  const aggregateTable = root.querySelector('[data-aggregate-table]');
  const dataError = root.querySelector('#data-error');
  let comparisonRequest = 0;
  let aggregateRequest = 0;

  function optionForYear(item, countrySubset, chooseBest = false) {
    const coverage = new Map();
    for (const country of countrySubset) {
      for (const row of item.data[country.code] || []) {
        if (row[1] !== null) coverage.set(row[0], (coverage.get(row[0]) || 0) + 1);
      }
    }
    const years = [...coverage.keys()].sort((a, b) => b.localeCompare(a));
    const selectedYear = comparisonPeriod.value;
    comparisonPeriod.replaceChildren(...years.map(year => new Option(year, year)));
    if (!years.length) return;
    let best = years[0];
    for (const year of years) if (coverage.get(year) > coverage.get(best)) best = year;
    comparisonPeriod.value = chooseBest || !years.includes(selectedYear) ? best : selectedYear;
  }

  function renderComparisonTable(item, year, subset, provider) {
    const data = subset.map(country => {
      const row = (item.data[country.code] || []).find(entry => entry[0] === year);
      return {country, row};
    }).sort((a, b) => {
      const av = a.row?.[1], bv = b.row?.[1];
      if (av === null || av === undefined) return bv === null || bv === undefined ? compareEconomies(a.country, b.country) : 1;
      if (bv === null || bv === undefined) return -1;
      return bv - av;
    });
    const validValues = data.map(({row}) => row?.[1]).filter(Number.isFinite);
    const maximumMagnitude = Math.max(1e-9, ...validValues.map(Math.abs));
    const table = document.createElement('table');
    const caption = document.createElement('caption');
    const period = year ? [year, item.periodLabel].filter(Boolean).join(' · ') : '未有年份';
    caption.textContent = item.label + '（' + period + '）';
    const thead = document.createElement('thead'), header = document.createElement('tr');
    for (const [label, scope] of [['經濟體', 'col'], ['洲別', 'col'], ['收入組別', 'col'], ['數值', 'col'], ['來源狀態', 'col'], ['來源註記', 'col']]) {
      const th = document.createElement('th');
      th.scope = scope;
      th.textContent = label === '數值' ? '數值（' + item.unit + '）' : label;
      header.append(th);
    }
    thead.append(header);
    const tbody = document.createElement('tbody');
    for (const {country, row} of data) {
      const tr = document.createElement('tr');
      const name = document.createElement('th');
      name.scope = 'row';
      const link = document.createElement('a');
      link.href = economyHref(country.code);
      link.textContent = economyName(country.code);
      name.append(link);
      const continent = document.createElement('td'); continent.textContent = continentName(country.continent);
      const income = document.createElement('td'); income.textContent = incomeName(country.income);
      const value = document.createElement('td');
      value.className = 'comparison-value';
      const number = document.createElement('span');
      number.textContent = formatComparisonNumber(row?.[1], item.unit);
      if (Number.isFinite(row?.[1])) {
        const bar = document.createElement('i');
        bar.className = row[1] < 0 ? 'negative' : '';
        bar.style.width = `${Math.max(2, Math.abs(row[1]) / maximumMagnitude * 100)}%`;
        bar.setAttribute('aria-hidden', 'true');
        value.append(bar);
      }
      value.append(number);
      const status = document.createElement('td'); status.textContent = statusLabel(row, provider);
      const footnote = document.createElement('td'); footnote.className = 'sea-footnote'; footnote.textContent = observationNote(item, row);
      tr.append(name, continent, income, value, status, footnote);
      tbody.append(tr);
    }
    table.append(caption, thead, tbody);
    comparisonTable.replaceChildren(table);
    return data;
  }

  let mapTemplate;
  async function renderComparisonVisual(item, year, data, version) {
    const displayed = data.filter(({row}) => Number.isFinite(row?.[1]));
    const ranks = displayed.slice(0, 10);
    const magnitude = Math.max(1e-9, ...ranks.map(({row}) => Math.abs(row[1])));
    const list = document.createElement('ol');
    list.className = 'comparison-ranking';
    for (const {country, row} of ranks) {
      const li = document.createElement('li');
      const link = document.createElement('a'); link.href = economyHref(country.code); link.textContent = economyName(country.code);
      const track = document.createElement('span'); track.className = 'rank-track';
      const fill = document.createElement('i'); fill.style.width = `${Math.max(2, Math.abs(row[1]) / magnitude * 100)}%`;
      if (row[1] < 0) fill.className = 'negative';
      track.append(fill);
      const value = document.createElement('strong'); value.textContent = `${formatComparisonNumber(row[1], item.unit)} ${item.unit}`;
      li.append(link, track, value); list.append(li);
    }
    const title = document.createElement('h3'); title.textContent = `${year} 年前十名`;
    comparisonRanking.replaceChildren(title, list);
    if (!mapTemplate) {
      const response = await fetch('./world-map.svg?v=20261127');
      if (!response.ok) throw new Error('Comparison map unavailable');
      const parsed = new DOMParser().parseFromString(await response.text(), 'image/svg+xml');
      if (parsed.documentElement.localName !== 'svg') throw new Error('Invalid comparison map');
      mapTemplate = parsed.documentElement;
    }
    if (version !== comparisonRequest) return;
    const map = document.importNode(mapTemplate, true);
    map.setAttribute('role', 'img');
    map.setAttribute('aria-label', `${year} 年 ${item.label} 地圖；有數值的經濟體按當前篩選結果的相對四級色階顯示。準確數值見排行及完整表格。`);
    const byCode = new Map(displayed.map(({country, row}) => [country.code, row[1]]));
    const ordered = [...byCode.values()].sort((a,b) => a - b);
    for (const shape of map.querySelectorAll('[data-map-code]')) {
      const value = byCode.get(shape.dataset.mapCode);
      if (!Number.isFinite(value)) continue;
      shape.dataset.level = String(Math.min(4, Math.floor(ordered.indexOf(value) / ordered.length * 4) + 1));
      const label = economies.find(country => country.code === shape.dataset.mapCode);
      const tooltip = document.createElementNS('http://www.w3.org/2000/svg', 'title');
      tooltip.textContent = `${label ? economyName(label.code) : shape.dataset.mapCode}：${formatComparisonNumber(value, item.unit)} ${item.unit}`;
      shape.append(tooltip);
    }
    const caption = document.createElement('p');
    caption.textContent = `有值地區相對色階 · 缺數以灰色表示 · ${year} 年 · ${item.unit}`;
    comparisonMap.replaceChildren(map, caption);
  }

  async function renderComparison(chooseBestYear = false) {
    const version = ++comparisonRequest;
    const meta = comparableIndicators.get(comparisonIndicator.value);
    if (!meta) return;
    const continent = comparisonContinent.value;
    const subset = economies.filter(country => continent === 'all' || country.continent === continent);
    comparisonSummary.textContent = '正在載入 ' + meta.label + '…';
    try {
      const {item} = await loadIndicator(meta);
      if (version !== comparisonRequest) return;
      optionForYear(item, subset, chooseBestYear);
      const year = comparisonPeriod.value;
      const count = subset.filter(country => (item.data[country.code] || []).some(row => row[0] === year && row[1] !== null)).length;
      comparisonSummary.textContent = meta.label + ' · ' + (year ? year + ' 年' : '未有年份') + ' · ' + count + ' / ' + subset.length + ' 個經濟體有值 · ';
      comparisonDefinition.textContent = item.description;
      const provider = meta.provider ?? 'WDI';
      const url = safeSourceUrl(item.source, provider);
      if (url) {
        const source = document.createElement('a');
        source.href = url;
        source.textContent = sourceLinkText(provider);
        comparisonSummary.append(' ', source);
      }
      const data = renderComparisonTable(item, year, subset, provider);
      await renderComparisonVisual(item, year, data, version).catch(error => {
        if (version === comparisonRequest) comparisonMap.textContent = '地圖暫時未能載入；排行及完整表格仍可查看。';
        console.error(error);
      });
    } catch (error) {
      if (version !== comparisonRequest) return;
      dataError.hidden = false;
      comparisonSummary.textContent = '此指標暫時未能載入。';
      console.error(error);
    }
  }

  function populateAggregateControls() {
    for (const group of aggregates) {
      const type = group.kind === 'income' ? '收入組別' : '世界銀行地區';
      aggregateGroup.add(new Option(aggregateName(group) + ' · ' + type, group.code));
    }
    aggregateGroup.value = aggregates.some(group => group.code === 'WLD') ? 'WLD' : aggregates[0]?.code;
  }

  async function renderAggregate() {
    const version = ++aggregateRequest;
    const meta = comparableIndicators.get(aggregateIndicator.value);
    const code = aggregateGroup.value;
    if (!meta || !code) return;
    aggregateSummary.textContent = '正在載入官方匯總…';
    try {
      const {item, databaseUpdatedAt} = await loadIndicator(meta);
      if (version !== aggregateRequest) return;
      const rows = item.data[code] || [];
      const name = aggregateName(aggregates.find(group => group.code === code) || {code});
      aggregateSummary.textContent = name + ' · ' + item.label + ' · WDI 資料庫版本 ' + databaseUpdatedAt + '。' + item.description;
      const chart = createLineChart(item, rows, name + ' ' + item.label);
      aggregateChart.replaceChildren();
      if (chart) aggregateChart.append(chart);
      const table = createObservationTableElement(item, rows, name + ' · ' + item.label, {formatValue: formatComparisonNumber, unitInHeader: true});
      const source = document.createElement('p');
      const link = document.createElement('a');
      link.href = item.source;
      link.textContent = '世界銀行 WDI 指標資料 ↗';
      source.append(link);
      aggregateTable.replaceChildren(table, source);
    } catch (error) {
      if (version !== aggregateRequest) return;
      dataError.hidden = false;
      aggregateSummary.textContent = '此官方匯總暫時未能載入。';
      console.error(error);
    }
  }

  fillContinentSelect(comparisonContinent);
  fillIndicatorSelect(comparisonIndicator, [...comparableIndicators.values()]);
  fillIndicatorSelect(aggregateIndicator, wdiIndicators);
  populateAggregateControls();
  if (comparableIndicators.has('population')) comparisonIndicator.value = 'population';
  if (comparableIndicators.has('gdp-growth')) aggregateIndicator.value = 'gdp-growth';

  comparisonIndicator.addEventListener('change', () => renderComparison(true));
  root.querySelector('.comparison-view-switch').addEventListener('click', event => {
    const view = event.target.closest('[data-comparison-view]')?.dataset.comparisonView;
    if (!view) return;
    comparisonVisual.hidden = view !== 'visual';
    comparisonTable.hidden = view !== 'table';
    root.querySelectorAll('[data-comparison-view]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.comparisonView === view)));
  });
  comparisonPeriod.addEventListener('change', () => renderComparison());
  comparisonContinent.addEventListener('change', () => renderComparison());
  aggregateIndicator.addEventListener('change', renderAggregate);
  aggregateGroup.addEventListener('change', renderAggregate);
  renderComparison(true);
  renderAggregate();

  function addIndicators(load, key, label) {
    load.then(module => {
      const selected = comparisonIndicator.value;
      for (const item of module[key]) {
        if (item.comparable !== false) comparableIndicators.set(item.id, item);
      }
      fillIndicatorSelect(comparisonIndicator, [...comparableIndicators.values()]);
      comparisonIndicator.value = selected;
    }).catch(error => {
      const notice = document.createElement('p');
      notice.className = 'us-notice';
      notice.textContent = label + '比較選項暫時未能載入。';
      comparisonSummary.before(notice);
      console.error(error);
    });
  }
  addIndicators(import('../world-economy-data/resource-energy-use-catalog.js?v=20261203-development-depth'),
    'resourceEnergyIndicators', '聯合國能源');
  addIndicators(import('../world-economy-data/development-trade-exposure-catalog.js?v=20261203-development-depth'),
    'tradeExposureIndicators', '出口集中度');
  addIndicators(import('../world-economy-data/development-value-chain-catalog.js?v=20261203-development-depth'),
    'valueChainIndicators', '貿易增加值');
  addIndicators(import('../world-economy-data/development-enterprise-catalog.js?v=20261203-development-depth'),
    'enterpriseIndicators', '企業存活與職位');
  addIndicators(import('../world-economy-data/development-sector-debt-catalog.js?v=20261203-development-depth'),
    'sectorDebtIndicators', '各部門債務壓力');
  addIndicators(import('../world-economy-data/development-wealth-catalog.js?v=20261203-development-depth'),
    'wealthIndicators', '長期財富');

  return function selectComparisonContinent(code) {
    comparisonContinent.value = code;
    renderComparison();
  };
}
