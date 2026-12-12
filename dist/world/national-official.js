import {getAnalysisReadings} from '../analysis/readings.js?v=20261212-primary-source-fix';
import {getNationalCore} from '../world-national-core.js?v=20261212-national-core';

const regions = {HKG: 'hk', USA: 'us', CHN: 'cn', JPN: 'jp'};
const themes = {
  population: ['population'],
  economy: ['economy'],
  prices: ['prices'],
  labour: ['employment'],
  living: ['income', 'affordability'],
  industry: ['industry'],
  environment: ['environment'],
  health: ['environment']
};
const sourceHosts = {
  HKG: ['censtatd.gov.hk', 'chp.gov.hk'],
  USA: ['bea.gov', 'bls.gov', 'census.gov', 'federalreserve.gov', 'epa.gov', 'cdc.gov'],
  CHN: ['stats.gov.cn', 'nhc.gov.cn'],
  JPN: ['stat.go.jp', 'cao.go.jp', 'mhlw.go.jp', 'customs.go.jp', 'env.go.jp'],
  GBR: ['ons.gov.uk'],
  CAN: ['statcan.gc.ca'],
  AUS: ['abs.gov.au'],
  BRA: ['ibge.gov.br']
};
const sourceNames = {
  'censtatd.gov.hk': '香港政府統計處',
  'chp.gov.hk': '香港衞生防護中心',
  'bea.gov': '美國經濟分析局',
  'bls.gov': '美國勞工統計局',
  'census.gov': '美國人口普查局',
  'federalreserve.gov': '美國聯邦儲備局',
  'epa.gov': '美國環境保護署',
  'cdc.gov': '美國疾病控制與預防中心',
  'stats.gov.cn': '中國國家統計局',
  'nhc.gov.cn': '中國國家衛生健康委員會',
  'stat.go.jp': '日本總務省統計局',
  'cao.go.jp': '日本內閣府',
  'mhlw.go.jp': '日本厚生勞動省',
  'customs.go.jp': '日本海關',
  'env.go.jp': '日本環境省',
  'ons.gov.uk': '英國國家統計局',
  'statcan.gc.ca': '加拿大統計局',
  'abs.gov.au': '澳洲統計局',
  'ibge.gov.br': '巴西地理統計局'
};
const statusLabels = {published: '已公布', revised: '修訂數字', preliminary: '初步數字', provisional: '暫定數字', final: '最終數字', unspecified: '此快照未標逐期狀態'};
const adjustmentLabels = {
  'not-seasonally-adjusted': '未經季節調整',
  'seasonally-adjusted': '經季節調整',
  'rolling-quarter': '重疊三個月期間',
  'overlapping-five-year': '重疊五年調查'
};
const priceBasisLabels = {
  current: '現價', 'current-prices': '現價', 'not-applicable': '不適用',
  'volume-index-1995': '1995 年平均＝100 的鏈量指數', '12-month-change': '十二個月變動',
  'index-2002': '2002 年＝100 的指數', 'index-sep-2025': '2025 年 9 月＝100 的指數'
};
const annualizationLabels = {'not-annualized': '未年率化', annualized: '年率化', 'annualized-level': '按年率表示的水平'};
const numberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 4});
const smallNumberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumSignificantDigits: 4});

function officialUrl(source, economyCode) {
  if (typeof source !== 'string') return null;
  try {
    const url = new URL(source);
    if (url.protocol !== 'https:' || url.username || url.password) return null;
    const host = url.hostname.toLowerCase();
    if (!sourceHosts[economyCode]?.some(allowed => host === allowed || host.endsWith(`.${allowed}`))) return null;
    return url.href;
  } catch {
    return null;
  }
}

function latestObservation(series) {
  return (Array.isArray(series.observations) ? series.observations : [])
    .filter(row => row && typeof row.period === 'string' && Number.isFinite(row.value))
    .sort((left, right) => right.period.localeCompare(left.period))[0] || null;
}

function formattedValue(value) {
  if (value !== 0 && Math.abs(value) < 0.0001) return smallNumberFormat.format(value);
  return numberFormat.format(value);
}

function sourceName(source) {
  const host = new URL(source).hostname.toLowerCase();
  return Object.entries(sourceNames).find(([domain]) => host === domain || host.endsWith(`.${domain}`))?.[1] || '政府原表';
}

function makeValue(series, observation, source, derived) {
  const card = document.createElement('div');
  card.className = 'world-official-value';

  const label = document.createElement('strong');
  label.textContent = series.label;
  const value = document.createElement('span');
  value.textContent = `${formattedValue(observation.value)} ${series.unit || ''}`.trim();
  const meta = document.createElement('small');
  const status = typeof observation.status === 'string' && observation.status ? observation.status : '發布狀態未標示';
  meta.textContent = `${observation.period} · ${statusLabels[status.toLowerCase()] || status}`;
  if (observation.releaseDate) meta.append(` · 來源記錄日期 ${observation.releaseDate}`);
  if (series.adjustment && series.adjustment !== 'unknown') {
    meta.append(` · ${adjustmentLabels[series.adjustment] || series.adjustment}`);
  }
  if (series.geography) meta.append(` · ${series.geography}`);
  if (series.periodMeaning) meta.append(` · ${series.periodMeaning}`);
  if (series.statusNote) meta.append(` · ${series.statusNote}`);
  if (derived) meta.append(' · 本站按官方原表計算');
  const sourceRow = document.createElement('p');
  sourceRow.className = 'world-official-source';
  const link = document.createElement('a');
  link.href = source;
  link.textContent = `來源：${sourceName(source)} ↗`;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  sourceRow.append(link);
  card.append(label, value, meta);
  if (derived) {
    const method = document.createElement('small');
    method.textContent = observation.note?.split('；來源 ')[0] || '由官方原表數值計算，計算口徑見地區專頁。';
    card.append(method);
  }
  card.append(sourceRow);
  return card;
}

function createNationalCorePanel(snapshot) {
  const {economyCode, series, checkedAt} = snapshot;
  const values = series.map(item => ({
    series: item,
    observation: latestObservation(item),
    source: officialUrl(item.source.url, economyCode)
  }));
  if (values.some(item => !item.source)) throw new Error(`Invalid local official source: ${economyCode}`);

  const section = document.createElement('section');
  section.className = 'world-official-panel';
  const heading = document.createElement('h3');
  heading.textContent = '當地官方數據';
  const note = document.createElement('p');
  note.className = 'world-official-note';
  note.textContent = `快照核對：${checkedAt}。本地原表的期間及口徑可能與下方 WDI 不同。`;
  const grid = document.createElement('div');
  grid.className = 'world-official-values';
  for (const {series: item, observation, source} of values) {
    const card = observation
      ? makeValue({label: item.labelZh, unit: item.unit, adjustment: item.seasonalAdjustment,
        geography: item.geography,
        periodMeaning: item.id === 'ons-unemployment-16-plus' ? '三個月移動（月份是中間月）' : '',
        statusNote: item.id === 'statcan-population-july' ? '官方表另列估計階段，見表註' : ''},
      observation, source, false)
      : document.createElement('div');
    if (!observation) {
      card.className = 'world-official-value';
      const label = document.createElement('strong');
      label.textContent = item.labelZh;
      const unavailable = document.createElement('span');
      unavailable.textContent = '缺數';
      card.append(label, unavailable);
    }
    const definition = document.createElement('small');
    definition.textContent = item.definition;
    card.append(definition);
    if (item.source.statusUrl) {
      const statusUrl = officialUrl(item.source.statusUrl, economyCode);
      if (!statusUrl) throw new Error(`Invalid local official status source: ${economyCode}`);
      const statusLink = document.createElement('a');
      statusLink.href = statusUrl;
      statusLink.target = '_blank';
      statusLink.rel = 'noopener noreferrer';
      statusLink.textContent = '查看官方發布狀態 ↗';
      card.append(statusLink);
    }
    const details = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = `查看${item.labelZh}原表數值與口徑`;
    const method = document.createElement('p');
    method.textContent = [item.geography, item.frequency === 'annual' ? '年度' : item.frequency === 'quarterly' ? '季度' : '月度',
      item.unit, adjustmentLabels[item.seasonalAdjustment] || '季調狀態未標示',
      priceBasisLabels[item.priceBasis] || item.priceBasis,
      annualizationLabels[item.annualization] || item.annualization].join(' · ');
    if (item.source.versionDate) method.append(` · 來源版本：${item.source.versionDate}`);
    if (item.id === 'ons-unemployment-16-plus') method.append(' · 三個月移動，期間標籤為中間月');
    const table = document.createElement('table');
    const caption = document.createElement('caption');
    caption.textContent = `${item.labelZh} · ${item.source.agency} · ${item.source.code}`;
    const thead = document.createElement('thead');
    const header = document.createElement('tr');
    for (const label of ['期間', `數值（${item.unit}）`, '狀態']) {
      const cell = document.createElement('th');
      cell.scope = 'col';
      cell.textContent = label;
      header.append(cell);
    }
    thead.append(header);
    const tbody = document.createElement('tbody');
    for (const row of [...item.observations].reverse()) {
      const tr = document.createElement('tr');
      const periodCell = document.createElement('th');
      periodCell.scope = 'row';
      periodCell.textContent = row.period;
      tr.append(periodCell);
      for (const text of [row.value === null ? '缺數' : formattedValue(row.value),
        row.value === null ? row.missingReason : [statusLabels[row.status] || row.status,
          row.releaseDate && `來源記錄日期 ${row.releaseDate}`].filter(Boolean).join(' · ')]) {
        const cell = document.createElement('td');
        cell.textContent = text;
        tr.append(cell);
      }
      tbody.append(tr);
    }
    table.append(caption, thead, tbody);
    const tableScroll = document.createElement('div');
    tableScroll.className = 'world-official-table-scroll';
    tableScroll.tabIndex = 0;
    tableScroll.setAttribute('role', 'region');
    tableScroll.setAttribute('aria-label', `${item.labelZh}歷年數據表，可橫向捲動`);
    tableScroll.append(table);
    details.append(summary, method, tableScroll);
    if (!item.source.dataUrl.includes('/wds/rest/getDataFromVectorsAndLatestNPeriods')) {
      const dataLink = document.createElement('a');
      dataLink.href = officialUrl(item.source.dataUrl, economyCode);
      dataLink.target = '_blank';
      dataLink.rel = 'noopener noreferrer';
      dataLink.textContent = '查看官方數據接口 ↗';
      details.append(dataLink);
    }
    card.append(details);
    grid.append(card);
  }
  section.append(heading, note, grid);
  return section;
}

export async function createNationalOfficialPanel(topic, economyCode) {
  const nationalCore = await getNationalCore(economyCode, topic);
  if (nationalCore) return createNationalCorePanel(nationalCore);
  const region = regions[economyCode];
  const selectedThemes = topic === 'health' && ['HKG', 'USA'].includes(economyCode) ? ['health'] : themes[topic];
  if (!region || !selectedThemes) return null;

  const groups = await Promise.allSettled(selectedThemes.map(theme => getAnalysisReadings(region, theme)));
  const chosen = [];
  for (const group of selectedThemes.map((_, index) => groups[index])) {
    if (group.status !== 'fulfilled') continue;
    const safe = group.value
      .filter(series => topic === 'health'
        ? series.id.startsWith('life-expectancy') || ['physicians', 'infant-mortality'].includes(series.id)
        : topic !== 'environment' || !['life-expectancy', 'physicians', 'infant-mortality'].includes(series.id))
      .map(series => ({series, observation: latestObservation(series), source: officialUrl(series.source, economyCode),
        derived: economyCode === 'USA' && ['renter-burden', 'renter-computable'].includes(series.id)}))
      .filter(item => item.observation && item.source);
    chosen.push(...safe.slice(0, topic === 'living' ? 2 : 4));
  }
  const values = chosen.slice(0, 4);
  if (!values.length) return null;

  const section = document.createElement('section');
  section.className = 'world-official-panel';
  const heading = document.createElement('h3');
  heading.textContent = '當地官方數據';
  const note = document.createElement('p');
  note.className = 'world-official-note';
  note.textContent = '本地政府來源快照；期間、範圍及口徑可能與 WDI 不同。下方另列 WDI 等國際資料，來源見各卡。';
  const first = document.createElement('div');
  first.className = 'world-official-values';
  values.slice(0, 2).forEach(item => first.append(makeValue(item.series, item.observation, item.source, item.derived)));
  section.append(heading, note, first);

  if (values.length > 2) {
    const details = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = `查看其餘 ${values.length - 2} 項當地數據`;
    const rest = document.createElement('div');
    rest.className = 'world-official-values';
    values.slice(2).forEach(item => rest.append(makeValue(item.series, item.observation, item.source, item.derived)));
    details.append(summary, rest);
    section.append(details);
  }

  return section;
}
