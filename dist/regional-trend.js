import {chartReader} from './chart-reader.js?v=20261212-labels';

const escapeText = value => String(value).replace(/[&<>"']/g, char =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[char]));

export function regionalTrend(rows, {
  title, unit, formatValue, periodLabel = period => period,
  timeIndex = Number, interval = 1, isBreak = () => false,
  statusLabel = () => '', zeroBaseline = true
}) {
  const values = rows.map(row => row[1]).filter(Number.isFinite);
  if (!values.length) return '<p>所列期間沒有可繪製的數據。</p>';
  const lower = Math.min(...values, zeroBaseline ? 0 : Infinity);
  const upper = Math.max(...values, zeroBaseline ? 0 : -Infinity);
  const first = timeIndex(rows[0][0]);
  const span = timeIndex(rows.at(-1)[0]) - first || 1;
  const dots = [];
  const path = [];
  let previous = null;
  const readings = rows.map(row => {
    const index = timeIndex(row[0]);
    const x = 8 + (index - first) * 284 / span;
    const period = periodLabel(row[0]);
    const note = statusLabel(row);
    if (!Number.isFinite(row[1])) {
      previous = null;
      return {x, period, value: note ? `缺數 · ${note}` : '缺數'};
    }
    const y = 88 - (row[1] - lower) * 70 / (upper - lower || 1);
    const connected = previous !== null && index - previous === interval && !isBreak(row);
    path.push(`${connected ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`);
    dots.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.8" fill="var(--us-primary)"></circle>`);
    previous = index;
    const label = formatValue(row);
    const value = `${label} ${unit}`.trim();
    return {x, y, period, label, value: note ? `${value} · ${note}` : value};
  });
  const svg = `<svg class="state-chart" viewBox="0 0 300 100" role="img" aria-label="${escapeText(title)}走勢"><path d="${path.join(' ')}"></path>${dots.join('')}</svg>`;
  return chartReader(svg, readings) + `<div class="state-range"><span>${escapeText(readings[0].period)}</span><span>${escapeText(readings.at(-1).period)}</span></div>`;
}
