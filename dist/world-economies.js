import {worldEconomyCatalog} from './world-economies-catalog.js?v=20261203-development';
import {
  aggregateName, continentName, createLineChart, createObservationTable,
  economyName, formatNumber, incomeName, loadWorldTopic, statusLabel
} from './world-economy-ui.js?v=20261203-development';

const countries = worldEconomyCatalog.economies;
const aggregates = worldEconomyCatalog.aggregates;
const indicators = worldEconomyCatalog.indicators;
const continentCodes = ['africa', 'asia', 'europe', 'north-america', 'south-america', 'oceania', 'antarctica'];
const topics = [
  ['population', '人口'], ['economy', '經濟'], ['prices', '物價'], ['labour', '就業'],
  ['living', '民生'], ['education', '教育'], ['health', '健康'], ['fiscal', '公共財政'],
  ['industry', '行業'], ['technology', '科技'], ['environment', '環境'], ['energy', '能源'], ['geography', '地理']
];
const byIndicator = new Map(indicators.map(item => [item.id, item]));
const formatter = new Intl.Collator('zh-Hant-HK');
const search = document.querySelector('#economy-search');
const continentFilter = document.querySelector('#continent-filter');
const incomeFilter = document.querySelector('#income-filter');
const directory = document.querySelector('[data-economy-list]');
const directorySummary = document.querySelector('[data-directory-summary]');
const comparisonIndicator = document.querySelector('#comparison-indicator');
const comparisonPeriod = document.querySelector('#comparison-period');
const comparisonContinent = document.querySelector('#comparison-continent');
const comparisonTable = document.querySelector('#comparison-table');
const comparisonSummary = document.querySelector('[data-comparison-summary]');
const aggregateIndicator = document.querySelector('#aggregate-indicator');
const aggregateGroup = document.querySelector('#aggregate-group');
const aggregateSummary = document.querySelector('[data-aggregate-summary]');
const aggregateChart = document.querySelector('[data-aggregate-chart]');
const aggregateTable = document.querySelector('[data-aggregate-table]');
const dataError = document.querySelector('#data-error');
const snapshotDate = document.querySelector('#snapshot-date');
let comparisonRequest = 0, aggregateRequest = 0;

function addOption(select, label, value) {
  select.add(new Option(label, value));
}

function fillContinentSelect(select) {
  select.replaceChildren();
  addOption(select, '全部洲別', 'all');
  for (const code of continentCodes) addOption(select, continentName(code), code);
}

function fillIndicatorSelect(select) {
  select.replaceChildren();
  for (const [topic, label] of topics) {
    const group = document.createElement('optgroup');
    group.label = label;
    for (const item of indicators.filter(indicator => indicator.topic === topic && indicator.comparable !== false)) {
      group.append(new Option(item.label + '（' + item.unit + '）', item.id));
    }
    if (group.children.length) select.append(group);
  }
}

function normalizedText(value) {
  return String(value || '').trim().toLocaleLowerCase();
}

function economyHref(code) {
  return './world-economy-' + code.toLowerCase() + '.html';
}

function detailHref(code) {
  const direct = {
    HKG: './hk-population.html', CHN: './china.html', USA: './us-economy.html', JPN: './japan.html',
    BRN: './southeast-asia-bn.html', KHM: './southeast-asia-kh.html', IDN: './southeast-asia-id.html',
    LAO: './southeast-asia-la.html', MYS: './southeast-asia-my.html', MMR: './southeast-asia-mm.html',
    PHL: './southeast-asia-ph.html', SGP: './southeast-asia-sg.html', THA: './southeast-asia-th.html',
    TLS: './southeast-asia-tl.html', VNM: './southeast-asia-vn.html'
  };
  if (direct[code]) return direct[code];
  const eu = {
    AUT: 'at', BEL: 'be', BGR: 'bg', HRV: 'hr', CYP: 'cy', CZE: 'cz', DNK: 'dk',
    EST: 'ee', FIN: 'fi', FRA: 'fr', DEU: 'de', GRC: 'el', HUN: 'hu', IRL: 'ie',
    ITA: 'it', LVA: 'lv', LTU: 'lt', LUX: 'lu', MLT: 'mt', NLD: 'nl', POL: 'pl',
    PRT: 'pt', ROU: 'ro', SVK: 'sk', SVN: 'si', ESP: 'es', SWE: 'se'
  };
  return eu[code] ? './eu-country-' + eu[code] + '.html' : '';
}

function renderCountryList() {
  const query = normalizedText(search.value);
  const continent = continentFilter.value;
  const income = incomeFilter.value;
  const filtered = countries.filter(country => {
    if (continent !== 'all' && country.continent !== continent) return false;
    if (income !== 'all' && country.income !== income) return false;
    const name = economyName(country.code);
    const terms = normalizedText([name, country.name, country.code, country.iso2, country.regionName, country.incomeName].join(' '));
    return !query || terms.includes(query);
  }).sort((a, b) => formatter.compare(economyName(a.code), economyName(b.code)));
  directory.replaceChildren();
  for (const country of filtered) {
    const li = document.createElement('li');
    const link = document.createElement('a');
    link.className = 'world-economy-link';
    link.href = economyHref(country.code);
    const name = document.createElement('span');
    name.textContent = economyName(country.code);
    const detail = document.createElement('small');
    detail.textContent = continentName(country.continent) + ' · ' + incomeName(country.income);
    link.append(name, detail);
    li.append(link);
    directory.append(li);
  }
  directorySummary.textContent = '顯示 ' + filtered.length + ' / ' + countries.length + ' 個經濟體';
}

function fillDirectoryFilters() {
  fillContinentSelect(continentFilter);
  const incomes = [...new Set(countries.map(country => country.income).filter(Boolean))].sort();
  incomeFilter.replaceChildren();
  addOption(incomeFilter, '全部收入組別', 'all');
  for (const code of incomes) addOption(incomeFilter, incomeName(code), code);
}

function fillContinentButtons() {
  const root = document.querySelector('[data-continent-links]');
  const all = [['all', '全部經濟體'], ...continentCodes.map(code => [code, continentName(code)])];
  for (const [code, label] of all) {
    const count = code === 'all' ? countries.length : countries.filter(country => country.continent === code).length;
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.continent = code;
    button.setAttribute('aria-pressed', code === 'all' ? 'true' : 'false');
    button.textContent = label + ' · ' + count;
    root.append(button);
  }
  root.addEventListener('click', event => {
    const code = event.target.closest('button[data-continent]')?.dataset.continent;
    if (!code) return;
    continentFilter.value = code;
    comparisonContinent.value = code;
    for (const button of root.querySelectorAll('button')) {
      button.setAttribute('aria-pressed', String(button.dataset.continent === code));
    }
    renderCountryList();
    renderComparison();
    const behavior = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
    document.querySelector('#countries').scrollIntoView({behavior, block: 'start'});
  });
}

function populateMap() {
  const viewport = document.querySelector('[data-world-map]');
  const status = document.querySelector('[data-map-status]');
  fetch('./world-map.svg?v=20261127')
    .then(response => {
      if (!response.ok) throw new Error('Map unavailable');
      return response.text();
    })
    .then(source => {
      const parsed = new DOMParser().parseFromString(source, 'image/svg+xml');
      const svg = document.importNode(parsed.documentElement, true);
      if (svg.localName !== 'svg') throw new Error('Invalid Natural Earth map');
      const paths = [...svg.querySelectorAll('[data-map-code]')];
      const mapCodes = {XKX: 'KOS'};
      for (const country of countries) {
        const mapCode = mapCodes[country.code] || country.code;
        const shape = paths.find(path => path.dataset.mapCode === mapCode);
        if (!shape) continue;
        const link = document.createElementNS('http://www.w3.org/2000/svg', 'a');
        link.setAttribute('href', economyHref(country.code));
        link.setAttribute('aria-label', '查看' + economyName(country.code) + '經濟體數據');
        link.classList.add('world-country');
        link.dataset.continent = country.continent;
        shape.removeAttribute('aria-hidden');
        shape.before(link);
        link.append(shape);
      }
      viewport.replaceChildren(svg);
      viewport.hidden = false;
      status.hidden = true;
    })
    .catch(() => {
      status.textContent = '地圖暫時未能載入，請使用搜尋和七大洲目錄。';
    });
}

function optionForYear(item, countrySubset, chooseBest = false) {
  const coverage = new Map();
  for (const country of countrySubset) {
    for (const row of item.data[country.code] || []) {
      if (row[1] !== null) coverage.set(row[0], (coverage.get(row[0]) || 0) + 1);
    }
  }
  const years = [...coverage.keys()].sort((a, b) => b.localeCompare(a));
  comparisonPeriod.replaceChildren(...years.map(year => new Option(year, year)));
  if (!years.length) return;
  let best = years[0];
  for (const year of years) if (coverage.get(year) > coverage.get(best)) best = year;
  if (chooseBest || !years.includes(comparisonPeriod.value)) comparisonPeriod.value = best;
}

function renderComparisonTable(item, year, subset) {
  const data = subset.map(country => {
    const row = (item.data[country.code] || []).find(entry => entry[0] === year);
    return {country, row};
  }).sort((a, b) => {
    const av = a.row?.[1], bv = b.row?.[1];
    if (av === null || av === undefined) return bv === null || bv === undefined ? formatter.compare(economyName(a.country.code), economyName(b.country.code)) : 1;
    if (bv === null || bv === undefined) return -1;
    return bv - av;
  });
  const table = document.createElement('table');
  const caption = document.createElement('caption');
  caption.textContent = item.label + '（' + (year || '未有年份') + '，' + item.unit + '）';
  const thead = document.createElement('thead'), header = document.createElement('tr');
  for (const [label, scope] of [['經濟體', 'col'], ['洲別', 'col'], ['收入組別', 'col'], ['數值', 'col'], ['來源狀態', 'col'], ['來源註記', 'col']]) {
    const th = document.createElement('th');
    th.scope = scope;
    th.textContent = label;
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
    const value = document.createElement('td'); value.textContent = formatNumber(row?.[1]);
    const status = document.createElement('td'); status.textContent = statusLabel(row);
    const footnote = document.createElement('td'); footnote.className = 'sea-footnote'; footnote.textContent = row?.[3] || '—';
    tr.append(name, continent, income, value, status, footnote);
    tbody.append(tr);
  }
  table.append(caption, thead, tbody);
  comparisonTable.replaceChildren(table);
}

async function renderComparison(chooseBestYear = false) {
  const version = ++comparisonRequest;
  const meta = byIndicator.get(comparisonIndicator.value);
  if (!meta) return;
  const continent = comparisonContinent.value;
  const subset = countries.filter(country => continent === 'all' || country.continent === continent);
  comparisonSummary.textContent = '正在載入 ' + meta.label + '…';
  try {
    const snapshot = await loadWorldTopic(meta.topic);
    if (version !== comparisonRequest) return;
    const item = snapshot.series[meta.id];
    if (!item) throw new Error('WDI series missing: ' + meta.id);
    optionForYear(item, subset, chooseBestYear);
    const year = comparisonPeriod.value;
    const count = subset.filter(country => (item.data[country.code] || []).some(row => row[0] === year && row[1] !== null)).length;
    comparisonSummary.textContent = meta.label + ' · ' + (year || '未有年份') + ' · ' + count + ' / ' + subset.length + ' 個經濟體有值。' + item.description;
    renderComparisonTable(item, year, subset);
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
    addOption(aggregateGroup, aggregateName(group) + ' · ' + type, group.code);
  }
  aggregateGroup.value = aggregates.some(group => group.code === 'WLD') ? 'WLD' : aggregates[0]?.code;
}

function renderAggregateTable(item, code, rows) {
  const table = document.createElement('table');
  const caption = document.createElement('caption');
  caption.textContent = aggregateName(aggregates.find(group => group.code === code) || {code}) + ' · ' + item.label + '（' + item.unit + '）';
  const thead = document.createElement('thead'), header = document.createElement('tr');
  for (const label of ['年份', '數值', '來源狀態', '來源註記']) {
    const th = document.createElement('th'); th.scope = 'col'; th.textContent = label; header.append(th);
  }
  thead.append(header);
  const tbody = document.createElement('tbody');
  for (const [period, value, status, note] of [...rows].reverse()) {
    const tr = document.createElement('tr');
    const year = document.createElement('th'); year.scope = 'row'; year.textContent = period;
    const amount = document.createElement('td'); amount.textContent = formatNumber(value);
    const state = document.createElement('td'); state.textContent = statusLabel([period, value, status, note]);
    const footnote = document.createElement('td'); footnote.className = 'sea-footnote'; footnote.textContent = note || '—';
    tr.append(year, amount, state, footnote); tbody.append(tr);
  }
  table.append(caption, thead, tbody);
  aggregateTable.replaceChildren(table);
}

async function renderAggregate() {
  const version = ++aggregateRequest;
  const meta = byIndicator.get(aggregateIndicator.value);
  const code = aggregateGroup.value;
  if (!meta || !code) return;
  aggregateSummary.textContent = '正在載入官方匯總…';
  try {
    const snapshot = await loadWorldTopic(meta.topic);
    if (version !== aggregateRequest) return;
    const item = snapshot.series[meta.id];
    if (!item) throw new Error('WDI series missing: ' + meta.id);
    const rows = item.data[code] || [];
    aggregateSummary.textContent = aggregateName(aggregates.find(group => group.code === code) || {code}) + ' · ' + item.label + ' · WDI 資料庫版本 ' + snapshot.databaseUpdatedAt + '。' + item.description;
    const chart = createLineChart(item, rows, aggregateName(aggregates.find(group => group.code === code) || {code}) + ' ' + item.label);
    aggregateChart.replaceChildren();
    if (chart) aggregateChart.append(chart);
    renderAggregateTable(item, code, rows);
    const source = document.createElement('p');
    const link = document.createElement('a');
    link.href = item.source;
    link.textContent = '世界銀行 WDI 指標資料 ↗';
    source.append(link);
    aggregateTable.append(source);
  } catch (error) {
    if (version !== aggregateRequest) return;
    dataError.hidden = false;
    aggregateSummary.textContent = '此官方匯總暫時未能載入。';
    console.error(error);
  }
}

fillDirectoryFilters();
fillContinentSelect(comparisonContinent);
fillContinentButtons();
fillIndicatorSelect(comparisonIndicator);
fillIndicatorSelect(aggregateIndicator);
populateAggregateControls();
if ([...comparisonIndicator.options].some(option => option.value === 'population')) comparisonIndicator.value = 'population';
if ([...aggregateIndicator.options].some(option => option.value === 'gdp-growth')) aggregateIndicator.value = 'gdp-growth';
if (worldEconomyCatalog.dataCheckedAt) {
  snapshotDate.textContent = '快照核對日期：' + worldEconomyCatalog.dataCheckedAt + ' · 各指標統計期間各自不同';
} else {
  snapshotDate.textContent = '各指標按 WDI 實際發布期間顯示';
}
search.addEventListener('input', renderCountryList);
continentFilter.addEventListener('change', renderCountryList);
incomeFilter.addEventListener('change', renderCountryList);
comparisonIndicator.addEventListener('change', () => renderComparison(true));
comparisonPeriod.addEventListener('change', () => renderComparison());
comparisonContinent.addEventListener('change', () => renderComparison());
aggregateIndicator.addEventListener('change', renderAggregate);
aggregateGroup.addEventListener('change', renderAggregate);
renderCountryList();
populateMap();
renderComparison(true);
renderAggregate();
