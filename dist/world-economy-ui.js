import {continentCodes, continentName} from './world/catalog.js?v=20261211-phase3-format';
import {createLineChart, isIncomeDistribution} from './world/line-chart.js?v=20261212-chart-values';

export {aggregateName, continentName, economyName, incomeName} from './world/catalog.js?v=20261211-phase3-format';
export {createLineChart};
export {loadWorldTopic} from './world/snapshots.js?v=20261212-reading-ui';

export function fillContinentSelect(select) {
  select.replaceChildren(new Option('全部洲別', 'all'), ...continentCodes.map(code => new Option(continentName(code), code)));
}

const numberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 4});
const cardNumberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});
const tinyNumberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumSignificantDigits: 6});
const scoreFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});

export function formatNumber(value) {
  if (value === null || value === undefined) return '缺數';
  return value !== 0 && Math.abs(value) < 0.005 ? tinyNumberFormat.format(value) : numberFormat.format(value);
}

function formatCardNumber(value) {
  return value !== 0 && Math.abs(value) < 0.005 ? formatNumber(value) : cardNumberFormat.format(value);
}

export function statusLabel(row, provider = 'WDI') {
  if (!row || row[1] === null) return row?.[2] || '缺數';
  return row[2] || provider + ' 未提供狀態旗標';
}

const freshwaterShareWarning = '原表比例高於 100%。';

function highFreshwaterShare(series, row) {
  return series.resourceGroup === 'water-use' && row?.[1] > 100;
}

export function observationNote(series, row) {
  const note = row?.[3] || '';
  if (!highFreshwaterShare(series, row)) return note || '—';
  return note ? note + ' ' + freshwaterShareWarning : freshwaterShareWarning;
}

function formatConfidenceInterval(bounds, format = formatNumber) {
  return bounds ? format(bounds[0]) + ' 至 ' + format(bounds[1]) : '—';
}

export function createObservationTableElement(series, rows, label = series.label, {provider = 'WDI', bounds, formatValue = formatNumber, unitInHeader = false} = {}) {
  const table = document.createElement('table');
  const caption = document.createElement('caption');
  caption.textContent = label + (unitInHeader ? '' : '（' + series.unit + '）');
  const thead = document.createElement('thead');
  const header = document.createElement('tr');
  const headers = [series.periodLabel || '年份', unitInHeader ? '數值（' + series.unit + '）' : '數值'];
  if (bounds) headers.push('90% 信賴區間');
  headers.push('來源狀態', '來源註記');
  for (const title of headers) {
    const th = document.createElement('th');
    th.scope = 'col';
    th.textContent = title;
    header.append(th);
  }
  thead.append(header);
  const tbody = document.createElement('tbody');
  for (const [period, value, status, note] of [...rows].reverse()) {
    const tr = document.createElement('tr');
    const year = document.createElement('th');
    year.scope = 'row';
    year.textContent = period;
    const amount = document.createElement('td');
    amount.textContent = formatValue(value, series.unit);
    const state = document.createElement('td');
    state.textContent = statusLabel([period, value, status, note], provider);
    const footnote = document.createElement('td');
    footnote.className = 'sea-footnote';
    footnote.textContent = observationNote(series, [period, value, status, note]);
    tr.append(year, amount);
    if (bounds) {
      const interval = document.createElement('td');
      interval.textContent = formatConfidenceInterval(bounds[period]);
      tr.append(interval);
    }
    tr.append(state, footnote);
    tbody.append(tr);
  }
  table.append(caption, thead, tbody);
  return table;
}

export function createObservationTable(series, rows, label = series.label, options) {
  const wrapper = document.createElement('div');
  wrapper.className = 'sea-table state-table';
  wrapper.setAttribute('role', 'region');
  wrapper.setAttribute('aria-label', label + '數據表');
  wrapper.tabIndex = 0;
  wrapper.append(createObservationTableElement(series, rows, label, options));
  return wrapper;
}

const sourceHosts = {
  '聯合國 SDG': ['unstats.un.org', 'www.who.int', 'databrowser.uis.unesco.org'],
  BIS: ['www.bis.org', 'data.bis.org', 'stats.bis.org'],
  BLS: ['www.bls.gov'],
  ONS: ['www.ons.gov.uk', 'download.ons.gov.uk'],
  ABS: ['www.abs.gov.au'],
  'Stats NZ': ['www.stats.govt.nz', 'stats.govt.nz', 'datainfoplus.stats.govt.nz'],
  DOSM: ['www.dosm.gov.my', 'dosm.gov.my'],
  Eurostat: ['ec.europa.eu'],
  'U.S. Census Bureau': ['www.census.gov', 'www2.census.gov'],
  CWON: ['api.worldbank.org', 'datacatalog.worldbank.org', 'datacatalogfiles.worldbank.org', 'www.worldbank.org'],
  'World Bank GDIM': ['datacatalog.worldbank.org', 'datacatalogfiles.worldbank.org', 'www.worldbank.org'],
  EIA: ['www.eia.gov', 'eia.gov', 'api.eia.gov'],
  BGR: ['www.bgr.bund.de'],
  USGS: ['www.usgs.gov', 'pubs.usgs.gov', 'www.sciencebase.gov'],
  UNSD: ['data.un.org', 'unstats.un.org'],
  OECD: ['www.oecd.org', 'sdmx.oecd.org', 'data-explorer.oecd.org', 'webfs.oecd.org', 'data.worldbank.org'],
  UNCTAD: ['unctad.org', 'unctadstat.unctad.org', 'unctadstat-api.unctad.org', 'unctadstat2.unctad.org'],
  FAO: ['data.fao.org', 'bulks-faostat.fao.org'],
  ITU: ['www.itu.int'],
  WHO: ['www.who.int', 'data.who.int', 'ghoapi.azureedge.net', 'xmart-api-public.who.int'],
  'World Bank Enterprise Surveys': ['www.enterprisesurveys.org', 'api.worldbank.org']
};

const nationalSourceProviders = new Set(['BLS', 'ONS', 'ABS', 'Stats NZ', 'DOSM', 'U.S. Census Bureau']);
const foreignGovernmentProviders = new Set(['EIA', 'USGS', 'BGR']);
const internationalSourceProviders = new Set(['聯合國 SDG', 'BIS', 'UNSD', 'OECD', 'UNCTAD', 'FAO', 'ITU', 'WHO']);
const worldBankSourceProviders = new Set([
  'WGI', 'CWON', 'World Bank GDIM', 'World Bank Enterprise Surveys',
  '世界銀行 LPI 2.0', '世界銀行 Global Findex'
]);

function sourceTierLabel(provider) {
  if (provider === 'WDI') return '世界銀行跨國彙編';
  if (nationalSourceProviders.has(provider)) return '當地官方原表';
  if (foreignGovernmentProviders.has(provider)) return '政府機構跨國資料（' + provider + '）';
  if (provider === 'Eurostat') return '歐盟統計局資料';
  if (worldBankSourceProviders.has(provider)) return '世界銀行專題資料';
  if (internationalSourceProviders.has(provider)) return '國際機構資料（' + provider + '）';
  return provider + ' 資料';
}

export function sourceLinkText(provider) {
  const labels = {
    UNSD: 'UNdata 聯合國能源統計',
    BIS: '國際結算銀行 BIS 指標資料',
    BLS: '美國勞工統計局 BLS 營業場所存活統計',
    ONS: '英國國家統計局 ONS 企業人口統計',
    ABS: '澳洲統計局 ABS 企業人口統計',
    'Stats NZ': '紐西蘭統計局 Stats NZ 企業人口統計',
    DOSM: '馬來西亞統計局 DOSM 企業人口統計',
    Eurostat: '歐盟統計局 Eurostat 指標資料',
    'U.S. Census Bureau': '美國人口普查局企業動態統計',
    CWON: '世界銀行 CWON 財富帳戶',
    'World Bank GDIM': '世界銀行 GDIM 代際流動數據',
    OECD: 'OECD 指標資料',
    UNCTAD: '聯合國貿發會 UNCTAD 指標資料',
    FAO: '聯合國糧農組織 FAO 健康飲食資料',
    ITU: '國際電信聯盟 ITU 寬頻價格資料',
    WHO: '世界衛生組織 WHO 健康結果資料',
    'World Bank Enterprise Surveys': '世界銀行企業調查資料',
    WDI: '世界銀行 WDI 指標資料'
  };
  return (labels[provider] ?? provider + ' 指標資料') + ' ↗';
}

export function safeSourceUrl(source, provider) {
  if (!source) return '';
  try {
    const url = new URL(source);
    const trustedHost = sourceHosts[provider]
      ? sourceHosts[provider].includes(url.hostname)
      : url.hostname === 'worldbank.org' || url.hostname.endsWith('.worldbank.org');
    if (url.protocol === 'https:' && trustedHost) return url.href;
  } catch {}
  return '';
}

export function createSeriesCard(series, code, provider = 'WDI') {
  const rows = series.data?.[code] ?? (provider === 'WDI' ? null : []);
  if (!Array.isArray(rows)) throw new Error('Missing observations for ' + code + ': ' + series.id);
  let previous = '';
  for (const row of rows) {
    if (!Array.isArray(row) || row.length !== 4 || !/^\d{4}$/.test(row[0]) || row[0] <= previous ||
        (row[1] !== null && !Number.isFinite(row[1])) || typeof row[2] !== 'string' || typeof row[3] !== 'string') {
      throw new Error('Invalid observation for ' + code + ': ' + series.id);
    }
    previous = row[0];
  }
  const latest = [...rows].reverse().find(row => row[1] !== null);
  const bounds = series.bounds ? (series.bounds[code] ?? {}) : undefined;
  const article = document.createElement('article');
  article.className = 'state-card';
  const heading = document.createElement('h3');
  heading.textContent = series.label;
  const value = document.createElement('p');
  value.className = 'state-value';
  const formatValue = ['WGI', 'CWON'].includes(provider) ? scoreFormat.format : formatCardNumber;
  value.textContent = latest ? formatValue(latest[1]) + ' ' + series.unit : '—';
  const detail = document.createElement('p');
  detail.textContent = latest
    ? (series.periodLabel || '所列期間最新') + '：' + latest[0] + ' · ' + statusLabel(latest, provider)
    : '所列期間沒有數據。';
  if (latest && provider === 'World Bank Enterprise Surveys' && Number(latest[0]) < new Date().getFullYear() - 5) {
    detail.append(' · 較早調查，請勿當作現況');
  }
  if (highFreshwaterShare(series, latest)) detail.append(' ' + freshwaterShareWarning);
  if (latest && isIncomeDistribution(series)) detail.append(' 折線只連接有註明相同口徑的相鄰年份。');
  detail.append(' · 來源：' + sourceTierLabel(provider));
  detail.append(' · 快照核對：' + (series.snapshotCheckedAt || '未提供'));
  article.append(heading, value, detail);
  if (latest && bounds?.[latest[0]]) {
    const interval = document.createElement('p');
    interval.textContent = '90% 信賴區間：' + formatConfidenceInterval(bounds[latest[0]], formatValue) + ' ' + series.unit;
    article.append(interval);
  }
  const chart = rows.filter(row => row[1] !== null).length > 1 ? createLineChart(series, rows, series.label, {formatValue: formatNumber}) : null;
  if (chart) article.append(chart);
  const disclosure = document.createElement('details');
  const summary = document.createElement('summary');
  summary.textContent = rows.length === 10 ? '查看十年數據、口徑及來源' : rows.length ? '查看數據、口徑及來源' : '查看資料定義及來源';
  disclosure.append(summary);
  if (series.description) {
    const explanation = document.createElement('p');
    explanation.textContent = series.description;
    disclosure.append(explanation);
  }
  if (rows.length) disclosure.append(createObservationTable(series, rows, series.label, {provider, bounds}));
  const source = document.createElement('div');
  source.className = 'world-wdi-source';
  const url = safeSourceUrl(series.source, provider);
  const link = document.createElement('a');
  if (url) {
    link.href = url;
    link.textContent = sourceLinkText(provider);
    source.append(link);
  } else {
    source.textContent = '來源連結未能驗證';
  }
  for (const [address, label] of [[series.sourceDownload, provider === 'WGI' ? '下載原始工作簿' : '下載原始資料'], [series.methodology, '統計方法']]) {
    const extraUrl = safeSourceUrl(address, provider);
    if (!extraUrl) continue;
    const extra = document.createElement('a');
    extra.href = extraUrl;
    extra.textContent = label + ' ↗';
    source.append(' · ', extra);
  }
  for (const version of Array.isArray(series.sourceVersions) ? series.sourceVersions : []) {
    if (!version || version.url === series.sourceDownload || !/^\d{4} 年版$/.test(version.label)) continue;
    const versionUrl = safeSourceUrl(version.url, provider);
    if (!versionUrl) continue;
    const extra = document.createElement('a');
    extra.href = versionUrl;
    extra.textContent = '下載 ' + version.label + '原表 ↗';
    source.append(' · ', extra);
  }
  if (provider === 'WDI') {
    const provenance = document.createElement('p');
    provenance.textContent = 'WDI 是世界銀行的跨國彙編。下列指標上游機構是整項指標的來源清單，不代表已核對這個經濟體數值的國家官方原表或發布版本。';
    source.append(provenance);
  }
  const upstream = document.createElement('p');
  upstream.textContent = (provider === 'WDI' ? '指標上游機構：' : '資料機構：') + (series.sourceOrganization || '未提供') + '。' + (series.sourceVersionLabel || '來源版本') + '：' +
    (series.databaseUpdatedAt || '未提供') + '。';
  const note = document.createElement('p');
  note.lang = series.sourceNoteLanguage || 'en';
  note.textContent = series.sourceNote || '未提供';
  source.append(upstream, note);
  disclosure.append(source);
  article.append(disclosure);
  return article;
}
