import {worldEconomyCatalog} from './world-economies-catalog.js?v=20261203-development';

const economyByCode = new Map(worldEconomyCatalog.economies.map(economy => [economy.code, economy]));
const continentNames = {
  africa: '非洲', asia: '亞洲', europe: '歐洲', 'north-america': '北美洲',
  'south-america': '南美洲', oceania: '大洋洲', antarctica: '南極洲'
};
const incomeNames = {
  HIC: '高收入經濟體', LIC: '低收入經濟體', LMC: '中低收入經濟體',
  UMC: '中高收入經濟體', MIC: '中等收入經濟體', LMY: '低及中等收入經濟體'
};
const aggregateNames = {
  WLD: '世界', AFR: '非洲', AFE: '非洲東部和南部', AFW: '非洲西部和中部',
  ARB: '阿拉伯世界', EAP: '東亞及太平洋（不含高收入經濟體）', EAS: '東亞及太平洋',
  ECA: '歐洲及中亞（不含高收入經濟體）', ECS: '歐洲及中亞', EUU: '歐盟', EMU: '歐元區',
  LAC: '拉丁美洲及加勒比（不含高收入經濟體）', LCN: '拉丁美洲及加勒比',
  MNA: '中東及北非（不含高收入經濟體）', MEA: '中東、北非、阿富汗及巴基斯坦',
  NAC: '北美洲', SAS: '南亞', SSA: '撒哈拉以南非洲（不含高收入經濟體）',
  SSF: '撒哈拉以南非洲'
};
const numberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 8});
const tinyNumberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumSignificantDigits: 6});
const scoreFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});
const displayNames = typeof Intl.DisplayNames === 'function' ? new Intl.DisplayNames(['zh-Hant'], {type: 'region'}) : null;
const topicCache = new Map();

export function continentName(code) {
  return continentNames[code] || '未分類';
}

export function incomeName(code) {
  return incomeNames[code] || code || '未分類';
}

export function economyName(code) {
  const economy = economyByCode.get(code);
  if (!economy) return code;
  if (code === 'HKG') return '香港';
  if (code === 'CHI') return '海峽群島';
  try {
    if (!displayNames) return economy.name;
    const name = displayNames.of(economy.iso2);
    if (name && name.toUpperCase() !== economy.iso2) return name;
  } catch {}
  return economy.name;
}

export function aggregateName(group) {
  return aggregateNames[group.code] || group.name || group.code;
}

export function formatNumber(value) {
  if (value === null || value === undefined) return '缺數';
  return value !== 0 && Math.abs(value) < 1e-8 ? tinyNumberFormat.format(value) : numberFormat.format(value);
}

export function statusLabel(row, provider = 'WDI') {
  if (!row || row[1] === null) return '缺數';
  return row[2] || provider + ' 未提供狀態旗標';
}

export async function loadWorldTopic(topic) {
  if (!topicCache.has(topic)) {
    const pending = import('./world-economy-data/' + topic + '.js?v=20261203-development')
      .then(module => {
        const snapshot = module.worldEconomyTopics;
        if (!snapshot || !snapshot.series || !snapshot.databaseUpdatedAt) throw new Error('Invalid topic snapshot: ' + topic);
        return snapshot;
      })
      .catch(error => {
        topicCache.delete(topic);
        throw error;
      });
    topicCache.set(topic, pending);
  }
  return topicCache.get(topic);
}

function isIncomeDistribution(series) {
  return series.id === 'income-share-bottom-20' || series.id === 'income-share-top-20';
}

export function createLineChart(series, rows, label = series.label) {
  const valid = rows.filter(row => row[1] !== null);
  if (!valid.length) return null;
  const values = valid.map(row => row[1]);
  const min = Math.min(...values, 0), max = Math.max(...values, series.bounds ? 100 : 0), range = max - min || 1;
  const svgNs = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNs, 'svg');
  svg.setAttribute('class', 'state-chart aggregate-chart');
  svg.setAttribute('viewBox', '0 0 300 110');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', label + '走勢；完整數值見下方數據表');
  const path = document.createElementNS(svgNs, 'path');
  const dots = [];
  const commands = [];
  const distribution = isIncomeDistribution(series);
  let previous = null;
  let previousBasis;
  rows.forEach(([period, value, status, note], index) => {
    if (value === null) {
      previous = null;
      return;
    }
    const x = 9 + index * 282 / Math.max(rows.length - 1, 1);
    const y = 82 - (value - min) * 64 / range;
    const basis = distribution ? /unit-record (income|consumption) data/i.exec(note)?.[1] : undefined;
    const basisChanged = distribution && (!basis || basis !== previousBasis);
    const broken = previous === null || Number(period) - Number(previous) !== 1 || /(^|[;, ])B($|[;, ])/.test(status || '') || basisChanged;
    commands.push((broken ? 'M' : 'L') + x.toFixed(1) + ' ' + y.toFixed(1));
    previous = period;
    previousBasis = basis;
    const dot = document.createElementNS(svgNs, 'circle');
    dot.setAttribute('cx', x.toFixed(1));
    dot.setAttribute('cy', y.toFixed(1));
    dot.setAttribute('r', '2.7');
    dots.push(dot);
  });
  path.setAttribute('d', commands.join(' '));
  svg.append(path, ...dots);
  const start = document.createElementNS(svgNs, 'text');
  start.setAttribute('x', '8');
  start.setAttribute('y', '104');
  start.textContent = rows[0][0];
  const end = document.createElementNS(svgNs, 'text');
  end.setAttribute('x', '292');
  end.setAttribute('y', '104');
  end.setAttribute('text-anchor', 'end');
  end.textContent = rows.at(-1)[0];
  svg.append(start, end);
  return svg;
}

function formatConfidenceInterval(bounds, format = formatNumber) {
  return bounds ? format(bounds[0]) + ' 至 ' + format(bounds[1]) : '—';
}

export function createObservationTable(series, rows, label = series.label, {provider = 'WDI', bounds} = {}) {
  const wrapper = document.createElement('div');
  wrapper.className = 'sea-table state-table';
  wrapper.setAttribute('role', 'region');
  wrapper.setAttribute('aria-label', label + '數據表');
  wrapper.tabIndex = 0;
  const table = document.createElement('table');
  const caption = document.createElement('caption');
  caption.textContent = label + '（' + series.unit + '）';
  const thead = document.createElement('thead');
  const header = document.createElement('tr');
  const headers = ['年份', '數值'];
  if (bounds) headers.push('90% 信賴區間');
  headers.push('來源狀態', '來源註記');
  for (const title of headers) {
    const th = document.createElement('th');
    th.scope = 'col';
    th.textContent = title;
    header.append(th);
  }
  thead.append(header);
  const tbody = document.createElement('tbody');
  for (const [period, value, status, note] of [...rows].reverse()) {
    const tr = document.createElement('tr');
    const year = document.createElement('th');
    year.scope = 'row';
    year.textContent = period;
    const amount = document.createElement('td');
    amount.textContent = formatNumber(value);
    const state = document.createElement('td');
    state.textContent = statusLabel([period, value, status, note], provider);
    const footnote = document.createElement('td');
    footnote.className = 'sea-footnote';
    footnote.textContent = note || '—';
    tr.append(year, amount);
    if (bounds) {
      const interval = document.createElement('td');
      interval.textContent = formatConfidenceInterval(bounds[period]);
      tr.append(interval);
    }
    tr.append(state, footnote);
    tbody.append(tr);
  }
  table.append(caption, thead, tbody);
  wrapper.append(table);
  return wrapper;
}

function safeSourceUrl(source, provider) {
  if (!source) return '';
  try {
    const url = new URL(source);
    const trustedHost = provider === '聯合國 SDG'
      ? ['unstats.un.org', 'www.who.int', 'databrowser.uis.unesco.org'].includes(url.hostname)
      : url.hostname === 'worldbank.org' || url.hostname.endsWith('.worldbank.org');
    if (url.protocol === 'https:' && trustedHost) return url.href;
  } catch {}
  return '';
}

export function createSeriesCard(series, code, provider = 'WDI') {
  const rows = series.data?.[code] ?? (provider === 'WDI' ? null : []);
  if (!Array.isArray(rows)) throw new Error('Missing observations for ' + code + ': ' + series.id);
  let previous = '';
  for (const row of rows) {
    if (!Array.isArray(row) || row.length !== 4 || !/^\d{4}$/.test(row[0]) || row[0] <= previous ||
        (row[1] !== null && !Number.isFinite(row[1])) || typeof row[2] !== 'string' || typeof row[3] !== 'string') {
      throw new Error('Invalid observation for ' + code + ': ' + series.id);
    }
    previous = row[0];
  }
  const latest = [...rows].reverse().find(row => row[1] !== null);
  const bounds = series.bounds ? (series.bounds[code] ?? {}) : undefined;
  const article = document.createElement('article');
  article.className = 'state-card';
  const heading = document.createElement('h3');
  heading.textContent = series.label;
  const value = document.createElement('p');
  value.className = 'state-value';
  const formatValue = provider === 'WGI' ? scoreFormat.format : formatNumber;
  value.textContent = latest ? formatValue(latest[1]) + ' ' + series.unit : '—';
  const detail = document.createElement('p');
  detail.textContent = latest
    ? '所列期間最新：' + latest[0] + ' · ' + statusLabel(latest, provider) + '。' + series.description
    : '所列期間沒有數據。' + series.description;
  if (latest && isIncomeDistribution(series)) detail.append(' 折線只連接有註明相同口徑的相鄰年份。');
  article.append(heading, value, detail);
  if (latest && bounds?.[latest[0]]) {
    const interval = document.createElement('p');
    interval.textContent = '90% 信賴區間：' + formatConfidenceInterval(bounds[latest[0]], formatValue) + ' ' + series.unit;
    article.append(interval);
  }
  const chart = createLineChart(series, rows);
  if (chart) article.append(chart);
  const disclosure = document.createElement('details');
  const summary = document.createElement('summary');
  summary.textContent = rows.length ? '查看十年數據及來源' : '查看資料定義及來源';
  disclosure.append(summary);
  if (rows.length) disclosure.append(createObservationTable(series, rows, series.label, {provider, bounds}));
  const source = document.createElement('div');
  source.className = 'world-wdi-source';
  const url = safeSourceUrl(series.source, provider);
  const link = document.createElement('a');
  if (url) {
    link.href = url;
    link.textContent = provider + ' 指標資料 ↗';
    source.append(link);
  } else {
    source.textContent = '來源連結未能驗證';
  }
  for (const [address, label] of [[series.sourceDownload, '下載原始工作簿'], [series.methodology, '統計方法']]) {
    const extraUrl = safeSourceUrl(address, provider);
    if (!extraUrl) continue;
    const extra = document.createElement('a');
    extra.href = extraUrl;
    extra.textContent = label + ' ↗';
    source.append(' · ', extra);
  }
  const upstream = document.createElement('p');
  upstream.textContent = '資料機構：' + (series.sourceOrganization || '未提供') + '。來源版本：' + (series.databaseUpdatedAt || '未提供') + '。';
  const description = document.createElement('details');
  const noteSummary = document.createElement('summary');
  noteSummary.textContent = '查看原文定義';
  const note = document.createElement('p');
  note.lang = 'en';
  note.textContent = series.sourceNote || '未提供';
  description.append(noteSummary, note);
  source.append(upstream, description);
  disclosure.append(source);
  article.append(disclosure);
  return article;
}
