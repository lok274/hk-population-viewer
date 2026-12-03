import {formatNumber, observationNote} from '../world-economy-ui.js?v=20261203-development-depth';

const externalDevelopment = item => item.topic === 'development';

export const developmentChapters = [
  {
    id: 'growth-living',
    label: '增長與民生',
    description: '實質人均 GDP 同每名就業者產出反映經濟表現。住戶收入同住屋負擔顯示變化有冇落到日常生活。預設年份有較多數據。可揀同一年並排閱讀。下方各卡顯示自己最新有數值的年份，展開可查看走勢及來源。',
    groupMissing: true,
    showYearReadings: true,
    bundles: [
      ['economy', 'WDI', item => item.id === 'gdp-per-capita-ppp-real'],
      ['industry', 'WDI', item => item.id === 'labour-productivity'],
      ['living', 'WDI', item => item.id === 'household-consumption-per-capita-ppp-real'],
      ['development-household-income', 'OECD', externalDevelopment],
      ['development-housing-burden', 'OECD', externalDevelopment]
    ]
  },
  {
    id: 'trade-value-chain',
    label: '對外依賴與價值鏈',
    description: '出口集中度量度貿易有幾依賴少數商品或市場。以進口額折算的官方儲備月數提供一個外部緩衝參考。本地增加值衡量出口貨品及服務有幾多價值在本地生產過程創造，居民所得由收入統計另行衡量。',
    groupMissing: true,
    showYearReadings: true,
    bundles: [
      ['economy', 'WDI', item => item.id === 'reserves-months-of-imports'],
      ['development-trade-exposure', 'UNCTAD', externalDevelopment],
      ['development-value-chain', 'OECD', externalDevelopment]
    ]
  }
];

export function createYearReadings(series, code, label, chooserLabel = '同年讀數') {
  const observations = series.map(item => ({
    item,
    byYear: new Map((item.data?.[code] ?? []).map(row => [row[0], row]))
  }));
  const coverage = new Map();
  for (const {byYear} of observations) {
    for (const [year, row] of byYear) {
      if (Number.isFinite(row[1])) coverage.set(year, (coverage.get(year) ?? 0) + 1);
    }
  }
  if (!coverage.size) return null;

  const section = document.createElement('div');
  const chooser = document.createElement('label');
  chooser.className = 'world-year-readings-label';
  chooser.textContent = chooserLabel;
  const yearSelect = document.createElement('select');
  const years = [...coverage.keys()].sort((a, b) => b.localeCompare(a));
  yearSelect.replaceChildren(...years.map(year => new Option(year + ' 年', year)));
  yearSelect.value = years.reduce((best, year) => coverage.get(year) > coverage.get(best) ? year : best);
  chooser.append(yearSelect);

  const wrapper = document.createElement('div');
  wrapper.className = 'sea-table world-year-readings';
  wrapper.setAttribute('role', 'region');
  wrapper.setAttribute('aria-label', label + '同年數據表');
  wrapper.tabIndex = 0;
  const table = document.createElement('table');
  const caption = document.createElement('caption');
  caption.setAttribute('aria-live', 'polite');
  const thead = table.createTHead();
  const header = thead.insertRow();
  for (const name of ['指標', '數值', '單位']) {
    const cell = document.createElement('th');
    cell.scope = 'col';
    cell.textContent = name;
    header.append(cell);
  }
  const body = table.createTBody();
  const values = observations.map(({item}) => {
    const row = body.insertRow();
    const name = document.createElement('th');
    name.scope = 'row';
    name.textContent = item.label;
    row.append(name);
    const value = row.insertCell();
    const unit = row.insertCell();
    return {value, unit};
  });
  table.prepend(caption);
  wrapper.append(table);
  section.append(chooser, wrapper);

  function updateYear() {
    const year = yearSelect.value;
    caption.textContent = label + ' · ' + year + ' 年 · ' + coverage.get(year) + ' / ' + observations.length + ' 項有數值';
    observations.forEach(({item, byYear}, index) => {
      const {value, unit} = values[index];
      const observation = byYear.get(year);
      value.textContent = formatNumber(observation?.[1]);
      unit.textContent = item.unit;
      const status = observation?.[2] ?? '';
      const note = observationNote(item, observation);
      const details = [
        /暫定|初步|估算|修訂|斷點/.test(status) ? status : '',
        item.periodLabel ?? '',
        note === '—' ? '' : note
      ].filter(Boolean);
      if (details.length) {
        const footnote = document.createElement('small');
        footnote.textContent = details.join('。 ');
        unit.append(footnote);
      }
    });
  }

  updateYear();
  yearSelect.addEventListener('change', updateYear);
  return section;
}
