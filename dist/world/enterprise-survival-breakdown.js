import {coveredEconomies} from '../world-economy-data/europe-enterprise-survival-coverage.js?v=20261203-other-survival';
import {oecdIndustrySurvivalEconomies} from '../world-economy-data/oecd-industry-survival-coverage.js?v=20261203-other-survival';
import {createSeriesCard} from '../world-economy-ui.js?v=20261212-reading-ui';
import {createYearReadings} from './development-chapters.js?v=20261212-reading-ui';

const sources = {
  GBR: {
    provider: 'ONS',
    description: '英國統計局追蹤有 VAT 或 PAYE 登記的企業。按行業及地區分開公布成立批次的一至五年存活率；表格年份為存活觀察年。同一觀察年的不同年期屬不同成立批次，未到觀察期的數字留空。',
    scopes: {
      industry: 'uk-enterprise-survival-industries.js',
      region: 'uk-enterprise-survival-regions.js'
    }
  },
  AUS: {
    provider: 'ABS',
    description: '澳洲統計局按企業登記資料追蹤進入統計範圍後仍營運的業務；「進入」包括新設及重新活躍。行業與州／領地數據分開公布，批次按財政年度計。同一觀察年的不同年期屬不同進入批次，只顯示已公布的數值。',
    scopes: {
      industry: 'australia-enterprise-survival-industries.js',
      region: 'australia-enterprise-survival-states.js'
    }
  },
  NZL: {
    provider: 'Stats NZ',
    description: '紐西蘭統計局按官方認定的企業出生年追蹤其後各年仍在統計範圍內的比例，並按 ANZSIC06 行業分開公布。表格保留每批企業的出生年和實際觀察年；數值為暫定，後續發布可以修訂。',
    scopes: {industry: 'new-zealand-enterprise-survival-industries.js'},
    countryKeyedScopes: ['industry']
  },
  MYS: {
    provider: 'DOSM',
    description: '馬來西亞統計局追蹤在公司委員會註冊的同批公司，按行業或州／聯邦直轄區列存活率。兩張表分別公布，並不提供州內行業交叉數據；未以公司形式註冊的商戶不在統計範圍。',
    scopes: {
      industry: 'malaysia-enterprise-survival-industries.js',
      region: 'malaysia-enterprise-survival-states.js'
    },
    countryKeyedScopes: ['industry']
  },
  Europe: {
    provider: 'Eurostat',
    description: '歐盟統計局按統計企業追蹤成立批次。行業表列三年和五年存活率，同一觀察年的兩個年期屬不同成立批次。地區表按 NUTS 2 地區列三年存活率，目前多數地區只有 2024 年觀察值。兩表各自公布，沒有行業與地區交叉資料。',
    scopes: {
      industry: 'europe-enterprise-survival-industries.js',
      region: 'europe-enterprise-survival-regions.js'
    },
    countryKeyedScopes: ['industry', 'region']
  },
  OECD: {
    provider: 'OECD',
    description: 'OECD 只計有僱員企業，按 ISIC Rev. 4 行業分開公布三年存活率。各經濟體最後觀察年不同，部分只得較早年份；此來源沒有地區細分。',
    scopes: {industry: 'oecd-enterprise-survival-industries.js'},
    countryKeyedScopes: ['industry']
  }
};

export function createOtherSurvivalBreakdown(code) {
  const source = sources[code] ?? (coveredEconomies.includes(code) ? sources.Europe :
    oecdIndustrySurvivalEconomies.includes(code) ? sources.OECD : null);
  if (!source) return null;

  const details = document.createElement('details');
  details.id = 'enterprise-survival-breakdown';
  details.className = 'world-topic-details';
  const summary = document.createElement('summary');
  summary.textContent = source.provider === 'OECD' ? '僱主企業三年存活率按行業'
    : source.provider === 'Stats NZ' ? '企業存活率按行業'
    : source.provider === 'DOSM' ? '註冊公司存活率按行業及州份'
    : '企業存活率按行業及地區';
  const panel = document.createElement('div');
  panel.className = 'world-topic-panel';
  const intro = document.createElement('p');
  intro.textContent = source.description;
  const controls = document.createElement('div');
  controls.className = 'sea-controls';
  const scopeLabel = document.createElement('label');
  scopeLabel.htmlFor = 'enterprise-survival-scope';
  scopeLabel.textContent = '分類';
  const scopeSelect = document.createElement('select');
  scopeSelect.id = scopeLabel.htmlFor;
  scopeSelect.replaceChildren(new Option('按行業', 'industry'),
    ...(source.scopes.region ? [new Option(code === 'AUS' ? '按州／領地' : code === 'MYS' ? '按州／聯邦直轄區' : '按地區', 'region')] : []));
  scopeLabel.hidden = !source.scopes.region;
  scopeLabel.append(scopeSelect);
  const groupLabel = document.createElement('label');
  groupLabel.htmlFor = 'enterprise-survival-group';
  const groupCaption = document.createElement('span');
  groupCaption.textContent = '行業';
  const groupSelect = document.createElement('select');
  groupSelect.id = groupLabel.htmlFor;
  groupSelect.disabled = true;
  groupLabel.append(groupCaption, groupSelect);
  const retry = document.createElement('button');
  retry.type = 'button';
  retry.textContent = '重試';
  retry.hidden = true;
  controls.append(scopeLabel, groupLabel, retry);
  const status = document.createElement('p');
  status.setAttribute('role', 'status');
  const results = document.createElement('div');
  panel.append(intro, controls, status, results);
  details.append(summary, panel);

  let started = false;
  let requestId = 0;
  let groups = [];
  let snapshotCheckedAt = null;
  const selected = new Map();
  const retries = new Map();

  function showGroup() {
    const group = groups.find(item => item.id === groupSelect.value);
    if (!group) return;
    selected.set(scopeSelect.value, group.id);
    const dataCode = source.countryKeyedScopes?.includes(scopeSelect.value) ? code : group.id;
    const grid = document.createElement('div');
    grid.className = 'state-grid';
    const series = [];
    for (const item of group.series) {
      try {
        grid.append(createSeriesCard({...item, snapshotCheckedAt}, dataCode, source.provider));
        series.push(item);
      } catch (error) {
        console.error(error);
      }
    }
    const readings = createYearReadings(series, dataCode, group.label + '存活率',
      ['Stats NZ', 'DOSM'].includes(source.provider) ? '同一出生批次' : '同年讀數');
    results.replaceChildren();
    if (readings) results.append(readings);
    results.append(grid);
    status.textContent = group.label + (series.length < group.series.length ? ' · 部分指標暫未能顯示' : '');
  }

  async function loadScope(retrying = false) {
    const id = ++requestId;
    const scope = scopeSelect.value;
    if (retrying) retries.set(scope, (retries.get(scope) ?? 0) + 1);
    const revision = retries.get(scope) ? '&retry=' + retries.get(scope) : '';
    groupCaption.textContent = scope === 'industry' ? '行業' : code === 'AUS' ? '州／領地' : code === 'MYS' ? '州／直轄區' : '地區';
    groupSelect.disabled = true;
    groupSelect.replaceChildren();
    results.replaceChildren();
    retry.hidden = true;
    status.textContent = '正在載入存活率數據…';
    try {
      const {worldEconomyTopics: snapshot} = await import('../world-economy-data/' + source.scopes[scope] + '?v=20261203-more-survival' + revision);
      if (id !== requestId) return;
      if (!Array.isArray(snapshot?.groups)) throw new Error('Invalid enterprise survival snapshot');
      snapshotCheckedAt = snapshot.checkedAt || null;
      groups = source.provider === 'Eurostat' && scope === 'region'
        ? (snapshot.groups.find(group => group.id === code)?.series ?? []).map(item => ({id: item.id, label: item.label, series: [item]}))
        : snapshot.groups.filter(group => !(code === 'GBR' && scope === 'region' && group.id === 'GBR') &&
            group.series?.some(item => item.data?.[source.countryKeyedScopes?.includes(scope) ? code : group.id]?.some(row => row[1] !== null)));
      if (!groups.length) {
        status.textContent = '此經濟體暫無該分類的官方存活率數據。';
        return;
      }
      groupSelect.replaceChildren(...groups.map(group => new Option(group.label, group.id)));
      const previous = selected.get(scope);
      if (groups.some(group => group.id === previous)) groupSelect.value = previous;
      groupSelect.disabled = false;
      showGroup();
    } catch (error) {
      if (id !== requestId) return;
      status.textContent = '暫未能載入存活率數據。可重試或切換分類。';
      retry.hidden = false;
      console.error(error);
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
