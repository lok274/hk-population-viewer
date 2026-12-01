const countries = {BN:'汶萊',KH:'柬埔寨',ID:'印尼',LA:'老撾',MY:'馬來西亞',MM:'緬甸',PH:'菲律賓',SG:'新加坡',TH:'泰國',TL:'東帝汶',VN:'越南'};
const iso3 = {BN:'BRN',KH:'KHM',ID:'IDN',LA:'LAO',MY:'MYS',MM:'MMR',PH:'PHL',SG:'SGP',TH:'THA',TL:'TLS',VN:'VNM'};
const topics = [['population','人口'],['economy','經濟'],['prices','物價'],['labour','就業'],['living','民生'],['education','教育'],['health','健康'],['fiscal','公共財政'],['industry','行業'],['technology','科技'],['society','社會'],['environment','環境'],['energy','能源']];
const country = document.body.dataset.country;
const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const format = value => value == null ? '缺數' : new Intl.NumberFormat('zh-Hant-HK',{maximumFractionDigits:10}).format(value);
const statusText = row => row[1] == null ? '缺數' : row[2] ? `WDI 旗標：${row[2]}` : 'WDI 未提供旗標；可能包含估算';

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
  let link = 'WDI 來源連結無法驗證';
  try {
    const url = new URL(item.source);
    if (url.protocol === 'https:' && (url.hostname === 'worldbank.org' || url.hostname.endsWith('.worldbank.org'))) link = `<a href="${escapeHtml(url.href)}">世界銀行指標資料 ↗</a>`;
  } catch { /* Keep the data available if a source link is malformed. */ }
  return `${link}<p>WDI 所列上游資料機構：${escapeHtml(item.sourceOrganization || '未提供')}。</p><p>WDI 資料庫版本日期：${escapeHtml(item.databaseUpdatedAt || '未提供')}，並非單筆數據的發布日期。</p><details><summary>查看 WDI 原文定義</summary><p class="sea-source-note" lang="en">${escapeHtml(item.sourceNote || '未提供')}</p></details>`;
}

function chart(item, rows) {
  const values = rows.filter(row => row[1] != null).map(row => row[1]);
  if (!values.length) return '';
  const min = Math.min(...values,0), max = Math.max(...values,0), range = max-min || 1;
  let previous = null;
  const dots = [];
  const path = rows.map(([period,value]) => {
    if (value == null) { previous = null; return ''; }
    const year = Number(period), first = Number(rows[0][0]), last = Number(rows.at(-1)[0]);
    const x = 8 + (year-first)*284/Math.max(last-first,1), y = 88-(value-min)*70/range;
    dots.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.8" fill="var(--us-primary)"></circle>`);
    const broken = previous === null || year-previous !== 1;
    previous = year;
    return `${broken ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(' ');
  return `<svg class="state-chart" viewBox="0 0 300 100" role="img" aria-label="${escapeHtml(item.label)}走勢；完整數值見下方數據表"><path d="${path}"></path>${dots.join('')}</svg><div class="state-range"><span>${escapeHtml(rows[0][0])}</span><span>${escapeHtml(rows.at(-1)[0])}</span></div>`;
}

function countryCard(item, code) {
  const rows = rowsFor(item,code), latest = rows.filter(row => row[1] != null).at(-1);
  const table = [...rows].reverse().map(row => `<tr><th scope="row">${escapeHtml(row[0])}</th><td>${format(row[1])}</td><td>${escapeHtml(statusText(row))}</td><td class="sea-footnote">${row[3] ? escapeHtml(row[3]) : '—'}</td></tr>`).join('');
  const latestFootnote = latest?.[3] ? `<p class="sea-footnote">最新數值的 WDI 腳註：${escapeHtml(latest[3])}</p>` : '';
  return `<article class="state-card"><h3>${escapeHtml(item.label)}</h3><p class="state-value">${latest ? format(latest[1]) : '缺數'} <small>${escapeHtml(item.unit)}</small></p><p>${latest ? `所列期間最新：${escapeHtml(latest[0])} · ${escapeHtml(statusText(latest))}` : '所列期間沒有數據'}。${escapeHtml(item.description)}</p>${latestFootnote}${chart(item,rows)}<details><summary>查看數據表及來源</summary><div class="sea-table" role="region" aria-label="${escapeHtml(item.label)}數據表" tabindex="0"><table><caption>${escapeHtml(item.label)}（${escapeHtml(item.unit)}）</caption><thead><tr><th scope="col">年份</th><th scope="col">數值</th><th scope="col">WDI 狀態</th><th scope="col">WDI 腳註原文</th></tr></thead><tbody>${table || '<tr><td colspan="4">沒有可用期間</td></tr>'}</tbody></table></div>${sourceDetails(item)}</details></article>`;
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
  for (const item of items) metric.add(new Option(item.label,item.id));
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
    document.querySelector('#comparison-description').textContent = `${item.description} 單位：${item.unit}。${year || '所選年份'}有 ${count} 個國家提供數值；各國使用同一年。`;
    document.querySelector('#comparison-table').innerHTML = `<table><caption>${escapeHtml(item.label)}（${escapeHtml(year)}，${escapeHtml(item.unit)}）</caption><thead><tr><th scope="col">國家</th><th scope="col">數值</th><th scope="col">WDI 狀態</th><th scope="col">WDI 腳註原文</th></tr></thead><tbody>${rows.map(({code,name,row}) => `<tr><th scope="row"><a href="./southeast-asia-${code.toLowerCase()}.html">${escapeHtml(name)}</a></th><td>${format(row?.[1])}</td><td>${row ? escapeHtml(statusText(row)) : '缺數'}</td><td class="sea-footnote">${row?.[3] ? escapeHtml(row[3]) : '—'}</td></tr>`).join('')}</tbody></table>`;
    document.querySelector('#comparison-source').innerHTML = sourceDetails(item);
  }
  metric.addEventListener('change',updatePeriods);
  period.addEventListener('change',updateComparison);
  if (items.length) updatePeriods();
}

function showCompanies(companies, code, container, nav) {
  const link = document.createElement('a'); link.href = '#companies'; link.textContent = '企業案例'; nav.append(link);
  const section = document.createElement('section'); section.className = 'us-topic'; section.id = 'companies';
  const title = document.createElement('h2'); title.textContent = '企業案例'; section.append(title);
  const note = document.createElement('p'); note.textContent = '企業資料來自公司官方報告，須人工核對及更新；集團合併報表的地域與業務範圍可能不同於本國行業統計。'; section.append(note);
  const entry = companies?.[iso3[code]];
  const list = Array.isArray(entry) ? entry : entry ? [entry] : [];
  if (!list.length) { const empty = document.createElement('p'); empty.textContent = '此國企業財務案例尚未完成官方資料核對。'; section.append(empty); }
  for (const company of list) {
    const card = document.createElement('article'); card.className = 'state-card';
    const heading = document.createElement('h3'); heading.textContent = `${company.name} · ${company.sector}`; card.append(heading);
    const value = document.createElement('p'); value.className = 'state-value'; value.textContent = `${format(company.value)} ${company.unit}`; card.append(value);
    const details = document.createElement('p'); details.textContent = `${company.year} 財政年度（截至 ${company.fiscalEnd}）· ${company.metric}。${company.scope}`; card.append(details);
    try { const url = new URL(company.source); if (url.protocol === 'https:') { const source = document.createElement('a'); source.href = url.href; source.textContent = '公司官方報告或業績公告 ↗'; card.append(source); } } catch { /* Retain the figure even if the link is malformed. */ }
    section.append(card);
  }
  container.append(section);
}

if (country && countries[country]) setupCountry(country);
try {
  if (country && !countries[country]) throw new Error('Unknown country');
  const {southeastAsiaSnapshot:snapshot} = await import('./southeast-asia-snapshot.js');
  if (!snapshot || !snapshot.series || !Object.keys(snapshot.series).length || !/^\d{4}-\d{2}-\d{2}$/.test(snapshot.checkedAt)) throw new Error('Invalid data snapshot');
  document.querySelector('#snapshot-date').textContent = `快照核對日期：${snapshot.checkedAt}；各指標有自己的統計期間。`;
  if (country) showCountry(snapshot,country);
  else showComparison(snapshot);
} catch (error) {
  document.querySelector('#data-error').hidden = false;
  document.querySelector('#snapshot-date').textContent = '資料快照未能載入。';
  console.error(error);
}

if (country && countries[country]) {
  const container = document.querySelector('#country-topics'), nav = document.querySelector('#country-chapters');
  try { const {southeastAsiaCompanies} = await import('./southeast-asia-companies.js'); showCompanies(southeastAsiaCompanies,country,container,nav); }
  catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  nav.querySelectorAll('a[href^="#"]').forEach(link => { if (link.getAttribute('href') === location.hash) link.setAttribute('aria-current','location'); });
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}
