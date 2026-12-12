import {euSociety} from './eu-society-snapshot.js';

const node = (tag, text, className) => {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
};
const fmt = (value, unit) => value === null ? '缺數' : `${new Intl.NumberFormat('zh-HK', {maximumFractionDigits: 4}).format(value)} ${unit}`;
const descriptions = {e:'估計', p:'暫定', b:'序列中斷', d:'定義不同', c:'保密', u:'可靠性較低', f:'預測', n:'統計不顯著'};
const status = (flag, value) => {
  if (!flag) return value === null ? '缺數' : '官方列示';
  const codes = flag.replace(/\s+/g, '').split('');
  return `${value === null ? '缺數；' : ''}${codes.map(code => descriptions[code] || code).join('、')}（${flag}）`;
};

function chart(item) {
  const chart = node('ul', undefined, 'japan-chart');
  chart.setAttribute('aria-label', `${item.label}各期數值`);
  const max = Math.max(1, ...item.observations.map(row => Math.abs(row.value ?? 0)));
  for (const row of item.observations) {
    const line = node('li', undefined, 'japan-row');
    const track = node('div', undefined, 'japan-track');
    if (row.value !== null) {
      const bar = node('div', undefined, 'japan-fill');
      bar.style.width = `${row.value / max * 100}%`;
      track.append(bar);
    }
    line.append(node('span', row.period), track, node('span', fmt(row.value, item.unit)));
    chart.append(line);
  }
  return chart;
}

function details(item) {
  const detail = node('details');
  detail.append(node('summary', '查看口徑及完整數據表'));
  detail.append(node('p', item.description));
  detail.append(node('p', '橫條以零為基準；數值缺失時留空，官方標記保留在下方表格。'));
  const wrapper = node('div', undefined, 'japan-table-wrap');
  wrapper.tabIndex = 0;
  wrapper.setAttribute('role', 'region');
  wrapper.setAttribute('aria-label', `${item.label}數據表`);
  const table = node('table', undefined, 'japan-table');
  table.append(node('caption', `${item.label}（${item.unit}）`));
  const header = node('thead'), row = node('tr');
  for (const label of ['期間', '數值', '官方狀態']) { const th = node('th', label); th.scope = 'col'; row.append(th); }
  header.append(row);
  const body = node('tbody');
  for (const observation of item.observations) {
    const tr = node('tr'), th = node('th', observation.period);
    th.scope = 'row';
    tr.append(th, node('td', fmt(observation.value, item.unit)), node('td', status(observation.flag, observation.value)));
    body.append(tr);
  }
  table.append(header, body); wrapper.append(table); detail.append(wrapper);
  return detail;
}

try {
  if (!euSociety || !Array.isArray(euSociety.topics)) throw new Error('Invalid snapshot');
  document.querySelector('#snapshot-meta').textContent = `快照更新日期：${euSociety.checkedAt}；各系列有自己的統計期間。`;
  for (const topic of euSociety.topics) {
    const container = document.querySelector(`[data-topic="${topic.id}"]`);
    if (!container) continue;
    for (const item of topic.items) {
      try {
        if (!Array.isArray(item.observations) || !item.observations.length || !Number.isFinite(item.value)) throw new Error('Invalid series');
        const card = node('article', undefined, 'society-card');
        card.append(node('h3', item.label), node('p', fmt(item.value, item.unit), 'society-stat'), node('p', `${item.period} · ${status(item.flag, item.value)}`, 'china-metadata'), node('p', '近期走勢 · 以零為基準', 'visual-chart-note'), chart(item));
        const source = new URL(item.sourceUrl), data = new URL(item.dataUrl);
        if (source.protocol !== 'https:' || source.hostname !== 'ec.europa.eu' || data.protocol !== 'https:' || data.hostname !== 'ec.europa.eu') throw new Error('Unknown source');
        const links = node('p'), official = node('a', 'Eurostat 原始資料'), api = node('a', '資料查詢');
        official.href = source.href; api.href = data.href;
        links.append(official, document.createTextNode(' · '), api);
        card.append(links, details(item)); container.append(card);
      } catch (error) {
        console.error(error); container.append(node('p', `${item.label || '此系列'}未能載入。`, 'us-notice'));
        document.querySelector('#data-error').hidden = false;
      }
    }
  }
} catch (error) {
  console.error(error); document.querySelector('#data-error').hidden = false;
  document.querySelector('#snapshot-meta').textContent = '資料未能完整載入。';
}
