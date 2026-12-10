import {comparableChange} from './metric-overview.js?v=20261210-all-regions';

const countries = {
  AT:'奧地利', BE:'比利時', BG:'保加利亞', HR:'克羅地亞', CY:'塞浦路斯', CZ:'捷克', DK:'丹麥',
  EE:'愛沙尼亞', FI:'芬蘭', FR:'法國', DE:'德國', EL:'希臘', HU:'匈牙利', IE:'愛爾蘭', IT:'意大利',
  LV:'拉脫維亞', LT:'立陶宛', LU:'盧森堡', MT:'馬耳他', NL:'荷蘭', PL:'波蘭', PT:'葡萄牙',
  RO:'羅馬尼亞', SK:'斯洛伐克', SI:'斯洛文尼亞', ES:'西班牙', SE:'瑞典'
};
const topics = [
  ['population','人口'], ['economy','經濟'], ['prices','物價'], ['labour','就業及工資'],
  ['living','民生'], ['education','教育'], ['health','健康'], ['fiscal','公共財政'],
  ['industry','行業'], ['technology','科技'], ['society','社會'], ['environment','環境'], ['energy','能源']
];
const baseTopics = {population:'population',gdp:'economy',gdp_growth:'economy',unemployment:'labour',inflation:'prices',income:'living',poverty:'society',education:'education',life:'health',renewable:'energy'};
const country = document.body.dataset.country;
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const format = (value, flag='') => value == null ? '缺數' : value === 0 && flag.includes('n') ? '接近零' : new Intl.NumberFormat('zh-Hant-HK',{maximumFractionDigits:10}).format(value);
const flagLabels = {b:'序列中斷',c:'保密',d:'定義有差異',e:'估計',f:'預測',p:'暫定',n:'不顯著或接近零',u:'可靠性低',z:'不適用'};
const describe = row => {
  const flag = row[2] || '';
  const labels = [...flag].map(code => flagLabels[code] || `官方標記 ${code}`).join('、');
  return row[1] == null ? `缺數${flag ? `（${labels}；${flag}）` : ''}` : flag ? `${labels}（${flag}）` : '官方表列';
};
const timeIndex = (value, frequency) => frequency === 'M' ? Number(value.slice(0,4))*12 + Number(value.slice(5,7)) : frequency === 'Q' ? Number(value.slice(0,4))*4 + Number(value.slice(-1)) : Number(value);

const select = document.querySelector('#country-select');
for (const [code,name] of Object.entries(countries)) select.add(new Option(name,code));
select.value = country;
document.querySelector('#country-form').addEventListener('submit', event => {
  event.preventDefault();
  if (countries[select.value]) location.href = `./eu-country-${select.value.toLowerCase()}.html`;
});

function card(item) {
  const rows = item.data?.[country] || [];
  const valid = rows.filter(row => Number.isFinite(row[1]));
  const latest = valid.at(-1);
  const adjustment = item.filters?.s_adj === 'SA' ? 'seasonally-adjusted'
    : item.dataset === 'prc_hicp_minr' ? 'not-seasonally-adjusted' : 'unknown';
  const change = latest ? comparableChange(rows.map(([period, value, flag]) => ({period, value, flag})),
    item.unit, adjustment, latest[0]) : null;
  const values = valid.map(row => row[1]);
  const min = Math.min(...values,0), max = Math.max(...values,0), range = max-min || 1;
  let previous = null;
  const points = [];
  const path = rows.map(row => {
    const [period,value,flag=''] = row;
    if (!Number.isFinite(value)) { previous = null; return ''; }
    const index = timeIndex(period,item.frequency);
    const x = 8 + (index-timeIndex(rows[0][0],item.frequency))*284 / Math.max(timeIndex(rows.at(-1)[0],item.frequency)-timeIndex(rows[0][0],item.frequency),1);
    const y = 88-(value-min)*70/range;
    points.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="2.8" fill="var(--us-primary)"></circle>`);
    const broken = previous === null || index-previous > 1 || flag.includes('b');
    previous = index;
    return `${broken ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(' ');
  const table = [...rows].reverse().map(row => `<tr><th scope="row">${esc(row[0])}</th><td>${format(row[1],row[2] || '')}</td><td>${esc(describe(row))}</td></tr>`).join('');
  let sourceLink = '來源連結無法驗證';
  try {
    const source = new URL(item.source);
    if (source.protocol === 'https:' && source.hostname === 'ec.europa.eu') sourceLink = `<a href="${esc(source.href)}">Eurostat 官方資料 ↗</a>`;
  } catch { /* Retain the data table when a source URL is malformed. */ }
  const graph = rows.length ? `<svg class="state-chart" viewBox="0 0 300 100" role="img" aria-label="${esc(item.label)}走勢；完整數值及旗標見下方數據表"><path d="${path}"></path>${points.join('')}</svg><div class="state-range"><span>${esc(rows[0][0])}</span><span>${esc(rows.at(-1)[0])}</span></div>` : '';
  return `<article class="state-card"><h3>${esc(item.label)}</h3><p class="state-value">${latest ? format(latest[1],latest[2] || '') : '缺數'} <small>${esc(item.unit)}</small></p>${change ? `<p class="metric-change">${esc(change)}</p>` : ''}<p>${latest ? `最新可用：${esc(latest[0])} · ${esc(describe(latest))}` : '此國暫無可用數據'}</p>${graph}<details><summary>查看數據、口徑及來源</summary><p>${esc(item.description)}</p><div class="state-table" role="region" aria-label="${esc(item.label)}數據表" tabindex="0"><table><caption>${esc(item.label)}（${esc(item.unit)}）</caption><thead><tr><th scope="col">期間</th><th scope="col">數值</th><th scope="col">官方狀態</th></tr></thead><tbody>${table || '<tr><td colspan="3">沒有可用期間</td></tr>'}</tbody></table></div><p>${sourceLink} · 資料集更新：${esc(item.datasetUpdated || '未提供')}；結構版本：${esc(item.structureVersion || '未提供')}</p></details></article>`;
}

function render(detail, companies, members) {
  const merged = Object.values(members?.series || {}).map(item => ({...item,topic:baseTopics[item.id]}));
  const existing = new Set(merged.map(item => item.id));
  for (const item of Object.values(detail?.series || {})) {
    if (!existing.has(item.id)) merged.push(item);
  }
  const container = document.querySelector('#country-topics');
  const nav = document.querySelector('#country-chapters');
  for (const [id,label] of topics) {
    const items = merged.filter(item => item.topic === id);
    if (!items.length) continue;
    const anchor = document.createElement('a'); anchor.href = `#${id}`; anchor.textContent = label; nav.append(anchor);
    const section = document.createElement('section'); section.className = 'us-topic'; section.id = id;
    const heading = document.createElement('h2'); heading.textContent = label;
    section.append(heading);
    if (id === 'industry') {
      const note = document.createElement('p');
      note.textContent = '製造業是工業的子項，不可與工業合計相加。工資為僱員工資及薪金總額，並非每人平均工資。';
      section.append(note);
      const groups = [
        ['現價增加值', item => !/^industry-(growth|employment|wages)-/.test(item.id)],
        ['實質增加值增長', item => item.id.startsWith('industry-growth-')],
        ['就業人數', item => item.id.startsWith('industry-employment-')],
        ['僱員工資及薪金總額', item => item.id.startsWith('industry-wages-')]
      ];
      for (const [groupLabel,matches] of groups) {
        const group = items.filter(matches);
        if (!group.length) continue;
        const details = document.createElement('details'); details.className = 'state-card country-industry-group';
        const summary = document.createElement('summary'); summary.textContent = `${groupLabel}（${group.length} 項）`;
        const grid = document.createElement('div'); grid.className = 'state-grid';
        details.append(summary,grid);
        details.addEventListener('toggle', () => { if (details.open && !grid.hasChildNodes()) grid.innerHTML = group.map(card).join(''); });
        section.append(details);
      }
    } else {
      const grid = document.createElement('div'); grid.className = 'state-grid';
      grid.innerHTML = items.map(card).join(''); section.append(grid);
    }
    container.append(section);
  }
  const company = companies?.[country];
  if (company) {
    const anchor = document.createElement('a'); anchor.href = '#companies'; anchor.textContent = '企業案例'; nav.append(anchor);
    const section = document.createElement('section'); section.className = 'us-topic'; section.id = 'companies';
    const heading = document.createElement('h2'); heading.textContent = '企業案例'; section.append(heading);
    const note = document.createElement('p'); note.textContent = '公司數據按全球合併報表呈列，與國內行業統計範圍不同；企業年報現由人手核對及更新。'; section.append(note);
    const card = document.createElement('article'); card.className = 'state-card';
    const title = document.createElement('h3'); title.textContent = `${company.name} · ${company.sector}`; card.append(title);
    const value = document.createElement('p'); value.className = 'state-value'; value.textContent = `${format(company.value)} ${company.unit}`; card.append(value);
    const description = document.createElement('p'); description.textContent = `${company.year} 財政年度（截至 ${company.fiscalEnd}）· ${company.metric}。${company.scope}`; card.append(description);
    try {
      const url = new URL(company.source);
      if (url.protocol === 'https:') { const link = document.createElement('a'); link.href = url.href; link.textContent = '公司官方報告或業績公告 ↗'; card.append(link); }
    } catch { /* Keep the verified figures available if a source URL is malformed. */ }
    section.append(card); container.append(section);
  }
  document.querySelector('#snapshot-date').textContent = `成員國快照：${members?.checkedAt || '未能載入'}；細分資料快照：${detail?.checkedAt || '未能載入'}。各系列有自己的統計期間。`;
  nav.querySelectorAll('a[href^="#"]').forEach(link => {
    if (location.hash && link.getAttribute('href') === location.hash) link.setAttribute('aria-current', 'location');
  });
  const initialTopic = [...topics.map(([id]) => id), 'companies'].find(id => `#${id}` === location.hash);
  if (initialTopic) document.getElementById(initialTopic)?.scrollIntoView();
}

try {
  if (!countries[country]) throw new Error('Unknown country');
  let members;
  try { ({euMembersSnapshot:members} = await import('./eu-members-snapshot.js')); }
  catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  let detail;
  try { ({euCountryDetailSnapshot:detail} = await import('./eu-country-detail-snapshot.js')); }
  catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  let companies;
  try { ({euCountryCompanies:companies} = await import('./eu-country-companies.js')); }
  catch (error) { document.querySelector('#data-error').hidden = false; console.error(error); }
  render(detail, companies, members);
} catch (error) {
  document.querySelector('#data-error').hidden = false;
  console.error(error);
}
