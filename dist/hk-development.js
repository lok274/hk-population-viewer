(() => {
  'use strict';
  const data = window.HK_DEVELOPMENT || {};
  const make = (name, text, className) => {
    const node = document.createElement(name);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  const format = value => new Intl.NumberFormat('zh-HK', {maximumFractionDigits: 1}).format(value);
  const date = (year, fiscal) => year.includes(' 至 ') ? year : /^\d{4}-\d{2}-\d{2}$/.test(year) ? `截至 ${year}` : fiscal ? `${year}–${Number(year) + 1} 財政年度` : `${year} 年`;
  const targets = {
    income: '#hk-detail-income', work: '#hk-detail-work', education: '#hk-detail-education',
    population: '#population .society-grid', health: '#health .society-grid', professionals: '#health .society-grid', access: '#health .society-grid', social: '#government .society-grid', benefits: '#government .society-grid',
    finance: '#government .society-grid', spending: '#government .society-grid',
    internet: '#transport .society-grid', transport: '#transport .society-grid', water: '#environment .society-grid', mortgage: '#rent-burden .society-grid', housingwait: '#housing-access .society-grid'
  };
  for (const [key, target] of Object.entries(targets)) {
    const section = document.querySelector(target);
    if (!section) continue;
    const item = data[key];
    if (!item || !Array.isArray(item.series)) {
      section.append(make('p', '此項數據暫時未能載入。'));
      continue;
    }
    const card = make('article', undefined, 'society-card');
    card.append(make('h3', item.title), make('p', item.note));
    card.append(make('p', `${date(item.period, item.fiscal)} · ${item.unit} · 數據核對 ${item.checkedAt}`));
    const latest = item.series.map(series => ({label: series.label, row: series.observations.find(row => row.year === item.period)}));
    if (latest.some(entry => !entry.row || !Number.isFinite(entry.row.value))) {
      card.append(make('p', '最新資料暫未能完整載入。'));
      section.append(card);
      continue;
    }
    const max = Math.max(item.unit === '%' ? 100 : 0, ...latest.map(entry => entry.row.value));
    card.append(make('p', item.unit === '%' ? '橫條以 100% 為上限。' : '橫條由零開始，最長橫條代表這組數據的最大值。'));
    const bars = make('ul', undefined, 'society-bars');
    bars.setAttribute('aria-label', item.title);
    for (const entry of latest) {
      const li = make('li');
      const label = make('div', undefined, 'society-bar-label');
      label.append(make('span', entry.label), make('strong', `${format(entry.row.value)} ${item.unit}（${entry.row.status}）`));
      const track = make('div', undefined, 'society-track');
      track.setAttribute('aria-hidden', 'true');
      const fill = make('div', undefined, 'society-fill');
      fill.style.setProperty('--width', `${max > 0 ? entry.row.value / max * 100 : 0}%`);
      track.append(fill); li.append(label, track); bars.append(li);
    }
    card.append(bars);
    const details = make('details');
    details.append(make('summary', '查看數據表及來源'));
    const wrapper = make('div', undefined, 'society-table-wrap');
    wrapper.tabIndex = 0; wrapper.setAttribute('role', 'region');
    wrapper.setAttribute('aria-label', `${item.title}數據表，可水平捲動`);
    const table = make('table');
    table.append(make('caption', `${item.title}（${item.unit}）`));
    const head = table.createTHead().insertRow();
    for (const text of ['期間', '項目', '數值', '狀態']) {
      const th = make('th', text); th.scope = 'col'; head.append(th);
    }
    const tbody = table.createTBody();
    const years = [...new Set(item.series.flatMap(series => series.observations.map(row => row.year)))].sort().reverse();
    for (const year of years) {
      for (const series of item.series) {
        const obs = series.observations.find(row => row.year === year);
        const tr = tbody.insertRow();
        const th = make('th', date(year, item.fiscal)); th.scope = 'row'; tr.append(th);
        tr.insertCell().textContent = series.label;
        tr.insertCell().textContent = obs ? format(obs.value) : '未提供';
        tr.insertCell().textContent = obs ? obs.status : '缺數';
      }
    }
    wrapper.append(table); details.append(wrapper);
    try {
      const url = new URL(item.source);
      const sources = {'www.censtatd.gov.hk': '政府統計處', 'www.ha.org.hk': '醫院管理局', 'www.td.gov.hk': '運輸署', 'www.swd.gov.hk': '社會福利署', 'www.info.gov.hk': '政府新聞處'};
      if (url.protocol === 'https:' && sources[url.hostname]) {
        const link = make('a', `${sources[url.hostname]}官方來源 ↗`);
        link.href = url.href; details.append(link);
      }
    } catch {}
    card.append(details, make('p', item.manual ? '固定資料，須人手核對及更新。' : '官方資料定期檢查，變動須經人工審核。'));
    section.append(card);
  }
})();
