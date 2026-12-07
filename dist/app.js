import { records, getResidentRecords } from './population-data.js';

const countFormat = new Intl.NumberFormat('zh-HK', { maximumFractionDigits: 0 });
const numberFormat = new Intl.NumberFormat('zh-HK', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const persons = thousands => countFormat.format(Math.round(thousands * 1000));
const tenThousands = thousands => numberFormat.format(thousands / 10);
const share = (value, total) => numberFormat.format(value / total * 100);
const signed = value => `${value > 0 ? '+' : value < 0 ? '−' : ''}${numberFormat.format(Math.abs(value))}`;
const escapeHtml = value => String(value).replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
const sourceAnchor = source => `<a class="source-link" href="${escapeHtml(source.url)}" target="_blank" rel="noreferrer">${escapeHtml(source.title)} ↗</a>`;
const status = slice => `<span class="status-pill ${/暫定|臨時/.test(slice.status) ? 'provisional' : /修訂/.test(slice.status) ? 'revised' : ''}">${escapeHtml(slice.status)}</span>`;
const ageGroups = [['under15', '未滿 15 歲', '#009b76'], ['age15to34', '15–34 歲', '#199fd1'], ['age35to64', '35–64 歲', '#396ce5'], ['age65plus', '65 歲或以上', 'var(--data-highlight, #d97706)']];
const sexes = [['female', '女性'], ['male', '男性']];
const residentTypes = [['usual', '常住居民'], ['mobile', '流動居民']];
const periodLabel = period => period.startMonth ? `${period.startYear && period.startYear !== period.year ? `${period.startYear} 年 ${period.startMonth} 月至 ${period.year} 年 ${period.endMonth} 月` : `${period.year} 年 ${period.startMonth}–${period.endMonth} 月`}` : period.quarter ? `${period.year} 年第 ${period.quarter} 季` : period.month ? `${period.year} 年 ${period.month} 月` : `${period.year} 年`;
const formattedValue = row => row.unit === '%' || row.unit.startsWith('指數') ? numberFormat.format(row.value) : countFormat.format(row.value);
const svg = (title, width, height, content) => `<svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(title)}">${content}</svg>`;
const details = (headers, rows) => `<details class="data-details"><summary>詳細數據與來源</summary><div class="table-scroll" role="region" aria-label="詳細數據表格" tabindex="0"><table class="data-table"><thead><tr>${headers.map(label => `<th scope="col">${escapeHtml(label)}</th>`).join('')}</tr></thead><tbody>${rows.map(cells => `<tr>${cells.map(cell => `<td>${cell}</td>`).join('')}</tr>`).join('')}</tbody></table></div></details>`;
const observationDetails = rows => details(['期間／項目', '數值', '單位', '資料狀態', '比較基準', '官方來源'], rows.map(([label, row]) => [escapeHtml(label), formattedValue(row), escapeHtml(row.unit), escapeHtml(row.status), `<span class="table-basis">${escapeHtml(row.basis)}</span>`, sourceAnchor(row.source)]));
const indicatorMeta = row => `<p class="indicator-basis">${escapeHtml(row.basis)}</p><div class="indicator-meta">${status(row)}${sourceAnchor(row.source)}</div>`;
const indicatorCard = (title, row, display = formattedValue(row)) => `<article class="economy-card ${row.value < 0 ? 'negative' : ''}"><h4>${escapeHtml(title)}</h4><p class="economy-period">${escapeHtml(periodLabel(row.period))}</p><p class="economy-card-value">${display}<small>${escapeHtml(row.unit)}</small></p>${indicatorMeta(row)}</article>`;

function renderLatest() {
  const latest = records.at(-1);
  const previous = records.at(-2);
  const change = latest.total.thousands - previous.total.thousands;
  const direction = change > 0 ? '增加' : change < 0 ? '減少' : '沒有變化';
  const changeText = `較 ${previous.year} 年${direction} ${persons(Math.abs(change))} 人（${signed(change / previous.total.thousands * 100)}%）`;
  const high = records.reduce((best, row) => row.total.thousands > best.total.thousands ? row : best);
  document.querySelector('#latest-total').innerHTML = `<div class="hero-stat-top"><p class="hero-stat-label">${latest.year} 年年中總人口</p><span class="hero-status">${escapeHtml(latest.total.status)}</span></div><p class="hero-number" aria-label="${persons(latest.total.thousands)} 人">${tenThousands(latest.total.thousands)}<span class="hero-unit">萬人</span></p><p class="stat-change">${changeText}</p>`;
  document.querySelector('#latest-change').textContent = high.year === latest.year
    ? `${latest.year} 年為現有系列高點`
    : `仍較 ${high.year} 年高點少 ${persons(high.total.thousands - latest.total.thousands)} 人`;
}

function renderTotals() {
  const shown = records.slice(-8);
  const values = shown.map(row => row.total.thousands);
  const step = Math.max(10, Math.ceil((Math.max(...values) - Math.min(...values)) / 30) * 10);
  const minimum = Math.max(0, Math.floor((Math.min(...values) - step) / step) * step);
  const maximum = Math.ceil((Math.max(...values) + step) / step) * step;
  const firstYear = shown[0].year;
  const lastYear = shown.at(-1).year;
  const latest = shown.at(-1);
  const high = shown.reduce((best, row) => row.total.thousands > best.total.thousands ? row : best);
  const low = shown.reduce((best, row) => row.total.thousands < best.total.thousands ? row : best);
  const fromLow = latest.total.thousands - low.total.thousands;
  const fromLowPercent = fromLow / low.total.thousands * 100;
  document.querySelector('#total-title').textContent = latest.total.thousands === high.total.thousands
    ? `${latest.year} 年中人口為近 ${shown.length} 年高點`
    : latest.total.thousands === low.total.thousands
      ? `${latest.year} 年中人口為近 ${shown.length} 年低點`
      : `${latest.year} 年中人口較 ${low.year} 年低位高 ${numberFormat.format(fromLowPercent)}%`;
  const x = year => 85 + (year - firstYear) / (lastYear - firstYear) * 830;
  const y = value => 235 - (value - minimum) / (maximum - minimum) * 185;
  const ticks = Array.from({length: Math.round((maximum - minimum) / step) + 1}, (_, i) => minimum + i * step).map(value => `<line class="gridline" x1="85" y1="${y(value)}" x2="915" y2="${y(value)}"/><text class="axis-label" x="69" y="${y(value) + 4}" text-anchor="end">${persons(value)}</text>`).join('');
  const gaps = shown.slice(1).filter((row, index) => row.year - shown[index].year > 1).map(row => {
    const index = shown.indexOf(row);
    const left = x(shown[index - 1].year) + 35;
    const right = x(row.year) - 35;
    return `<rect class="total-gap" x="${left}" y="38" width="${right - left}" height="198" rx="10"/><text x="${(left + right) / 2}" y="123" text-anchor="middle">${shown[index - 1].year + 1}–${row.year - 1} 年</text><text x="${(left + right) / 2}" y="146" text-anchor="middle">來源未列載 · 不連線</text>`;
  }).join('');
  const lines = shown.slice(1).map((row, index) => row.year === shown[index].year + 1 ? `<line class="total-line" data-total-segment="${shown[index].year}-${row.year}" x1="${x(shown[index].year)}" y1="${y(shown[index].total.thousands)}" x2="${x(row.year)}" y2="${y(row.total.thousands)}" stroke-width="4" stroke-linecap="round"/>` : '').join('');
  const points = shown.map((row, index) => `<line class="gridline" x1="${x(row.year)}" x2="${x(row.year)}" y1="${y(row.total.thousands) + 8}" y2="242"/><circle class="total-point" cx="${x(row.year)}" cy="${y(row.total.thousands)}" r="${index === shown.length - 1 ? 7 : 6}" stroke-width="3"/><text class="value-label ${index === shown.length - 1 ? 'latest-label' : ''}" x="${x(row.year) + (index === 0 ? 14 : 0)}" y="${y(row.total.thousands) - 19}" text-anchor="${index === 0 ? 'start' : 'middle'}">${persons(row.total.thousands)}</text><text x="${x(row.year)}" y="266" text-anchor="middle">${row.year} 年${/暫定/.test(row.total.status) ? ' 暫定' : ''}</text>`).join('');
  const previous = records.find(row => row.year === latest.year - 1);
  const latestChange = previous ? latest.total.thousands - previous.total.thousands : null;
  const latestNote = previous
    ? `較 ${previous.year} 年 ${latestChange > 0 ? '+' : latestChange < 0 ? '−' : ''}${persons(Math.abs(latestChange))} 人（${signed(latestChange / previous.total.thousands * 100)}%）`
    : '上一年未列載，不計算按年變化';
  const card = (label, amount, unit, note, period, emphasis = false) => `<article class="total-card ${emphasis ? 'latest' : ''}"><h3 class="card-year">${escapeHtml(label)}</h3><p class="card-value">${escapeHtml(amount)}<small>${escapeHtml(unit)}</small></p><p class="card-change">${escapeHtml(note)}</p><p class="card-foot">${escapeHtml(period)}</p></article>`;
  const cards = [
    card('最新人口', tenThousands(latest.total.thousands), '萬人', latestNote, `${latest.year} 年中 · ${latest.total.status}`, true),
    card(`近 ${shown.length} 年高點`, tenThousands(high.total.thousands), '萬人', `${persons(high.total.thousands)} 人`, `${high.year} 年中 · ${high.total.status}`),
    card(`近 ${shown.length} 年低點`, tenThousands(low.total.thousands), '萬人', `${persons(low.total.thousands)} 人`, `${low.year} 年中 · ${low.total.status}`),
    card('較低點變化', signed(fromLow / 10), '萬人', `${signed(fromLowPercent)}% · ${persons(Math.abs(fromLow))} 人`, `${low.year} 至 ${latest.year} 年中`),
  ].join('');
  document.querySelector('#total-chart').innerHTML = `<div class="total-plot chart-scroll">${svg(`年中總人口，顯示 ${firstYear} 至 ${lastYear} 年，縱軸由 ${persons(minimum)} 至 ${persons(maximum)} 人。`, 1000, 291, gaps + ticks + lines + points)}</div><p class="chart-explainer">縱軸從 ${persons(minimum)} 人開始，並非零；缺少年份不補值。手機可左右捲動。</p><div class="total-cards">${cards}</div>${details(['年份', '年中人口（人）', '資料狀態', '統計項目', '官方來源'], records.map(row => [`${row.year} 年`, persons(row.total.thousands), escapeHtml(row.total.status), '全香港年中總人口', sourceAnchor(row.total.source)]))}`;
}

function renderAge() {
  const all = records.filter(row => row.age);
  const available = all.slice(-3);
  const first = all[0];
  const latest = available.at(-1);
  const initialShare = first.age.age65plus / first.total.thousands * 100;
  const latestShare = latest.age.age65plus / latest.total.thousands * 100;
  const ageScale = Math.max(50, Math.ceil(Math.max(...available.flatMap(row => ageGroups.map(([field]) => row.age[field] / row.total.thousands * 100))) / 10) * 10);
  const cards = ageGroups.map(([field, label, color]) => `<article class="age-card" style="--chart-color:${color}"><div class="age-card-head"><h3>${label}</h3><span class="age-share">${share(latest.age[field], latest.total.thousands)}%<small>${latest.year} 年</small></span></div><div class="age-visual" aria-hidden="true">${available.map(row => `<span class="age-column"><span class="column-fill" style="--height:${row.age[field] / row.total.thousands * 100 / ageScale * 100}%"></span></span>`).join('')}</div><div class="age-labels" aria-hidden="true">${available.map(row => `<span>${row.year}</span>`).join('')}</div><div class="mini-data">${available.map(row => `<div><span>${row.year}</span><b>${persons(row.age[field])}</b><em>${share(row.age[field], row.total.thousands)}%</em></div>`).join('')}</div></article>`).join('');
  const rows = all.flatMap(row => ageGroups.map(([field, label]) => [`${row.year} 年 · ${label}`, persons(row.age[field]), `${share(row.age[field], row.total.thousands)}%`, escapeHtml(row.age.status), `五歲組表列數字加總 ÷ ${row.year} 年總人口`, sourceAnchor(row.age.source)]));
  const ageChange = latest.age.age65plus - first.age.age65plus;
  document.querySelector('#age-chart').innerHTML = `<aside class="age-insight"><span class="insight-symbol" aria-hidden="true">△</span><div><h3>65 歲或以上佔比：${numberFormat.format(initialShare)}% → ${numberFormat.format(latestShare)}%</h3><p>${first.year} 至 ${latest.year} 年，人數由 ${persons(first.age.age65plus)} 人變為 ${persons(latest.age.age65plus)} 人，${ageChange > 0 ? '增加' : ageChange < 0 ? '減少' : '變動'} ${persons(Math.abs(ageChange))} 人。</p></div><span class="insight-change">${signed(latestShare - initialShare)} 個百分點</span></aside><div class="chart-panel"><div class="age-scale"><span>顯示最近 ${available.length} 年，每組直條均以 0–${ageScale}% 為刻度；完整數據見下方表格。${latest.year} 年：${escapeHtml(latest.age.status)}。</span></div><div class="age-grid">${cards}</div><div class="source-foot"><span>年齡分組由官方表列五歲組相加，因四捨五入可能與總數有差異。</span>${sourceAnchor(latest.age.source)}</div>${details(['年份／年齡組別', '人數（人）', '佔比', '資料狀態', '計算基準', '官方來源'], rows)}</div>`;
}

function renderSex(year) {
  const available = records.filter(row => row.sex);
  const row = available.find(record => record.year === Number(year)) || available.at(-1);
  const femaleShare = row.sex.female / row.total.thousands * 100;
  const ratio = record => Math.round(record.sex.male / record.sex.female * 1000);
  const previous = available.find(record => record.year === row.year - 1);
  const ratioChange = previous ? ratio(row) - ratio(previous) : null;
  const ratioNote = previous
    ? ratioChange === 0 ? `與 ${previous.year} 年相同（以整數顯示）`
      : `較 ${previous.year} 年${ratioChange > 0 ? '增加' : '減少'} ${Math.abs(ratioChange)} 名`
    : '最早列載年份，未計算按年變化';
  const ratioRows = available.filter(record => record.year <= row.year).slice(-4)
    .map(record => `<div class="ratio-row"><span>${record.year} 年中</span><strong>${countFormat.format(ratio(record))}<small> 名男性</small></strong></div>`).join('');
  const metrics = sexes.map(([field, label]) => `<div class="sex-metric ${field}"><div class="metric-label"><span>${label}</span><strong>${share(row.sex[field], row.total.thousands)}%</strong></div><p>${persons(row.sex[field])} <small>人</small></p></div>`).join('');
  const rows = available.flatMap(record => sexes.map(([field, label]) => [`${record.year} 年 · ${label}`, persons(record.sex[field]), `${share(record.sex[field], record.total.thousands)}%`, escapeHtml(record.sex.status), `人數 ÷ ${record.year} 年總人口`, sourceAnchor(record.sex.source)]));
  const ratioHistory = available.map(record => [`${record.year} 年中`, persons(record.sex.male), persons(record.sex.female), countFormat.format(ratio(record)), escapeHtml(record.sex.status), sourceAnchor(record.sex.source)]);
  document.querySelector('#sex-title').textContent = `${row.year} 年女性佔人口 ${numberFormat.format(femaleShare)}%`;
  document.querySelector('#sex-chart').innerHTML = `<div class="sex-layout"><div class="chart-panel"><div class="donut-layout"><div class="donut" role="img" aria-label="${row.year} 年女性佔 ${numberFormat.format(femaleShare)}%，男性佔 ${share(row.sex.male, row.total.thousands)}%"><svg viewBox="0 0 220 220" aria-hidden="true"><circle class="donut-male" cx="110" cy="110" r="86" fill="none" stroke-width="29"/><circle class="donut-female" cx="110" cy="110" r="86" fill="none" stroke-width="29" pathLength="100" stroke-dasharray="${femaleShare} ${100 - femaleShare}"/></svg><div class="donut-center"><span>${row.year} 年女性佔比</span><strong>${numberFormat.format(femaleShare)}%</strong><small>女性人口</small></div></div><div class="sex-metrics"><p class="sex-total">${row.year} 年年中總人口<br><strong>${persons(row.total.thousands)} 人</strong> · ${status(row.sex)}</p>${metrics}</div></div><div class="source-foot"><span>單位 · 人及佔總人口比例</span>${sourceAnchor(row.sex.source)}</div>${details(['年份／性別', '人數（人）', '佔比', '資料狀態', '計算基準', '官方來源'], rows)}</div><div class="chart-panel"><div class="panel-heading"><h3>${row.year} 年每千名女性對應 ${countFormat.format(ratio(row))} 名男性</h3></div><p class="ratio-explainer">${ratioNote}。男性人數 ÷ 女性人數 × 1,000，按整數顯示。</p><div class="ratio-list">${ratioRows}</div>${details(['年份', '男性（人）', '女性（人）', '每千名女性對應男性', '資料狀態', '官方來源'], ratioHistory)}</div></div>`;
}

function renderResidents(available) {
  const latest = available.at(-1);
  const previous = available.at(-2);
  const usualShare = latest.residents.usual / latest.residents.baseTotal * 100;
  const mobileShare = latest.residents.mobile / latest.residents.baseTotal * 100;
  const gaugeGap = Math.min(0.8, usualShare, 100 - usualShare);
  const signedPersons = thousands => `${thousands > 0 ? '+' : thousands < 0 ? '−' : ''}${persons(Math.abs(thousands))}`;
  const card = (label, amount, unit, note) => `<div class="resident-summary-item"><h3>${escapeHtml(label)}</h3><p>${escapeHtml(amount)} <small>${escapeHtml(unit)}</small></p><small>${escapeHtml(note)}</small></div>`;
  const cards = [
    card('常住居民', tenThousands(latest.residents.usual), '萬人', `${numberFormat.format(usualShare)}% · ${latest.year} 年中`),
    card('流動居民', tenThousands(latest.residents.mobile), '萬人', `${numberFormat.format(mobileShare)}% · ${latest.year} 年中`),
    ...(previous ? [
      card('常住居民變化', signedPersons(latest.residents.usual - previous.residents.usual), '人', `較 ${previous.year} 年中（${previous.residents.status}）`),
      card('流動居民變化', signedPersons(latest.residents.mobile - previous.residents.mobile), '人', `較 ${previous.year} 年中（${previous.residents.status}）`),
    ] : []),
  ].join('');
  const rows = available.flatMap(row => residentTypes.map(([field, label]) => [`${row.year} 年 · ${label}`, persons(row.residents[field]), `${share(row.residents[field], row.residents.baseTotal)}%`, escapeHtml(row.residents.status), `人數 ÷ 同一公告的 ${row.year} 年總人口`, sourceAnchor(row.residents.source)]));
  document.querySelector('#residents-title').textContent = `${latest.year} 年常住居民佔同公告總人口 ${numberFormat.format(usualShare)}%`;
  document.querySelector('#residents-chart').innerHTML = `<div class="residents-layout"><div class="chart-panel gauge-card"><div class="panel-heading"><h3>${latest.year} 年居民結構</h3>${status(latest.residents)}</div><div class="gauge" role="img" aria-label="${latest.year} 年常住居民 ${numberFormat.format(usualShare)}%，流動居民 ${numberFormat.format(mobileShare)}%"><svg viewBox="0 0 340 195" aria-hidden="true"><path class="gauge-usual" d="M 35 165 A 135 135 0 0 1 305 165" fill="none" stroke-width="30" stroke-linecap="butt" pathLength="100" stroke-dasharray="${usualShare - gaugeGap / 2} 100"/><path class="gauge-mobile" d="M 35 165 A 135 135 0 0 1 305 165" fill="none" stroke-width="30" stroke-linecap="butt" pathLength="100" stroke-dasharray="${100 - usualShare - gaugeGap / 2} 100" stroke-dashoffset="-${usualShare + gaugeGap / 2}"/></svg><div class="gauge-center"><strong>${numberFormat.format(usualShare)}%</strong><span>常住居民佔總人口</span></div></div><div class="gauge-key"><span>0%</span><b>常住 ${numberFormat.format(usualShare)}%</b><b class="mobile">流動 ${numberFormat.format(mobileShare)}%</b><span>100%</span></div><div class="source-foot"><span>${latest.year} 年中 · ${escapeHtml(latest.residents.status)} · ${escapeHtml(latest.residents.releaseDate)} 公告</span>${sourceAnchor(latest.residents.source)}</div></div><div class="chart-panel resident-summary-grid">${cards}</div></div><div class="chart-panel resident-details">${details(['年份／居民類別', '人數（人）', '佔比', '資料狀態', '計算基準', '官方來源'], rows)}</div>`;
}

function renderEconomy(economy) {
  const maximum = Math.max(1, Math.ceil(Math.max(...economy.annualRealGrowth.map(row => Math.abs(row.percent)))));
  document.querySelector('#economy-annual').innerHTML = `<div class="gdp-chart">${economy.annualRealGrowth.map(row => `<div class="gdp-row"><strong>${row.year}</strong><div class="diverging-bar" aria-hidden="true"><span class="${row.percent < 0 ? 'negative' : ''}" style="width:${Math.abs(row.percent) / maximum * 50}%"></span></div><span class="${row.percent < 0 ? 'negative' : ''}">${signed(row.percent)}%</span></div>`).join('')}</div><div class="gdp-axis" aria-hidden="true"><span>−${maximum}%</span><span>0%</span><span>+${maximum}%</span></div><p class="series-note">左右刻度相同，向左為負增長。</p>${details(['年份', '實質增長率', '單位', '資料狀態', '比較基準', '官方來源'], economy.annualRealGrowth.map(row => [`${row.year} 年`, signed(row.percent), '%', escapeHtml(row.status), '與上年全年比較', sourceAnchor(row.source)]))}`;
  const annual = economy.annualSnapshot;
  document.querySelector('#economy-levels').innerHTML = [['currentPriceGdp', '本地生產總值'], ['perCapitaGdp', '人均本地生產總值']].map(([key, label]) => indicatorCard(label, { ...annual[key], period: { year: annual.year }, basis: '全年現價金額' })).join('');
  const quarter = economy.latestQuarter;
  document.querySelector('#economy-quarter').innerHTML = [['yearOnYear', '按年', '與上年同季比較'], ['seasonallyAdjustedQuarterOnQuarter', '經季節性調整按季', '與上一季比較']].map(([key, label, basis]) => indicatorCard(label, { ...quarter[key], value: quarter[key].percent, period: { year: quarter.year, quarter: quarter.quarter }, basis }, `${signed(quarter[key].percent)}`)).join('');
}

function columnsChart(rows, maximum, ticks, color, valueLabel, periodTitle) {
  const width = 560;
  const height = 265;
  const left = 48;
  const right = 532;
  const top = 35;
  const bottom = 215;
  const x = index => left + (index + 0.5) * (right - left) / rows.length;
  const y = value => bottom - value / maximum * (bottom - top);
  const grid = ticks.map(value => `<line class="gridline" x1="${left}" y1="${y(value)}" x2="${right}" y2="${y(value)}"/><text class="axis-label" x="${left - 9}" y="${y(value) + 4}" text-anchor="end">${countFormat.format(value)}</text>`).join('');
  const bars = rows.map((row, index) => `<rect x="${x(index) - 20}" y="${y(row.value)}" width="40" height="${bottom - y(row.value)}" rx="5" fill="${index === rows.length - 1 ? color : '#c8dbe2'}"/><text class="value-label" x="${x(index)}" y="${y(row.value) - 11}" text-anchor="middle">${escapeHtml(valueLabel(row))}</text><text x="${x(index)}" y="241" text-anchor="middle">${row.period.year}</text>`).join('');
  return `<div class="chart-scroll column-chart">${svg(periodTitle, width, height, grid + bars)}</div>`;
}

function renderInflation(data) {
  const maximum = Math.max(1, Math.ceil(Math.max(...data.annual.map(row => Math.abs(row.value)))));
  document.querySelector('#inflation-annual').innerHTML = `<div class="gdp-chart">${data.annual.map(row => `<div class="gdp-row"><strong>${row.period.year}</strong><div class="diverging-bar" aria-hidden="true"><span class="${row.value < 0 ? 'negative' : ''}" style="width:${Math.abs(row.value) / maximum * 50}%"></span></div><span>${signed(row.value)}%</span></div>`).join('')}</div><div class="gdp-axis" aria-hidden="true"><span>−${maximum}%</span><span>0%</span><span>+${maximum}%</span></div>` + observationDetails(data.annual.map(row => [periodLabel(row.period), row]));
  document.querySelector('#inflation-latest').innerHTML = indicatorCard('綜合消費物價指數按年變動', data.latestYoY, signed(data.latestYoY.value)) + indicatorCard('綜合消費物價指數水平', data.latestIndex);
}

function renderUnemployment(data) {
  const width = 1000;
  const bottom = 200;
  const x = index => 80 + index * 166;
  const maximum = Math.max(5, Math.ceil(Math.max(...data.rolling.map(row => row.value))));
  const y = value => bottom - value / maximum * 150;
  const grid = Array.from({ length: 6 }, (_, index) => maximum * index / 5).map(value => `<line class="gridline" x1="80" x2="910" y1="${y(value)}" y2="${y(value)}"/><text class="axis-label" x="61" y="${y(value) + 4}" text-anchor="end">${numberFormat.format(value)}%</text>`).join('');
  const line = `<polyline points="${data.rolling.map((row, index) => `${x(index)},${y(row.value)}`).join(' ')}" fill="none" stroke="#009b76" stroke-width="3"/>`;
  const points = data.rolling.map((row, index) => `<circle cx="${x(index)}" cy="${y(row.value)}" r="5" fill="#fff" stroke="#009b76" stroke-width="3"/><text class="value-label" x="${x(index)}" y="${y(row.value) - 18}" text-anchor="middle">${numberFormat.format(row.value)}%</text><text x="${x(index)}" y="229" text-anchor="middle">${row.period.year}/${row.period.endMonth}${row.status === '臨時數字' ? ' *' : ''}</text>`).join('');
  document.querySelector('#unemployment-chart').innerHTML = `<div class="panel-heading"><h3>三個月期間</h3><span>${numberFormat.format(data.rolling.at(-1).value)}% · ${status(data.rolling.at(-1))}</span></div><div class="chart-scroll unemployment-chart">${svg(`經季節性調整失業率，連續三個月期間，縱軸0至${maximum}%。`, width, 250, grid + line + points)}</div><p class="series-note">標籤顯示該三個月期間的最後月份；* 表示臨時數字。相鄰期間重疊，連線只表示各三個月期間的變化。</p>${observationDetails(data.rolling.map(row => [periodLabel(row.period), row]))}`;
}

function renderEarnings(data) {
  const maximum = Math.max(25000, Math.ceil(Math.max(...data.total.map(row => row.value)) / 5000) * 5000);
  document.querySelector('#earnings-chart').innerHTML = columnsChart(data.total, maximum, [0, maximum / 2, maximum], '#3276e9', row => countFormat.format(row.value), `第一季每月就業收入中位數，單位港元每月，縱軸0至${maximum}。`) + observationDetails(data.total.map(row => [periodLabel(row.period), row]));
  document.querySelector('#earnings-latest').innerHTML = [indicatorCard('合計', data.total.at(-1)), indicatorCard('女性', data.female), indicatorCard('男性', data.male)].join('');
}

function renderTrade(data) {
  const maximum = Math.max(200000, Math.ceil(Math.max(...data.monthly.flatMap(pair => [pair.imports.value, pair.exports.value])) / 200000) * 200000);
  const bottom = 230;
  const y = value => bottom - value / maximum * 180;
  const grid = Array.from({ length: 5 }, (_, index) => maximum * index / 4).map(value => `<line class="gridline" x1="80" x2="964" y1="${y(value)}" y2="${y(value)}"/><text class="axis-label" x="66" y="${y(value) + 4}" text-anchor="end">${countFormat.format(value)}</text>`).join('');
  const bars = data.monthly.map((pair, index) => {
    const x = 136 + index * 109;
    return `${[['imports', '#009b76', -23], ['exports', '#efb54c', 4]].map(([key, color, offset]) => `<rect x="${x + offset}" y="${y(pair[key].value)}" width="20" height="${bottom - y(pair[key].value)}" rx="4" fill="${color}"/>`).join('')}<text x="${x}" y="256" text-anchor="middle">${pair.imports.period.year}/${pair.imports.period.month}</text>`;
  }).join('');
  document.querySelector('#trade-chart').innerHTML = `<div class="panel-heading"><h3>每月貨值</h3><div class="chart-legend"><span><i class="legend-dot" style="--legend-color:#009b76"></i>進口</span><span><i class="legend-dot" style="--legend-color:#efb54c"></i>整體出口</span></div></div><div class="chart-scroll trade-chart">${svg(`每月進口及整體出口貨值，單位百萬港元，兩系列共用0至${maximum}的刻度。`, 1000, 278, grid + bars)}</div><p class="series-note">單位 · 百萬港元。展開下方表格可查看每月確實貨值。</p>${observationDetails(data.monthly.flatMap(pair => [['進口', pair.imports], ['整體出口', pair.exports]].map(([label, row]) => [`${periodLabel(row.period)} · ${label}`, row])))}`;
  document.querySelector('#trade-latest').innerHTML = [indicatorCard('進口貨值按年變動', data.importYoY, signed(data.importYoY.value)), indicatorCard('整體出口貨值按年變動', data.exportYoY, signed(data.exportYoY.value)), indicatorCard('商品貿易差額（官方表列）', data.balance, `${data.balance.value < 0 ? '逆差' : data.balance.value > 0 ? '順差' : '平衡'} ${countFormat.format(Math.abs(data.balance.value))}`)].join('');
}

function showIndicatorError(key, error) {
  console.error(`${key} indicator failed`, error);
  const section = document.querySelector(`#${key}`);
  section.querySelectorAll('.loading').forEach(node => {
    node.outerHTML = '<p class="loading">此項數據暫時無法顯示，請使用本節的政府統計處原表連結。</p>';
  });
}

const indicatorRenderers = [['inflation', renderInflation], ['unemployment', renderUnemployment], ['earnings', renderEarnings], ['trade', renderTrade]];
if (document.querySelector('#latest-total')) {
renderLatest();
renderTotals();
renderAge();
const sexYear = document.querySelector('#sex-year');
sexYear.innerHTML = records.filter(row => row.sex).map(row => `<option value="${row.year}">${row.year}</option>`).join('');
sexYear.value = String(records.filter(row => row.sex).at(-1).year);
sexYear.addEventListener('change', () => renderSex(sexYear.value));
renderSex(sexYear.value);
getResidentRecords().then(renderResidents).catch(error => {
  console.error('Resident categories failed', error);
  document.querySelector('#residents-chart').textContent = '居民類別數據暫時無法顯示，請查看政府統計處人口公告。';
});
}
if (document.querySelector('#economy')) {
import('./economic-data.js?v=20261130-hk-refresh').then(({ economy }) => renderEconomy(economy)).catch(error => {
  console.error('GDP failed', error);
  document.querySelectorAll('#economy .loading').forEach(node => {
    node.outerHTML = '<p class="loading">本地生產總值數據暫時無法顯示，請使用本節的政府統計處原表連結。</p>';
  });
});
import('./indicator-data.js?v=20261130-hk-refresh').then(({ getIndicator }) => {
  for (const [key, render] of indicatorRenderers) {
    try { render(getIndicator(key)); } catch (error) { showIndicatorError(key, error); }
  }
}).catch(error => {
  for (const [key] of indicatorRenderers) showIndicatorError(key, error);
});
}


