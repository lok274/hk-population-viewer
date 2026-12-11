import {comparableChange} from './metric-overview.js?v=20261211-phase3-format';

const countries = {BN:'汶萊',KH:'柬埔寨',ID:'印尼',LA:'寮國',MY:'馬來西亞',MM:'緬甸',PH:'菲律賓',SG:'新加坡',TH:'泰國',TL:'東帝汶',VN:'越南'};
const iso3 = {BN:'BRN',KH:'KHM',ID:'IDN',LA:'LAO',MY:'MYS',MM:'MMR',PH:'PHL',SG:'SGP',TH:'THA',TL:'TLS',VN:'VNM'};
const topics = [['population','人口'],['economy','經濟'],['prices','物價'],['labour','就業'],['living','民生'],['education','教育'],['health','健康'],['fiscal','公共財政'],['industry','行業'],['finance','金融可及性'],['technology','科技'],['society','社會'],['environment','環境'],['energy','能源']];
const country = document.body.dataset.country;
const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const format = value => value == null ? '缺數' : new Intl.NumberFormat('zh-Hant-HK',{maximumFractionDigits:4}).format(value);
const compactNumber = new Intl.NumberFormat('zh-Hant-HK',{maximumFractionDigits:2});
const formatEstimate = value => value == null ? '缺數' : compactNumber.format(value);
const providerName = item => item.provider === 'UNSD' ? '聯合國 SDG' : 'WDI';
const statusText = (row, item) => {
  if (row[1] == null) return '缺數';
  if (item.provider === 'FINDEX') return row[2] || '調查估算';
  if (item.provider === 'ADB') return row[2] === 'B' ? '統計口徑或來源中斷' : row[2] || '來源未標示狀態';
  if (item.provider === 'UNSD' && row[2]) {
    const labels = {C:'國家數據', CA:'經調整國家數據', E:'估算', G:'全球監測數據', M:'模型估算', N:'不適用', NA:'來源未提供性質'};
    return `${labels[row[2]] || '官方性質'}（${row[2]}）`;
  }
  return row[2] ? `${providerName(item)} 狀態：${row[2]}` : `${providerName(item)} 未提供旗標；可能包含估算`;
};

function rowsFor(item, code) {
  const rows = item.data?.[code];
  if (!Array.isArray(rows)) throw new Error(`Missing observations for ${code}: ${item.id}`);
  let previous = '';
  for (const row of rows) {
    if (!Array.isArray(row) || row.length !== 4 || !/^\d{4}$/.test(row[0]) || row[0] <= previous || (row[1] !== null && !Number.isFinite(row[1])) || typeof row[2] !== 'string' || typeof row[3] !== 'string') throw new Error(`Invalid observation for ${code}: ${item.id}`);
    previous = row[0];
  }
  return rows;
}

function sourceDetails(item) {
  if (item.provider === 'FINDEX') {
    const url = officialUrl(item.source,['worldbank.org']);
    return `${url ? `<a href="${escapeHtml(url)}">世界銀行 Global Findex ↗</a>` : ''}
      <p>${escapeHtml(item.sourceOrganization || '世界銀行 Global Findex')}</p>
      <p class="sea-source-note">${escapeHtml(item.sourceNote || '')}</p>`;
  }
  if (item.provider === 'ADB') {
    const url = officialUrl(item.source,['adb.org']);
    return url ? `<a href="${escapeHtml(url)}">亞洲開發銀行中小微企資料 ↗</a>` : '亞洲開發銀行來源連結未能驗證';
  }
  if (item.provider === 'UNSD') {
    let link = '聯合國來源連結無法驗證';
    try {
      const url = new URL(item.source);
      if (url.protocol === 'https:' && (url.hostname === 'who.int' || url.hostname.endsWith('.who.int') || url.hostname === 'unstats.un.org')) link = `<a href="${escapeHtml(url.href)}">聯合國或世衞指標資料 ↗</a>`;
    } catch { /* Keep the data available if a source link is malformed. */ }
    return `${link}<p>來源：${escapeHtml(item.sourceOrganization || '聯合國 SDG／世衞')}。UN SDG 系列代碼：${escapeHtml(item.seriesCode || '未提供')}。</p><p>${escapeHtml(item.sourceNote || '')}</p>`;
  }
  let link = 'WDI 來源連結無法驗證';
  try {
    const url = new URL(item.source);
    if (url.protocol === 'https:' && (url.hostname === 'worldbank.org' || url.hostname.endsWith('.worldbank.org'))) link = `<a href="${escapeHtml(url.href)}">世界銀行指標資料 ↗</a>`;
  } catch { /* Keep the data available if a source link is malformed. */ }
  return `${link}<p>WDI 所列上游資料機構：${escapeHtml(item.sourceOrganization || '未提供')}。</p><p>WDI 資料庫版本日期：${escapeHtml(item.databaseUpdatedAt || '未提供')}，並非單筆數據的發布日期。</p><details><summary>查看 WDI 原文定義</summary><p class="sea-source-note" lang="en">${escapeHtml(item.sourceNote || '未提供')}</p></details>`;
}

function officialUrl(source, domains) {
  try {
    const url = new URL(source);
    if (url.protocol === 'https:' && domains.some(domain => url.hostname === domain || url.hostname.endsWith(`.${domain}`))) {
      return url.href;
    }
  } catch { /* The published number remains available when a source link is invalid. */ }
  return '';
}

function chart(item, rows) {
  const values = rows.filter(row => row[1] != null).map(row => row[1]);
  if (!values.length) return '';
  const min = Math.min(...values,0), max = Math.max(...values,0), range = max-min || 1;
  let previous = null;
  const dots = [];
  const path = rows.map(([period,value,status]) => {
    if (value == null) { previous = null; return ''; }
    const year = Number(period), first = Number(rows[0][0]), last = Number(rows.at(-1)[0]);
    const x = 8 + (year-first)*284/Math.max(last-first,1), y = 88-(value-min)*70/range;
    dots.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.8" fill="var(--us-primary)"></circle>`);
    const broken = previous === null || year-previous !== 1 || /(^|[;, ])B($|[;, ])/.test(status || '');
    previous = year;
    return `${broken ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(' ');
  return `<svg class="state-chart" viewBox="0 0 300 100" role="img" aria-label="${escapeHtml(item.label)}走勢；完整數值見下方數據表"><path d="${path}"></path>${dots.join('')}</svg><div class="state-range"><span>${escapeHtml(rows[0][0])}</span><span>${escapeHtml(rows.at(-1)[0])}</span></div>`;
}

function countryCard(item, code) {
  const rows = rowsFor(item,code), latest = rows.filter(row => row[1] != null).at(-1);
  const change = latest ? comparableChange(rows.map(([period, value, flag]) => ({period, value,
    flag: /^[A-Z]{1,2}$/.test(flag) ? flag : ''})), item.unit, 'unknown', latest[0]) : null;
  const showValue = item.provider === 'FINDEX' ? formatEstimate : format;
  const table = [...rows].reverse().map(row => {
    const url = item.provider === 'ADB' && item.observationSources?.[row[0]] !== item.source
      ? officialUrl(item.observationSources?.[row[0]],['adb.org']) : '';
    const note = row[3] ? escapeHtml(row[3]) : '—';
    return `<tr><th scope="row">${escapeHtml(row[0])}</th><td>${showValue(row[1])}</td><td>${escapeHtml(statusText(row,item))}</td>
      <td class="sea-footnote">${note}${url ? `<br><a href="${escapeHtml(url)}">該年官方來源 ↗</a>` : ''}</td></tr>`;
  }).join('');
  const latestFootnote = latest?.[3] ? `<p class="sea-footnote">最新數值的來源註記：${escapeHtml(latest[3])}</p>` : '';
  return `<article class="state-card"><h3>${escapeHtml(item.label)}</h3><p class="state-value">${showValue(latest?.[1])} <small>${escapeHtml(item.unit)}</small></p>${change ? `<p class="metric-change">${escapeHtml(change)}</p>` : ''}<p>${latest ? `所列期間最新：${escapeHtml(latest[0])} · ${escapeHtml(statusText(latest,item))}` : '所列期間沒有數據'}</p>${chart(item,rows)}<details><summary>查看數據、口徑及來源</summary><p>${escapeHtml(item.description)}</p>${latestFootnote}<div class="sea-table" role="region" aria-label="${escapeHtml(item.label)}數據表" tabindex="0"><table><caption>${escapeHtml(item.label)}（${escapeHtml(item.unit)}）</caption><thead><tr><th scope="col">年份</th><th scope="col">數值</th><th scope="col">來源狀態</th><th scope="col">來源註記</th></tr></thead><tbody>${table || '<tr><td colspan="4">沒有可用期間</td></tr>'}</tbody></table></div>${sourceDetails(item)}</details></article>`;
}

function setupCountry(code) {
  const select = document.querySelector('#country-select');
  for (const [key,name] of Object.entries(countries)) select.add(new Option(name,key));
  select.value = code;
  document.querySelector('#country-form').addEventListener('submit', event => {
    event.preventDefault();
    if (countries[select.value]) location.href = `./southeast-asia-${select.value.toLowerCase()}.html`;
  });
}

function showCountry(snapshot, code) {
  const container = document.querySelector('#country-topics'), nav = document.querySelector('#country-chapters');
  for (const [id,label] of topics) {
    const items = Object.values(snapshot.series).filter(item => item.topic === id);
    if (!items.length) continue;
    const section = document.createElement('section'); section.className = 'us-topic'; section.id = id;
    const title = document.createElement('h2'); title.textContent = label; section.append(title);
    if (id === 'finance') {
      const note = document.createElement('p');
      note.textContent = '世界銀行 Global Findex 問卷調查以 15 歲或以上人士為對象。收入組別按各國住戶收入分組，圖表只顯示有估計值的調查年份。';
      section.append(note);
    }
    const grid = document.createElement('div'); grid.className = 'state-grid';
    for (const item of items) {
      try { grid.insertAdjacentHTML('beforeend',countryCard(item,code)); }
      catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
    }
    section.append(grid); container.append(section);
    const link = document.createElement('a'); link.href = `#${id}`; link.textContent = label; nav.append(link);
  }
}

function showComparison(snapshot) {
  const metric = document.querySelector('#metric-select'), period = document.querySelector('#period-select');
  const items = Object.values(snapshot.series);
  for (const [id,label] of [...topics,['other','其他']]) {
    const group = document.createElement('optgroup');
    group.label = label;
    for (const item of items) {
      if (item.topic === id || (id === 'other' && !topics.some(([topic]) => topic === item.topic))) {
        group.append(new Option(item.label,item.id));
      }
    }
    if (group.children.length) metric.append(group);
  }
  function updatePeriods() {
    const item = snapshot.series[metric.value];
    const years = [...new Set(Object.keys(countries).flatMap(code => rowsFor(item,code).map(row => row[0])))].sort().reverse();
    period.replaceChildren(...years.map(year => new Option(year,year)));
    if (years.length) {
      const coverage = year => Object.keys(countries).filter(code => rowsFor(item,code).some(row => row[0] === year && row[1] != null)).length;
      period.value = years.reduce((best,year) => coverage(year) > coverage(best) ? year : best,years[0]);
    }
    updateComparison();
  }
  function updateComparison() {
    const item = snapshot.series[metric.value], year = period.value;
    const rows = Object.entries(countries).map(([code,name]) => ({code,name,row:rowsFor(item,code).find(row => row[0] === year)}));
    const count = rows.filter(entry => entry.row?.[1] != null).length;
    document.querySelector('#comparison-title').textContent = `${item.label} · ${year || '未有年份'}`;
    document.querySelector('#comparison-description').textContent = `${count} 國 · 同年 · ${item.unit}`;
    document.querySelector('#comparison-definition').textContent = item.description;
    const showValue = item.provider === 'FINDEX' ? formatEstimate : format;
    document.querySelector('#comparison-table').innerHTML = `<table><caption>${escapeHtml(item.label)}（${escapeHtml(year)}，${escapeHtml(item.unit)}）</caption><thead><tr><th scope="col">國家</th><th scope="col">數值</th><th scope="col">來源狀態</th><th scope="col">來源註記</th></tr></thead><tbody>${rows.map(({code,name,row}) => `<tr><th scope="row"><a href="./southeast-asia-${code.toLowerCase()}.html">${escapeHtml(name)}</a></th><td>${showValue(row?.[1])}</td><td>${row ? escapeHtml(statusText(row,item)) : '缺數'}</td><td class="sea-footnote">${row?.[3] ? escapeHtml(row[3]) : '—'}</td></tr>`).join('')}</tbody></table>`;
    document.querySelector('#comparison-source').innerHTML = sourceDetails(item);
  }
  metric.addEventListener('change',updatePeriods);
  period.addEventListener('change',updateComparison);
  if (items.length) updatePeriods();
}

const formatPercent = value => value == null ? '缺數' :
  `${new Intl.NumberFormat('zh-Hant-HK',{maximumFractionDigits:2}).format(value)}%`;

function shareBars(entries) {
  if (!entries.length) return '<p>所選期間沒有可繪製的數據。</p>';
  return `<ol class="sea-trade-bars" role="list">${entries.map(({label,value}) =>
    `<li><span>${escapeHtml(label)}</span><span class="sea-trade-bar" aria-hidden="true"><span style="width:${value}%"></span></span><strong>${formatPercent(value)}</strong></li>`
  ).join('')}</ol>`;
}

function businessSection(snapshot, code, container, nav, id, label, explanation, anchor) {
  const items = snapshot.data?.[code];
  if (!Array.isArray(items) || !/^\d{4}-\d{2}-\d{2}$/.test(snapshot.checkedAt)) {
    throw new Error(`Invalid ${id} snapshot`);
  }
  const section = document.createElement('section');
  section.className = 'us-topic';
  section.id = id;
  section.innerHTML = `<h2>${label}</h2><p>${explanation} 資料核對日期 ${escapeHtml(snapshot.checkedAt)}。</p>`;
  const link = document.createElement('a');
  link.href = `#${id}`;
  link.textContent = label;
  const relatedLink = nav.querySelector(`a[href="#${anchor}"]`);
  const related = container.querySelector(`#${anchor}`);
  if (relatedLink) relatedLink.after(link); else nav.append(link);
  if (related) related.after(section); else container.append(section);
  return {items,section};
}

function showSme(snapshot, code, container, nav) {
  const {items,section} = businessSection(snapshot,code,container,nav,'sme','中小微企發展',
    `亞洲開發銀行 ${escapeHtml(snapshot.publicationYear)} 年版報告。各國按本地僱員人數、營業額或其他門檻界定中小微企，數字用於了解本國情況。`,'industry');
  if (!items.length) {
    const source = officialUrl(snapshot.publication,['adb.org']);
    section.insertAdjacentHTML('beforeend',`<p>這個國家在所用的亞洲開發銀行附表沒有可用數值。</p>
      ${source ? `<p><a href="${escapeHtml(source)}">亞洲開發銀行中小微企報告 ↗</a></p>` : ''}`);
    return;
  }
  const grid = document.createElement('div');
  grid.className = 'state-grid';
  for (const item of items) {
    const rows = item.observations.map(row => [row.year,row.value,row.status || '',row.note || '']);
    const observationSources = Object.fromEntries(item.observations.map(row => [row.year,row.source]));
    grid.insertAdjacentHTML('beforeend',countryCard({...item,provider:'ADB',observationSources,data:{[code]:rows}},code));
  }
  section.append(grid);
}

function showFdi(snapshot, code, container, nav) {
  const {items,section} = businessSection(snapshot,code,container,nav,'fdi-industry','外資按行業分布',
    '東盟統計的外來直接投資為期內淨流入，單位是現價百萬美元。負數表示減少投資的交易多於增加投資的交易。','economy');
  const sourceNote = document.createElement('p');
  sourceNote.className = 'sea-source-note';
  sourceNote.textContent = `來源更新日期 ${snapshot.sourceUpdatedAt}。${snapshot.sourceNote || ''} 原表 n.a. 可能指無、保密或金額很小，頁面保留缺數。行業數值不能直接加總為全國總額。`;
  section.append(sourceNote);
  if (snapshot.countryNotes?.[code]) {
    const note = document.createElement('p');
    note.className = 'sea-source-note';
    note.textContent = snapshot.countryNotes[code];
    section.append(note);
  }
  const years = [...new Set(items.flatMap(item => item.observations.filter(row => row.value != null).map(row => row.year)))].sort().reverse();
  if (!years.length) {
    section.insertAdjacentHTML('beforeend','<p>這個國家在來源表所列年份沒有可用數值。</p><p><a href="https://data.aseanstats.org/indicator/FDI.HOS.X.SECT">查看東盟統計外資資料 ↗</a></p>');
    return;
  }
  section.insertAdjacentHTML('beforeend',`<div class="sea-controls"><label for="fdi-year">外資年份<select id="fdi-year"></select></label></div>
    <p role="status" data-fdi-summary></p><div data-fdi-result></div>`);
  const year = section.querySelector('#fdi-year');
  const result = section.querySelector('[data-fdi-result]');
  const summary = section.querySelector('[data-fdi-summary]');
  year.replaceChildren(...years.map(period => new Option(period,period)));
  function render() {
    const rows = items.map(item => ({item,point:item.observations.find(row => row.year === year.value)}));
    const values = rows.filter(({item,point}) => item.kind === 'sector' && Number.isFinite(point?.value));
    const unallocated = rows.find(({item}) => item.kind === 'unallocated');
    values.sort((a,b) => Math.abs(b.point.value) - Math.abs(a.point.value));
    const top = values.slice(0,8);
    const max = Math.max(...top.map(({point}) => Math.abs(point.value)),1);
    const bars = top.map(({item,point}) => {
      const side = point.value < 0 ? 'negative' : 'positive';
      return `<li><span>${escapeHtml(item.label)}</span><span class="sea-fdi-bar" aria-hidden="true">
        <span class="${side}" style="width:${Math.abs(point.value)/max*50}%"></span></span><strong>${formatEstimate(point.value)}</strong></li>`;
    }).join('');
    const table = rows.map(({item,point}) => `<tr><th scope="row">${escapeHtml(item.label)}</th><td>${format(point?.value)}</td>
      <td>${escapeHtml(point?.status || (point?.value == null ? '缺數' : '來源未標示狀態'))}${point?.note ? `<br><small>${escapeHtml(point.note)}</small>` : ''}</td></tr>`).join('');
    const links = [...new Set(rows.map(({item,point}) => officialUrl(point?.source || item.source,['asean.org','aseanstats.org','adb.org'])).filter(Boolean))];
    summary.textContent = `${year.value} 年有 ${values.length} 個行業數值。${unallocated?.point?.value != null ? `未分類淨流入 ${formatEstimate(unallocated.point.value)} 百萬美元。` : ''}`;
    result.innerHTML = `${top.length ? `<p>按淨額大小顯示最多八個行業，左方為負數、右方為正數。</p>
      <ol class="sea-trade-bars" role="list">${bars}</ol>` : ''}
      <details><summary>查看所有行業及官方來源</summary><div class="sea-table" role="region" aria-label="行業外資流量數據表" tabindex="0">
      <table><caption>${escapeHtml(year.value)} 年外來直接投資（現價百萬美元）</caption>
      <thead><tr><th scope="col">行業</th><th scope="col">淨流入</th><th scope="col">來源狀態</th></tr></thead><tbody>${table}</tbody></table></div>
      ${links.map(url => `<p><a href="${escapeHtml(url)}">查看官方外資資料 ↗</a></p>`).join('')}</details>`;
  }
  year.addEventListener('change',render);
  render();
}

function showRegionalTrade(snapshot) {
  const section = document.querySelector('#regional-trade');
  const filter = section.querySelector('#regional-trade-metric');
  const year = section.querySelector('#regional-trade-year');
  const result = section.querySelector('[data-regional-result]');
  const summary = section.querySelector('[data-regional-summary]');
  const percentFields = ['regionalShare','reportedRegionalShare','top3Share'];
  const series = Object.entries(countries).map(([code,name]) => {
    const group = snapshot.data?.[code]?.exports?.partners;
    const rows = group?.regional;
    if (!Array.isArray(rows)) throw new Error(`Missing regional trade data: ${code}`);
    for (const row of rows) {
      if (!/^\d{4}$/.test(row.period) || percentFields.some(key => row[key] != null &&
          (!Number.isFinite(row[key]) || row[key] < 0 || row[key] > 100)) ||
          !Number.isInteger(row.regionalPartnerCount) || row.regionalPartnerCount < 0 || row.regionalPartnerCount > 10 ||
          (row.worldTotal != null && (!Number.isFinite(row.worldTotal) || row.worldTotal < 0))) {
        throw new Error(`Invalid regional trade observation: ${code}`);
      }
    }
    const partnerNames = new Map(group.items.map(item => [item.code,item.label]));
    return {code,name,rows,partnerNames};
  });
  const years = [...new Set(series.flatMap(item => item.rows.filter(row =>
    row.regionalShare != null || row.reportedRegionalShare != null || row.top3Share != null).map(row => row.period)))].sort().reverse();
  if (!years.length) throw new Error('No years available for regional trade');
  year.replaceChildren(...years.map(period => new Option(period,period)));
  function update() {
    const chosen = filter.value;
    const observations = series.map(item => ({...item,row:item.rows.find(row => row.period === year.value)}));
    const entries = observations.filter(item => item.row?.[chosen] != null)
      .map(({name,row}) => ({label:name,value:row[chosen]})).sort((a,b) => b.value - a.value);
    const label = filter.selectedOptions[0].textContent;
    const detail = chosen === 'regionalShare' ? '區內出口圖表只列出有齊區內夥伴資料的國家。' : '前三大以已公布、可識別的個別夥伴計算。';
    summary.textContent = `${year.value} 年 · ${label} · ${entries.length}／${series.length} 國。${detail}`;
    const table = observations.map(({code,name,row,partnerNames}) => {
      const regional = row?.regionalShare != null ? formatPercent(row.regionalShare)
        : row?.reportedRegionalShare != null ? `至少 ${formatPercent(Math.floor(row.reportedRegionalShare * 100) / 100)}` : '缺數';
      const partners = row?.top3PartnerCodes?.map(partner => partnerNames.get(partner) || partner).join('、');
      return `<tr><th scope="row"><a href="./southeast-asia-${code.toLowerCase()}.html#trade-detail">${name}</a></th>
        <td>${regional}</td><td>${row ? `${row.regionalPartnerCount}／10` : '缺數'}</td>
        <td>${formatPercent(row?.top3Share)}${partners ? `<br><small>${escapeHtml(partners)}</small>` : ''}</td><td>${format(row?.worldTotal)}</td></tr>`;
    }).join('');
    result.innerHTML = `${shareBars(entries)}<details><summary>查看各國數值及資料覆蓋</summary>
      <div class="sea-table sea-regional-table" role="region" aria-label="區內商品出口比較數據表" tabindex="0">
      <table><caption>${escapeHtml(year.value)} 年東南亞商品出口比較</caption><thead><tr><th scope="col">出口國</th>
      <th scope="col">區內出口佔比</th><th scope="col">已公布區內夥伴</th><th scope="col">前三大出口市場佔比</th>
      <th scope="col">全球出口（現價千美元）</th></tr></thead><tbody>${table}</tbody></table></div></details>`;
  }
  filter.disabled = false;
  year.disabled = false;
  filter.addEventListener('change',update);
  year.addEventListener('change',update);
  update();
}

function showLivingDetail(snapshot, code, container, nav) {
  const data = snapshot.data?.[code];
  if (!Array.isArray(data?.wages) || !data.wages.length || !Array.isArray(data.spending) || !data.spending.length ||
      !/^\d{4}-\d{2}-\d{2}$/.test(snapshot.checkedAt)) throw new Error('Invalid living snapshot');

  const domains = code === 'MY' ? ['dosm.gov.my'] : ['mom.gov.sg','singstat.gov.sg','data.gov.sg'];
  function validateSource(source) {
    const url = new URL(source);
    if (url.protocol !== 'https:' || !domains.some(domain => url.hostname === domain || url.hostname.endsWith(`.${domain}`))) {
      throw new Error('Invalid living data source');
    }
  }
  function validate(item, share = false) {
    if (!item.label || !item.unit || !item.description || !Array.isArray(item.observations) || !item.observations.length) {
      throw new Error('Invalid living series');
    }
    validateSource(item.source);
    let previous = '';
    for (const {year,value,status,source} of item.observations) {
      if (!/^\d{4}$/.test(year) || year <= previous || typeof status !== 'string' ||
          (value !== null && (!Number.isFinite(value) || (share && (value < 0 || value > 100))))) {
        throw new Error('Invalid living observation');
      }
      if (source) validateSource(source);
      previous = year;
    }
  }
  data.wages.forEach(item => validate(item));
  data.spending.forEach(item => validate(item,true));
  const spendingMethod = data.spending[0].description;

  const section = document.createElement('section');
  section.className = 'us-topic';
  section.id = 'living-detail';
  section.innerHTML = `<h2>購買力與住戶開支</h2>
    <p>扣除物價變動後的收入反映購買力變化。收入和支出來自各自的官方調查，統計對象及分類以本頁標示為準。快照核對日期 ${escapeHtml(snapshot.checkedAt)}。</p>
    <div class="state-grid" data-wages></div>
    <h3>住戶開支分布</h3>
    <p>${escapeHtml(spendingMethod)}</p>
    <div class="sea-controls"><label for="spending-year">住戶開支調查年份<select id="spending-year"></select></label></div>
    <p role="status" data-spending-summary></p><div data-spending-result></div>`;
  const wages = section.querySelector('[data-wages]');
  for (const item of data.wages) {
    const rows = item.observations.map(({year,value,status}) => [year,value,status,'']);
    const latest = rows.filter(row => row[1] != null).at(-1);
    const change = latest ? comparableChange(rows.map(([period, value, status]) => ({period, value, status})),
      item.unit, 'unknown', latest[0]) : null;
    const table = [...rows].reverse().map(row =>
      `<tr><th scope="row">${escapeHtml(row[0])}</th><td>${format(row[1])}</td><td>${escapeHtml(row[2])}</td></tr>`
    ).join('');
    wages.insertAdjacentHTML('beforeend',`<article class="state-card">
      <h3>${escapeHtml(item.label)}</h3>
      <p class="state-value">${format(latest?.[1])} <small>${escapeHtml(item.unit)}</small></p>
      ${change ? `<p class="metric-change">${escapeHtml(change)}</p>` : ''}
      <p>${latest ? `${escapeHtml(latest[0])} 年 · ${escapeHtml(latest[2])}` : '所列期間沒有數據'}</p>
      ${rows.filter(row => row[1] != null).length > 1 ? chart(item,rows) : ''}
      <details><summary>查看數據表及來源</summary><p>${escapeHtml(item.description)}</p><div class="sea-table" role="region" aria-label="${escapeHtml(item.label)}數據表" tabindex="0">
      <table><caption>${escapeHtml(item.label)}（${escapeHtml(item.unit)}）</caption><thead><tr><th scope="col">年份</th><th scope="col">數值</th><th scope="col">狀態</th></tr></thead><tbody>${table}</tbody></table></div>
      <p><a href="${escapeHtml(item.source)}">官方收入統計 ↗</a></p></details></article>`);
  }
  const year = section.querySelector('#spending-year');
  const summary = section.querySelector('[data-spending-summary]');
  const result = section.querySelector('[data-spending-result]');
  const years = [...new Set(data.spending.flatMap(item => item.observations.map(row => row.year)))].sort().reverse();
  year.replaceChildren(...years.map(period => new Option(period,period)));
  function showSpendingYear() {
    const rows = data.spending.map(item => ({item,observation:item.observations.find(row => row.year === year.value)}));
    const visible = rows.filter(row => row.observation?.value != null);
    const bars = visible.map(({item,observation}) => ({label:item.label,value:observation.value}));
    const table = rows.map(({item,observation}) => {
      const note = item.description.startsWith(spendingMethod) ? item.description.slice(spendingMethod.length) : item.description;
      return `<tr><th scope="row">${escapeHtml(item.label)}</th><td>${formatPercent(observation?.value)}</td>
        <td>${escapeHtml(observation?.status || '缺數')}${note ? `<br><small>${escapeHtml(note)}</small>` : ''}</td></tr>`;
    }).join('');
    const sources = [...new Set(visible.map(({item,observation}) => observation.source || item.source))];
    const links = sources.map(url => `<p><a href="${escapeHtml(url)}">查看 ${escapeHtml(year.value)} 年官方調查 ↗</a></p>`).join('');
    summary.textContent = `${year.value} 年有 ${visible.length} 類開支數據。`;
    result.innerHTML = `${shareBars(bars)}<details><summary>查看調查數據表及來源</summary>
      <div class="sea-table" role="region" aria-label="住戶開支分布數據表" tabindex="0">
      <table><caption>${escapeHtml(year.value)} 年住戶開支分布</caption><thead><tr><th scope="col">開支類別</th><th scope="col">佔總開支</th><th scope="col">狀態</th></tr></thead><tbody>${table}</tbody></table></div>${links}</details>`;
  }
  year.addEventListener('change',showSpendingYear);
  showSpendingYear();
  const link = document.createElement('a');
  link.href = '#living-detail';
  link.textContent = '購買力與住戶開支';
  const livingLink = nav.querySelector('a[href="#living"]');
  if (livingLink) livingLink.after(link); else nav.append(link);
  const living = container.querySelector('#living');
  if (living) living.after(section); else container.append(section);
}

function showCompanies(companies, code, container, nav) {
  const link = document.createElement('a'); link.href = '#companies'; link.textContent = '企業案例'; nav.append(link);
  const section = document.createElement('section'); section.className = 'us-topic'; section.id = 'companies';
  const title = document.createElement('h2'); title.textContent = '企業案例'; section.append(title);
  const note = document.createElement('p'); note.textContent = '企業資料來自公司官方報告，須人工核對及更新；集團合併報表的地域與業務範圍可能不同於本國行業統計。此為原案例快照，較新數據請參閱企業多年走勢。'; section.append(note);
  const grid = document.createElement('div'); grid.className = 'state-grid'; section.append(grid);
  const entry = companies?.[iso3[code]];
  const list = Array.isArray(entry) ? entry : entry ? [entry] : [];
  if (!list.length) { const empty = document.createElement('p'); empty.textContent = '此國企業財務案例尚未完成官方資料核對。'; section.append(empty); }
  for (const company of list) {
    const card = document.createElement('article'); card.className = 'state-card';
    const heading = document.createElement('h3'); heading.textContent = `${company.name} · ${company.sector}`; card.append(heading);
    const value = document.createElement('p'); value.className = 'state-value'; value.textContent = `${format(company.value)} ${company.unit}`; card.append(value);
    const details = document.createElement('p'); details.textContent = `${company.year} 財政年度（截至 ${company.fiscalEnd}）· ${company.metric}。${company.scope}`; card.append(details);
    try { const url = new URL(company.source); if (url.protocol === 'https:') { const source = document.createElement('a'); source.href = url.href; source.textContent = '公司官方報告或業績公告 ↗'; card.append(source); } } catch { /* Retain the figure even if the link is malformed. */ }
    grid.append(card);
  }
  container.append(section);
}

function showLabour(labour, code, container, nav) {
  if (!Array.isArray(labour.indicators) || !/^\d{4}-\d{2}-\d{2}$/.test(labour.checkedAt)) throw new Error('Invalid ILO snapshot');
  const section = document.createElement('section'); section.className = 'us-topic'; section.id = 'labour-detail';
  const heading = document.createElement('h2'); heading.textContent = '工資、工時及非正式就業'; section.append(heading);
  const note = document.createElement('p'); note.textContent = '各調查對象不同 · 工資不可直接比較 · B＝序列中斷'; section.append(note);
  const grid = document.createElement('div'); grid.className = 'state-grid'; section.append(grid);
  for (const item of labour.indicators) {
    const sources = item.data?.[code];
    if (!Array.isArray(sources)) throw new Error(`Invalid ILO country data: ${item.id}`);
    const article = document.createElement('article'); article.className = 'state-card';
    article.dataset.metricAvailable = sources.some(source => !source.warning && Array.isArray(source.observations)
      && source.observations.some(row => Number.isFinite(row.value))) ? 'true' : 'false';
    const title = document.createElement('h3'); title.textContent = item.label; article.append(title);
    const description = document.createElement('details'); description.className='method-details'; const dSummary=document.createElement('summary'); dSummary.textContent='口徑與來源'; const dText=document.createElement('p'); dText.textContent=item.description; description.append(dSummary,dText); article.append(description);
    if (!sources.length) { const empty = document.createElement('p'); empty.textContent = '所列期間沒有可用調查數據。'; article.append(empty); }
    for (const source of sources) {
      if (!Array.isArray(source.observations) || !source.sourceCode || !source.sourceLabel || typeof source.sourceKey !== 'string') throw new Error(`Invalid ILO survey: ${item.id}`);
      let last = '';
      const rows = source.observations.map(observation => {
        const {period,value,status,notes} = observation;
        if (!/^\d{4}$/.test(period) || period <= last || (value !== null && !Number.isFinite(value)) || typeof status !== 'string' || !Array.isArray(notes) || notes.some(note => typeof note !== 'string')) throw new Error(`Invalid ILO observation: ${item.id}`);
        last = period;
        return [period,value,status,notes.join('；')];
      });
      const latest = rows.filter(row => row[1] != null).at(-1);
      const group = document.createElement('div'); group.className = 'sea-survey';
      const table = [...rows].reverse().map(row => `<tr><th scope="row">${escapeHtml(row[0])}</th><td>${format(row[1])}</td><td>${escapeHtml(row[2] || '—')}</td><td class="sea-footnote">${escapeHtml(row[3] || '—')}</td></tr>`).join('');
      const currencyUnknown = item.id.startsWith('monthly-pay-') && source.sourceKey?.endsWith('|unspecified');
      const plot = currencyUnknown || source.warning ? '<p>幣別尚待核對，故不繪製跨年走勢。</p>' : chart(item,rows);
      group.innerHTML = `<h4>${escapeHtml(source.sourceLabel)}（${escapeHtml(source.sourceCode)}）</h4>${source.warning ? `<p class="us-notice">${escapeHtml(source.warning)}</p>` : ''}<p>${source.warning ? '來源數值待核對，原值保留於數據表' : latest ? `${escapeHtml(latest[0])}：${format(latest[1])} ${escapeHtml(item.unit)}` : '所列期間沒有數據'}。</p>${latest?.[3] ? `<p class="sea-footnote">最新數值註記：${escapeHtml(latest[3])}</p>` : ''}${plot}<details><summary>查看此調查數據表</summary><div class="sea-table" role="region" aria-label="${escapeHtml(item.label)}調查數據表" tabindex="0"><table><caption>${escapeHtml(item.label)}（${escapeHtml(item.unit)}）</caption><thead><tr><th scope="col">年份</th><th scope="col">數值</th><th scope="col">狀態</th><th scope="col">官方註記</th></tr></thead><tbody>${table}</tbody></table></div></details>`;
      article.append(group);
    }
    try { const url = new URL(item.sourceUrl); if (url.protocol === 'https:' && (url.hostname === 'ilo.org' || url.hostname.endsWith('.ilo.org'))) { const link = document.createElement('a'); link.href = url.href; link.textContent = 'ILOSTAT 官方資料 ↗'; article.append(link); } } catch { /* Retain the data if a source URL is invalid. */ }
    grid.append(article);
  }
  const link = document.createElement('a'); link.href = '#labour-detail'; link.textContent = '工資及工時'; nav.append(link);
  container.append(section);
}

function showTrade(trade, code, container, nav) {
  const data = trade.data?.[code];
  if (!data || !/^\d{4}-\d{2}-\d{2}$/.test(trade.checkedAt)) throw new Error('Invalid WITS snapshot');
  const section = document.createElement('section'); section.className = 'us-topic'; section.id = 'trade-detail';
  section.innerHTML = `<h2>商品及貿易夥伴</h2><p>世界銀行 WITS 整理聯合國商品貿易數據；快照核對 ${escapeHtml(trade.checkedAt)}。只包括商品，出口一般以離岸價（FOB）、進口一般以到岸價（CIF）計算，與國民帳戶商品及服務總額口徑不同。未發布的資料保留缺數，不以零代替。</p><div class="sea-controls"><label>貿易方向<select data-trade-flow><option value="exports">出口</option><option value="imports">進口</option></select></label><label>資料類別<select data-trade-category><option value="products">商品類別</option><option value="partners">貿易夥伴</option></select></label><label>年份<select data-trade-year></select></label></div><div data-trade-content></div>`;
  const flow = section.querySelector('[data-trade-flow]'), category = section.querySelector('[data-trade-category]'), year = section.querySelector('[data-trade-year]'), content = section.querySelector('[data-trade-content]');
  function refreshYears() {
    const group = data[flow.value]?.[category.value];
    if (!group || !Array.isArray(group.items)) throw new Error('Invalid WITS categories');
    const years = [...new Set(group.items.flatMap(item => item.values.filter(row => row.value != null).map(row => row.period)))].sort().reverse();
    year.replaceChildren(...years.map(value => new Option(value,value)));
    refreshTable();
  }
  function refreshTable() {
    const group = data[flow.value][category.value];
    if (group.status && group.status !== 'available') { content.textContent = '來源暫未能確認，請稍後重試；這不代表貿易數值為零。'; return; }
    const rows = group.items.map(item => ({item, observation:item.values.find(row => row.period === year.value)}));
    const visible = rows.filter(entry => entry.observation?.value != null).sort((a,b) => b.observation.value - a.observation.value);
    if (!visible.length) { content.textContent = '所選期間沒有可用資料。'; return; }
    for (const {item,observation} of visible) if (!item.label || !Number.isFinite(observation.value) || observation.value < 0) throw new Error('Invalid WITS observation');
    const max = Math.max(...visible.map(entry => entry.observation.value),1);
    const table = visible.map(({item,observation}) => `<tr><th scope="row">${escapeHtml(item.label)}</th><td>${format(observation.value)}</td><td>${escapeHtml(observation.status || '—')}</td><td class="sea-footnote">${escapeHtml(Object.entries(observation.notes || {}).map(([key,value]) => `${key}: ${value}`).join('；') || '—')}</td></tr>`).join('');
    const bars = visible.slice(0,10).map(({item,observation}) => `<li><span>${escapeHtml(item.label)}</span><span class="sea-trade-bar" aria-hidden="true"><span style="width:${Math.max(0,Math.min(100,observation.value/max*100)).toFixed(2)}%"></span></span><strong>${format(observation.value)}</strong></li>`).join('');
    content.innerHTML = `<p>${escapeHtml(year.value)} 年 · ${flow.value === 'exports' ? '出口' : '進口'} · ${category.value === 'products' ? '商品類別' : '貿易夥伴'} · 現價千美元。圖表顯示已發布數據中數值最高的十項；各國發布範圍可能不完整。</p><ol class="sea-trade-bars">${bars}</ol><details><summary>查看全部已發布數據及來源</summary><div class="sea-table" role="region" aria-label="商品貿易數據表" tabindex="0"><table><caption>${escapeHtml(year.value)} 年商品貿易（現價千美元）</caption><thead><tr><th scope="col">類別或夥伴</th><th scope="col">金額</th><th scope="col">狀態</th><th scope="col">來源註記</th></tr></thead><tbody>${table}</tbody></table></div></details>`;
    try { const url = new URL(group.sourceUrl); if (url.protocol === 'https:' && url.hostname === 'wits.worldbank.org') { const link = document.createElement('a'); link.href = url.href; link.textContent = 'WITS 官方原始資料 ↗'; content.querySelector('details').append(link); } } catch { /* Retain visible data if the source URL is malformed. */ }
  }
  flow.addEventListener('change',refreshYears); category.addEventListener('change',refreshYears); year.addEventListener('change',refreshTable);
  refreshYears();
  const link = document.createElement('a'); link.href = '#trade-detail'; link.textContent = '商品及貿易夥伴'; nav.append(link);
  container.append(section);
}

function companyReportUrl(source) {
  if (!source) return '';
  try {
    const url = new URL(source);
    return url.protocol === 'https:' ? url.href : '';
  } catch {
    return '';
  }
}

function showCompanyHistory(history, code, container, nav) {
  const company = history?.[iso3[code]];
  if (!company) return;
  if (!Array.isArray(company.series)) throw new Error('Invalid company history');
  const section = document.createElement('section'); section.className = 'us-topic'; section.id = 'company-history';
  const heading = document.createElement('h2'); heading.textContent = `${company.name}：企業多年走勢`; section.append(heading);
  const note = document.createElement('p'); note.textContent = `官方企業資料由人手核對，${company.scope || ''}；財政年度結束：${company.fiscalEnd || '請參閱報表'}。公司財政年度和資料範圍各異，不能視作全國行業數據。`; section.append(note);
  const grid = document.createElement('div'); grid.className = 'state-grid'; section.append(grid);
  for (const item of company.series) {
    if (!Array.isArray(item.observations)) throw new Error('Invalid company history series');
    let last = '';
    const rows = item.observations.map(observation => {
      const {period,value,source} = observation;
      if (!/^\d{4}$/.test(period) || period <= last || (value !== null && !Number.isFinite(value))) throw new Error('Invalid company observation');
      last = period;
      return [period,value,item.breakYears?.includes(period) ? 'B' : '',companyReportUrl(source)];
    });
    const article = document.createElement('article'); article.className = 'state-card';
    const hasYearSources = rows.some(row => row[3]);
    const table = [...rows].reverse().map(([year,value,,report]) => {
      const source = report ? `<a href="${escapeHtml(report)}" aria-label="${escapeHtml(year)} 財政年度數據的來源報告">報告 ↗</a>` : '—';
      return `<tr><th scope="row">${escapeHtml(year)}</th><td>${format(value)}</td>${hasYearSources ? `<td>${source}</td>` : ''}</tr>`;
    }).join('');
    const latest = rows.filter(row => row[1] != null).at(-1);
    const report = companyReportUrl(item.source);
    const change = latest ? comparableChange(rows.map(([period, value, flag]) => ({period, value, flag})),
      item.unit, 'unknown', latest[0]) : null;
    article.innerHTML = `<h3>${escapeHtml(item.label)}</h3><p class="state-value">${latest ? format(latest[1]) : '缺數'} <small>${escapeHtml(item.unit)}</small></p>${change ? `<p class="metric-change">${escapeHtml(change)}</p>` : ''}<p>${latest ? `最新可用：${escapeHtml(latest[0])} 財政年度。` : '所列期間沒有數據。'} ${escapeHtml(item.note || '')}</p>${chart(item,rows)}<details><summary>查看數據表及來源</summary><div class="sea-table" role="region" aria-label="${escapeHtml(item.label)}數據表" tabindex="0"><table><caption>${escapeHtml(item.label)}（${escapeHtml(item.unit)}）</caption><thead><tr><th scope="col">財政年度</th><th scope="col">${escapeHtml(item.unit)}</th>${hasYearSources ? '<th scope="col">來源</th>' : ''}</tr></thead><tbody>${table}</tbody></table></div>${report ? `<a href="${escapeHtml(report)}">公司或交易所官方資料 ↗</a>` : ''}</details>`;
    grid.append(article);
  }
  const link = document.createElement('a'); link.href = '#company-history'; link.textContent = '企業多年走勢'; nav.append(link);
  container.append(section);
}

if (country && countries[country]) setupCountry(country);
try {
  if (country && !countries[country]) throw new Error('Unknown country');
  const modules = [
    {name:'WDI', key:'southeastAsiaSnapshot', load:import('./southeast-asia-snapshot.js?v=20261201-development-batch3')},
    {name:'聯合國 SDG', key:'southeastAsiaHealthSnapshot', load:import('./southeast-asia-health-snapshot.js')},
    {name:'Global Findex', key:'southeastAsiaFindexSnapshot', load:import('./southeast-asia-findex-snapshot.js')}
  ];
  const loaded = await Promise.allSettled(modules.map(module => module.load));
  const snapshot = {series:{}}, dates = [];
  for (const [index, result] of loaded.entries()) {
    try {
      if (result.status !== 'fulfilled') throw result.reason;
      const {key,name} = modules[index];
      const part = result.value[key];
      if (!part || !part.series || !Object.keys(part.series).length || !/^\d{4}-\d{2}-\d{2}$/.test(part.checkedAt)) throw new Error('Invalid data snapshot');
      if (Object.keys(part.series).some(id => id in snapshot.series)) throw new Error('Duplicate indicator identifier');
      Object.assign(snapshot.series, part.series);
      dates.push(`${name}：${part.checkedAt}`);
    } catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  }
  if (!Object.keys(snapshot.series).length) throw new Error('No statistical snapshots available');
  document.querySelector('#snapshot-date').textContent = `快照核對日期：${dates.join('；')}。各指標有自己的統計期間。`;
  if (country) showCountry(snapshot,country); else showComparison(snapshot);
} catch (error) {
  document.querySelector('#data-error').hidden = false;
  document.querySelector('#snapshot-date').textContent = '資料快照未能載入。';
  console.error(error);
}

if (country && countries[country]) {
  const container = document.querySelector('#country-topics'), nav = document.querySelector('#country-chapters');
  if (country === 'MY' || country === 'SG') {
    try {
      const {southeastAsiaLiving} = await import('./southeast-asia-living-snapshot.js');
      showLivingDetail(southeastAsiaLiving,country,container,nav);
    } catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  }
  try {
    const {southeastAsiaSme} = await import('./southeast-asia-sme-snapshot.js');
    showSme(southeastAsiaSme,country,container,nav);
  } catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  try {
    const {southeastAsiaFdi} = await import('./southeast-asia-fdi-snapshot.js');
    showFdi(southeastAsiaFdi,country,container,nav);
  } catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  try { const {southeastAsiaLabour} = await import('./southeast-asia-labour-snapshot.js'); showLabour(southeastAsiaLabour,country,container,nav); }
  catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  try { const {southeastAsiaTrade} = await import('./southeast-asia-trade-snapshot.js'); showTrade(southeastAsiaTrade,country,container,nav); }
  catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  try { const {southeastAsiaCompanies} = await import('./southeast-asia-companies.js?v=20261201-development-batch3'); showCompanies(southeastAsiaCompanies,country,container,nav); }
  catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  try { const {southeastAsiaCompanyHistory} = await import('./southeast-asia-company-history.js?v=20261201-development-batch3'); showCompanyHistory(southeastAsiaCompanyHistory,country,container,nav); }
  catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  nav.querySelectorAll('a[href^="#"]').forEach(link => { if (link.getAttribute('href') === location.hash) link.setAttribute('aria-current','location'); });
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}

if (!country && document.querySelector('#regional-trade')) {
  try {
    const {southeastAsiaTrade} = await import('./southeast-asia-trade-snapshot.js?v=20261201-regional');
    showRegionalTrade(southeastAsiaTrade);
    if (location.hash === '#regional-trade') document.querySelector('#regional-trade').scrollIntoView();
  } catch (error) {
    document.querySelector('[data-regional-summary]').textContent = '區內貿易資料暫時未能載入。';
    console.error(error);
  }
}
