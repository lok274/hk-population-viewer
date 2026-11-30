(() => {
  'use strict';
  const data = window.US_POPULATION_SNAPSHOT;
  const fmt = new Intl.NumberFormat('zh-Hant-HK');
  const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const source = url => {
    try {
      const parsed = new URL(url);
      if (parsed.protocol === 'https:' && parsed.hostname === 'www2.census.gov') return `<a href="${escape(parsed.href)}" target="_blank" rel="noopener noreferrer">美國人口普查局原始資料 ↗</a>`;
    } catch {}
    return '官方來源暫時無法顯示';
  };
  const chart = (title, rows, total, unit) => {
    if (!Array.isArray(rows) || !rows.length || !(total > 0)) return '<p>暫無資料。</p>';
    const max = Math.max(...rows.map(row => row.value));
    const bars = rows.map(row => `<li><div class="society-bar-label"><span>${escape(row.label)}</span><strong>${fmt.format(row.value)} ${unit}（${(row.value / total * 100).toFixed(1)}%）</strong></div><div class="society-track" aria-hidden="true"><div class="society-fill" style="--width:${(row.value / max * 100).toFixed(3)}%"></div></div></li>`).join('');
    const table = rows.map(row => `<tr><th scope="row">${escape(row.label)}</th><td>${fmt.format(row.value)} ${unit}</td><td>${(row.value / total * 100).toFixed(1)}%</td></tr>`).join('');
    return `<ul class="society-bars" aria-label="${escape(title)}">${bars}</ul><details><summary>查看數據表</summary><div class="society-table-wrap" tabindex="0" role="region" aria-label="${escape(title)}數據表"><table><caption>${escape(title)}</caption><thead><tr><th scope="col">類別</th><th scope="col">數目</th><th scope="col">佔比</th></tr></thead><tbody>${table}</tbody></table></div></details>`;
  };
  const populate = (id, rows, label) => {
    const select = document.getElementById(id);
    [...rows].sort((a, b) => b.year - a.year).forEach(row => select.add(new Option(label(row), row.year)));
    return select;
  };
  try {
    if (!data || !data.population?.observations?.length || !data.households?.length) throw new Error('population or household snapshot missing');
    document.getElementById('snapshot-date').textContent = `固定快照 · 核對日期：${data.checkedAt}`;
    const year = populate('population-year', data.population.observations, row => `${row.year} 年`);
    const householdYear = populate('household-year', data.households, row => `${row.period} 年`);
    const showPopulation = () => {
      const row = data.population.observations.find(item => item.year === Number(year.value));
      document.getElementById('population-summary').textContent = `${row.year} 年 7 月 1 日 · 全國 ${fmt.format(row.total)} 人 · V${data.population.vintage} 估計`;
      document.getElementById('age-chart').innerHTML = chart('年齡分布', row.age, row.total, '人');
      document.getElementById('sex-chart').innerHTML = chart('性別分布', row.sex, row.total, '人');
      document.getElementById('population-source').innerHTML = source(data.population.sourceUrl);
    };
    const showHouseholds = () => {
      const row = data.households.find(item => item.year === Number(householdYear.value));
      document.getElementById('household-summary').textContent = `${row.period} 年五年期估計 · ${fmt.format(row.total)} 戶`;
      document.getElementById('household-chart').innerHTML = chart('住戶人數分布', row.sizes, row.total, '戶');
      document.getElementById('household-source').innerHTML = `${source(row.sourceUrl)} · ACS B25009`;
    };
    year.addEventListener('change', showPopulation);
    householdYear.addEventListener('change', showHouseholds);
    showPopulation(); showHouseholds();
  } catch (error) {
    document.getElementById('snapshot-date').textContent = '人口數據暫未能載入';
    document.getElementById('population-summary').textContent = '人口資料暫未能載入，請稍後再試。';
    document.getElementById('household-summary').textContent = '住戶資料暫未能載入，請稍後再試。';
    console.error('US population snapshot unavailable:', error);
  }
})();
