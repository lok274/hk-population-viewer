import {euMembersSnapshot as snapshot} from './eu-members-snapshot.js';

const countries = {
  AT:'奧地利', BE:'比利時', BG:'保加利亞', HR:'克羅地亞', CY:'塞浦路斯', CZ:'捷克', DK:'丹麥',
  EE:'愛沙尼亞', FI:'芬蘭', FR:'法國', DE:'德國', EL:'希臘', HU:'匈牙利', IE:'愛爾蘭', IT:'意大利',
  LV:'拉脫維亞', LT:'立陶宛', LU:'盧森堡', MT:'馬耳他', NL:'荷蘭', PL:'波蘭', PT:'葡萄牙',
  RO:'羅馬尼亞', SK:'斯洛伐克', SI:'斯洛文尼亞', ES:'西班牙', SE:'瑞典'
};
const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const format = (value, flag='') => value == null ? '缺數' : value === 0 && flag.includes('n') ? '接近零' : new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits:4}).format(value);
const flags = {b:'序列中斷',c:'保密',d:'定義有差異',e:'估計',f:'預測',p:'暫定',n:'不顯著',u:'可靠性低',z:'不適用'};
const describe = row => {
  const status = row[1] === 0 && row[2].includes('n') ? '數值大於零但小於顯示精度一半' : row[2] ? [...row[2]].map(flag => flags[flag] || `官方標記 ${flag}`).join('、') : '官方表列';
  return row[1] == null ? `缺數${row[2] ? `（${status}）` : ''}` : status;
};
const timeIndex = (value, frequency) => frequency === 'M' ? Number(value.slice(0,4))*12 + Number(value.slice(5,7)) : Number(value);
const select = document.querySelector('#member-select');
const metricSelect = document.querySelector('#metric-select');
const periodSelect = document.querySelector('#period-select');
const metrics = Object.values(snapshot.series);
for (const [code,name] of Object.entries(countries)) select.add(new Option(name, code));
for (const item of metrics) metricSelect.add(new Option(item.label,item.id));
select.value = 'DE';
document.querySelector('#snapshot-date').textContent = `快照核對日期：${snapshot.checkedAt}；各系列的最新期間可能不同。`;

function chart(item, country) {
  const rows = item.data[country], valid = rows.filter(row => row[1] != null);
  const values = valid.map(row => row[1]);
  const min = Math.min(...values, 0), max = Math.max(...values, 0), range = max - min || 1;
  let previous = null;
  const points = [];
  const path = rows.map(row => {
    const [period,value,flag] = row;
    if (value == null) { previous = null; return ''; }
    const x = 8 + (timeIndex(period,item.frequency) - timeIndex(rows[0][0],item.frequency)) * 284 /
      Math.max(timeIndex(rows.at(-1)[0],item.frequency) - timeIndex(rows[0][0],item.frequency), 1);
    const y = 88 - (value - min) * 70 / range;
    points.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.8" fill="var(--us-primary)"></circle>`);
    const index = timeIndex(period,item.frequency);
    const broken = previous == null || index - previous > 1 || flag.includes('b');
    previous = index;
    return `${broken ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(' ');
  const latest = valid.at(-1);
  const table = [...rows].reverse().map(row => `<tr><th scope="row">${esc(row[0])}</th><td>${format(row[1],row[2])}</td><td>${esc(describe(row))}${row[2] ? `（${esc(row[2])}）` : ''}</td></tr>`).join('');
  return `<article class="state-card"><h3>${esc(item.label)}</h3><p class="state-value">${latest ? format(latest[1],latest[2]) : '缺數'} <small>${esc(item.unit)}</small></p><p>${latest ? `${esc(latest[0])} · ${esc(describe(latest))}` : '沒有可用數據'}。${esc(item.description)}</p><svg class="state-chart" viewBox="0 0 300 100" role="img" aria-label="${esc(item.label)}走勢；完整數值在下方表格"><path d="${path}"></path>${points.join('')}</svg><div class="state-range"><span>${esc(rows[0][0])}</span><span>${esc(rows.at(-1)[0])}</span></div><details><summary>查看數據表和來源</summary><div class="state-table" role="region" aria-label="${esc(item.label)}數據表" tabindex="0"><table><caption>${esc(item.label)}（${esc(item.unit)}）</caption><thead><tr><th scope="col">期間</th><th scope="col">數值</th><th scope="col">狀態</th></tr></thead><tbody>${table}</tbody></table></div><p><a href="${esc(item.source)}">Eurostat 官方資料 ↗</a> · 資料集更新：${esc(item.datasetUpdated)}；結構版本 ${esc(item.structureVersion)}</p></details></article>`;
}
function renderMember() {
  const country = select.value;
  const detailLink = document.querySelector('#country-detail-link');
  detailLink.href = `./eu-country-${country.toLowerCase()}.html`;
  detailLink.textContent = `查看${countries[country]}詳細資料頁`;
  detailLink.hidden = false;
  document.querySelector('#member-title').textContent = `${countries[country]} · 各項走勢`;
  document.querySelector('#member-charts').innerHTML = metrics.map(item => chart(item,country)).join('');
}
function updatePeriods() {
  const item = snapshot.series[metricSelect.value];
  const periods = [...new Set(Object.values(item.data).flat().map(row => row[0]))].sort().reverse();
  periodSelect.replaceChildren(...periods.map(period => new Option(period, period)));
  const coverage = period => Object.values(item.data).filter(rows => rows.some(row => row[0] === period && row[1] != null)).length;
  periodSelect.value = periods.reduce((best, period) => coverage(period) > coverage(best) ? period : best, periods[0]);
  renderComparison();
}
function renderComparison() {
  const item = snapshot.series[metricSelect.value];
  const latest = periodSelect.value;
  document.querySelector('#comparison-title').textContent = `${item.label} · ${latest}`;
  const available = Object.values(item.data).filter(rows => rows.some(row => row[0] === latest && row[1] != null)).length;
  document.querySelector('#comparison-description').textContent = `${item.description} 單位：${item.unit}。此期間有 ${available} 國提供數值；只比較同一期間，缺數不以其他期間替代，可選擇較早期間。`;
  document.querySelector('#comparison-source').href = item.source;
  const rows = Object.entries(countries).map(([code,name]) => ({name,row:item.data[code].find(row => row[0]===latest)}));
  rows.sort((a,b) => (b.row?.[1] ?? -Infinity) - (a.row?.[1] ?? -Infinity));
  document.querySelector('#comparison-body').innerHTML = rows.map(({name,row}) => `<tr><th scope="row">${esc(name)}</th><td>${format(row?.[1],row?.[2])}</td><td>${row ? esc(describe(row)) : '缺數'}${row?.[2] ? `（${esc(row[2])}）` : ''}</td></tr>`).join('');
}
select.addEventListener('change',renderMember);
metricSelect.addEventListener('change',updatePeriods);
periodSelect.addEventListener('change',renderComparison);
renderMember();
updatePeriods();
