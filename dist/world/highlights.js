import {worldEconomyHighlights} from '../world-economy-highlights.js?v=20261211-phase3-format';
import {chartReader} from '../chart-reader.js?v=20261212-labels';

const number = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});
const smallPercent = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});
const svgNs = 'http://www.w3.org/2000/svg';

function valueText(value, unit) {
  if (value === null) return '缺數';
  if (unit === '人') {
    if (Math.abs(value) >= 1e8) return number.format(value / 1e8) + ' 億人';
    if (Math.abs(value) >= 1e4) return number.format(value / 1e4) + ' 萬人';
    return number.format(value) + ' 人';
  }
  if (unit === '%') return (Math.abs(value) < 0.1 ? smallPercent : number).format(value) + '%';
  return number.format(value) + ' ' + unit;
}

function trend(card) {
  const rows = card.rows;
  const valid = rows.filter(row => row[1] !== null);
  if (valid.length < 2) return null;
  const values = valid.map(row => row[1]);
  const low = Math.min(...values), high = Math.max(...values);
  const padding = (high - low) * 0.12 || Math.max(Math.abs(high) * 0.05, 1);
  const y = value => 72 - (value - low + padding) / (high - low + padding * 2) * 58;
  const svg = document.createElementNS(svgNs, 'svg');
  svg.setAttribute('class', 'visual-mini-trend');
  svg.setAttribute('viewBox', '0 0 240 96');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', card.label + '年度走勢');
  const path = document.createElementNS(svgNs, 'path');
  let previous = null;
  const commands = [];
  const readings = rows.map(([year, value, status], index) => {
    const x = 12 + index * 216 / Math.max(rows.length - 1, 1);
    if (value === null) { previous = null; return {x, period: year, value: '缺數'}; }
    const broken = previous === null || Number(year) - Number(previous) !== 1 || /(^|[;, ])B($|[;, ])|統計斷點|時間序列斷點/.test(status || '');
    commands.push(`${broken ? 'M' : 'L'}${x.toFixed(1)} ${y(value).toFixed(1)}`);
    previous = year;
    const display = valueText(value, card.unit);
    return {x, y: y(value), period: year, label: display, value: display};
  });
  path.setAttribute('d', commands.join(' '));
  svg.append(path);
  for (const [x, text, anchor] of [[12, rows[0][0], 'start'], [228, rows.at(-1)[0], 'end']]) {
    const label = document.createElementNS(svgNs, 'text');
    label.setAttribute('x', x);
    label.setAttribute('y', '91');
    label.setAttribute('text-anchor', anchor);
    label.textContent = text;
    svg.append(label);
  }
  return chartReader(svg, readings);
}

export function renderWorldHighlights(root, code) {
  if (!root) return;
  const cards = worldEconomyHighlights[code];
  if (!Array.isArray(cards)) {
    root.textContent = '數據速覽暫時未能載入。';
    return;
  }
  root.replaceChildren(...cards.map(card => {
    const article = document.createElement('article');
    article.className = 'state-card visual-highlight-card';
    const title = document.createElement('h3');
    title.textContent = card.label;
    const latest = [...card.rows].reverse().find(row => row[1] !== null);
    const value = document.createElement('p');
    value.className = 'state-value';
    value.textContent = valueText(latest?.[1] ?? null, card.unit);
    const period = document.createElement('p');
    period.className = 'visual-highlight-period';
    period.textContent = `${latest ? latest[0] + ' 年' : '缺數（所列期間沒有數據）'} · WDI · 快照核對 ${card.checkedAt}`;
    article.append(title, value, period);
    const chart = trend(card);
    if (chart) article.append(chart);
    const links = document.createElement('p');
    links.className = 'visual-highlight-links';
    const detail = document.createElement('a');
    detail.href = '#' + card.topic;
    detail.textContent = '完整走勢與數據表 →';
    links.append(detail);
    try {
      const url = new URL(card.source);
      if (url.protocol === 'https:' && url.hostname === 'data.worldbank.org') {
        const source = document.createElement('a');
        source.href = url.href;
        source.textContent = '世界銀行 WDI ↗';
        links.append(source);
      }
    } catch {}
    article.append(links);
    return article;
  }));
}
