import {euIndustry as data} from './eu-industry-snapshot.js';

const metricSelect = document.querySelector('#industry-metric');
const yearSelect = document.querySelector('#industry-year');
const esc = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const fmt = value => value === null ? '缺數' : new Intl.NumberFormat('zh-HK',{maximumFractionDigits:10}).format(value);

if (!data || !Array.isArray(data.metrics) || !data.metrics.length) {
  document.querySelector('#snapshot-date').textContent = '資料未能載入，請參閱官方來源。';
} else {
  document.querySelector('#snapshot-date').textContent = `快照更新：${data.checkedAt}；各指標可用年度不同。`;
  data.metrics.forEach(metric => metricSelect.add(new Option(metric.label, metric.id)));
  function setYears() {
    const metric = data.metrics.find(item => item.id === metricSelect.value);
    yearSelect.replaceChildren();
    [...metric.rows].reverse().forEach(row => yearSelect.add(new Option(`${row.year} 年`,row.year)));
    render();
  }
  function render() {
    const metric = data.metrics.find(item => item.id === metricSelect.value);
    const row = metric.rows.find(item => item.year === yearSelect.value);
    if (!row) return;
    const items = Object.entries(data.industries).map(([code,label]) => ({label,...row.values[code]}));
    const numbers = items.map(item => item.value).filter(Number.isFinite);
    const min = Math.min(0,...numbers), max = Math.max(0,...numbers), range = max - min || 1, zero = -min / range * 100;
    const title = `${row.year} 年 · ${metric.label}`;
    document.querySelector('#industry-title').textContent = title;
    document.querySelector('#industry-chart').innerHTML = `<ul class="japan-bars">${items.map(item => `<li><span>${esc(item.label)}</span><div class="japan-track" aria-hidden="true">${item.value === null ? '' : `<div class="japan-bar ${item.value < 0 ? 'negative' : ''}" style="left:${(Math.min(item.value,0)-min)/range*100}%;width:${Math.abs(item.value)/range*100}%"></div>`}<span class="japan-zero" style="left:${zero}%"></span></div><strong>${fmt(item.value)}${item.value === null ? '' : ` ${esc(metric.unit)}`}</strong></li>`).join('')}</ul>`;
    document.querySelector('#industry-table').innerHTML = `<div class="japan-table-wrap" tabindex="0" role="region" aria-label="${esc(title)}數據表"><table><caption>${esc(title)}（${esc(metric.unit)}）</caption><thead><tr><th scope="col">行業</th><th scope="col">數值</th><th scope="col">官方旗標</th></tr></thead><tbody>${items.map(item => `<tr><th scope="row">${esc(item.label)}</th><td>${fmt(item.value)}</td><td>${esc(item.status || '—')}</td></tr>`).join('')}</tbody></table></div><p>旗標：e 估計、p 暫定、b 序列中斷、c 保密、u 可靠性低；其他旗標保留原碼，請參閱官方來源。</p>`;
    const source = new URL(metric.source);
    document.querySelector('#industry-source').innerHTML = source.protocol === 'https:' && source.hostname === 'ec.europa.eu' ? `來源：<a href="${esc(source.href)}">Eurostat 官方數據表</a>。` : '來源連結無法驗證。';
  }
  metricSelect.addEventListener('change',setYears);
  yearSelect.addEventListener('change',render);
  setYears();
}
