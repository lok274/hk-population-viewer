import {chartReader} from './chart-reader.js?v=20261212-labels';

const percent = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 1, maximumFractionDigits: 1});

export function shareChart(items) {
  const width = 360;
  const sum = items.reduce((total, item) => total + item.share, 0);
  if (!(sum > 0)) return '<p>沒有可用佔比。</p>';
  let x = 0;
  const readings = [];
  const bands = [];
  const values = [];
  for (const {label, share, color, detail} of items) {
    const size = width * share / sum;
    const display = percent.format(share) + '%';
    bands.push(`<rect class="${color}" x="${x}" y="3" width="${size}" height="34"/>`);
    if (size >= 44 || items.length === 2) {
      const centre = Math.max(24, Math.min(width - 24, x + size / 2));
      values.push(`<text x="${centre}" y="21" text-anchor="middle" dominant-baseline="middle">${display}</text>`);
    }
    readings.push({x, endX: x + size, period: label, value: detail ? display + ' · ' + detail : display});
    x += size;
  }
  const svg = `<svg class="hk-share-plot" viewBox="0 0 ${width} 40" role="img" aria-label="分類佔比" data-reading-axis="分類">${bands.join('')}${values.join('')}</svg>`;
  return chartReader(svg, readings);
}
