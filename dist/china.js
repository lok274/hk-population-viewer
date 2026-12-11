import {chinaSnapshot} from './china-snapshot.js?v=20261201-insurance';
import {chinaPopulation} from './china-population-snapshot.js';
import {appendMetricChange} from './metric-overview.js?v=20261211-phase3-format';

const format = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 4});
const groupNames = {fiscal: '全國一般公共預算', 'fiscal-final': '一般公共預算主要支出決算', passengers: '全年各運輸方式客運量', age: '人口年齡組別', sex: '人口性別', residence: '城鄉人口', 'birth-death': '出生與死亡', 'gdp-industries': '三次產業增加值', trade: '貨物貿易', 'income-region': '城鄉居民人均可支配收入', students: '各教育階段在校生', schools: '小學及初中數目', teachers: '小學及初中專任教師', 'pupil-teacher': '小學及初中生師比', 'sample-education': '抽樣推算的部分人口文化程度', 'rd-activity': '按活動類型劃分的研發經費', 'rd-sector': '按執行主體劃分的研發經費', 'health-workers': '部分衛生技術人員', 'energy-share': '部分能源消費比例', 'pension-coverage': '基本養老保險參保', dibao: '最低生活保障人數', 'hospital-ownership': '公立及民營醫院', 'internet-access': '全國及農村互聯網普及率', 'power-capacity': '各類發電裝機容量'};
Object.assign(groupNames, {'insurance-coverage': '基本醫保參保', 'insurance-hospital-pay': '住院目錄內費用支付比例', 'insurance-hospital-cost': '平均每次住院費用', 'longterm-care': '長期護理保險參保及待遇', 'migrant-facilities': '進城農民工戶居住設施', 'dibao-standard': '城市與農村低保平均標準'});
function periodText(period) {
  if (/^\d{4}$/.test(period)) return `${period} 年`;
  if (/^\d{4}-Q[1-4]$/.test(period)) return `${period.slice(0, 4)} 年第 ${period.slice(-1)} 季`;
  if (/^\d{4}-\d{2}$/.test(period)) return `${period.slice(0, 4)} 年 ${Number(period.slice(5))} 月`;
  if (/^\d{4}-Q1–Q[23]$/.test(period)) return `${period.slice(0, 4)} 年首${period.endsWith('Q2') ? '兩' : '三'}季`;
  return period;
}
const node = (tag, text, className) => {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
};
const oneDecimal = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 1, maximumFractionDigits: 1});
const valueText = (item, exact = false) => {
  if (item.value === null) return '缺數';
  if (!exact && item.unit === '萬人' && Math.abs(item.value) >= 10000) return `${oneDecimal.format(item.value / 10000)} 億人`;
  if (!exact && item.unit.startsWith('億元') && Math.abs(item.value) >= 10000) return `${oneDecimal.format(item.value / 10000)} 兆${item.unit.slice(2)}`;
  return `${format.format(item.value)} ${item.unit}`;
};
function sourceLink(url) {
  const link = node('a', '官方來源 ↗');
  link.href = url;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  return link;
}
function table(title, rows) {
  const wrap = node('div', undefined, 'society-table-wrap');
  wrap.tabIndex = 0;
  wrap.setAttribute('role', 'region');
  wrap.setAttribute('aria-label', `${title}數據表，可橫向捲動`);
  const table = node('table');
  table.append(node('caption', `${title}數據表`));
  const thead = node('thead'), header = node('tr');
  for (const label of ['項目', '數值', '期間及狀態', '來源']) {
    const th = node('th', label); th.scope = 'col'; header.append(th);
  }
  thead.append(header);
  const tbody = node('tbody');
  for (const row of rows) {
    const tr = node('tr'), th = node('th', row.label);
    th.scope = 'row';
    const source = node('td'); source.append(sourceLink(row.sourceUrl));
    tr.append(th, node('td', valueText(row, true)), node('td', `${periodText(row.period)} · ${row.status} · 快照核對 ${row.checkedAt || chinaSnapshot.checkedAt}`), source);
    tbody.append(tr);
  }
  table.append(thead, tbody); wrap.append(table);
  return wrap;
}
function bars(rows, label) {
  const list = node('ul', undefined, 'society-bars');
  list.setAttribute('aria-label', label);
  const max = Math.max(0, ...rows.map(row => Number.isFinite(row.value) ? row.value : 0));
  for (const row of rows) {
    const item = node('li'), text = node('div', undefined, 'society-bar-label');
    text.append(node('span', row.label), node('strong', valueText(row)));
    const track = node('div', undefined, 'society-track');
    track.setAttribute('aria-hidden', 'true');
    const fill = node('div', undefined, 'society-fill');
    fill.style.setProperty('--width', `${max && row.value !== null ? Math.max(0, row.value) / max * 100 : 0}%`);
    track.append(fill); item.append(text, track); list.append(item);
  }
  return list;
}
function historyDetail(item) {
  const previous = chinaSnapshot.history?.[item.id];
  if (!Array.isArray(previous) || !previous.length) return null;
  const rows = [...previous, item].map(row => ({...row, label: row.period, unit: item.unit}));
  const title = `${item.label}歷年數據`;
  const details = node('details');
  details.append(node('summary', `查看${title}`));
  details.append(node('p', item.id === 'library-loans'
    ? '按各年官方公報原列數字展示；原表精度不同，不以四捨五入數字重算增長。歷史修訂須人工核對。'
    : '每年數字按該年官方公報原列；歷史修訂須人工核對。'));
  details.append(table(title, rows));
  return [bars(rows, title), details];
}
function dataCard(item) {
  const card = node('article', undefined, 'society-card');
  card.append(node('h3', item.label), node('p', valueText(item), 'society-stat'), node('p', `${periodText(item.period)} · ${item.status} · 快照核對 ${item.checkedAt || chinaSnapshot.checkedAt}`, 'china-metadata'));
  const historyRows = chinaSnapshot.history?.[item.id];
  if (Array.isArray(historyRows)) appendMetricChange(card, [...historyRows, item], item.unit, 'unknown', item.period);
  if (item.description) {
    const explanation = node('details');
    explanation.append(node('summary', '查看統計口徑'), node('p', item.description));
    card.append(explanation);
  }
  const source = node('p'); source.append(sourceLink(item.sourceUrl)); card.append(source);
  const history = historyDetail(item); if (history) card.append(...history);
  return card;
}
function groupCard(name, items) {
  const card = node('article', undefined, 'society-card');
  const status = items.every(item => item.status === items[0].status) ? items[0].status : '狀態見數據表';
  card.append(node('h3', name), node('p', `${periodText(items[0].period)} · ${status} · ${items[0].unit}；各項快照核對見數據表。橫條由零開始，最長一條代表圖中最大數值。`));
  card.append(bars(items, name));
  const details = node('details'); details.append(node('summary', '查看數據、口徑及來源'));
  for (const item of items) if (item.description) details.append(node('p', `${item.label}：${item.description}`, 'china-metadata'));
  details.append(table(name, items)); card.append(details);
  const rail = items.find(item => item.id === 'rail-passengers');
  if (rail) { const history = historyDetail(rail); if (history) card.append(...history); }
  return card;
}
try {
  if (!chinaSnapshot || !Array.isArray(chinaPopulation.population) || !Array.isArray(chinaSnapshot.topics)) throw new Error('Invalid snapshot');
  document.querySelector('#snapshot-meta').textContent = '各項數據分別列出統計期間、狀態和快照核對；部分資料仍需人工更新。';
  const population = chinaPopulation.population.map(item => ({...item, label: item.period, unit: '萬人', checkedAt: chinaPopulation.checkedAt}));
  if (!population.length) throw new Error('Missing population');
  const chart = node('article', undefined, 'society-card population-chart');
  chart.append(node('h3', '年末人口走勢'));
  chart.append(bars(population, '年末人口走勢'));
  const details = node('details'); details.append(node('summary', '查看年末人口數據表及口徑'), node('p', chinaSnapshot.populationNote), node('p', `人口快照核對 ${chinaPopulation.checkedAt}；有更新時先建立待審 PR。橫條由零開始；歷史數字依官方表列版本，可能修訂。`), table('年末人口', population)); chart.append(details);

  const headlineBox = document.querySelector('#china-headlines');
  const headlineItems = [{label:'年末人口', value:population.at(-1).value, unit:'萬人', period:population.at(-1).period, href:'#population'}];
  for (const [topicId, href] of [['economy','#economy'],['living','#livelihood'],['education','#education']]) {
    const item = chinaSnapshot.topics.find(topic => topic.id === topicId)?.series.find(row => !row.group);
    if (item) headlineItems.push({...item, href});
  }
  for (const item of headlineItems) {
    const card = node('a', undefined, 'us-headline'); card.href = item.href;
    card.append(node('span', item.label), node('strong', valueText(item)), node('small', periodText(item.period)));
    headlineBox.append(card);
  }
  document.querySelector('#population-chart').append(chart);
  for (const topic of chinaSnapshot.topics) {
    const container = document.querySelector(`[data-topic="${topic.id}"]`);
    if (!container || !Array.isArray(topic.series)) continue;
    const seen = new Set();
    for (const item of topic.series) {
      if (item.group && !seen.has(item.group)) {
        const group = topic.series.filter(row => row.group === item.group);
        if (group.length > 1 && group.every(row => row.unit === item.unit && row.period === item.period && (row.value === null || row.value >= 0))) {
          container.append(groupCard(groupNames[item.group] || item.group, group)); seen.add(item.group); continue;
        }
      }
      if (!seen.has(item.group)) container.append(dataCard(item));
    }
  }
} catch (error) {
  document.querySelector('#snapshot-meta').textContent = '數據快照未能載入。';
  document.querySelector('#data-error').hidden = false;
  console.error('China snapshot unavailable', error);
}
