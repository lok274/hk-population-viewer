(() => {
  'use strict';
  const snapshot = window.CHINA_INDUSTRY_SNAPSHOT;
  const cases = window.chinaIndustryCases || {};
  const escape = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
  const format = value => Number.isFinite(value) ? new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2}).format(value) : '—';
  const link = (url, label) => {
    try { const parsed = new URL(url); return parsed.protocol === 'https:' ? `<a href="${escape(parsed.href)}" target="_blank" rel="noopener noreferrer">${escape(label)} ↗</a>` : '來源待核對'; }
    catch { return '來源待核對'; }
  };
  const metric = {
    value: {label: '現價增加值', unit: '億元人民幣', description: '行業產出扣除中間投入，採現價計算。'},
    share: {label: 'GDP 佔比', unit: '%', description: '同年度行業增加值佔 GDP 比例。'},
    growth: {label: '實質增長', unit: '%', description: '根據官方不變價數據，與上年比較。'}
  };
  const byYear = (a, b) => Number(a.year) - Number(b.year);
  const valueText = (value, unit) => Number.isFinite(value) ? `${format(value)} ${unit}` : '缺數';
  const bars = (rows, unit, jump = false) => {
    const values = rows.map(row => row.value).filter(Number.isFinite);
    if (!values.length) return '<p>這項資料暫時沒有可顯示數字。</p>';
    const min = Math.min(0, ...values), max = Math.max(0, ...values), range = max - min || 1, zero = -min / range * 100;
    return `<ul class="industry-bars">${rows.map(row => {
      const position = Number.isFinite(row.value) ? (row.value - min) / range * 100 : zero;
      const fill = Number.isFinite(row.value) ? `<span class="${row.value < 0 ? 'negative' : ''}" style="--start:${Math.min(zero, position)}%;--width:${Math.abs(position - zero)}%"></span>` : '';
      const label = jump ? `<a href="#${escape(row.id)}">${escape(row.label)}</a>` : escape(row.label);
      return `<li><span>${label}</span><span class="industry-bar-track" aria-hidden="true" style="--zero:${zero}%">${fill}</span><strong class="industry-bar-value">${escape(valueText(row.value, unit))}</strong></li>`;
    }).join('')}</ul>`;
  };
  const table = (title, rows, unit) => `<div class="industry-table" tabindex="0" role="region" aria-label="${escape(title)}數據表"><table><caption>${escape(title)}</caption><thead><tr><th scope="col">項目</th><th scope="col">數值</th><th scope="col">狀態及來源</th></tr></thead><tbody>${rows.map(row => `<tr><th scope="row">${escape(row.label)}</th><td>${escape(valueText(row.value, unit))}</td><td>${escape(row.status || '缺數')}${row.sourceUrl ? ` · ${link(row.sourceUrl, '官方來源')}` : ''}</td></tr>`).join('')}</tbody></table></div>`;
  const listYears = (select, rows) => {
    [...rows].sort((a,b) => byYear(b,a)).forEach(row => select.add(new Option(`${row.year} 年`, String(row.year))));
  };
  const wageStatus = row => [row?.status || '官方表列', row?.reportYear && Number(row.reportYear) !== Number(row.year) ? `${row.reportYear} 年報告所列的 ${row.year} 年數字` : null].filter(Boolean).join('；');
  const sourceLine = (row, url = row?.sourceUrl, status = row?.status || '官方表列') => row ? `${escape(row.year)} 年 · ${escape(status)} · ${link(url, '國家統計局原文')}` : '來源資料待核對。';
  const metricSource = (row, key) => key === 'growth' ? row?.growthSourceUrl || row?.sourceUrl : row?.sourceUrl;
  const metricStatus = (record, item, key) => [record?.status || '官方表列', key === 'share' ? record?.shareBasis : null, key === 'growth' ? record?.growthBasis : null, key !== 'growth' ? item?.valueBasis : null].filter(Boolean).join('；');
  const industryRows = (row, key) => (row?.industries || []).map(item => ({id:item.id, label:item.label, value:item[key], status:Number.isFinite(item[key]) ? metricStatus(row, item, key) : '缺數', sourceUrl:Number.isFinite(item[key]) ? metricSource(row, key) : null}));
  function renderComparison() {
    const selected = document.querySelector('#industry-metric').value;
    const year = Number(document.querySelector('#industry-year').value);
    const record = snapshot.gdp.find(item => Number(item.year) === year);
    const info = metric[selected];
    const rows = industryRows(record, selected).sort((a,b) => (Number.isFinite(b.value) ? b.value : -Infinity) - (Number.isFinite(a.value) ? a.value : -Infinity));
    document.querySelector('#comparison-title').textContent = `${year} 年 · ${info.label}`;
    document.querySelector('#comparison-description').textContent = `${info.description} ${record?.status || ''}${selected === 'share' && record?.shareBasis ? `；${record.shareBasis}。` : ''}${selected === 'growth' && record?.growthBasis ? `；${record.growthBasis}。` : ''} 製造業是工業子項。`;
    document.querySelector('#comparison-chart').innerHTML = bars(rows, info.unit, true);
    document.querySelector('#comparison-table').innerHTML = table(`${year} 年 ${info.label}`, rows, info.unit);
    document.querySelector('#comparison-source').innerHTML = rows.some(item => Number.isFinite(item.value)) ? sourceLine(record, metricSource(record, selected)) : '該年度暫無已核對數字。';
  }
  function renderWages() {
    const sector = document.querySelector('#wage-sector').value;
    const year = Number(document.querySelector('#wage-year').value);
    const record = snapshot.wages.find(item => Number(item.year) === year);
    const sectorName = sector === 'private' ? '城鎮私營單位' : '城鎮非私營單位';
    const rows = (record?.[sector] || []).map(item => ({label:item.label, value:item.value, status:wageStatus(record)})).sort((a,b) => (Number.isFinite(b.value) ? b.value : -Infinity) - (Number.isFinite(a.value) ? a.value : -Infinity));
    document.querySelector('#wage-chart-title').textContent = `${year} 年 · ${sectorName}平均工資`;
    document.querySelector('#wage-description').textContent = '人民幣元／年，名義平均值；不代表所有就業人口。與 GDP 行業分類不同。';
    document.querySelector('#wage-chart').innerHTML = bars(rows, '元／年');
    document.querySelector('#wage-table').innerHTML = table(`${year} 年 ${sectorName}平均工資`, rows, '元／年');
    document.querySelector('#wage-source').innerHTML = sourceLine(record, record?.sourceUrl, wageStatus(record));
  }
  function renderDetailedIndustries() {
    const year = Number(document.querySelector('#detailed-year').value);
    const record = snapshot.gdp.find(item => Number(item.year) === year);
    const rows = (record?.detailedIndustries || []).map(item => ({label:item.label, value:item.value, status:record.status, sourceUrl:record.sourceUrl}));
    document.querySelector('#detailed-chart-title').textContent = `${year} 年 · 19 個行業增加值`;
    document.querySelector('#detailed-description').textContent = `${record?.status || '來源待核對'}；億元人民幣，現價。年鑑版本與其他年度的初步或最終核算公告可能不同。`;
    document.querySelector('#detailed-chart').innerHTML = bars(rows, '億元人民幣');
    document.querySelector('#detailed-table').innerHTML = table(`${year} 年行業細分現價增加值`, rows, '億元人民幣');
    document.querySelector('#detailed-source').innerHTML = sourceLine(record);
  }
  function wageCategories() {
    const sector = document.querySelector('#wage-sector').value;
    const selector = document.querySelector('#wage-industry');
    const previous = selector.value;
    const labels = new Map();
    [...snapshot.wages].sort(byYear).forEach(row => (row[sector] || []).forEach(item => labels.set(item.id, item.label)));
    selector.replaceChildren();
    for (const [id, label] of labels) selector.add(new Option(label, id));
    if (labels.has(previous)) selector.value = previous;
    renderWageHistory();
  }
  function renderWageHistory() {
    const sector = document.querySelector('#wage-sector').value;
    const id = document.querySelector('#wage-industry').value;
    const records = [...snapshot.wages].sort(byYear);
    const earliest = Math.max(Number(records.at(-1).year) - 9, Number(records[0].year));
    const rows = [];
    for (let year = Number(records.at(-1).year); year >= earliest; year--) {
      const record = records.find(entry => Number(entry.year) === year);
      const item = record?.[sector]?.find(entry => entry.id === id);
      rows.push({label:`${year} 年`, value:item?.value ?? null, status:Number.isFinite(item?.value) ? wageStatus(record) : '缺數', sourceUrl:Number.isFinite(item?.value) ? record?.sourceUrl : null});
    }
    const label = document.querySelector('#wage-industry').selectedOptions[0]?.textContent || '行業';
    document.querySelector('#wage-history-chart').innerHTML = bars(rows, '元／年');
    document.querySelector('#wage-history-table').innerHTML = table(`${label} 歷年平均工資`, rows, '元／年');
  }
  function example(id) {
    const item = cases[id];
    if (!item) return '<section class="industry-case"><h4>企業案例</h4><p>案例資料暫未能載入。</p></section>';
    const financials = Array.isArray(item.financials) ? item.financials : [];
    return `<section class="industry-case"><h4>企業案例：${escape(item.name)}</h4><p>${escape(item.description)}</p><p>${escape(item.scope)} ${escape(item.period)}</p>${financials.length ? `<ul>${financials.map(row => `<li>${escape(row.label)}：${escape(row.value)} ${escape(row.unit || '')}${row.period ? ` · ${escape(row.period)}` : ''}${row.note ? ` · ${escape(row.note)}` : ''}${row.sourceUrl ? ` · ${link(row.sourceUrl, row.sourceLabel || '官方來源')}` : ''}</li>`).join('')}</ul>` : '<p>財務數字待核對。</p>'}<p>${link(item.sourceUrl, item.sourceLabel || '企業官方年報')}</p></section>`;
  }
  function history(id, key) {
    const records = [...snapshot.gdp].sort(byYear);
    const info = metric[key];
    const earliest = Math.max(Number(records.at(-1).year) - 9, Number(records[0].year));
    const rows = [];
    for (let year = Number(records.at(-1).year); year >= earliest; year--) {
      const record = records.find(entry => Number(entry.year) === year);
      const item = record?.industries?.find(entry => entry.id === id);
      const status = Number.isFinite(item?.[key]) ? metricStatus(record, item, key) : '缺數';
      rows.push({label:`${year} 年`, value:item?.[key] ?? null, status, sourceUrl:Number.isFinite(item?.[key]) ? metricSource(record, key) : null});
    }
    return `<section class="industry-chart"><h4>${escape(info.label)}</h4><p>${escape(info.description)}</p>${bars(rows, info.unit)}<details><summary>查看歷年${escape(info.label)}數據及來源</summary>${table(info.label, rows, info.unit)}</details></section>`;
  }
  function openHash() {
    let id; try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    const article = document.getElementById(id);
    if (article?.classList.contains('industry-item')) {
      const detail = article.querySelector('details');
      if (detail) detail.open = true;
      requestAnimationFrame(() => article.scrollIntoView({block:'start'}));
    }
  }
  try {
    if (!snapshot) throw new Error('missing industry snapshot');
    document.querySelector('#industry-snapshot-date').textContent = `固定快照 · 數據核對日期：${snapshot.checkedAt || '見各來源'}`;
    try {
    if (Array.isArray(snapshot.gdp) && snapshot.gdp.length) {
      snapshot.gdp.sort(byYear);
      const latest = snapshot.gdp.at(-1);
      if (Array.isArray(latest.industries) && latest.industries.length) {
        listYears(document.querySelector('#industry-year'), snapshot.gdp);
        ['industry-metric','industry-year'].forEach(id => document.getElementById(id).addEventListener('change', renderComparison));
        renderComparison();
        document.querySelector('#industry-index').innerHTML = latest.industries.map(item => `<a href="#${escape(item.id)}">${escape(item.label)}</a>`).join('');
        const list = document.querySelector('#industry-list');
        list.innerHTML = latest.industries.map(item => `<article class="industry-item" id="${escape(item.id)}"><h3>${escape(item.label)}</h3>${item.id === 'manufacturing' ? '<p>製造業包含在工業總額內。</p>' : item.id === 'other' ? '<p>其他行業是多個行業的合計；單一企業案例不能代表整組。</p>' : ''}<details><summary>查看${escape(item.label)}走勢及案例</summary><div class="industry-detail"></div></details></article>`).join('');
        list.addEventListener('toggle', event => {
          if (!(event.target instanceof HTMLDetailsElement) || !event.target.open) return;
          const detail = event.target.querySelector(':scope > .industry-detail');
          if (!detail || detail.childElementCount) return;
          const id = event.target.closest('.industry-item').id;
          detail.innerHTML = `<div class="industry-metrics">${Object.keys(metric).map(key => history(id, key)).join('')}</div>${example(id)}`;
        }, true);
        window.addEventListener('hashchange', openHash); openHash();
      } else {
        document.querySelector('#industry-list').textContent = '行業資料暫時未能載入。';
        document.querySelector('#comparison-description').textContent = '行業比較暫時未能載入。';
      }
    } else {
      document.querySelector('#industry-list').textContent = '行業資料暫時未能載入。';
      document.querySelector('#comparison-description').textContent = '行業比較暫時未能載入。';
    }
    } catch (error) {
      document.querySelector('#industry-list').textContent = '行業資料暫時未能載入。';
      document.querySelector('#comparison-description').textContent = '行業比較暫時未能載入。';
      console.error('China industry GDP data unavailable:', error);
    }
    try {
      const detailed = (snapshot.gdp || []).filter(row => Array.isArray(row.detailedIndustries) && row.detailedIndustries.length === 19);
      if (!detailed.length) throw new Error('No verified detailed industries');
      listYears(document.querySelector('#detailed-year'), detailed);
      document.querySelector('#detailed-year').addEventListener('change', renderDetailedIndustries);
      renderDetailedIndustries();
    } catch (error) {
      document.querySelector('#detailed-description').textContent = '已核對的行業細分數據暫時未能載入。';
      console.error('China detailed industry data unavailable:', error);
    }
    try {
    if (Array.isArray(snapshot.wages) && snapshot.wages.length) {
      snapshot.wages.sort(byYear);
      listYears(document.querySelector('#wage-year'), snapshot.wages);
      document.getElementById('wage-year').addEventListener('change', renderWages);
      document.getElementById('wage-sector').addEventListener('change', () => { renderWages(); wageCategories(); });
      document.getElementById('wage-industry').addEventListener('change', renderWageHistory);
      renderWages(); wageCategories();
    } else document.querySelector('#wage-description').textContent = '工資資料暫時未能載入。';
    } catch (error) {
      document.querySelector('#wage-description').textContent = '工資資料暫時未能載入。';
      console.error('China industry wage data unavailable:', error);
    }
  } catch (error) {
    document.querySelector('#industry-snapshot-date').textContent = '數據快照暫時未能載入。';
    document.querySelector('#industry-list').textContent = '行業資料暫時未能載入，請稍後再試。';
    document.querySelector('#comparison-description').textContent = '行業比較暫時未能載入。';
    document.querySelector('#wage-description').textContent = '工資數據暫時未能載入。';
    console.error('China industry snapshot unavailable:', error);
  }
})();
