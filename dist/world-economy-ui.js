import {worldEconomyCatalog} from './world-economies-catalog.js?v=20261202-geography';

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
  return value === null || value === undefined ? '缺數' : numberFormat.format(value);
}

export function statusLabel(row) {
  if (!row || row[1] === null) return '缺數';
  return row[2] || 'WDI 未提供狀態旗標';
}

export async function loadWorldTopic(topic) {
  if (!topicCache.has(topic)) {
    const pending = import('./world-economy-data/' + topic + '.js?v=20261202-world')
      .then(module => {
        const snapshot = module.worldEconomyTopics;
        if (!snapshot || !snapshot.series || !snapshot.databaseUpdatedAt) throw new Error('Invalid WDI topic snapshot: ' + topic);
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

export function createLineChart(series, rows, label = series.label) {
  const valid = rows.filter(row => row[1] !== null);
  if (!valid.length) return null;
  const values = valid.map(row => row[1]);
  const min = Math.min(...values, 0), max = Math.max(...values, 0), range = max - min || 1;
  const svgNs = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNs, 'svg');
  svg.setAttribute('class', 'state-chart aggregate-chart');
  svg.setAttribute('viewBox', '0 0 300 110');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', label + '走勢；完整數值見下方數據表');
  const path = document.createElementNS(svgNs, 'path');
  const dots = [];
  const commands = [];
  let previous = null;
  rows.forEach(([period, value, status], index) => {
    if (value === null) {
      previous = null;
      return;
    }
    const x = 9 + index * 282 / Math.max(rows.length - 1, 1);
    const y = 82 - (value - min) * 64 / range;
    const broken = previous === null || Number(period) - Number(previous) !== 1 || /(^|[;, ])B($|[;, ])/.test(status || '');
    commands.push((broken ? 'M' : 'L') + x.toFixed(1) + ' ' + y.toFixed(1));
    previous = period;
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

export function createObservationTable(series, rows, label = series.label) {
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
  for (const title of ['年份', '數值', '來源狀態', '來源註記']) {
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
    state.textContent = statusLabel([period, value, status, note]);
    const footnote = document.createElement('td');
    footnote.className = 'sea-footnote';
    footnote.textContent = note || '—';
    tr.append(year, amount, state, footnote);
    tbody.append(tr);
  }
  table.append(caption, thead, tbody);
  wrapper.append(table);
  return wrapper;
}

function safeWdiUrl(source) {
  try {
    const url = new URL(source);
    if (url.protocol === 'https:' && (url.hostname === 'worldbank.org' || url.hostname.endsWith('.worldbank.org'))) return url.href;
  } catch {}
  return '';
}

export function createSeriesCard(series, code) {
  const rows = series.data?.[code];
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
  const article = document.createElement('article');
  article.className = 'state-card';
  const heading = document.createElement('h3');
  heading.textContent = series.label;
  const value = document.createElement('p');
  value.className = 'state-value';
  value.textContent = formatNumber(latest?.[1]) + ' ' + series.unit;
  const detail = document.createElement('p');
  detail.textContent = latest
    ? '所列期間最新：' + latest[0] + ' · ' + statusLabel(latest) + '。' + series.description
    : '所列期間沒有數據。' + series.description;
  article.append(heading, value, detail);
  const chart = createLineChart(series, rows);
  if (chart) article.append(chart);
  const disclosure = document.createElement('details');
  const summary = document.createElement('summary');
  summary.textContent = '查看完整十年數據及來源';
  disclosure.append(summary, createObservationTable(series, rows));
  const source = document.createElement('div');
  source.className = 'world-wdi-source';
  const url = safeWdiUrl(series.source);
  const link = document.createElement('a');
  if (url) {
    link.href = url;
    link.textContent = '世界銀行 WDI 指標資料 ↗';
    source.append(link);
  } else {
    source.textContent = '世界銀行來源連結未能驗證';
  }
  const upstream = document.createElement('p');
  upstream.textContent = 'WDI 上游資料機構：' + (series.sourceOrganization || '未提供') + '。資料庫版本：' + (series.databaseUpdatedAt || '未提供') + '。';
  const description = document.createElement('details');
  const noteSummary = document.createElement('summary');
  noteSummary.textContent = '查看 WDI 原文定義';
  const note = document.createElement('p');
  note.lang = 'en';
  note.textContent = series.sourceNote || '未提供';
  description.append(noteSummary, note);
  source.append(upstream, description);
  disclosure.append(source);
  article.append(disclosure);
  return article;
}
