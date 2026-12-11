import {worldEthnicity} from '../world-ethnicity-data.js?v=20261210-outcomes';
import {economyName} from './catalog.js?v=20261210-world-five';
import {loadWorldTopic} from './snapshots.js?v=20261210-outcomes';

const number = new Intl.NumberFormat('zh-Hant-HK');
const percent = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});

function groupRows(record) {
  return record.shares || record.groups.map(([name, count]) => [name, count / record.total * 100, count]);
}

function createSource(record) {
  const source = document.createElement('p');
  source.className = 'world-wdi-source';
  source.textContent = '來源：';
  const link = document.createElement('a');
  link.href = record.source;
  link.textContent = record.sourceLabel + ' ↗';
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  source.append(link);
  return source;
}

export function createEthnicityChart(code) {
  const record = worldEthnicity[code];
  if (!record) return null;
  const box = document.createElement('section');
  box.className = 'world-ethnicity-chart';
  const intro = document.createElement('p');
  intro.textContent = `${record.year} 年 · ${record.scope} · ${record.classification}`;
  const list = document.createElement('ol');
  list.className = 'world-ethnicity-bars';
  for (const [label, share, count] of groupRows(record)) {
    const row = document.createElement('li');
    const name = document.createElement('span');
    name.textContent = label;
    const amount = document.createElement('strong');
    amount.textContent = `${percent.format(share)}%`;
    const track = document.createElement('span');
    track.className = 'world-ethnicity-track';
    const fill = document.createElement('span');
    fill.style.inlineSize = `${Math.min(100, Math.max(0, share))}%`;
    track.append(fill);
    row.append(name, amount, track);
    if (count !== undefined) {
      const detail = document.createElement('small');
      detail.textContent = `${number.format(count)} 人`;
      row.append(detail);
    }
    list.append(row);
  }
  box.append(intro, list);
  if (record.total) {
    const total = document.createElement('p');
    total.textContent = `分類所用人口總數：${number.format(record.total)} 人。`;
    box.append(total);
  }
  box.append(createSource(record));
  return box;
}

export function ethnicityChapter(code) {
  return worldEthnicity[code]
    ? {id: 'ethnicity', label: '族裔與人口分類', render: () => createEthnicityChart(code)}
    : null;
}

export async function mountEthnicityCoverage(root) {
  const target = root.querySelector('#ethnicity-coverage');
  if (!target) return;
  const heading = document.createElement('h3');
  heading.textContent = '各地族裔資料覆蓋';
  const lead = document.createElement('p');
  const full = Object.entries(worldEthnicity).filter(([, value]) => value.total !== null);
  lead.textContent = `${Object.keys(worldEthnicity).length} 個經濟體有官方分類，${full.length} 個涵蓋全人口；新加坡只涵蓋居民。分類與年份各異，無法合成全球族裔比例。`;
  const links = document.createElement('ul');
  links.className = 'world-ethnicity-links';
  for (const [code, record] of Object.entries(worldEthnicity)) {
    const item = document.createElement('li');
    const link = document.createElement('a');
    link.href = `./world-economy-${code.toLowerCase()}.html#ethnicity`;
    link.textContent = `${economyName(code)} · ${record.year}`;
    item.append(link);
    links.append(item);
  }
  const details = document.createElement('details');
  details.className = 'world-ethnicity-details';
  const detailsSummary = document.createElement('summary');
  detailsSummary.textContent = '關於本洲數據（族裔資料覆蓋）';
  details.append(detailsSummary, heading, links);
  target.replaceChildren(lead, details);
  try {
    const snapshot = await loadWorldTopic('population');
    const data = snapshot.series.population.data;
    const world = data.WLD?.find(row => row[0] === '2025')?.[1];
    const covered = full.reduce((sum, [code]) => sum + (data[code]?.find(row => row[0] === '2025')?.[1] || 0), 0);
    if (!(world > 0) || !(covered > 0)) return;
    const coverage = document.createElement('p');
    coverage.className = 'world-ethnicity-coverage';
    coverage.textContent = `5 個全人口地區約佔 2025 年全球人口 ${percent.format(covered / world * 100)}%。這是地區覆蓋率，並非全球族裔比例。`;
    const method = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = '查看覆蓋率算法與官方來源';
    const explanation = document.createElement('p');
    explanation.textContent = `採同一年的世界銀行 WDI 人口：涵蓋地區 ${number.format(covered)} 人 ÷ 全球 ${number.format(world)} 人。族裔分類本身仍按各地不同年份。`;
    const source = document.createElement('a');
    source.href = 'https://data.worldbank.org/indicator/SP.POP.TOTL';
    source.textContent = '世界銀行 WDI 人口來源 ↗';
    method.append(summary, explanation, source);
    details.insertBefore(coverage, links);
    details.insertBefore(method, links);
  } catch (error) {
    console.error('World ethnicity coverage population unavailable', error);
  }
}
