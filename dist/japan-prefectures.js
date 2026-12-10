import snapshot from './japan-prefectures-snapshot.js';
import {unemploymentModel} from './japan-prefecture-unemployment.js';
import {comparableChange} from './metric-overview.js?v=20261210-all-regions';

const names = ['北海道','青森縣','岩手縣','宮城縣','秋田縣','山形縣','福島縣','茨城縣','栃木縣','群馬縣','埼玉縣','千葉縣','東京都','神奈川縣','新潟縣','富山縣','石川縣','福井縣','山梨縣','長野縣','岐阜縣','靜岡縣','愛知縣','三重縣','滋賀縣','京都府','大阪府','兵庫縣','奈良縣','和歌山縣','鳥取縣','島根縣','岡山縣','廣島縣','山口縣','德島縣','香川縣','愛媛縣','高知縣','福岡縣','佐賀縣','長崎縣','熊本縣','大分縣','宮崎縣','鹿兒島縣','沖繩縣'];
const dash = code => `https://dashboard.e-stat.go.jp/api/1.0/Json/getData?Lang=EN&IndicatorCode=${code}&RegionalRank=3`;
const cao = 'https://www.esri.cao.go.jp/jp/sna/data/data_list/kenmin/files/files_kenmin.html';
const metrics = {
  population: ['總人口','人','包括外國居民；每年 10 月 1 日。2020 和 2025 年為人口普查，其他為人口估計；基期不同，圖線在普查年之前斷開。',dash('0201010000000010000'),1],
  gdp: ['現價地區生產總值','百萬日圓','內閣府財政年度現價生產側 GDP，不是人均收入。',cao,1],
  income: ['人均縣民所得','千日圓','內閣府財政年度平均數，含企業所得，不等於住戶收入或工資中位數。',cao,1],
  employed: ['地區就業人數','人','內閣府財政年度工作地點口徑，包含重複就業，與人口普查的居住地就業人數不同。',cao,1],
  unemployment: ['人口普查失業率','%','人口普查中的失業者佔勞動人口比例；五年一次，並非勞動力調查每季模型估計。',dash('0301100000020020010'),5],
  unemploymentModel: ['季度失業率（地區估計）','%','未經季節調整；大部分地區使用時序回歸模型，北海道、東京、神奈川、愛知、大阪及沖繩使用比率估計。部分地區樣本較少，精度低於全國結果。與人口普查口徑不同，不直接相接。官方每年回溯修訂最近五年；自動擷取候選須經人工核對。',unemploymentModel.source,0.25],
  fertility: ['總生育率','每名女性子女數','按當年各年齡生育率計算的指標，不代表每名女性實際子女數。',dash('0203010010000020010'),1],
  physicians: ['醫療機構醫生密度','每 10 萬人','在醫療機構工作的醫生人數與人口比率，不能直接代表醫療服務質量。',dash('1505040000000110010'),2],
};
const esc = v => String(v).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const format = v => v === null || v === undefined ? '缺數' : new Intl.NumberFormat('zh-Hant-HK',{maximumFractionDigits:2}).format(v);
const status = (key, row) => row[1] === null ? '缺數' : key === 'unemploymentModel' ? '地區估計' : row[2] === '1' ? '暫定' : key === 'population' && Number(row[0]) % 5 === 0 ? '人口普查' : key === 'population' ? '人口估計' : '官方表列';
const labelPeriod = (key, year) => key === 'unemploymentModel' ? `${year.slice(0,4)} 年第 ${year.slice(-1)} 季` : ['gdp','income','employed'].includes(key) ? `${year} 財年` : `${year} 年`;
const timeValue = (key, period) => key === 'unemploymentModel' ? Number(period.slice(0,4)) + (Number(period.slice(-1)) - 1) / 4 : Number(period);
snapshot.series.unemploymentModel = Object.fromEntries(unemploymentModel.values.map((values, index) => [String(index + 1).padStart(2, '0'), values.map((value, i) => [unemploymentModel.periods[i], value, '0'])]));
const select = document.querySelector('#prefecture-select');
const metricSelect = document.querySelector('#metric-select');
names.forEach((name, index) => select.add(new Option(name, String(index + 1).padStart(2, '0'))));
Object.entries(metrics).forEach(([key, value]) => metricSelect.add(new Option(value[0], key)));
select.value = '13';
document.querySelector('#snapshot-date').textContent = `快照核對日期：${snapshot.checkedAt}；每項資料各有統計期間。`;

function chart(key, rows) {
  const [title, unit, description, source, interval] = metrics[key];
  const valid = rows.filter(row => row[1] !== null);
  const latest = valid.at(-1), values = valid.map(row => row[1]);
  const change = latest && !(key === 'population' && Number(latest[0]) % 5 === 0)
    ? comparableChange(rows.map(([period, value, flag]) => ({period, value, flag})), unit,
      key === 'unemploymentModel' ? 'not-seasonally-adjusted' : 'unknown', latest[0]) : null;
  const min = Math.min(...values), range = Math.max(...values) - min || 1;
  let previous = null;
  const points = [];
  const path = rows.map(([year, value]) => {
    if (value === null) { previous = null; return ''; }
    const x = 8 + (timeValue(key, year) - timeValue(key, rows[0][0])) * 284 / Math.max(timeValue(key, rows.at(-1)[0]) - timeValue(key, rows[0][0]),0.25);
    const y = 88 - (value - min) / range * 70;
    points.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.8" fill="var(--us-primary)"></circle>`);
    const breakLine = previous === null || timeValue(key, year) - previous > interval || (key === 'population' && Number(year) % 5 === 0);
    previous = timeValue(key, year);
    return `${breakLine ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(' ');
  const lines = [...rows].reverse().map(row => `<tr><th scope="row">${esc(labelPeriod(key,row[0]))}</th><td>${format(row[1])}</td><td>${esc(status(key,row))}</td></tr>`).join('');
  return `<article class="state-card"><h3>${esc(title)}</h3><p class="state-value">${latest ? format(latest[1]) : '缺數'} <small>${esc(unit)}</small></p>${change ? `<p class="metric-change">${esc(change)}</p>` : ''}<p>${latest ? esc(labelPeriod(key,latest[0])) + ' · ' + esc(status(key,latest)) : '沒有數據'}。${esc(description)}${key === 'unemploymentModel' ? ` 快照核對日期：${esc(unemploymentModel.checkedAt)}。` : ''}</p><svg class="state-chart" viewBox="0 0 300 100" role="img" aria-label="${esc(title)}走勢；詳細數據可在下方表格查看"><path d="${path}"></path>${points.join('')}</svg><div class="state-range"><span>${esc(labelPeriod(key,rows[0][0]))}</span><span>${esc(labelPeriod(key,rows.at(-1)[0]))}</span></div><details><summary>查看數據表和來源</summary><div class="state-table" role="region" aria-label="${esc(title)}數據表" tabindex="0"><table><caption>${esc(title)}（${esc(unit)}）</caption><thead><tr><th scope="col">期間</th><th scope="col">數值</th><th scope="col">狀態</th></tr></thead><tbody>${lines}</tbody></table></div><p><a href="${esc(source)}">官方數據及定義 ↗</a></p></details></article>`;
}

function renderPrefecture() {
  const code = select.value;
  document.querySelector('#prefecture-title').textContent = `${names[Number(code)-1]} · 各項走勢`;
  document.querySelector('#prefecture-charts').innerHTML = Object.keys(metrics).map(key => chart(key, snapshot.series[key][code])).join('');
}

function renderComparison() {
  const key = metricSelect.value, [name,unit,description,source] = metrics[key];
  const rows = snapshot.series[key];
  const year = Object.values(rows).flat().map(row => row[0]).sort().at(-1);
  const ordered = names.map((name,index) => ({name, row: rows[String(index+1).padStart(2,'0')].find(row => row[0] === year)})).sort((a,b) => (b.row?.[1] ?? -Infinity) - (a.row?.[1] ?? -Infinity));
  document.querySelector('#comparison-title').textContent = `${name} · ${labelPeriod(key,year)}`;
  document.querySelector('#comparison-description').textContent = `${description} 單位：${unit}。各地只比較同一期間，缺數留空。`;
  document.querySelector('#comparison-source').href = source;
  document.querySelector('#comparison-body').innerHTML = ordered.map(({name,row}) => `<tr><th scope="row">${esc(name)}</th><td>${format(row?.[1])}</td><td>${row ? esc(status(key,row)) : '缺數'}</td></tr>`).join('');
}
select.addEventListener('change', renderPrefecture);
metricSelect.addEventListener('change', renderComparison);
renderPrefecture();
renderComparison();
