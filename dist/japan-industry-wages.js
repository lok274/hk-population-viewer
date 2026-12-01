(() => {
  'use strict';
  const data = window.JAPAN_INDUSTRY_WAGES;
  const year = document.querySelector('#wages-year');
  const metric = document.querySelector('#wages-metric');
  const format = n => new Intl.NumberFormat('zh-Hant-HK').format(n);
  const escape = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  if (!data || !Array.isArray(data.labels) || !Array.isArray(data.observations)) {
    document.querySelector('#wages-chart').textContent = '工資資料暫未能載入，請參閱厚生勞動省。';
    return;
  }
  for (const obs of [...data.observations].reverse()) year.add(new Option(`${obs.year} 年`,obs.year));
  function render() {
    const item = data.observations.find(o => String(o.year) === year.value);
    const selected = Number(metric.value);
    if (!item || !Number.isInteger(selected) || selected < 0 || selected > 4 || item.values.length !== data.labels.length) {
      document.querySelector('#wages-chart').textContent = '資料格式不符，請參閱官方來源。'; return;
    }
    const rows = data.labels.map((label,i) => ({label,value:item.values[i]?.[selected]}));
    if (rows.some(row => !Number.isFinite(row.value) || row.value < 0)) {
      document.querySelector('#wages-chart').textContent = '資料格式不符，請參閱官方來源。'; return;
    }
    const title = `${item.year} 年 · ${metric.selectedOptions[0].textContent}`;
    const maximum = Math.max(...rows.map(r => r.value),1);
    document.querySelector('#wages-title').textContent = title;
    document.querySelector('#wages-chart').innerHTML = `<ul class="japan-bars">${rows.map(r => `<li><span>${escape(r.label)}</span><div class="japan-track" aria-hidden="true"><div class="japan-bar" style="left:0;width:${r.value / maximum * 100}%"></div></div><strong>${format(r.value)} 日圓</strong></li>`).join('')}</ul>`;
    document.querySelector('#wages-table').innerHTML = `<div class="japan-table-wrap" tabindex="0" role="region" aria-label="${escape(title)}數據表"><table><caption>${escape(title)}（每名僱員每月日圓）</caption><thead><tr><th scope="col">行業</th><th scope="col">金額</th></tr></thead><tbody>${rows.map(r => `<tr><th scope="row">${escape(r.label)}</th><td>${format(r.value)}</td></tr>`).join('')}</tbody></table></div>`;
    const url = new URL(item.reportUrl);
    document.querySelector('#wages-source').innerHTML = url.protocol === 'https:' && url.hostname === 'www.mhlw.go.jp' ? `來源：<a href="${escape(url.href)}">日本厚生勞動省 ${item.year} 年確報第 1 表</a>；名義月平均，五人以上事業所。` : '來源連結無法驗證。';
  }
  year.addEventListener('change',render);metric.addEventListener('change',render);render();
})();
