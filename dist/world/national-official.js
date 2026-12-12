import {getAnalysisReadings} from '../analysis/readings.js?v=20261212-primary-source-fix';

const regions = {HKG: 'hk', USA: 'us', CHN: 'cn', JPN: 'jp'};
const themes = {
  population: ['population'],
  economy: ['economy'],
  prices: ['prices'],
  labour: ['employment'],
  living: ['income', 'affordability'],
  industry: ['industry'],
  environment: ['environment'],
  health: ['environment']
};
const sourceHosts = {
  HKG: ['censtatd.gov.hk', 'chp.gov.hk'],
  USA: ['bea.gov', 'bls.gov', 'census.gov', 'federalreserve.gov', 'epa.gov', 'cdc.gov'],
  CHN: ['stats.gov.cn', 'nhc.gov.cn'],
  JPN: ['stat.go.jp', 'cao.go.jp', 'mhlw.go.jp', 'customs.go.jp', 'env.go.jp']
};
const sourceNames = {
  'censtatd.gov.hk': '香港政府統計處',
  'chp.gov.hk': '香港衞生防護中心',
  'bea.gov': '美國經濟分析局',
  'bls.gov': '美國勞工統計局',
  'census.gov': '美國人口普查局',
  'federalreserve.gov': '美國聯邦儲備局',
  'epa.gov': '美國環境保護署',
  'cdc.gov': '美國疾病控制與預防中心',
  'stats.gov.cn': '中國國家統計局',
  'nhc.gov.cn': '中國國家衛生健康委員會',
  'stat.go.jp': '日本總務省統計局',
  'cao.go.jp': '日本內閣府',
  'mhlw.go.jp': '日本厚生勞動省',
  'customs.go.jp': '日本海關',
  'env.go.jp': '日本環境省'
};
const statusLabels = {published: '已公布', revised: '修訂數字', preliminary: '初步數字', provisional: '暫定數字', final: '最終數字'};
const adjustmentLabels = {
  'not-seasonally-adjusted': '未經季節調整',
  'seasonally-adjusted': '經季節調整',
  'rolling-quarter': '重疊三個月期間',
  'overlapping-five-year': '重疊五年調查'
};
const numberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 4});
const smallNumberFormat = new Intl.NumberFormat('zh-Hant-HK', {maximumSignificantDigits: 4});

function officialUrl(source, economyCode) {
  if (typeof source !== 'string') return null;
  try {
    const url = new URL(source);
    if (url.protocol !== 'https:' || url.username || url.password) return null;
    const host = url.hostname.toLowerCase();
    if (!sourceHosts[economyCode]?.some(allowed => host === allowed || host.endsWith(`.${allowed}`))) return null;
    return url.href;
  } catch {
    return null;
  }
}

function latestObservation(series) {
  return (Array.isArray(series.observations) ? series.observations : [])
    .filter(row => row && typeof row.period === 'string' && Number.isFinite(row.value))
    .sort((left, right) => right.period.localeCompare(left.period))[0] || null;
}

function formattedValue(value) {
  if (value !== 0 && Math.abs(value) < 0.0001) return smallNumberFormat.format(value);
  return numberFormat.format(value);
}

function sourceName(source) {
  const host = new URL(source).hostname.toLowerCase();
  return Object.entries(sourceNames).find(([domain]) => host === domain || host.endsWith(`.${domain}`))?.[1] || '政府原表';
}

function makeValue(series, observation, source, derived) {
  const card = document.createElement('div');
  card.className = 'world-official-value';

  const label = document.createElement('strong');
  label.textContent = series.label;
  const value = document.createElement('span');
  value.textContent = `${formattedValue(observation.value)} ${series.unit || ''}`.trim();
  const meta = document.createElement('small');
  const status = typeof observation.status === 'string' && observation.status ? observation.status : '發布狀態未標示';
  meta.textContent = `${observation.period} · ${statusLabels[status.toLowerCase()] || status}`;
  if (series.adjustment && series.adjustment !== 'unknown') {
    meta.append(` · ${adjustmentLabels[series.adjustment] || series.adjustment}`);
  }
  if (derived) meta.append(' · 本站按官方原表計算');
  const sourceRow = document.createElement('p');
  sourceRow.className = 'world-official-source';
  const link = document.createElement('a');
  link.href = source;
  link.textContent = `來源：${sourceName(source)} ↗`;
  link.target = '_blank';
  link.rel = 'noopener noreferrer';
  sourceRow.append(link);
  card.append(label, value, meta);
  if (derived) {
    const method = document.createElement('small');
    method.textContent = observation.note?.split('；來源 ')[0] || '由官方原表數值計算，計算口徑見地區專頁。';
    card.append(method);
  }
  card.append(sourceRow);
  return card;
}

export async function createNationalOfficialPanel(topic, economyCode) {
  const region = regions[economyCode];
  const selectedThemes = topic === 'health' && ['HKG', 'USA'].includes(economyCode) ? ['health'] : themes[topic];
  if (!region || !selectedThemes) return null;

  const groups = await Promise.allSettled(selectedThemes.map(theme => getAnalysisReadings(region, theme)));
  const chosen = [];
  for (const group of selectedThemes.map((_, index) => groups[index])) {
    if (group.status !== 'fulfilled') continue;
    const safe = group.value
      .filter(series => topic === 'health'
        ? series.id.startsWith('life-expectancy') || ['physicians', 'infant-mortality'].includes(series.id)
        : topic !== 'environment' || !['life-expectancy', 'physicians', 'infant-mortality'].includes(series.id))
      .map(series => ({series, observation: latestObservation(series), source: officialUrl(series.source, economyCode),
        derived: economyCode === 'USA' && ['renter-burden', 'renter-computable'].includes(series.id)}))
      .filter(item => item.observation && item.source);
    chosen.push(...safe.slice(0, topic === 'living' ? 2 : 4));
  }
  const values = chosen.slice(0, 4);
  if (!values.length) return null;

  const section = document.createElement('section');
  section.className = 'world-official-panel';
  const heading = document.createElement('h3');
  heading.textContent = '當地官方數據';
  const note = document.createElement('p');
  note.className = 'world-official-note';
  note.textContent = '本地政府來源快照；期間、範圍及口徑可能與 WDI 不同。下方另列 WDI 等國際資料，來源見各卡。';
  const first = document.createElement('div');
  first.className = 'world-official-values';
  values.slice(0, 2).forEach(item => first.append(makeValue(item.series, item.observation, item.source, item.derived)));
  section.append(heading, note, first);

  if (values.length > 2) {
    const details = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = `查看其餘 ${values.length - 2} 項當地數據`;
    const rest = document.createElement('div');
    rest.className = 'world-official-values';
    values.slice(2).forEach(item => rest.append(makeValue(item.series, item.observation, item.source, item.derived)));
    details.append(summary, rest);
    section.append(details);
  }

  return section;
}
