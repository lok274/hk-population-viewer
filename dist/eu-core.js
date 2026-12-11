import { euCore as japanSnapshot } from './eu-core-snapshot.js';
import { appendMetricChange } from './metric-overview.js?v=20261211-phase3-format';

const el = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
};
const display = (value, unit) => value === null ? '缺數' : `${new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 4}).format(value)} ${unit}`;
const oneDecimal = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 1, maximumFractionDigits: 1});
// 重點數字格用萬／億／兆一位小數；精確值保留喺下方數據表
const headlineDisplay = (value, unit) => {
  if (value === null) return '缺數';
  const abs = Math.abs(value);
  if (unit === '人' && abs >= 100_000_000) return `${oneDecimal.format(value / 100_000_000)} 億人`;
  if (unit === '人' && abs >= 10_000) return `${oneDecimal.format(value / 10_000)} 萬人`;
  if (unit === '百萬歐元' && abs >= 1_000_000) return `${oneDecimal.format(value / 1_000_000)} 兆歐元`;
  if (unit === '百萬歐元' && abs >= 100) return `${oneDecimal.format(value / 100)} 億歐元`;
  if (unit === '歐元' && abs >= 1_000_000_000_000) return `${oneDecimal.format(value / 1_000_000_000_000)} 兆歐元`;
  if (unit === '歐元' && abs >= 100_000_000) return `${oneDecimal.format(value / 100_000_000)} 億歐元`;
  return display(value, unit);
};
const period = value => value.endsWith('-FY') ? `${value.slice(0, 4)} 財政年度` : value;
const link = (url, text) => {
  const target = new URL(url);
  if (target.protocol !== 'https:' || !['ec.europa.eu', 'www.ecb.europa.eu', 'data-api.ecb.europa.eu'].includes(target.hostname)) throw new Error('Unknown source');
  const a = el('a', text); a.href = target.href; return a;
};

function chart(item) {
  const rows = item.observations.slice(-12);
  const chart = el('div', undefined, 'japan-chart');
  chart.setAttribute('aria-hidden', 'true');
  const signed = rows.some(row => row.value < 0);
  const max = Math.max(...rows.map(row => Math.abs(row.value || 0)), 1);
  for (const row of rows) {
    const line = el('div', undefined, 'japan-row');
    const track = el('div', undefined, `japan-track${signed ? ' signed' : ''}`);
    if (row.value !== null) {
      const fill = el('div', undefined, 'japan-fill');
      const width = Math.abs(row.value) / max * (signed ? 50 : 100);
      fill.style.width = `${width}%`;
      fill.style.left = `${signed ? (row.value < 0 ? 50 - width : 50) : 0}%`;
      track.append(fill);
    }
    line.append(el('span', period(row.period)), track, el('span', display(row.value, item.unit)));
    chart.append(line);
  }
  return chart;
}

function details(item) {
  const d = el('details'); d.append(el('summary', '查看口徑及完整數據表'));
  d.append(el('p', '橫條以零為基準；只展示最近 12 個期間，缺數不當作零。完整數據及註記見下表。'));
  d.append(el('p', item.description));
  const wrap = el('div', undefined, 'japan-table-wrap'); wrap.tabIndex = 0; wrap.setAttribute('role', 'region'); wrap.setAttribute('aria-label', `${item.label}數據表，可捲動`);
  const table = el('table', undefined, 'japan-table'); table.append(el('caption', `${item.label}（${item.unit}）`));
  const head = el('thead'), hr = el('tr');
  for (const name of ['期間', '數值', '狀態', '註記']) { const th = el('th', name); th.scope = 'col'; hr.append(th); }
  head.append(hr); const body = el('tbody');
  for (const row of item.observations) {
    const tr = el('tr'), th = el('th', period(row.period)); th.scope = 'row'; tr.append(th, el('td', display(row.value, item.unit)), el('td', row.status), el('td', row.note || '—')); body.append(tr);
  }
  table.append(head, body); wrap.append(table); d.append(wrap);
  return d;
}

try {
  if (!japanSnapshot || !Array.isArray(japanSnapshot.topics)) throw new Error('Invalid snapshot');
  document.querySelector('#snapshot-meta').textContent = `快照核對：${japanSnapshot.checkedAt}；各系列有自己的統計期間。`;

  const headlineBox = document.querySelector('#eu-headlines');
  for (const topicId of ['population','output','prices','labour']) {
    const item = japanSnapshot.topics.find(topic => topic.id === topicId)?.items[0];
    if (!item) continue;
    const card = el('a', undefined, 'us-headline'); card.href = `#${topicId}`;
    card.append(el('span', item.label), el('strong', headlineDisplay(item.value, item.unit)), el('small', period(item.period)));
    headlineBox.append(card);
  }
  for (const topic of japanSnapshot.topics) {
    const container = document.querySelector(`[data-topic="${topic.id}"]`);
    if (!container) continue;
    for (const item of topic.items) {
      try {
        if (!Array.isArray(item.observations) || !item.observations.length || (item.value !== null && !Number.isFinite(item.value))) throw new Error('Invalid series');
        const card = el('article', undefined, 'society-card');
        card.append(el('h3', item.label), el('p', display(item.value, item.unit), 'society-stat'), el('p', `${period(item.period)} · ${item.status}`, 'china-metadata'), el('p', `官方統計：${item.statName}`, 'china-metadata'));
        appendMetricChange(card, item.observations, item.unit, item.seasonalAdjustment, item.period);
        const source = el('p'); source.append(link(item.sourceUrl, '原始統計說明'));
        if (item.dataUrl !== item.sourceUrl) source.append(document.createTextNode(' · '), link(item.dataUrl, item.dataset === 'ECB' ? '歐洲央行數據' : 'Eurostat 數據'));
        card.append(el('p', '最近最多 12 期 · 以零為基準', 'visual-chart-note'), chart(item), source, details(item)); container.append(card);
      } catch (error) {
        console.error(error);
        container.append(el('p', `${item.label || '此系列'}未能載入。`, 'us-notice'));
        document.querySelector('#data-error').hidden = false;
      }
    }
  }
} catch (error) {
  console.error(error);
  document.querySelector('#data-error').hidden = false;
  document.querySelector('#snapshot-meta').textContent = '資料未能完整載入。';
}
