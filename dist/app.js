import { records, getResidentRecords } from './population-data.js';
import { chartReader } from './chart-reader.js?v=20261212-labels';
import { shareChart } from './hk-share-chart.js?v=20261212-labels';

const countFormat = new Intl.NumberFormat('zh-Hant-HK', { maximumFractionDigits: 0 });
const numberFormat = new Intl.NumberFormat('zh-Hant-HK', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const persons = thousands => countFormat.format(Math.round(thousands * 1000));
const tenThousands = thousands => numberFormat.format(thousands / 10);
const share = (value, total) => numberFormat.format(value / total * 100);
const signed = value => `${value > 0 ? '+' : value < 0 ? '−' : ''}${numberFormat.format(Math.abs(value))}`;
const escapeHtml = value => String(value).replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
const sourceAnchor = source => `<a class="source-link" href="${escapeHtml(source.url)}" target="_blank" rel="noreferrer">${escapeHtml(source.title)} ↗</a>`;
const status = slice => `<span class="status-pill ${/暫定|臨時/.test(slice.status) ? 'provisional' : /修訂/.test(slice.status) ? 'revised' : ''}">${escapeHtml(slice.status)}</span>`;
const ageGroups = [['under15', '未滿 15 歲'], ['age15to34', '15–34 歲'], ['age35to64', '35–64 歲'], ['age65plus', '65 歲或以上']];
const sexes = [['female', '女性'], ['male', '男性']];
const residentTypes = [['usual', '常住居民'], ['mobile', '流動居民']];
const periodLabel = period => period.startMonth ? `${period.startYear && period.startYear !== period.year ? `${period.startYear} 年 ${period.startMonth} 月至 ${period.year} 年 ${period.endMonth} 月` : `${period.year} 年 ${period.startMonth}–${period.endMonth} 月`}` : period.quarter ? `${period.year} 年第 ${period.quarter} 季` : period.month ? `${period.year} 年 ${period.month} 月` : `${period.year} 年`;
const formattedValue = row => row.unit === '%' || row.unit.startsWith('指數') ? numberFormat.format(row.value) : countFormat.format(row.value);
function svg(title, width, height, content, readings) {
  const markup = `<svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="${escapeHtml(title)}">${content}</svg>`;
  return readings ? chartReader(markup, readings) : markup;
}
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
  const shown = records.slice(-8), first = shown[0], latest = shown.at(-1);
  const low = shown.reduce((best, row) => row.total.thousands < best.total.thousands ? row : best);
  const values = shown.map(row => row.total.thousands);
  const minimum = Math.floor((Math.min(...values) - 30) / 50) * 50;
  const maximum = Math.ceil((Math.max(...values) + 30) / 50) * 50;
  const x = year => 70 + (year - first.year) / (latest.year - first.year || 1) * 760;
  const y = value => 205 - (value - minimum) / (maximum - minimum) * 155;
  const runs = [];
  for (const row of shown) {
    if (!runs.length || row.year !== runs.at(-1).at(-1).year + 1) runs.push([]);
    runs.at(-1).push(row);
  }
  const area = runs.filter(run => run.length > 1).map(run => `<path class="total-area" d="M ${x(run[0].year)} 205 L ${run.map(row => `${x(row.year)} ${y(row.total.thousands)}`).join(' L ')} L ${x(run.at(-1).year)} 205 Z"/>`).join('');
  const lines = runs.filter(run => run.length > 1).map(run => `<polyline class="total-line" points="${run.map(row => `${x(row.year)},${y(row.total.thousands)}`).join(' ')}"/>`).join('');
  const marks = shown.map(row => `<circle class="total-point" cx="${x(row.year)}" cy="${y(row.total.thousands)}" r="5"/>`).join('');
  const readings = shown.map(row => ({
    x: x(row.year), y: y(row.total.thousands), period: row.year + ' 年中', label: persons(row.total.thousands) + ' 人',
    value: persons(row.total.thousands) + ' 人 · ' + row.total.status,
  }));
  const years = shown.map((row, index) => `<span class="${index % 2 ? 'alternate-year' : ''}">${row.year}</span>`).join('');
  const gapNote = runs.length > 1 ? '缺少年份沒有補值，折線已斷開。' : '';
  const delta = (latest.total.thousands / first.total.thousands - 1) * 100;
  const cards = [['最新', tenThousands(latest.total.thousands) + ' 萬', `${latest.year} 年中 · ${latest.total.status}`], ['低位', tenThousands(low.total.thousands) + ' 萬', `${low.year} 年中 · ${low.total.status}`], ['期間變幅', signed(delta) + '%', `${first.year} 至 ${latest.year} 年中`]].map(([label, value, period]) => `<div class="visual-kpi"><span>${label}</span><strong>${value}</strong><small>${period}</small></div>`).join('');
  document.querySelector('#total-title').textContent = '年中人口趨勢';
  document.querySelector('#total-chart').innerHTML = `<div class="visual-kpis">${cards}</div><div class="total-area-chart">${svg(`${first.year} 至 ${latest.year} 年中人口。低位 ${low.year} 年 ${persons(low.total.thousands)} 人；最新 ${latest.year} 年 ${persons(latest.total.thousands)} 人。縱軸由 ${persons(minimum)} 人開始。${gapNote}`, 900, 220, `<defs><linearGradient id="population-area" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--data-primary)" stop-opacity=".28"/><stop offset="1" stop-color="var(--data-primary)" stop-opacity=".02"/></linearGradient></defs><line class="total-baseline" x1="70" x2="830" y1="205" y2="205"/>${area}${lines}${marks}`, readings)}</div><div class="total-year-row" aria-hidden="true">${years}</div><p class="chart-explainer">縱軸由 ${persons(minimum)} 人開始。${gapNote}</p><div class="source-foot"><span>${latest.year} 年中 · ${latest.total.status}</span>${sourceAnchor(latest.total.source)}</div>${details(['年份', '年中人口（人）', '資料狀態', '統計項目', '官方來源'], records.map(row => [`${row.year} 年`, persons(row.total.thousands), escapeHtml(row.total.status), '全香港年中總人口', sourceAnchor(row.total.source)]))}`;
}

function renderAge() {
  const all = records.filter(row => row.age), latest = all.at(-1);
  const shares = ageGroups.map(([field]) => latest.age[field] / latest.total.thousands * 100);
  const counts = shares.map(Math.floor);
  let rest = 100 - counts.reduce((sum, n) => sum + n, 0);
  for (const index of shares.map((value, index) => ({index, fraction:value % 1})).sort((a,b) => b.fraction - a.fraction).map(item => item.index)) {
    if (rest-- <= 0) break;
    counts[index]++;
  }
  const cells = counts.flatMap((count, group) => Array.from({length:count}, () => `<span class="waffle-cell group-${group}"></span>`)).join('');
  let startCell = 0;
  const waffleValues = counts.map((count, group) => {
    if (!count) return '';
    const endCell = startCell + count;
    const row = Math.floor((startCell + endCell - 1) / 20);
    const first = Math.max(startCell, row * 10);
    const end = Math.min(endCell, row * 10 + 10);
    const column = (first + end) / 2 - row * 10;
    startCell = endCell;
    return `<strong class="waffle-value" aria-hidden="true" style="--waffle-x:${column * 10}%;top:${row * 10 + 5}%">${numberFormat.format(shares[group])}%</strong>`;
  }).join('');
  const labels = ageGroups.map(([field, label], index) => `<div class="age-legend-item"><i class="group-${index}"></i><span>${label}</span><strong>${numberFormat.format(shares[index])}%</strong></div>`).join('');
  const segments = shareChart(ageGroups.map(([field, label], index) => ({
    label, share: shares[index], color: 'group-' + index, detail: persons(latest.age[field]) + ' 人',
  })));
  const rows = all.flatMap(row => ageGroups.map(([field, label]) => [`${row.year} 年 · ${label}`, persons(row.age[field]), `${share(row.age[field], row.total.thousands)}%`, escapeHtml(row.age.status), `五歲組表列數字加總 ÷ ${row.year} 年總人口`, sourceAnchor(row.age.source)]));
  document.querySelector('#age-title').textContent = '年齡分布';
  document.querySelector('#age-chart').innerHTML = `<div class="chart-panel visual-age"><div class="age-visual-head"><strong>${latest.year} 年中</strong>${status(latest.age)}</div><div class="age-visual-layout"><div class="waffle" role="img" aria-label="${latest.year} 年四個年齡組人口佔比：${ageGroups.map(([,label],i) => `${label} ${numberFormat.format(shares[i])}%`).join('；')}">${cells}${waffleValues}</div><div class="age-legend">${labels}<p>每格約佔人口 1%</p></div></div>${segments}<div class="source-foot"><span>單位：人及百分比；五歲組相加可能有四捨五入差異。</span>${sourceAnchor(latest.age.source)}</div>${details(['年份／年齡組別', '人數（人）', '佔比', '資料狀態', '計算基準', '官方來源'], rows)}</div>`;
}

function renderSex(year) {
  const available = records.filter(row => row.sex);
  const row = available.find(record => record.year === Number(year)) || available.at(-1);
  const female = row.sex.female / row.total.thousands * 100, male = row.sex.male / row.total.thousands * 100;
  const ratio = record => Math.round(record.sex.male / record.sex.female * 1000);
  const shown = available.filter(record => record.year <= row.year).slice(-7);
  const ratios = shown.map(ratio), min = Math.min(...ratios) - 8, max = Math.max(...ratios) + 8;
  const x = index => 16 + index * 288 / Math.max(1, shown.length - 1);
  const y = value => 85 - (value - min) / (max - min) * 65;
  const readings = shown.map((record, i) => ({
    x: x(i), y: y(ratios[i]), period: record.year + ' 年中', value: '每千名女性對應 ' + countFormat.format(ratios[i]) + ' 名男性', label: countFormat.format(ratios[i]) + ' 人',
  }));
  const trend = shown.slice(1).map((record, index) => record.year === shown[index].year + 1 ? `<line x1="${x(index)}" y1="${y(ratios[index])}" x2="${x(index+1)}" y2="${y(ratios[index+1])}"/>` : '').join('');
  const icon = `<svg viewBox="0 0 16 30" aria-hidden="true"><circle cx="8" cy="4" r="3"/><path d="M 8 9 L 8 21 M 2 13 L 14 13 M 8 21 L 3 29 M 8 21 L 13 29" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>`;
  const femaleIcons = Math.round(female / 5);
  const segments = shareChart(sexes.map(([field, label]) => ({
    label, share: field === 'female' ? female : male, color: field, detail: persons(row.sex[field]) + ' 人',
  })));
  const people = Array.from({length:20}, (_, index) => `<span class="person-icon ${index < femaleIcons ? 'female' : 'male'}">${icon}</span>`).join('');
  const rows = available.flatMap(record => sexes.map(([field, label]) => [`${record.year} 年 · ${label}`, persons(record.sex[field]), `${share(record.sex[field], record.total.thousands)}%`, escapeHtml(record.sex.status), `人數 ÷ ${record.year} 年總人口`, sourceAnchor(record.sex.source)]));
  const ratioHistory = available.map(record => [`${record.year} 年中`, persons(record.sex.male), persons(record.sex.female), countFormat.format(ratio(record)), escapeHtml(record.sex.status), sourceAnchor(record.sex.source)]);
  document.querySelector('#sex-title').textContent = '性別分布';
  document.querySelector('#sex-chart').innerHTML = `<div class="sex-visual-layout"><div class="chart-panel"><div class="sex-visual-top"><strong>${row.year} 年中</strong>${status(row.sex)}</div><div class="people-row" aria-hidden="true">${people}</div><p class="people-note">每個圖示約佔 5%。</p>${segments}<div class="sex-big-values"><div class="female"><span>女性</span><strong>${numberFormat.format(female)}%</strong><small>${persons(row.sex.female)} 人</small></div><div class="male"><span>男性</span><strong>${numberFormat.format(male)}%</strong><small>${persons(row.sex.male)} 人</small></div></div><div class="source-foot"><span>單位：人及總人口佔比</span>${sourceAnchor(row.sex.source)}</div>${details(['年份／性別', '人數（人）', '佔比', '資料狀態', '計算基準', '官方來源'], rows)}</div><div class="chart-panel ratio-visual"><h3>每千名女性對應男性</h3><strong>${countFormat.format(ratio(row))} 人</strong>${svg(`${shown[0].year} 至 ${shown.at(-1).year} 年每千名女性對應男性的變化；最新 ${ratio(row)} 人。`, 320, 105, `<g>${trend}</g><circle cx="${x(shown.length-1)}" cy="${y(ratios.at(-1))}" r="5"/>`, readings)}<div class="ratio-years"><span>${shown[0].year}</span><span>${shown.at(-1).year}</span></div><p>男性 ÷ 女性 × 1,000；數字按整數顯示。</p>${details(['年份', '男性（人）', '女性（人）', '每千名女性對應男性', '資料狀態', '官方來源'], ratioHistory)}</div></div>`;
}

function renderResidents(available) {
  const latest = available.at(-1);
  const usual = latest.residents.usual / latest.residents.baseTotal * 100;
  const mobile = latest.residents.mobile / latest.residents.baseTotal * 100;
  const segments = shareChart(residentTypes.map(([field, label]) => ({
    label, share: field === 'usual' ? usual : mobile, color: field, detail: persons(latest.residents[field]) + ' 人',
  })));
  const rows = available.flatMap(row => residentTypes.map(([field, label]) => [`${row.year} 年 · ${label}`, persons(row.residents[field]), `${share(row.residents[field], row.residents.baseTotal)}%`, escapeHtml(row.residents.status), `人數 ÷ 同一公告的 ${row.year} 年總人口`, sourceAnchor(row.residents.source)]));
  document.querySelector('#residents-title').textContent = '居民類別';
  document.querySelector('#residents-chart').innerHTML = `<div class="chart-panel resident-visual"><div class="resident-visual-head"><strong>${latest.year} 年中</strong>${status(latest.residents)}</div>${segments}<div class="resident-values"><div><span>常住居民</span><strong>${numberFormat.format(usual)}%</strong><small>${persons(latest.residents.usual)} 人</small></div><div><span>流動居民</span><strong>${numberFormat.format(mobile)}%</strong><small>${persons(latest.residents.mobile)} 人</small></div></div><div class="source-foot"><span>${escapeHtml(latest.residents.releaseDate)} 公告 · 同公告總人口為分母</span>${sourceAnchor(latest.residents.source)}</div>${details(['年份／居民類別', '人數（人）', '佔比', '資料狀態', '計算基準', '官方來源'], rows)}</div>`;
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
  const bars = rows.map((row, index) => `<rect x="${x(index) - 20}" y="${y(row.value)}" width="40" height="${bottom - y(row.value)}" rx="5" fill="${index === rows.length - 1 ? color : '#c8dbe2'}"/><text class="value-label ${index === 0 || index === rows.length - 1 ? '' : 'mobile-secondary-label'}" x="${x(index)}" y="${y(row.value) - 11}" text-anchor="middle">${escapeHtml(valueLabel(row))}</text><text class="${index === 0 || index === rows.length - 1 ? '' : 'mobile-secondary-label'}" x="${x(index)}" y="241" text-anchor="middle">${row.period.year}</text>`).join('');
  const readings = rows.map((row, i) => ({
    x: x(i), y: y(row.value), period: periodLabel(row.period), value: valueLabel(row) + ' ' + row.unit,
  }));
  return `<div class="chart-scroll column-chart">${svg(periodTitle, width, height, grid + bars, readings)}</div>`;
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
  const readings = data.rolling.map((row, i) => ({
    x: x(i), y: y(row.value), period: periodLabel(row.period), value: numberFormat.format(row.value) + '% · ' + row.status,
  }));
  const points = data.rolling.map((row, index) => `<circle cx="${x(index)}" cy="${y(row.value)}" r="5" fill="#fff" stroke="#009b76" stroke-width="3"/><text class="value-label ${index === 0 || index === data.rolling.length - 1 ? '' : 'mobile-secondary-label'}" x="${x(index)}" y="${y(row.value) - 18}" text-anchor="middle">${numberFormat.format(row.value)}%</text><text class="${index === 0 || index === data.rolling.length - 1 ? '' : 'mobile-secondary-label'}" x="${x(index)}" y="229" text-anchor="middle">${row.period.year}/${row.period.endMonth}${row.status === '臨時數字' ? ' *' : ''}</text>`).join('');
  document.querySelector('#unemployment-chart').innerHTML = `<div class="panel-heading"><h3>三個月期間</h3><span>${numberFormat.format(data.rolling.at(-1).value)}% · ${status(data.rolling.at(-1))}</span></div><div class="chart-scroll unemployment-chart">${svg(`經季節性調整失業率，連續三個月期間，縱軸0至${maximum}%。`, width, 250, grid + line + points, readings)}</div><p class="series-note">標籤顯示該三個月期間的最後月份；* 表示臨時數字。相鄰期間重疊，連線只表示各三個月期間的變化。</p>${observationDetails(data.rolling.map(row => [periodLabel(row.period), row]))}`;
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
  const centre = i => 136 + i * 109;
  const flows = [['imports', '進口', '#009b76', -23], ['exports', '整體出口', '#efb54c', 4]];
  const readings = data.monthly.map((pair, i) => ({
    x: centre(i), period: periodLabel(pair.imports.period),
    value: flows.map(([key, label]) => label + ' ' + formattedValue(pair[key]) + ' ' + pair[key].unit),
    points: flows.map(([key, , , offset]) => ({
      x: centre(i) + offset + 10, y: y(pair[key].value), label: formattedValue(pair[key]),
    })),
  }));
  const grid = Array.from({ length: 5 }, (_, index) => maximum * index / 4).map(value => `<line class="gridline" x1="80" x2="964" y1="${y(value)}" y2="${y(value)}"/><text class="axis-label" x="66" y="${y(value) + 4}" text-anchor="end">${countFormat.format(value)}</text>`).join('');
  const bars = data.monthly.map((pair, index) => {
    const x = centre(index);
    return `${flows.map(([key, , color, offset]) => `<rect x="${x + offset}" y="${y(pair[key].value)}" width="20" height="${bottom - y(pair[key].value)}" rx="4" fill="${color}"/>`).join('')}<text class="${index === 0 || index === data.monthly.length - 1 ? '' : 'mobile-secondary-label'}" x="${x}" y="256" text-anchor="middle">${pair.imports.period.year}/${pair.imports.period.month}</text>`;
  }).join('');
  document.querySelector('#trade-chart').innerHTML = `<div class="panel-heading"><h3>每月貨值</h3><div class="chart-legend"><span><i class="legend-dot" style="--legend-color:#009b76"></i>進口</span><span><i class="legend-dot" style="--legend-color:#efb54c"></i>整體出口</span></div></div><div class="chart-scroll trade-chart">${svg(`每月進口及整體出口貨值，單位百萬港元，兩系列共用0至${maximum}的刻度。`, 1000, 278, grid + bars, readings)}</div><p class="series-note">單位 · 百萬港元。</p>${observationDetails(data.monthly.flatMap(pair => [['進口', pair.imports], ['整體出口', pair.exports]].map(([label, row]) => [`${periodLabel(row.period)} · ${label}`, row])))}`;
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


