import {comparableChange} from './metric-overview.js';
import {getAnalysisReadings, readingFingerprint} from './analysis/readings.js';

const region = document.body.dataset.region;
const page = location.pathname.split('/').at(-1) || 'index.html';
const number = new Intl.NumberFormat('zh-Hant-HK', {maximumSignificantDigits: 5});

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

function metricSentence(series) {
  const latest = latestObservation(series);
  if (!latest) return null;
  const displayed = `${number.format(latest.value)}${series.unit === '%' ? '%' : ' ' + series.unit}`;
  const change = comparableChange(series.observations, series.unit, series.adjustment, latest.period);
  return `${series.label}：${latest.period} 為 ${displayed}${change ? '；' + change : ''}。`;
}

function paragraph(label, content) {
  const p = element('p');
  p.append(element('strong', label + '：'), document.createTextNode(content));
  return p;
}

function renderAnalysis(entry, readings, checkedAt) {
  const section = document.getElementById(entry.section);
  if (!section) return;
  const box = element('aside', undefined, 'analysis-card');
  box.setAttribute('aria-label', entry.title);
  box.append(element('h3', entry.title));
  const quick = element('div', undefined, 'analysis-quick');
  for (const series of readings) {
    const sentence = metricSentence(series);
    if (sentence) quick.append(element('p', sentence));
  }
  quick.append(element('p', entry.takeaway));
  box.append(quick);
  if (readings.some(series => entry.basis?.[series.id] !== readingFingerprint(series))) {
    box.append(element('p', '資料觀測已更新；以下人工解讀待覆核。', 'analysis-review-warning'));
  }
  const details = element('details');
  details.append(element('summary', '深入理解'));
  const body = element('div', undefined, 'analysis-detail');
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
  if (heading) heading.after(box);
  else section.prepend(box);
}

try {
  const response = await fetch(new URL(`./analysis/${region}.json`, import.meta.url));
  if (!response.ok) throw new Error('Analysis content unavailable');
  const content = await response.json();
  for (const [theme, entry] of Object.entries(content.themes)) {
    if (entry.page !== page) continue;
    const mount = async () => {
      try {
        renderAnalysis(entry, await getAnalysisReadings(region, theme), content.reviewedAt);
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
