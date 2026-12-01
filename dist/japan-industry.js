(() => {
  'use strict';
  const data = window.JAPAN_INDUSTRY_SNAPSHOT;
  const units = {output:'十億日圓', growth:'%', employment:'萬人', hours:'小時／年'};
  const labels = {output:'現價增加值', growth:'實質按年增長', employment:'就業人數', hours:'僱員全年平均工時'};
  const format = n => new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits:1}).format(n);
  const escape = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  if (!data || !Array.isArray(data.years) || !Array.isArray(data.industries)) {
    document.querySelector('#snapshot-date').textContent = '數據暫時未能載入，請參閱官方來源。';
    return;
  }
  document.querySelector('#snapshot-date').textContent = `內閣府 ${data.reportYear} 年報 · 數據核對 ${data.checkedAt}`;
  function render(section) {
    const metric = document.querySelector(`#${section}-metric`).value;
    const year = Number(document.querySelector(`#${section}-year`).value);
    const index = data.years.indexOf(year);
    const rows = data.industries.map(i => ({label:i.label, value:i[metric]?.[index]})).filter(i => Number.isFinite(i.value));
    const min = Math.min(0,...rows.map(r => r.value));
    const max = Math.max(0,...rows.map(r => r.value));
    const range = max - min || 1;
    const zero = -min / range * 100;
    const title = `${year} 年 · ${labels[metric]}`;
    document.querySelector(`#${section}-title`).textContent = title;
    document.querySelector(`#${section}-chart`).innerHTML = rows.length ? `<ul class="japan-bars">${rows.map(r => `<li><span>${escape(r.label)}</span><div class="japan-track" aria-hidden="true"><div class="japan-bar ${r.value < 0 ? 'negative' : ''}" style="left:${(Math.min(r.value,0)-min)/range*100}%;width:${Math.abs(r.value)/range*100}%"></div><span class="japan-zero" style="left:${zero}%"></span></div><strong>${format(r.value)} ${units[metric]}</strong></li>`).join('')}</ul>` : '<p>這個年度沒有可顯示數據。</p>';
    document.querySelector(`#${section}-table`).innerHTML = `<div class="japan-table-wrap" role="region" aria-label="${escape(title)}數據表" tabindex="0"><table><caption>${escape(title)}（${units[metric]}）</caption><thead><tr><th scope="col">行業</th><th scope="col">數值</th></tr></thead><tbody>${rows.map(r => `<tr><th scope="row">${escape(r.label)}</th><td>${format(r.value)}</td></tr>`).join('')}</tbody></table></div>`;
    const url = new URL(data.sources[metric]);
    document.querySelector(`#${section}-source`).innerHTML = url.protocol === 'https:' && url.hostname === 'www.esri.cao.go.jp' ? `來源：<a href="${escape(url.href)}">日本內閣府原始資料表</a>；曆年、未季節調整，${data.reportYear} 年報版本。` : '來源連結無法驗證。';
  }
  for (const section of ['output','employment']) {
    const year = document.querySelector(`#${section}-year`);
    for (const y of [...data.years].reverse()) year.add(new Option(`${y} 年`, y));
    year.addEventListener('change', () => render(section));
    document.querySelector(`#${section}-metric`).addEventListener('change', () => render(section));
    render(section);
  }
})();
