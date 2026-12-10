import {aggregateName, aggregates, compareEconomies, continentName, economies, economyHref, economyName, incomeName, indicators, indicatorTopics} from './catalog.js?v=20261209-redesign';
import {loadIndicator} from './snapshots.js?v=20261209-series-version';
import {createLineChart, createObservationTableElement, fillContinentSelect, formatNumber, observationNote, safeSourceUrl, sourceLinkText, statusLabel} from '../world-economy-ui.js?v=20261210-read-world';

const wdiIndicators = indicators.filter(item => item.comparable !== false);
const comparisonWhole = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 0});
const comparisonDecimal = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});

const CATEGORY_GROUPS = [
  ['all', '全部', null],
  ['population', '人口', ['population']],
  ['economy', '經濟', ['economy']],
  ['prices-labour', '物價與就業', ['prices', 'labour']],
  ['living-health', '民生與健康', ['living', 'health']],
  ['edu-tech', '教育與科技', ['education', 'technology']],
  ['fiscal-debt', '財政與債務', ['fiscal', '各部門債務壓力', '長期財富']],
  ['industry-ent', '行業與企業', ['industry', '企業存活與職位']],
  ['trade', '貿易與價值鏈', ['development']],
  ['env-energy', '環境與能源', ['environment', 'energy']],
  ['resources-geo', '自然資源與地理', ['resources', 'geography']]
];

function formatComparisonNumber(value, unit) {
  if (value === null || value === undefined) return '缺數';
  const whole = unit === '人' || unit === '美元';
  if (value !== 0 && Math.abs(value) < (whole ? 0.5 : 0.005)) return formatNumber(value);
  return (whole ? comparisonWhole : comparisonDecimal).format(value);
}

function formatCompactLegend(value, unit) {
  if (!Number.isFinite(value)) return '—';
  const abs = Math.abs(value);
  if (unit === '人' && abs >= 1e8) return comparisonDecimal.format(value / 1e8) + '億';
  if (unit === '人' && abs >= 1e4) return comparisonWhole.format(value / 1e4) + '萬';
  if (abs >= 1e12) return comparisonDecimal.format(value / 1e12) + '兆';
  if (abs >= 1e9) return comparisonDecimal.format(value / 1e8) + '億';
  if (abs >= 1e6) return comparisonDecimal.format(value / 1e4) + '萬';
  return formatComparisonNumber(value, unit);
}

function fillIndicatorSelect(select, available, {category = 'all', query = ''} = {}) {
  const catDef = CATEGORY_GROUPS.find(([id]) => id === category);
  const allowedTopics = catDef?.[2];
  const q = query.trim().toLocaleLowerCase();

  const filtered = available.filter(indicator => {
    const grp = indicator.comparisonGroup ?? indicator.topic;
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
  for (const [topic, label] of topics) {
    const group = document.createElement('optgroup');
    group.label = label;
    for (const item of filtered.filter(indicator => (indicator.comparisonGroup ?? indicator.topic) === topic)) {
      group.append(new Option(item.label + '（' + item.unit + '）', item.id));
    }
    if (group.children.length) select.append(group);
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
  const comparisonMap = root.querySelector('[data-comparison-map]');
  const comparisonRanking = root.querySelector('[data-comparison-ranking]');
  const comparisonSummary = root.querySelector('[data-comparison-summary]');
  const comparisonDefinition = root.querySelector('[data-comparison-definition]');
  const selectedPanel = root.querySelector('#comparison-selected');
  const selectedForm = root.querySelector('#selected-economy-form');
  const selectedInput = root.querySelector('#selected-economy-input');
  const selectedOptions = root.querySelector('#selected-economy-options');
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
  let activeCategory = 'all';
  const initialParams = new URLSearchParams(location.search);
  const economyByCode = new Map(economies.map(economy => [economy.code, economy]));
  const selectedEconomies = [...new Set((initialParams.get('compare') || '').split(',').map(code => code.trim().toUpperCase()))]
    .filter(code => economyByCode.has(code)).slice(0, 4);
  let activeComparisonView = initialParams.get('view') === 'selected' ? 'selected' : 'visual';
  let rankDirection = 'top';
  let latestComparisonContext = null;
  const requestedIndicator = initialParams.get('indicator');
  const requestedYear = initialParams.get('year');

  function refreshIndicatorSelect({keepSelection = true} = {}) {
    const prev = comparisonIndicator.value;
    const total = comparableIndicators.size;
    const count = fillIndicatorSelect(comparisonIndicator, [...comparableIndicators.values()], {
      category: activeCategory,
      query: comparisonIndicatorFilter?.value || ''
    });
    if (indicatorCountEl) {
      indicatorCountEl.textContent = count === total ? `（共 ${total} 項）` : `（顯示 ${count} / ${total} 項）`;
    }
    if (keepSelection && prev && [...comparisonIndicator.options].some(o => o.value === prev)) {
      comparisonIndicator.value = prev;
    } else if (comparisonIndicator.options.length && comparisonIndicator.options[0].value) {
      comparisonIndicator.value = comparisonIndicator.options[0].value;
      renderComparison(true);
    }
  }

  function renderCategoryPills() {
    if (!categoryBar) return;
    categoryBar.replaceChildren();
    for (const [id, label] of CATEGORY_GROUPS) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'pill-btn pill-subtle';
      btn.dataset.categoryId = id;
      btn.setAttribute('aria-pressed', String(id === activeCategory));
      btn.textContent = label;
      btn.addEventListener('click', () => {
        activeCategory = id;
        categoryBar.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.categoryId === activeCategory)));
        refreshIndicatorSelect({keepSelection: true});
      });
      categoryBar.append(btn);
    }
  }

  function optionForYear(item, countrySubset, chooseBest = false) {
    const coverage = new Map();
    for (const country of countrySubset) {
      for (const row of item.data[country.code] || []) {
        if (row[1] !== null) coverage.set(row[0], (coverage.get(row[0]) || 0) + 1);
      }
    }
    const years = [...coverage.keys()].sort((a, b) => b.localeCompare(a));
    const selectedYear = comparisonPeriod.value || requestedYear;
    comparisonPeriod.replaceChildren(...years.map(year => new Option(year, year)));
    if (!years.length) return;
    let best = years[0];
    for (const year of years) if (coverage.get(year) > coverage.get(best)) best = year;
    comparisonPeriod.value = chooseBest || !years.includes(selectedYear) ? best : selectedYear;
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
    for (const [label, scope] of [['排名', 'col'], ['經濟體', 'col'], ['洲別', 'col'], ['收入組別', 'col'], ['數值', 'col'], ['來源狀態', 'col'], ['來源註記', 'col']]) {
      const th = document.createElement('th');
      th.scope = scope;
      th.textContent = label === '數值' ? '數值（' + item.unit + '）' : label;
      header.append(th);
    }
    thead.append(header);
    const tbody = document.createElement('tbody');
    let rankCounter = 0;
    for (const entry of data) {
      const {country, row} = entry;
      const hasVal = Number.isFinite(row?.[1]);
      if (hasVal) {
        rankCounter++;
        entry.rank = rankCounter;
      } else {
        entry.rank = null;
      }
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
    return data;
  }

  const choices = new Map();
  for (const economy of [...economies].sort(compareEconomies)) {
    const label = `${economyName(economy.code)} (${economy.code})`;
    const option = document.createElement('option');
    option.value = label;
    option.label = economy.name;
    selectedOptions.append(option);
    choices.set(label.toLocaleLowerCase(), economy.code);
    choices.set(economy.name.toLocaleLowerCase(), economy.code);
  }

  function updateCompareUrl() {
    const url = new URL(location.href);
    if (selectedEconomies.length) url.searchParams.set('compare', selectedEconomies.join(','));
    else url.searchParams.delete('compare');
    if (activeComparisonView === 'selected') {
      url.searchParams.set('view', 'selected');
      url.searchParams.set('indicator', comparisonIndicator.value);
      if (comparisonPeriod.value) url.searchParams.set('year', comparisonPeriod.value);
    } else {
      url.searchParams.delete('view');
      url.searchParams.delete('year');
    }
    history.replaceState(null, '', url);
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
        renderComparison();
      });
      li.append(button);
      selectedList.append(li);
    }
  }

  function renderSelectedValues(item, year, provider) {
    if (!selectedEconomies.length) {
      const hint = document.createElement('p');
      hint.textContent = '搜尋並加入 2 至 4 個經濟體，即可並排比較。';
      selectedValues.replaceChildren(hint);
      return;
    }
    const observations = selectedEconomies.map(code => ({
      code, row: (item.data[code] || []).find(entry => entry[0] === year)
    }));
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
      value.textContent = formatComparisonNumber(row?.[1], item.unit) + (Number.isFinite(row?.[1]) ? ' ' + item.unit : '');
      top.append(link, value);
      const note = document.createElement('small');
      const footnote = observationNote(item, row);
      note.textContent = [year ? year + ' 年' : '', statusLabel(row, provider)].filter(Boolean).join(' · ');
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
    title.textContent = `${year} 年${rankDirection === 'top' ? '最高' : '最低'}前 10`;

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

    // Quick Country Rank Lookup inside Ranking Card
    const lookupWrap = document.createElement('div');
    lookupWrap.className = 'ranking-lookup';
    const lookupInput = document.createElement('input');
    lookupInput.type = 'search';
    lookupInput.placeholder = '查特定經濟體排名（如：香港、日本、美國）…';
    lookupInput.setAttribute('aria-label', '查詢特定經濟體排名');
    const lookupResult = document.createElement('div');
    lookupResult.className = 'ranking-lookup-result';
    lookupResult.hidden = true;
    lookupInput.addEventListener('input', () => {
      const q = lookupInput.value.trim().toLocaleLowerCase();
      if (!q) {
        lookupResult.hidden = true;
        lookupResult.replaceChildren();
        return;
      }
      const hits = data.filter(({country}) => {
        const hay = `${economyName(country.code)} ${country.name} ${country.code} ${country.iso2}`.toLocaleLowerCase();
        return hay.includes(q);
      }).slice(0, 4);
      lookupResult.replaceChildren();
      if (!hits.length) {
        const p = document.createElement('p');
        p.textContent = '目前篩選範圍內找不到該經濟體。';
        lookupResult.append(p);
      } else {
        for (const {country, row, rank} of hits) {
          const rowEl = document.createElement('a');
          rowEl.className = 'lookup-hit';
          rowEl.href = economyHref(country.code);
          const left = document.createElement('span');
          left.textContent = `${rank ? '#' + rank + ' ' : ''}${economyName(country.code)}`;
          const right = document.createElement('strong');
          right.textContent = Number.isFinite(row?.[1]) ? `${formatComparisonNumber(row[1], item.unit)} ${item.unit}` : '缺數';
          rowEl.append(left, right);
          lookupResult.append(rowEl);
        }
      }
      lookupResult.hidden = false;
    });
    lookupWrap.append(lookupInput, lookupResult);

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
      value.textContent = `${formatComparisonNumber(row[1], item.unit)} ${item.unit}`;
      li.append(rankBadge, link, track, value);
      list.append(li);
    }
    if (!ranks.length) {
      const empty = document.createElement('p');
      empty.className = 'ranking-empty';
      empty.textContent = '所選年份及洲別暫無可用數據。';
      comparisonRanking.replaceChildren(header, lookupWrap, empty);
      return;
    }
    comparisonRanking.replaceChildren(header, lookupWrap, list);
  }

  let mapTemplate;
  async function renderComparisonVisual(item, year, data, version) {
    renderRankingCard(item, year, data);
    const displayed = data.filter(({row}) => Number.isFinite(row?.[1]));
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
    map.setAttribute('aria-label', `${year} 年 ${item.label} 地圖；點擊有資料的經濟體可進入詳細頁面。`);

    const byCode = new Map(displayed.map(entry => [entry.country.code, entry]));
    const ordered = displayed.map(entry => entry.row[1]).sort((a, b) => a - b);

    const mapWrap = document.createElement('div');
    mapWrap.className = 'comparison-map-stage';
    const tooltip = document.createElement('div');
    tooltip.className = 'map-hover-tooltip';
    tooltip.hidden = true;

    for (const shape of map.querySelectorAll('[data-map-code]')) {
      const code = shape.dataset.mapCode;
      const entry = byCode.get(code);
      if (!entry) continue;
      const value = entry.row[1];
      const level = Math.min(4, Math.floor(ordered.indexOf(value) / ordered.length * 4) + 1);
      shape.dataset.level = String(level);
      shape.classList.add('is-clickable');
      const zhName = economyName(code);
      const formatted = `${formatComparisonNumber(value, item.unit)} ${item.unit}`;
      const svgTitle = document.createElementNS('http://www.w3.org/2000/svg', 'title');
      svgTitle.textContent = `${zhName}（第 ${entry.rank} 名）：${formatted}`;
      shape.append(svgTitle);

      shape.addEventListener('pointerenter', () => {
        tooltip.textContent = `${zhName} · #${entry.rank} · ${formatted}`;
        tooltip.hidden = false;
      });
      shape.addEventListener('pointerleave', () => {
        tooltip.hidden = true;
      });
      shape.addEventListener('click', () => {
        location.href = economyHref(code);
      });
    }

    const legend = document.createElement('div');
    legend.className = 'comparison-map-legend';
    if (ordered.length >= 4) {
      const q1 = ordered[0];
      const q2 = ordered[Math.floor(ordered.length * 0.25)];
      const q3 = ordered[Math.floor(ordered.length * 0.5)];
      const q4 = ordered[Math.floor(ordered.length * 0.75)];
      const qMax = ordered.at(-1);
      legend.innerHTML =
        `<span class="legend-item"><i class="lvl-1"></i>${formatCompactLegend(q1, item.unit)}–${formatCompactLegend(q2, item.unit)}</span>` +
        `<span class="legend-item"><i class="lvl-2"></i>${formatCompactLegend(q2, item.unit)}–${formatCompactLegend(q3, item.unit)}</span>` +
        `<span class="legend-item"><i class="lvl-3"></i>${formatCompactLegend(q3, item.unit)}–${formatCompactLegend(q4, item.unit)}</span>` +
        `<span class="legend-item"><i class="lvl-4"></i>${formatCompactLegend(q4, item.unit)}–${formatCompactLegend(qMax, item.unit)}</span>` +
        `<span class="legend-item"><i class="lvl-0"></i>缺數</span>`;
    } else {
      legend.textContent = `有值地區相對色階 · 缺數以灰色表示 · ${year} 年 · ${item.unit}`;
    }

    const hint = document.createElement('p');
    hint.className = 'map-click-hint';
    hint.textContent = `點擊地圖上任意著色經濟體即可進入其完整數據頁 · 單位：${item.unit}`;

    mapWrap.append(map, tooltip);
    comparisonMap.replaceChildren(mapWrap, legend, hint);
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
      let yearSubset = subset;
      if (activeComparisonView === 'selected') {
        const chosen = selectedEconomies.map(code => economyByCode.get(code));
        yearSubset = chosen.length && chosen.some(country =>
          (item.data[country.code] || []).some(row => row[1] !== null)) ? chosen : economies;
      }
      optionForYear(item, yearSubset, chooseBestYear);
      const year = comparisonPeriod.value;
      const displayedCountries = activeComparisonView === 'selected'
        ? selectedEconomies.map(code => economyByCode.get(code)) : subset;
      const count = displayedCountries.filter(country => (item.data[country.code] || []).some(row => row[0] === year && row[1] !== null)).length;
      const coverage = activeComparisonView === 'selected' && !displayedCountries.length
        ? '請先加入經濟體' : `${count} / ${displayedCountries.length} 個${activeComparisonView === 'selected' ? '已選' : ''}經濟體有值`;
      comparisonSummary.textContent = `${meta.label} · ${year ? year + ' 年' : '未有年份'} · ${coverage} · `;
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
      latestComparisonContext = {item, year, data};
      renderSelectedValues(item, year, provider);
      updateCompareUrl();
      if (activeComparisonView === 'visual') {
        await renderComparisonVisual(item, year, data, version).catch(error => {
          if (version === comparisonRequest) comparisonMap.textContent = '地圖暫時未能載入；排行及完整表格仍可查看。';
          console.error(error);
        });
      }
    } catch (error) {
      if (version !== comparisonRequest) return;
      dataError.hidden = false;
      comparisonSummary.textContent = '此指標暫時未能載入。';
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
      aggregateSummary.textContent = `${name} · ${item.label} · WDI 版本 ${databaseUpdatedAt}。${item.description}`;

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
          val.textContent = `${formatComparisonNumber(latest[1], item.unit)} ${item.unit}`;
          box.append(lbl, val);
          aggregateKpi.append(box);
          if (earliest && earliest[0] !== latest[0]) {
            const diff = latest[1] - earliest[1];
            const sub = document.createElement('div');
            sub.className = 'agg-kpi-sub';
            sub.textContent = `${earliest[0]} 年：${formatComparisonNumber(earliest[1], item.unit)} ${item.unit}（期間變動 ${diff >= 0 ? '+' : ''}${formatComparisonNumber(diff, item.unit)}）`;
            aggregateKpi.append(sub);
          }
        }
      }

      const chart = createLineChart(item, rows, name + ' ' + item.label, {wide: true});
      aggregateChart.replaceChildren();
      if (chart) aggregateChart.append(chart);
      const table = createObservationTableElement(item, rows, name + ' · ' + item.label, {formatValue: formatComparisonNumber, unitInHeader: true});
      const source = document.createElement('p');
      source.className = 'agg-source-link';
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

  if (requestedIndicator && comparableIndicators.has(requestedIndicator)) {
    comparisonIndicator.value = requestedIndicator;
  } else if (comparableIndicators.has('population')) {
    comparisonIndicator.value = 'population';
  }
  if (comparableIndicators.has('gdp-growth')) aggregateIndicator.value = 'gdp-growth';

  renderCategoryPills();
  if (indicatorCountEl) indicatorCountEl.textContent = `（共 ${comparableIndicators.size} 項）`;

  comparisonIndicator.addEventListener('change', () => {
    selectedStatus.textContent = '';
    renderComparison(true);
  });
  comparisonIndicatorFilter?.addEventListener('input', () => refreshIndicatorSelect({keepSelection: true}));
  comparisonTableSearch?.addEventListener('input', applyTableSearch);

  function setComparisonView(view) {
    activeComparisonView = view;
    selectedStatus.textContent = '';
    comparisonVisual.hidden = view !== 'visual';
    selectedPanel.hidden = view !== 'selected';
    comparisonTableWrap.hidden = view !== 'table';
    comparisonContinent.disabled = view === 'selected';
    root.querySelectorAll('[data-comparison-view]').forEach(button =>
      button.setAttribute('aria-pressed', String(button.dataset.comparisonView === view)));
    updateCompareUrl();
  }
  root.querySelector('.comparison-view-switch').addEventListener('click', event => {
    const view = event.target.closest('[data-comparison-view]')?.dataset.comparisonView;
    if (!view || view === activeComparisonView) return;
    setComparisonView(view);
    renderComparison();
  });
  selectedInput.addEventListener('input', () => {
    selectedInput.removeAttribute('aria-invalid');
    selectedStatus.textContent = '';
  });
  selectedForm.addEventListener('submit', event => {
    event.preventDefault();
    const text = selectedInput.value.trim();
    const code = choices.get(text.toLocaleLowerCase()) ||
      (economyByCode.has(text.toUpperCase()) ? text.toUpperCase() : null);
    if (!code) {
      selectedInput.setAttribute('aria-invalid', 'true');
      selectedStatus.textContent = '請從建議清單選擇經濟體，或輸入三字代碼。';
      return;
    }
    if (selectedEconomies.includes(code)) {
      selectedStatus.textContent = economyName(code) + '已在對照中。';
      return;
    }
    if (selectedEconomies.length === 4) {
      selectedStatus.textContent = '最多可對照 4 個經濟體；請先移除一個。';
      return;
    }
    selectedEconomies.push(code);
    selectedInput.value = '';
    selectedStatus.textContent = '已加入' + economyName(code);
    renderSelectedList();
    renderComparison();
  });
  comparisonPeriod.addEventListener('change', () => {
    selectedStatus.textContent = '';
    renderComparison();
  });
  comparisonContinent.addEventListener('change', () => renderComparison());
  aggregateIndicator.addEventListener('change', renderAggregate);
  aggregateGroup.addEventListener('change', renderAggregate);
  renderSelectedList();
  setComparisonView(activeComparisonView);
  renderComparison(!requestedYear);
  renderAggregate();

  function addIndicators(load, key, label) {
    load.then(module => {
      const selected = comparisonIndicator.value;
      for (const item of module[key]) {
        if (item.comparable !== false) comparableIndicators.set(item.id, item);
      }
      refreshIndicatorSelect({keepSelection: true});
      if (requestedIndicator && comparableIndicators.has(requestedIndicator) && comparisonIndicator.value !== requestedIndicator) {
        comparisonIndicator.value = requestedIndicator;
        renderComparison(!requestedYear);
      } else if (selected && [...comparisonIndicator.options].some(o => o.value === selected)) {
        comparisonIndicator.value = selected;
      }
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
