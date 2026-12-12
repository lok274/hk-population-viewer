import {createSeriesCard} from '../world-economy-ui.js?v=20261212-reading-ui';
import {createYearReadings} from './development-chapters.js?v=20261212-reading-ui';

const scopes = {
  industry: {label: '行業', file: 'us-establishment-survival-industries.js'},
  state: {label: '州份', file: 'us-establishment-survival-states.js'}
};

export function createUsSurvivalBreakdown() {
  const details = document.createElement('details');
  details.id = 'us-survival-breakdown';
  details.className = 'world-topic-details';
  const summary = document.createElement('summary');
  summary.textContent = '營業場所存活率按行業及州份';
  const panel = document.createElement('div');
  panel.className = 'world-topic-panel';
  const intro = document.createElement('p');
  intro.textContent = '行業數據涵蓋全美的個別私營行業。州份數據涵蓋 50 州及華盛頓哥倫比亞特區各自的全部私營行業。每個年期對應自己的開業批次，缺數留空。';

  const filters = document.createElement('search');
  filters.className = 'sea-controls';
  filters.setAttribute('aria-label', '篩選營業場所存活率');
  const scopeLabel = document.createElement('label');
  scopeLabel.htmlFor = 'us-survival-scope';
  scopeLabel.textContent = '分類';
  const scopeSelect = document.createElement('select');
  scopeSelect.id = scopeLabel.htmlFor;
  scopeSelect.replaceChildren(new Option('按行業', 'industry'), new Option('按州份', 'state'));
  scopeLabel.append(scopeSelect);
  const groupLabel = document.createElement('label');
  groupLabel.htmlFor = 'us-survival-group';
  const groupCaption = document.createElement('span');
  groupCaption.textContent = scopes.industry.label;
  const groupSelect = document.createElement('select');
  groupSelect.id = groupLabel.htmlFor;
  groupSelect.disabled = true;
  groupLabel.append(groupCaption, groupSelect);
  const retry = document.createElement('button');
  retry.type = 'button';
  retry.textContent = '重試';
  retry.hidden = true;
  filters.append(scopeLabel, groupLabel, retry);

  const loading = document.createElement('p');
  loading.textContent = '載入存活率數據中…';
  loading.hidden = true;
  const status = document.createElement('p');
  status.setAttribute('role', 'status');
  const results = document.createElement('div');
  panel.append(intro, filters, loading, status, results);
  details.append(summary, panel);

  let started = false;
  let requestId = 0;
  let groups = [];
  let snapshotCheckedAt = null;
  const selectedGroups = new Map();
  const retries = new Map();

  function showGroup() {
    const group = groups.find(item => item.id === groupSelect.value);
    if (!group) return;
    selectedGroups.set(scopeSelect.value, group.id);
    const grid = document.createElement('div');
    grid.className = 'state-grid';
    const items = Array.isArray(group.series) ? group.series : [];
    const series = [];
    for (const item of items) {
      try {
        grid.append(createSeriesCard({...item, snapshotCheckedAt}, group.id, 'BLS'));
        series.push(item);
      } catch (error) {
        console.error(error);
      }
    }
    const readings = createYearReadings(series, group.id, group.label + '存活率');
    results.replaceChildren();
    if (readings) results.append(readings);
    results.append(grid);
    const period = Number.isInteger(group.latestObservation) ? ' · 原表觀察至 ' + group.latestObservation + ' 年 3 月' : '';
    status.textContent = group.label + period;
    if (!series.length) status.append(' · 暫未能顯示數據');
    else if (series.length < items.length) status.append(' · 部分指標暫未能顯示');
  }

  async function loadScope(retrying = false) {
    const id = ++requestId;
    const scope = scopeSelect.value;
    const {label, file} = scopes[scope];
    if (retrying) retries.set(scope, (retries.get(scope) ?? 0) + 1);
    const retryNumber = retries.get(scope);
    groupCaption.textContent = label;
    groupSelect.disabled = true;
    groupSelect.replaceChildren();
    results.replaceChildren();
    retry.hidden = true;
    status.textContent = '';
    loading.hidden = false;

    try {
      const revision = retryNumber ? '&retry=' + retryNumber : '';
      const {worldEconomyTopics: snapshot} = await import('../world-economy-data/' + file + '?v=20261203-us-bed-breakdown' + revision);
      if (id !== requestId) return;
      if (!Array.isArray(snapshot?.groups) || !snapshot.groups.length) throw new Error('No survival groups: ' + scope);
      snapshotCheckedAt = snapshot.checkedAt || null;
      groups = snapshot.groups;
      groupSelect.replaceChildren(...groups.map(group => new Option(group.label, group.id)));
      const previous = selectedGroups.get(scope);
      if (groups.some(group => group.id === previous)) groupSelect.value = previous;
      groupSelect.disabled = false;
      showGroup();
    } catch (error) {
      if (id !== requestId) return;
      status.textContent = '暫未能載入' + label + '存活率數據。可重試或切換分類。';
      retry.hidden = false;
      console.error(error);
    } finally {
      if (id === requestId) loading.hidden = true;
    }
  }

  details.addEventListener('toggle', () => {
    if (!details.open || started) return;
    started = true;
    loadScope();
  });
  scopeSelect.addEventListener('change', () => loadScope());
  groupSelect.addEventListener('change', showGroup);
  retry.addEventListener('click', () => {
    scopeSelect.focus({preventScroll: true});
    loadScope(true);
  });
  return details;
}
