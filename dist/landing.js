import {compareEconomies, continentName, economies, economyHref, economyName} from './world/catalog.js?v=20261211-phase3-format';
import {formatComparisonNumber, formatHeadlineNumber, sourceLinkText} from './world/indicators.js?v=20261212-reading-ui';
import {observationNote} from './world-economy-ui.js?v=20261212-reading-ui';

const countries = new Map(economies.map(country => [country.code, country]));
const map = document.querySelector('[data-world-map]');
const mapReading = document.querySelector('[data-map-reading]');
const mapScreenreaderStatus = document.querySelector('[data-map-screenreader-status]');
const legend = document.querySelector('[data-map-data-legend]');
const preview = document.querySelector('[data-region-preview]');
const title = document.querySelector('#preview-title');
const description = document.querySelector('#preview-description');
const metrics = document.querySelector('#preview-metrics');
const sources = document.querySelector('#preview-sources');
const enter = document.querySelector('#preview-enter');
const search = document.querySelector('#economy-preview-search');
const searchStatus = document.querySelector('[data-economy-search-status]');
const actions = document.querySelector('[data-economy-actions]');
const actionsLabel = document.querySelector('[data-economy-actions-label]');
const comparisonPanel = document.querySelector('#comparison');
const headline = document.querySelector('[data-world-headline-reading]');
const headlineLabel = document.querySelector('[data-world-headline-label]');
const headlineValue = document.querySelector('[data-world-headline-value]');
const headlineSource = document.querySelector('[data-world-headline-source]');

let comparison = {state: 'loading', message: '正在載入同年比較數據…'};
let selected = null;
let globe;

function readingFor(code) {
  if (comparison.state !== 'ready') return comparison.message;
  if (!comparison.rows.has(code)) return '篩選範圍外';
  const value = comparison.rows.get(code)?.[1];
  return Number.isFinite(value) ? formatHeadlineNumber(value, comparison.item.unit) : '缺數';
}

function showSummary() {
  const {state, item, year, continent, coverage, provider, sourceUrl} = comparison;
  const ready = state === 'ready';
  const name = selected ? economyName(selected.code) : '';
  const scope = continent && continent !== 'all' ? continentName(continent) : '全球';
  const worldRow = item?.data?.WLD?.find(row => row[0] === year);
  const showWorldReading = ready && !selected && continent === 'all' && provider === 'WDI' && Number.isFinite(worldRow?.[1]);
  headline.hidden = !ready;
  if (ready) {
    headline.dataset.readingKind = selected ? 'selected' : showWorldReading ? 'aggregate' : 'coverage';
    headlineLabel.textContent = selected
      ? [name, item.label, year && year + ' 年'].filter(Boolean).join(' · ')
      : showWorldReading
        ? ['世界銀行世界匯總', item.label, year + ' 年'].join(' · ')
        : ['本站快照統計', scope, item.label, year && year + ' 年', '有值經濟體'].filter(Boolean).join(' · ');
    headlineValue.textContent = selected ? readingFor(selected.code) : showWorldReading ? formatHeadlineNumber(worldRow[1], item.unit) : coverage;
    headlineSource.textContent = showWorldReading ? '官方來源 ↗' : '指標來源 ↗';
    headlineSource.hidden = !sourceUrl;
    if (sourceUrl) headlineSource.href = sourceUrl;
    else headlineSource.removeAttribute('href');
  }
  mapReading.hidden = !selected || map.hidden;
  mapReading.textContent = selected
    ? [name, year && year + ' 年', item?.label, readingFor(selected.code)].filter(Boolean).join(' · ')
    : '';
  const announcement = selected && ready
    ? `已選取${name}。${year} 年${item.label}：${readingFor(selected.code)}。可在摘要查看來源或進入完整數據。`
    : selected ? `已選取${name}；比較資料正在載入。` : '';
  if (mapScreenreaderStatus.textContent !== announcement) mapScreenreaderStatus.textContent = announcement;
  title.textContent = name || item?.label || '全球同年比較';
  description.textContent = [name && item?.label, year && year + ' 年', scope].filter(Boolean).join(' · ');

  metrics.replaceChildren();
  if (ready) {
    const figure = document.createElement('strong');
    figure.className = 'preview-reading';
    figure.textContent = selected ? readingFor(selected.code) : coverage;
    metrics.append(figure);
    if (selected) {
      const row = comparison.rows.get(selected.code);
      if (Number.isFinite(row?.[1])) figure.title = formatComparisonNumber(row[1], item.unit) + ' ' + item.unit;
      const note = observationNote(item, row);
      if (note && note !== '—') {
        const footnote = document.createElement('small');
        footnote.textContent = note;
        metrics.append(footnote);
      }
    }
  } else metrics.textContent = comparison.message;

  sources.replaceChildren();
  sources.hidden = !ready;
  if (ready && sourceUrl) {
    const link = document.createElement('a');
    link.href = sourceUrl;
    link.textContent = sourceLinkText(provider);
    sources.append(link);
  } else if (ready) sources.textContent = provider;
  enter.hidden = !selected;
  if (selected) {
    enter.href = economyHref(selected.code);
    enter.textContent = '查看' + name + '完整數據 →';
  } else enter.removeAttribute('href');
}

function updateSelection() {
  actions.hidden = !selected;
  if (selected) {
    actionsLabel.textContent = '已選：' + economyName(selected.code) + '（' + selected.code + '）';
    preview.dataset.selectedEconomy = selected.code;
  } else {
    actionsLabel.textContent = '';
    delete preview.dataset.selectedEconomy;
  }
  for (const group of map.querySelectorAll('g[data-map-economy]')) {
    const active = group.dataset.mapEconomy === selected?.code;
    group.classList.toggle('is-selected', active);
    group.setAttribute('aria-pressed', String(active));
  }
  showSummary();
}

function updateColors() {
  const ready = comparison.state === 'ready';
  for (const group of map.querySelectorAll('g[data-map-economy]')) {
    const code = group.dataset.mapEconomy;
    const level = ready && comparison.levels.get(code);
    if (level) {
      group.dataset.mapLevel = String(level);
      delete group.dataset.mapStatus;
    } else {
      delete group.dataset.mapLevel;
      group.dataset.mapStatus = ready ? (comparison.rows.has(code) ? 'missing' : 'outside') : comparison.state;
    }
    const label = [economyName(code), comparison.item?.label, comparison.year && comparison.year + ' 年', readingFor(code)].filter(Boolean).join(' · ');
    group.querySelector('title').textContent = label;
    group.setAttribute('aria-label', '選取' + label);
  }
}

function updateLegend() {
  const ready = comparison.state === 'ready';
  legend.hidden = !ready;
  legend.replaceChildren();
  if (!ready) return;
  const heading = document.createElement('strong');
  heading.className = 'legend-heading';
  heading.textContent = '地圖色階';
  legend.append(heading);
  if (comparison.item.unit) {
    const unit = document.createElement('span');
    unit.className = 'legend-unit';
    unit.textContent = '單位 · ' + comparison.item.unit;
    legend.append(unit);
  }
  const entries = [...comparison.legend, {level: 'missing', label: '缺數'}];
  if (comparison.continent !== 'all') entries.push({level: 'outside', label: '篩選範圍外'});
  for (const {level, label} of entries) {
    const item = document.createElement('span');
    item.className = 'legend-item';
    const swatch = document.createElement('i');
    swatch.className = 'lvl-' + level;
    swatch.setAttribute('aria-hidden', 'true');
    item.append(swatch, label);
    legend.append(item);
  }
}

window.addEventListener('world-comparison-change', event => {
  comparison = event.detail;
  updateColors();
  updateLegend();
  showSummary();
});

function selectEconomy(code, center = false, focusPreview = false) {
  const country = countries.get(code);
  if (!country) return;
  selected = country;
  search.value = economyName(code) + '（' + code + '）';
  searchStatus.textContent = '';
  if (focusPreview) focusComparisonSection(preview);
  else if (comparisonPanel.hidden) location.hash = '#comparison';
  if (center) globe?.centerEconomy(code);
  updateSelection();
}

window.addEventListener('world-preview-economy', event => selectEconomy(event.detail?.code, true, true));

const options = document.querySelector('#economy-preview-options');
for (const country of [...economies].sort(compareEconomies)) {
  options.append(new Option(country.name, economyName(country.code) + '（' + country.code + '）'));
}

function selectSearchResult() {
  const query = search.value.trim().toLocaleLowerCase();
  if (!query) return;
  const matches = economies.filter(country => {
    const name = economyName(country.code);
    return [name + '（' + country.code + '）', name, country.name, country.code, country.iso2]
      .some(value => value?.toLocaleLowerCase() === query);
  });
  if (matches.length === 1) selectEconomy(matches[0].code, true);
  else searchStatus.textContent = '請從建議中選擇經濟體，或輸入完整名稱或代碼。';
}
search.addEventListener('change', selectSearchResult);
search.addEventListener('keydown', event => {
  if (event.key !== 'Enter') return;
  event.preventDefault();
  selectSearchResult();
});
search.addEventListener('input', () => {
  searchStatus.textContent = '';
  if (search.value === '' && selected) {
    selected = null;
    updateSelection();
  }
});

function focusComparisonSection(target) {
  const focus = () => {
    target.scrollIntoView({block: 'start'});
    target.focus({preventScroll: true});
  };
  if (location.hash === '#comparison') focus();
  else {
    window.addEventListener('hashchange', () => requestAnimationFrame(focus), {once: true});
    location.hash = '#comparison';
  }
}

actions.addEventListener('click', event => {
  if (!selected) return;
  const action = event.target.closest('[data-economy-action]')?.dataset.economyAction;
  const detail = {code: selected.code};
  if (action === 'preview') focusComparisonSection(preview);
  else if (action === 'compare') {
    window.dispatchEvent(new CustomEvent('economy-add-compare', {detail}));
    focusComparisonSection(document.querySelector('#comparison-selected'));
  } else if (action === 'directory') {
    window.dispatchEvent(new CustomEvent('economy-show-directory', {detail}));
    if (location.hash !== '#countries') location.hash = '#countries';
    else document.querySelector('#countries').scrollIntoView({block: 'start'});
  }
});
document.querySelectorAll('[data-goto-economy-search]').forEach(button => {
  button.addEventListener('click', () => {
    search.scrollIntoView({block: 'center'});
    search.focus();
    search.select();
  });
});

map.addEventListener('click', event => {
  const group = event.target.closest('g[data-map-economy]');
  if (group && event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) selectEconomy(group.dataset.mapEconomy);
});
map.addEventListener('keydown', event => {
  if (event.key !== 'Enter' && event.key !== ' ') return;
  const group = event.target.closest('g[data-map-economy]');
  if (!group) return;
  event.preventDefault();
  selectEconomy(group.dataset.mapEconomy);
});

async function initializeGlobe() {
  const status = document.querySelector('.map-status[data-map-status]');
  try {
    const {enableGlobe} = await import('./home-globe.js?v=20261212-reading-ui');
    globe = enableGlobe(map);
    if (selected) globe.centerEconomy(selected.code);
    updateColors();
    updateSelection();
  } catch (error) {
    map.hidden = true;
    status.hidden = false;
    status.textContent = '地球暫時未能載入，可使用搜尋及比較表。';
    console.warn('Globe unavailable', error);
  }
}

if (map.querySelector('svg')) initializeGlobe();
else map.addEventListener('map-ready', initializeGlobe, {once: true});
updateSelection();
window.dispatchEvent(new Event('world-comparison-request'));
