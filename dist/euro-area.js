import {appendMetricChange} from './metric-overview.js?v=20261210-all-regions';

const el = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
};
const display = (value, unit) => value === null ? '缺數' : `${new Intl.NumberFormat('zh-HK', {maximumFractionDigits: 4}).format(value)} ${unit}`;
const period = value => value.endsWith('-FY') ? `${value.slice(0, 4)} 財政年度` : value;
function validPeriod(value) {
  if (typeof value !== 'string') return false;
  if (/^[1-9]\d{3}(?:-Q[1-4]|-(?:0[1-9]|1[0-2]))?$/.test(value)) return true;
  if (!/^[1-9]\d{3}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === value;
}
const link = (url, text) => {
  const target = new URL(url);
  if (target.protocol !== 'https:' || !['ec.europa.eu', 'www.ecb.europa.eu', 'data-api.ecb.europa.eu'].includes(target.hostname)) throw new Error('Unknown source');
  const a = el('a', text); a.href = target.href; return a;
};

function chart(item) {
  const rows = item.observations.slice(-12);
  const chart = el('ul', undefined, 'japan-chart');
  chart.setAttribute('aria-label', `${item.label}各期數值`);
  const signed = rows.some(row => row.value < 0);
  const max = Math.max(...rows.map(row => Math.abs(row.value || 0)), 1);
  for (const row of rows) {
    const line = el('li', undefined, 'japan-row');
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
  const wrap = el('div', undefined, 'japan-table-wrap'); wrap.tabIndex = 0; wrap.setAttribute('role', 'region'); wrap.setAttribute('aria-label', `${item.label}數據表`);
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

const notice = document.querySelector('#data-error');
const errors = new Set();
function report(message, error) {
  console.error(error);
  errors.add(message);
  notice.textContent = `${[...errors].join('；')}。請參閱官方來源。`;
  notice.hidden = false;
}

function renderTopics(topics, sourceName) {
  for (const topic of topics) {
    try {
      if (!topic || typeof topic.id !== 'string' || !Array.isArray(topic.items) || !topic.items.length) throw new Error('Invalid topic');
      const container = [...document.querySelectorAll('[data-topic]')].find(node => node.dataset.topic === topic.id);
      if (!container) throw new Error(`Unknown topic: ${topic.id}`);
      for (const item of topic.items) {
        let target = container;
        try {
          if (!item || typeof item.id !== 'string' || !validPeriod(item.period) || typeof item.status !== 'string' || !Array.isArray(item.observations) || !item.observations.length || (item.value !== null && !Number.isFinite(item.value))) throw new Error('Invalid series');
          for (const row of item.observations) {
            if (!row || !validPeriod(row.period) || (row.value !== null && !Number.isFinite(row.value)) || typeof row.status !== 'string') throw new Error('Invalid observation');
          }
          if (topic.id === 'industry') {
            const kind = item.id.split('-')[1];
            target = [...container.querySelectorAll('[data-industry]')].find(node => node.dataset.industry === kind);
            if (!target) throw new Error(`Unknown industry series: ${item.id}`);
          }
          const card = el('article', undefined, 'society-card');
          card.append(el('h3', item.label), el('p', display(item.value, item.unit), 'society-stat'), el('p', `${period(item.period)} · ${item.status}`, 'china-metadata'), el('p', `官方統計：${item.statName}`, 'china-metadata'));
          appendMetricChange(card, item.observations, item.unit, item.seasonalAdjustment, item.period);
          const source = el('p'); source.append(link(item.sourceUrl, '原始統計說明'));
          if (item.dataUrl !== item.sourceUrl) source.append(document.createTextNode(' · '), link(item.dataUrl, item.dataset === 'ECB' ? '歐洲央行數據' : 'Eurostat 數據'));
          card.append(el('p', '最近最多 12 期 · 以零為基準', 'visual-chart-note'), chart(item), source, details(item)); target.append(card);
        } catch (error) {
          (target || container).append(el('p', `${item?.label || '此系列'}未能載入。`, 'us-notice'));
          report(`${sourceName}部分數據未能載入`, error);
        }
      }
    } catch (error) {
      report(`${sourceName}部分主題未能載入`, error);
    }
  }
}

async function loadArea() {
  try {
    const {euroArea} = await import('./euro-area-snapshot.js');
    if (!euroArea || !Array.isArray(euroArea.topics) || !euroArea.topics.length || typeof euroArea.checkedAt !== 'string') throw new Error('Invalid EA21 snapshot');
    document.querySelector('#snapshot-meta').textContent = `快照更新日期：${euroArea.checkedAt}；各系列有自己的統計期間。`;
    renderTopics(euroArea.topics, '歐元區');
  } catch (error) {
    document.querySelector('#snapshot-meta').textContent = '歐元區資料快照未能載入。';
    report('歐元區資料快照未能載入', error);
  }
}

async function loadRates() {
  try {
    const {euCore} = await import('./eu-core-snapshot.js');
    if (!euCore || !Array.isArray(euCore.topics) || typeof euCore.checkedAt !== 'string') throw new Error('Invalid ECB snapshot');
    const rates = euCore.topics.filter(topic => topic?.id === 'rates');
    if (!rates.length) throw new Error('ECB policy rates missing');
    document.querySelector('#ecb-snapshot-meta').textContent = `政策利率快照更新日期：${euCore.checkedAt}。`;
    renderTopics(rates, '歐洲央行政策利率');
  } catch (error) {
    document.querySelector('#ecb-snapshot-meta').textContent = '政策利率快照未能載入。';
    report('歐洲央行政策利率快照未能載入', error);
  }
}

loadArea();
loadRates();
