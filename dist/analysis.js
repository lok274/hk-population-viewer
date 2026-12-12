import {comparableChange} from './metric-overview.js?v=20261211-phase3-format';
import {chartReader} from './chart-reader.js?v=20261212-labels';
import {getAnalysisReadings, readingFingerprint} from './analysis/readings.js?v=20261210-batch3-review';

const region = document.body.dataset.region;
const page = location.pathname.split('/').at(-1) || 'index.html';
const exactNumber = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 4});
const approximateNumber = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});
const themeOrder = ['population', 'economy', 'income', 'employment', 'affordability', 'industry', 'environment'];

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function officialLink(source) {
  const url = new URL(source.url);
  if (url.protocol !== 'https:') throw new Error('Analysis source must use HTTPS');
  const link = element('a', source.label + ' ↗');
  link.href = url.href;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  return link;
}

function latestObservation(series) {
  return [...series.observations].reverse().find(row => Number.isFinite(row.value));
}

function periodLabel(period) {
  if (/^\d{4}$/.test(period)) return `${period} 年`;
  const quarter = /^(\d{4})-Q([1-4])$/.exec(period);
  if (quarter) return `${quarter[1]} 年第 ${quarter[2]} 季`;
  const fiscal = /^(\d{4})-FY$/.exec(period);
  if (fiscal) return `${fiscal[1]} 財政年度`;
  const month = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(period);
  if (month) return `${month[1]} 年 ${Number(month[2])} 月`;
  const years = /^(\d{4})–(\d{4})$/.exec(period);
  if (years) return `${years[1]} 至 ${years[2]} 年`;
  if (/^\d{4}\/\d{2}$/.test(period)) return `${period} 年度`;
  const partial = /^(\d{4})-Q1–Q([23])$/.exec(period);
  if (partial) return `${partial[1]} 年首${partial[2] === '2' ? '兩' : '三'}季`;
  const rolling = /^(\d{4})-(\d{2})–(\d{4})-(\d{2})$/.exec(period);
  if (rolling) return `${rolling[1]} 年 ${Number(rolling[2])} 月至 ${rolling[3]} 年 ${Number(rolling[4])} 月`;
  return period;
}

function metricSentence(series) {
  const latest = latestObservation(series);
  if (!latest) return null;
  const rounded = region === 'world';
  const formatter = rounded ? approximateNumber : exactNumber;
  const displayed = `${rounded ? '約 ' : ''}${formatter.format(latest.value)}${series.unit === '%' ? '%' : ' ' + series.unit}`;
  const change = series.comparisonAllowed === false ? null
    : comparableChange(series.observations, series.unit, series.adjustment, latest.period, formatter);
  const status = {published: '已公布', estimate: '估計數字', preliminary: '初步數字', revised: '修訂數字'}[latest.status]
    || latest.status || '';
  const comparable = (rounded ? change?.replace(/(上升|下降) /, '$1約 ') : change)
    ?.replace(/較 (\d{4})-FY/, '較 $1 財政年度');
  return `${series.label}：${periodLabel(latest.period)}為${rounded ? '' : ' '}${displayed}${status ? `（${status}）` : ''}${comparable ? '；' + comparable : ''}。`;
}

function miniTrend(series) {
  const rows = series.observations;
  const valid = rows.filter(row => Number.isFinite(row.value));
  if (valid.length < 2) return null;
  const values = valid.map(row => row.value);
  const low = Math.min(...values), span = Math.max(...values) - low || 1;
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.classList.add('analysis-mini-trend');
  svg.setAttribute('viewBox', '0 0 260 82');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', `${series.label}：${valid[0].period} 至 ${valid.at(-1).period} 走勢；單位 ${series.unit}。`);
  const path = document.createElementNS(svg.namespaceURI, 'path');
  const points = [];
  let previous = null;
  const readings = rows.map((row, index) => {
    const x = 8 + index * 244 / Math.max(rows.length - 1, 1);
    const period = periodLabel(row.period);
    if (!Number.isFinite(row.value)) { previous = null; return {x, period, value: '缺數'}; }
    const y = 62 - (row.value - low) / span * 48;
    const broken = /\b[bd]\b|統計斷點|時間序列斷點/i.test(`${row.flag} ${row.status} ${row.note}`);
    const connected = previous && Number(row.period) - Number(previous.period) === 1 && !broken;
    points.push(`${connected ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`);
    previous = row;
    const amount = exactNumber.format(row.value);
    return {x, y, period, label: amount, value: amount + ' ' + series.unit};
  });
  path.setAttribute('d', points.join(' '));
  svg.append(path);
  for (const [x, text, anchor] of [[8, rows[0].period, 'start'], [252, rows.at(-1).period, 'end']]) {
    const label = document.createElementNS(svg.namespaceURI, 'text');
    label.setAttribute('x', x); label.setAttribute('y', '80');
    label.setAttribute('text-anchor', anchor); label.setAttribute('class', 'analysis-mini-trend-year');
    label.textContent = text; svg.append(label);
  }
  return chartReader(svg, readings);
}

function paragraph(label, content) {
  const p = element('p');
  p.append(element('strong', label + '：'), document.createTextNode(content));
  return p;
}

function renderAnalysis(theme, entry, readings, checkedAt) {
  const section = document.getElementById(entry.section);
  if (!section) return;
  const box = element('aside', undefined, 'analysis-card');
  box.dataset.analysisTheme = theme;
  box.setAttribute('aria-label', entry.title);
  box.append(element('h3', entry.title));
  /* 世界 WLD 速覽定位已在匯總區標題下統一說明，每張卡不再重複同一句。 */
  const quick = element('div', undefined, 'analysis-quick');
  /* 香港／全球解讀卡：可見只留一行短警告，數值句入「深入理解」，
     不在卡面重述同頁圖表已有的 exact value。 */
  const conciseCard = region === 'hk' || region === 'world';
  const metricSentences = [];
  for (const series of readings) {
    const sentence = metricSentence(series);
    if (sentence && conciseCard) metricSentences.push(sentence);
    else if (sentence) quick.append(element('p', sentence));
    if (region === 'world') {
      const trend = miniTrend(series);
      if (trend) quick.append(trend);
    }
  }
  quick.append(element('p', entry.takeaway));
  box.append(quick);
  if (readings.some(series => entry.basis?.[series.id] !== readingFingerprint(series))) {
    box.append(element('p', '資料觀測已更新；以下人工解讀待覆核。', 'analysis-review-warning'));
  }
  const details = element('details');
  details.append(element('summary', '深入理解'));
  const body = element('div', undefined, 'analysis-detail');
  if (metricSentences.length) body.append(paragraph('最新數字', metricSentences.join('')));
  body.append(
    paragraph('觀察', entry.observation),
    paragraph('背景與可能機制', entry.background),
    paragraph('對生活／決策的意義', entry.impact),
    paragraph('統計限制', entry.limitations),
    element('p', `人工解讀核對：${checkedAt} · 依據指標：${readings.map(series => series.label).join('、')}`, 'analysis-meta')
  );
  const sources = element('p', undefined, 'analysis-sources');
  sources.append(element('strong', '官方來源：'));
  for (const source of entry.sources) sources.append(officialLink(source));
  body.append(sources);
  details.append(body);
  box.append(details);
  const heading = section.querySelector(':scope > .section-heading, :scope > .panel-top-row, :scope > h2');
  const cards = [...section.querySelectorAll(':scope > .analysis-card'), box]
    .sort((a, b) => themeOrder.indexOf(a.dataset.analysisTheme) - themeOrder.indexOf(b.dataset.analysisTheme));
  if (heading) heading.after(...cards);
  else section.prepend(...cards);
}

try {
  const contentUrl = new URL(`./analysis/${region}.json`, import.meta.url);
  contentUrl.search = new URL(import.meta.url).search;
  const response = await fetch(contentUrl);
  if (!response.ok) throw new Error('Analysis content unavailable');
  const content = await response.json();
  for (const [theme, entry] of Object.entries(content.themes)) {
    if (entry.page !== page) continue;
    const mount = async () => {
      try {
        renderAnalysis(theme, entry, await getAnalysisReadings(region, theme), content.reviewedAt);
      } catch (error) {
        console.error(`Analysis unavailable: ${region}/${theme}`, error);
      }
    };
    const section = document.getElementById(entry.section);
    if (region === 'world' && section?.hidden) {
      const onTabChange = event => {
        if (event.detail?.tab !== 'aggregates') return;
        removeEventListener('world-tab-change', onTabChange);
        mount();
      };
      addEventListener('world-tab-change', onTabChange);
    } else mount();
  }
} catch (error) {
  console.error('Analysis content unavailable', error);
}
