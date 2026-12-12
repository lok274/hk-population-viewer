import {aggregateName, aggregates, compareEconomies, continentName, economies, economyHref, economyName, incomeName, indicators, indicatorTopics} from './catalog.js?v=20261211-phase3-format';
import {loadIndicator} from './snapshots.js?v=20261210-world-five';
import {createLineChart, createObservationTableElement, fillContinentSelect, formatNumber, observationNote, safeSourceUrl, sourceLinkText, statusLabel} from '../world-economy-ui.js?v=20261212-primary-source';
export {sourceLinkText};

const wdiIndicators = indicators.filter(item => item.comparable !== false);
const comparisonWhole = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 0});
const comparisonDecimal = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});

const CATEGORY_GROUPS = [
  ['all', '全部', null],
  ['population-society', '人口與社會', ['population', 'education', 'health']],
  ['economy-output', '經濟產出', ['economy']],
  ['labour-prices-living', '就業、物價與生活成本', ['labour', 'prices', 'living']],
  ['fiscal-monetary', '財政、貨幣與金融', ['fiscal', '各部門債務壓力', '長期財富']],
  ['trade-external', '貿易與對外', ['development']],
  ['industry-tech-environment', '產業、科技與環境', ['industry', '企業存活與職位', 'technology', 'environment', 'energy', 'resources', 'geography']]
];

// 貿易貨物／服務及外資在目錄中屬主題 economy，但應歸入貿易與對外；
// 總儲備是貨幣金融存量，應歸入財政、貨幣與金融。目錄中沒有其他
// 獨立利率指標，唯一的利息相關指標（中央政府利息開支佔收入）本身
// 已屬 fiscal，因此無需另設利率對應。
const TRADE_INDICATOR_IDS = new Set([
  'trade', 'exports', 'imports', 'fdi',
  'trade-food', 'trade-fuel', 'trade-manufactures', 'trade-agri-raw',
  'trade-ores-metals', 'trade-high-tech-share', 'trade-high-tech-value',
  'trade-services-value', 'trade-services-transport', 'trade-services-travel',
  'trade-services-ict'
]);

/* 大類入面嘅子分組標題（唔加新掣）：只用於第 1 類同第 6 類，
   因為兩類分別有 31 同 73 項。子組數目加埋要等於大類總數：
   人口 16＋教育 6＋健康 9＝31；
   產業、企業與科技 21＋環境與能源 18＋自然資源與地理 34＝73。
   科技跟用戶決定放產業嗰組。其他大類維持平列。 */
const CATEGORY_SUB_GROUPS = {
  'population-society': [
    ['人口', ['population']],
    ['教育', ['education']],
    ['健康', ['health']]
  ],
  'industry-tech-environment': [
    ['產業、企業與科技', ['industry', '企業存活與職位', 'technology']],
    ['環境與能源', ['environment', 'energy']],
    ['自然資源與地理', ['resources', 'geography']]
  ]
};

function effectiveGroup(indicator) {
  if (TRADE_INDICATOR_IDS.has(indicator.id)) return 'development';
  if (indicator.id === 'reserves-months-of-imports') return 'fiscal';
  return indicator.comparisonGroup ?? indicator.topic;
}

export function formatComparisonNumber(value, unit) {
  if (value === null || value === undefined) return '缺數';
  const whole = unit === '人' || unit === '美元';
  if (value !== 0 && Math.abs(value) < (whole ? 0.5 : 0.005)) return formatNumber(value);
  return (whole ? comparisonWhole : comparisonDecimal).format(value);
}

/* 數字格式規則（見 AGENTS.md）：排行／速覽等標題數字用億／萬
   （一位小數），數據表保留精確數字加千分位；圖例區間兩端用同一單位。 */
const comparisonOneDecimal = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 1, maximumFractionDigits: 1});
export function formatHeadlineNumber(value, unit) {
  if (!Number.isFinite(value)) return '缺數';
  const abs = Math.abs(value);
  if ((unit === '人' || unit === '美元') && abs >= 1e12) return comparisonOneDecimal.format(value / 1e12) + '兆' + unit;
  if ((unit === '人' || unit === '美元') && abs >= 1e8) return comparisonOneDecimal.format(value / 1e8) + '億' + unit;
  if ((unit === '人' || unit === '美元') && abs >= 1e4) return comparisonOneDecimal.format(value / 1e4) + '萬' + unit;
  return formatComparisonNumber(value, unit) + ' ' + unit;
}
function formatLegendRange(low, high, unit) {
  if (!Number.isFinite(low) || !Number.isFinite(high)) return '缺數';
  if (low === high) return formatComparisonNumber(low, unit);
  const abs = Math.max(Math.abs(low), Math.abs(high));
  let scale = 1, suffix = '';
  if (abs >= 1e12) { scale = 1e12; suffix = '兆'; }
  else if (abs >= 1e8) { scale = 1e8; suffix = '億'; }
  else if (abs >= 1e4) { scale = 1e4; suffix = '萬'; }
  if (!suffix) return formatComparisonNumber(low, unit) + '–' + formatComparisonNumber(high, unit);
  return comparisonOneDecimal.format(low / scale) + '–' + comparisonOneDecimal.format(high / scale) + suffix;
}

function comparisonColors(sortedEntries, unit) {
  const ascending = sortedEntries.filter(({row}) => Number.isFinite(row?.[1])).reverse();
  const levels = new Map();
  const ranges = new Map();
  let previous, level;
  ascending.forEach(({country, row}, index) => {
    const value = row[1];
    if (value !== previous) level = Math.floor(index * 4 / ascending.length) + 1;
    previous = value;
    levels.set(country.code, level);
    if (!ranges.has(level)) ranges.set(level, {low: value, high: value});
    else ranges.get(level).high = value;
  });
  const legend = Array.from(ranges, ([level, {low, high}]) => ({level, label: formatLegendRange(low, high, unit)}));
  return {levels, legend};
}

function fillIndicatorSelect(select, available, {category = 'all', query = ''} = {}) {
  const catDef = CATEGORY_GROUPS.find(([id]) => id === category);
  const allowedTopics = catDef?.[2];
  const q = query.trim().toLocaleLowerCase();

  const filtered = available.filter(indicator => {
    const grp = effectiveGroup(indicator);
    if (allowedTopics && !allowedTopics.includes(grp)) return false;
    if (q) {
      const hay = `${indicator.label} ${indicator.unit || ''} ${indicator.id} ${grp}`.toLocaleLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  select.replaceChildren();
  const topics = new Map([...indicatorTopics, ['development', '對外依賴與價值鏈']]);
  for (const label of ['企業存活與職位', '各部門債務壓力', '長期財富']) topics.set(label, label);
  const appendTopicItems = (parent, topic) => {
    for (const item of filtered.filter(indicator => effectiveGroup(indicator) === topic)) {
      parent.append(new Option(item.label + '（' + item.unit + '）', item.id));
    }
  };
  const subGroups = CATEGORY_SUB_GROUPS[category];
  if (subGroups) {
    for (const [subLabel, subTopics] of subGroups) {
      const items = filtered.filter(indicator => subTopics.includes(effectiveGroup(indicator)));
      if (!items.length) continue;
      const group = document.createElement('optgroup');
      group.label = `${subLabel}（${items.length} 項）`;
      for (const topic of subTopics) appendTopicItems(group, topic);
      select.append(group);
    }
  } else {
    for (const [topic] of topics) appendTopicItems(select, topic);
  }
  if (!select.options.length) {
    select.add(new Option('（找不到相符指標）', ''));
  }
  return filtered.length;
}

export function mountWorldIndicators(root) {
  const comparableIndicators = new Map(wdiIndicators.map(item => [item.id, item]));
  const comparisonIndicator = root.querySelector('#comparison-indicator');
  const comparisonIndicatorFilter = root.querySelector('#comparison-indicator-filter');
  const indicatorCountEl = root.querySelector('[data-indicator-count]');
  const categoryBar = root.querySelector('[data-indicator-categories]');
  const comparisonPeriod = root.querySelector('#comparison-period');
  const comparisonContinent = root.querySelector('#comparison-continent');
  const comparisonTableWrap = root.querySelector('#comparison-table-wrap');
  const comparisonTable = root.querySelector('#comparison-table');
  const comparisonTableSearch = root.querySelector('#comparison-table-search');
  const tableFilterCount = root.querySelector('[data-table-filter-count]');
  const comparisonVisual = root.querySelector('#comparison-visual');
  const comparisonRanking = root.querySelector('[data-comparison-ranking]');
  const comparisonDefinition = root.querySelector('[data-comparison-definition]');
  const selectedPanel = root.querySelector('#comparison-selected');
  const selectedList = root.querySelector('#selected-economy-list');
  const selectedStatus = root.querySelector('#selected-economy-status');
  const selectedValues = root.querySelector('#selected-economy-values');

  const aggregateIndicator = root.querySelector('#aggregate-indicator');
  const aggregateGroup = root.querySelector('#aggregate-group');
  const aggregateSummary = root.querySelector('[data-aggregate-summary]');
  const aggregateKpi = root.querySelector('[data-aggregate-kpi]');
  const aggregateChart = root.querySelector('[data-aggregate-chart]');
  const aggregateTable = root.querySelector('[data-aggregate-table]');
  const dataError = root.querySelector('#data-error');

  let comparisonRequest = 0;
  let aggregateRequest = 0;
  const requestedCategory = new URLSearchParams(location.search).get('category');
  let activeCategory = CATEGORY_GROUPS.some(([id]) => id === requestedCategory) ? requestedCategory : 'all';
  const initialParams = new URLSearchParams(location.search);
  const economyByCode = new Map(economies.map(economy => [economy.code, economy]));
  const selectedEconomies = [...new Set((initialParams.get('compare') || '').split(',').map(code => code.trim().toUpperCase()))]
    .filter(code => economyByCode.has(code)).slice(0, 4);
  let activeComparisonView = ['selected', 'table'].includes(initialParams.get('view')) ? initialParams.get('view') : 'visual';
  let rankDirection = 'top';
  let latestComparisonContext = null;
  let requestedIndicator = initialParams.get('indicator');
  let preferredYear = initialParams.get('year');
  let shareFilters = ['indicator', 'year', 'category', 'view', 'compare'].some(key => initialParams.has(key));

  function publishComparison(detail) {
    latestComparisonContext = detail;
    window.dispatchEvent(new CustomEvent('world-comparison-change', {detail}));
  }
  window.addEventListener('world-comparison-request', () => {
    if (latestComparisonContext) publishComparison(latestComparisonContext);
  });

  function refreshIndicatorSelect(preferred = comparisonIndicator.value) {
    const total = comparableIndicators.size;
    const count = fillIndicatorSelect(comparisonIndicator, [...comparableIndicators.values()], {
      category: activeCategory,
      query: comparisonIndicatorFilter?.value || ''
    });
    if (indicatorCountEl) {
      indicatorCountEl.textContent = count === total ? `（共 ${total} 項）` : `（顯示 ${count} / ${total} 項）`;
    }
    if ([...comparisonIndicator.options].some(option => option.value === preferred)) comparisonIndicator.value = preferred;
  }

  function renderCategoryPills() {
    if (!categoryBar) return;
    categoryBar.replaceChildren();
    const makePill = ([id, label]) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'pill-btn pill-subtle';
      btn.dataset.categoryId = id;
      btn.setAttribute('aria-pressed', String(id === activeCategory));
      btn.textContent = label;
      btn.addEventListener('click', () => {
        activeCategory = id;
        categoryBar.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.categoryId === activeCategory)));
        requestedIndicator = null;
        shareFilters = true;
        refreshIndicatorSelect();
        renderComparison();
      });
      return btn;
    };
    for (const group of CATEGORY_GROUPS) categoryBar.append(makePill(group));
  }

  function optionForYear(item, countrySubset) {
    const coverage = new Map();
    for (const country of countrySubset) {
      for (const row of item.data[country.code] || []) {
        if (Number.isFinite(row[1])) coverage.set(row[0], (coverage.get(row[0]) || 0) + 1);
      }
    }
    const years = [...coverage.keys()].sort((a, b) => b.localeCompare(a));
    comparisonPeriod.replaceChildren(...years.map(year => new Option(year, year)));
    if (!years.length) return;
    let best = years[0];
    for (const year of years) if (coverage.get(year) > coverage.get(best)) best = year;
    comparisonPeriod.value = years.includes(preferredYear) ? preferredYear : best;
  }

  function applyTableSearch() {
    const tbody = comparisonTable.querySelector('tbody');
    if (!tbody) return;
    const q = (comparisonTableSearch?.value || '').trim().toLocaleLowerCase();
    let visible = 0;
    const rows = [...tbody.rows];
    for (const tr of rows) {
      const hay = tr.dataset.searchTerms || tr.textContent.toLocaleLowerCase();
      const match = !q || hay.includes(q);
      tr.hidden = !match;
      if (match) visible++;
    }
    if (tableFilterCount) {
      tableFilterCount.textContent = q ? `符合 ${visible} / ${rows.length} 個經濟體` : `共 ${rows.length} 個經濟體`;
    }
  }

  function comparisonEntries(item, year, subset) {
    const entries = subset.map(country => {
      const row = (item.data[country.code] || []).find(entry => entry[0] === year) ?? null;
      return {country, row};
    }).sort((a, b) => {
      const av = a.row?.[1], bv = b.row?.[1];
      if (av === null || av === undefined) return bv === null || bv === undefined ? compareEconomies(a.country, b.country) : 1;
      if (bv === null || bv === undefined) return -1;
      return bv - av || compareEconomies(a.country, b.country);
    });
    return entries.map((entry, index) => ({...entry, rank: Number.isFinite(entry.row?.[1]) ? index + 1 : null}));
  }

  function renderComparisonTable(item, year, data, provider) {
    const validValues = data.map(({row}) => row?.[1]).filter(Number.isFinite);
    const maximumMagnitude = Math.max(1e-9, ...validValues.map(Math.abs));
    const table = document.createElement('table');
    const caption = document.createElement('caption');
    const period = year ? [year, item.periodLabel].filter(Boolean).join(' · ') : '未有年份';
    caption.textContent = item.label + '（' + period + '）';
    const thead = document.createElement('thead'), header = document.createElement('tr');
    for (const [label, scope] of [['排名', 'col'], ['經濟體', 'col'], ['洲別', 'col'], ['收入組別', 'col'], ['數值', 'col'], ['來源狀態', 'col'], ['來源註記', 'col']]) {
      const th = document.createElement('th');
      th.scope = scope;
      th.textContent = label === '數值' ? '數值（' + item.unit + '）' : label;
      header.append(th);
    }
    thead.append(header);
    const tbody = document.createElement('tbody');
    for (const entry of data) {
      const {country, row} = entry;
      const hasVal = Number.isFinite(row?.[1]);
      const tr = document.createElement('tr');
      const zhName = economyName(country.code);
      tr.dataset.searchTerms = `${zhName} ${country.name} ${country.code} ${country.iso2} ${continentName(country.continent)}`.toLocaleLowerCase();

      const rankCell = document.createElement('td');
      rankCell.className = 'rank-col';
      rankCell.textContent = entry.rank ? `#${entry.rank}` : '—';

      const name = document.createElement('th');
      name.scope = 'row';
      const link = document.createElement('a');
      link.href = economyHref(country.code);
      link.textContent = zhName;
      name.append(link);

      const continent = document.createElement('td'); continent.textContent = continentName(country.continent);
      const income = document.createElement('td'); income.textContent = incomeName(country.income);
      const value = document.createElement('td');
      value.className = 'comparison-value';
      const number = document.createElement('span');
      number.textContent = formatComparisonNumber(row?.[1], item.unit);
      if (hasVal) {
        const bar = document.createElement('i');
        bar.className = row[1] < 0 ? 'negative' : '';
        bar.style.width = `${Math.max(2, Math.abs(row[1]) / maximumMagnitude * 100)}%`;
        bar.setAttribute('aria-hidden', 'true');
        value.append(bar);
      }
      value.append(number);
      const status = document.createElement('td'); status.textContent = statusLabel(row, provider);
      const footnote = document.createElement('td'); footnote.className = 'sea-footnote'; footnote.textContent = observationNote(item, row);
      tr.append(rankCell, name, continent, income, value, status, footnote);
      tbody.append(tr);
    }
    table.append(caption, thead, tbody);
    comparisonTable.replaceChildren(table);
    applyTableSearch();
  }

  function updateCompareUrl() {
    const url = new URL(location.href);
    if (selectedEconomies.length) url.searchParams.set('compare', selectedEconomies.join(','));
    else url.searchParams.delete('compare');
    if (activeComparisonView !== 'visual') url.searchParams.set('view', activeComparisonView);
    else url.searchParams.delete('view');
    if (activeCategory !== 'all') url.searchParams.set('category', activeCategory);
    else url.searchParams.delete('category');
    if (comparisonContinent.value !== 'all') url.searchParams.set('continent', comparisonContinent.value);
    else url.searchParams.delete('continent');
    if (shareFilters && !requestedIndicator) {
      if (comparisonIndicator.value) url.searchParams.set('indicator', comparisonIndicator.value);
      else url.searchParams.delete('indicator');
      if (comparisonPeriod.value) url.searchParams.set('year', comparisonPeriod.value);
      else url.searchParams.delete('year');
    }
    if (url.href !== location.href) history.replaceState(history.state, '', url);
  }

  function renderSelectedList() {
    selectedList.replaceChildren();
    for (const code of selectedEconomies) {
      const li = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = economyName(code) + ' ×';
      button.setAttribute('aria-label', '移除' + economyName(code));
      button.addEventListener('click', () => {
        selectedEconomies.splice(selectedEconomies.indexOf(code), 1);
        selectedStatus.textContent = '已移除' + economyName(code);
        renderSelectedList();
        refreshSelectedValues();
      });
      li.append(button);
      selectedList.append(li);
    }
  }

  function renderSelectedValues({item, year, provider, rows}) {
    if (!selectedEconomies.length) {
      const hint = document.createElement('p');
      hint.textContent = '用頁頂「搜尋經濟體」加入 2 至 4 個經濟體，即可並排比較。';
      selectedValues.replaceChildren(hint);
      return;
    }
    const observations = selectedEconomies.map(code => ({code, row: rows.get(code)}));
    const max = Math.max(0, ...observations.map(({row}) => Number.isFinite(row?.[1]) ? Math.abs(row[1]) : 0));
    const hasNegative = observations.some(({row}) => Number.isFinite(row?.[1]) && row[1] < 0);
    const list = document.createElement('ul');
    list.className = 'selected-economy-values';
    for (const {code, row} of observations) {
      const li = document.createElement('li');
      const top = document.createElement('div');
      const link = document.createElement('a');
      link.href = economyHref(code);
      link.textContent = economyName(code);
      const value = document.createElement('strong');
      value.textContent = rows.has(code) ? formatHeadlineNumber(row?.[1], item.unit) : '篩選範圍外';
      top.append(link, value);
      const note = document.createElement('small');
      const footnote = observationNote(item, row);
      note.textContent = [year ? year + ' 年' : '', rows.has(code) ? statusLabel(row, provider) : ''].filter(Boolean).join(' · ');
      li.append(top, note);
      if (footnote !== '—') {
        const detail = document.createElement('details');
        const summary = document.createElement('summary');
        summary.textContent = '來源註記';
        const text = document.createElement('p');
        text.textContent = footnote;
        detail.append(summary, text);
        li.append(detail);
      }
      if (Number.isFinite(row?.[1]) && max > 0) {
        const track = document.createElement('span');
        track.className = 'selected-economy-track';
        if (hasNegative) track.classList.add('is-signed');
        track.setAttribute('aria-hidden', 'true');
        const fill = document.createElement('i');
        const width = Math.abs(row[1]) / max * (hasNegative ? 50 : 100);
        fill.style.width = width + '%';
        if (hasNegative) fill.style.left = row[1] < 0 ? `calc(50% - ${width}%)` : '50%';
        if (row[1] < 0) fill.className = 'negative';
        track.append(fill);
        li.append(track);
      }
      list.append(li);
    }
    selectedValues.replaceChildren(list);
  }

  function renderRankingCard(item, year, data) {
    const displayed = data.filter(({row}) => Number.isFinite(row?.[1]));
    const header = document.createElement('div');
    header.className = 'ranking-header';
    const title = document.createElement('h3');
    title.textContent = `${year ? year + ' 年' : ''}${rankDirection === 'top' ? '最高' : '最低'}前 10`;

    const toggle = document.createElement('div');
    toggle.className = 'ranking-dir-switch';
    toggle.setAttribute('role', 'group');
    toggle.setAttribute('aria-label', '排行方向');
    for (const [dir, label] of [['top', '最高'], ['bottom', '最低']]) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.setAttribute('aria-pressed', String(rankDirection === dir));
      btn.textContent = label;
      btn.addEventListener('click', () => {
        rankDirection = dir;
        renderRankingCard(item, year, data);
      });
      toggle.append(btn);
    }
    header.append(title, toggle);

    const ranks = rankDirection === 'top' ? displayed.slice(0, 10) : displayed.slice(-10).reverse();
    const magnitude = Math.max(1e-9, ...ranks.map(({row}) => Math.abs(row[1])));
    const list = document.createElement('ol');
    list.className = 'comparison-ranking';
    for (const {country, row, rank} of ranks) {
      const li = document.createElement('li');
      const rankBadge = document.createElement('span');
      rankBadge.className = 'rank-num';
      rankBadge.textContent = `#${rank}`;
      const link = document.createElement('a');
      link.href = economyHref(country.code);
      link.textContent = economyName(country.code);
      link.title = `${economyName(country.code)}（${continentName(country.continent)}）`;
      const track = document.createElement('span');
      track.className = 'rank-track';
      const fill = document.createElement('i');
      fill.style.width = `${Math.max(3, Math.abs(row[1]) / magnitude * 100)}%`;
      if (row[1] < 0) fill.className = 'negative';
      track.append(fill);
      const value = document.createElement('strong');
      value.textContent = formatHeadlineNumber(row[1], item.unit);
      li.append(rankBadge, link, track, value);
      list.append(li);
    }
    if (!ranks.length) {
      const empty = document.createElement('p');
      empty.className = 'ranking-empty';
      empty.textContent = '缺數（所選年份及洲別沒有可用數據）。';
      comparisonRanking.replaceChildren(header, empty);
      return;
    }
    comparisonRanking.replaceChildren(header, list);
  }

  function refreshSelectedValues() {
    if (latestComparisonContext?.state === 'ready') renderSelectedValues(latestComparisonContext);
    updateCompareUrl();
  }

  function clearComparison(state, message) {
    comparisonDefinition.textContent = '';
    comparisonTable.replaceChildren();
    comparisonRanking.replaceChildren();
    selectedValues.replaceChildren();
    if (tableFilterCount) tableFilterCount.textContent = '';
    publishComparison({state, message, continent: comparisonContinent.value});
  }

  async function renderComparison() {
    const version = ++comparisonRequest;
    if (requestedIndicator && !comparableIndicators.has(requestedIndicator)) {
      clearComparison('loading', '正在載入指標目錄…');
      return;
    }
    const meta = comparableIndicators.get(comparisonIndicator.value);
    if (!meta) {
      comparisonPeriod.replaceChildren();
      clearComparison('error', '找不到相符指標。');
      return;
    }
    const continent = comparisonContinent.value;
    const subset = economies.filter(country => continent === 'all' || country.continent === continent);
    clearComparison('loading', '正在載入 ' + meta.label + '…');
    try {
      const {item} = await loadIndicator(meta);
      if (version !== comparisonRequest) return;
      optionForYear(item, subset);
      const year = comparisonPeriod.value;
      const data = comparisonEntries(item, year, subset);
      const rows = new Map(data.map(({country, row}) => [country.code, row]));
      const {levels, legend} = comparisonColors(data, item.unit);
      const coverage = levels.size + ' / ' + subset.length + ' 個經濟體有值';
      const provider = meta.provider ?? 'WDI';
      const sourceUrl = safeSourceUrl(item.source, provider);
      comparisonDefinition.textContent = item.description;
      const context = {state: 'ready', item, year, provider, continent, rows, levels, legend, sourceUrl, coverage};
      renderComparisonTable(item, year, data, provider);
      renderRankingCard(item, year, data);
      renderSelectedValues(context);
      publishComparison(context);
      updateCompareUrl();
    } catch (error) {
      if (version !== comparisonRequest) return;
      comparisonPeriod.replaceChildren();
      clearComparison('error', '此指標暫時未能載入。');
      console.error(error);
    }
  }

  function populateAggregateControls() {
    const sorted = [...aggregates].sort((a, b) => {
      if (a.code === 'WLD') return -1;
      if (b.code === 'WLD') return 1;
      if (a.kind !== b.kind) return a.kind === 'income' ? -1 : 1;
      return aggregateName(a).localeCompare(aggregateName(b), 'zh-Hant-HK');
    });
    const incomeGrp = document.createElement('optgroup');
    incomeGrp.label = '世界與收入組別';
    const regionGrp = document.createElement('optgroup');
    regionGrp.label = '世界銀行區域與專題組別';
    for (const group of sorted) {
      const opt = new Option(aggregateName(group), group.code);
      if (group.code === 'WLD' || group.kind === 'income') incomeGrp.append(opt);
      else regionGrp.append(opt);
    }
    aggregateGroup.replaceChildren(incomeGrp, regionGrp);
    const requestedAggregate = initialParams.get('aggregate');
    aggregateGroup.value = aggregates.some(group => group.code === requestedAggregate)
      ? requestedAggregate : aggregates.some(group => group.code === 'WLD') ? 'WLD' : aggregates[0]?.code;

  }

  async function renderAggregate() {
    const version = ++aggregateRequest;
    const meta = comparableIndicators.get(aggregateIndicator.value);
    const code = aggregateGroup.value;
    if (!meta || !code) return;
    aggregateSummary.textContent = '正在載入官方匯總…';
    try {
      const {item} = await loadIndicator(meta);
      if (version !== aggregateRequest) return;
      const rows = item.data[code] || [];
      const name = aggregateName(aggregates.find(group => group.code === code) || {code});
      aggregateSummary.textContent = `${name} · ${item.label}`;
      const aggregateDefinition = document.querySelector('[data-aggregate-definition]');
      if (aggregateDefinition) aggregateDefinition.textContent = item.description;

      if (aggregateKpi) {
        const valid = rows.filter(r => r[1] !== null);
        const latest = valid.at(-1);
        const earliest = valid[0];
        aggregateKpi.replaceChildren();
        if (latest) {
          const box = document.createElement('div');
          box.className = 'agg-kpi-main';
          const lbl = document.createElement('span');
          lbl.textContent = `${name} · ${latest[0]} 年最新`;
          const val = document.createElement('strong');
          val.textContent = formatHeadlineNumber(latest[1], item.unit);
          box.append(lbl, val);
          aggregateKpi.append(box);
          if (earliest && earliest[0] !== latest[0]) {
            const diff = latest[1] - earliest[1];
            const sub = document.createElement('div');
            sub.className = 'agg-kpi-sub';
            sub.textContent = `${earliest[0]} 年：${formatHeadlineNumber(earliest[1], item.unit)}（期間變動 ${diff >= 0 ? '+' : ''}${formatHeadlineNumber(diff, item.unit)}）`;
            aggregateKpi.append(sub);
          }
        }
      }

      const chart = createLineChart(item, rows, name + ' ' + item.label, {wide: true, formatValue: formatComparisonNumber});
      aggregateChart.replaceChildren();
      if (chart) aggregateChart.append(chart);
      const table = createObservationTableElement(item, rows, name + ' · ' + item.label, {formatValue: formatComparisonNumber, unitInHeader: true});
      /* 來源統一在頁底 #sources 及上方摘要交代，表格下不再重複 WDI 連結。 */
      aggregateTable.replaceChildren(table);
    } catch (error) {
      if (version !== aggregateRequest) return;
      dataError.hidden = false;
      aggregateSummary.textContent = '此官方匯總暫時未能載入。';
      console.error(error);
    }
  }

  fillContinentSelect(comparisonContinent);
  const requestedContinent = initialParams.get('continent');
  if ([...comparisonContinent.options].some(option => option.value === requestedContinent)) comparisonContinent.value = requestedContinent;
  refreshIndicatorSelect(requestedIndicator || 'population');
  fillIndicatorSelect(aggregateIndicator, wdiIndicators);
  populateAggregateControls();

  if (comparableIndicators.has(requestedIndicator)) requestedIndicator = null;
  if (comparableIndicators.has('gdp-growth')) aggregateIndicator.value = 'gdp-growth';

  renderCategoryPills();

  comparisonIndicator.addEventListener('change', () => {
    selectedStatus.textContent = '';
    requestedIndicator = null;
    shareFilters = true;
    renderComparison();
  });
  comparisonIndicatorFilter?.addEventListener('input', () => {
    const previous = comparisonIndicator.value;
    requestedIndicator = null;
    refreshIndicatorSelect();
    if (comparisonIndicator.value !== previous || latestComparisonContext?.state !== 'ready') {
      shareFilters = true;
      renderComparison();
    }
  });
  comparisonTableSearch?.addEventListener('input', applyTableSearch);

  function setComparisonView(view) {
    activeComparisonView = view;
    selectedStatus.textContent = '';
    comparisonVisual.hidden = view !== 'visual';
    selectedPanel.hidden = view !== 'selected';
    comparisonTableWrap.hidden = view !== 'table';
    root.querySelectorAll('[data-comparison-view]').forEach(button =>
      button.setAttribute('aria-pressed', String(button.dataset.comparisonView === view)));
  }
  root.querySelector('.comparison-view-switch').addEventListener('click', event => {
    const view = event.target.closest('[data-comparison-view]')?.dataset.comparisonView;
    if (!view || view === activeComparisonView) return;
    setComparisonView(view);
    shareFilters = true;
    updateCompareUrl();
  });
  /* 加入對照唔再有自己嘅搜尋框：全頁共用頁頂搜尋，
     撳「加入對照」會經 economy-add-compare 事件嚟到呢度。 */
  window.addEventListener('economy-add-compare', event => {
    const code = event.detail?.code;
    if (!economyByCode.has(code)) return;
    shareFilters = true;
    setComparisonView('selected');
    updateCompareUrl();
    if (selectedEconomies.includes(code)) {
      selectedStatus.textContent = economyName(code) + '已在對照中。';
      return;
    }
    if (selectedEconomies.length === 4) {
      selectedStatus.textContent = '最多可對照 4 個經濟體；請先移除一個。';
      return;
    }
    selectedEconomies.push(code);
    selectedStatus.textContent = '已加入' + economyName(code);
    renderSelectedList();
    refreshSelectedValues();
  });
  comparisonPeriod.addEventListener('change', () => {
    selectedStatus.textContent = '';
    preferredYear = comparisonPeriod.value;
    shareFilters = true;
    renderComparison();
  });
  comparisonContinent.addEventListener('change', () => {
    shareFilters = true;
    renderComparison();
  });
  aggregateIndicator.addEventListener('change', renderAggregate);
  aggregateGroup.addEventListener('change', () => {
    const url = new URL(location.href);
    if (aggregateGroup.value === 'WLD') url.searchParams.delete('aggregate');
    else url.searchParams.set('aggregate', aggregateGroup.value);
    history.replaceState(null, '', url);
    renderAggregate();
  });
  renderSelectedList();
  setComparisonView(activeComparisonView);
  renderComparison();
  renderAggregate();

  async function addIndicators([load, key, label]) {
    try {
      const module = await load;
      for (const item of module[key]) {
        if (item.comparable !== false) comparableIndicators.set(item.id, item);
      }
    } catch (error) {
      const notice = document.createElement('p');
      notice.className = 'us-notice';
      notice.textContent = label + '比較選項暫時未能載入。';
      root.querySelector('.indicator-tools').after(notice);
      console.error(error);
    }
  }
  const catalogues = [
    [import('../world-economy-data/resource-energy-use-catalog.js?v=20261211-phase3-format'), 'resourceEnergyIndicators', '聯合國能源'],
    [import('../world-economy-data/development-trade-exposure-catalog.js?v=20261211-phase3-format'), 'tradeExposureIndicators', '出口集中度'],
    [import('../world-economy-data/development-value-chain-catalog.js?v=20261211-phase3-format'), 'valueChainIndicators', '貿易增加值'],
    [import('../world-economy-data/development-enterprise-catalog.js?v=20261211-phase3-format'), 'enterpriseIndicators', '企業存活與職位'],
    [import('../world-economy-data/development-sector-debt-catalog.js?v=20261211-phase3-format'), 'sectorDebtIndicators', '各部門債務壓力'],
    [import('../world-economy-data/development-wealth-catalog.js?v=20261211-phase3-format'), 'wealthIndicators', '長期財富']
  ];
  Promise.all(catalogues.map(addIndicators)).then(() => {
    const previous = comparisonIndicator.value;
    const awaitingIndicator = Boolean(requestedIndicator);
    refreshIndicatorSelect(requestedIndicator || previous);
    requestedIndicator = null;
    if (awaitingIndicator || comparisonIndicator.value !== previous) renderComparison();
  });

  return function selectComparisonContinent(code) {
    if (comparisonContinent.value === code) return;
    comparisonContinent.value = code;
    renderComparison();
  };
}
