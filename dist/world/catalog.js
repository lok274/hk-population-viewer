import {worldEconomyCatalog} from '../world-economies-catalog.js?v=20261203-development-profile';

export const {economies, aggregates, indicators, dataCheckedAt} = worldEconomyCatalog;

export const indicatorTopics = [
  ['population', '人口'], ['economy', '經濟'], ['prices', '物價'], ['labour', '就業'],
  ['living', '民生'], ['education', '教育'], ['health', '健康'], ['fiscal', '公共財政'],
  ['industry', '行業'], ['technology', '科技'], ['environment', '環境'], ['energy', '能源'],
  ['resources', '自然資源'], ['geography', '地理']
];

const economyByCode = new Map(economies.map(economy => [economy.code, economy]));
const continentNames = {
  africa: '非洲', asia: '亞洲', europe: '歐洲', 'north-america': '北美洲',
  'south-america': '南美洲', oceania: '大洋洲', antarctica: '南極洲'
};
const incomeNames = {
  HIC: '高收入經濟體', LIC: '低收入經濟體', LMC: '中低收入經濟體',
  UMC: '中高收入經濟體', MIC: '中等收入經濟體', LMY: '低及中等收入經濟體'
};
const aggregateNames = {
  WLD: '世界', AFR: '非洲', AFE: '非洲東部和南部', AFW: '非洲西部和中部',
  ARB: '阿拉伯世界', EAP: '東亞及太平洋（不含高收入經濟體）', EAS: '東亞及太平洋',
  ECA: '歐洲及中亞（不含高收入經濟體）', ECS: '歐洲及中亞', EUU: '歐盟', EMU: '歐元區',
  LAC: '拉丁美洲及加勒比（不含高收入經濟體）', LCN: '拉丁美洲及加勒比',
  MNA: '中東及北非（不含高收入經濟體）', MEA: '中東、北非、阿富汗及巴基斯坦',
  NAC: '北美洲', SAS: '南亞', SSA: '撒哈拉以南非洲（不含高收入經濟體）',
  SSF: '撒哈拉以南非洲'
};

export const continentCodes = Object.keys(continentNames);

const displayNames = typeof Intl.DisplayNames === 'function' ? new Intl.DisplayNames(['zh-Hant'], {type: 'region'}) : null;

const economyNameCollator = new Intl.Collator('zh-Hant-HK');

export function compareEconomies(a, b) {
  return economyNameCollator.compare(economyName(a.code), economyName(b.code));
}

export function continentName(code) {
  return continentNames[code] || '未分類';
}

export function incomeName(code) {
  return incomeNames[code] || code || '未分類';
}

export function economyName(code) {
  const economy = economyByCode.get(code);
  if (!economy) return code;
  if (code === 'HKG') return '香港';
  if (code === 'CHI') return '海峽群島';
  try {
    if (!displayNames) return economy.name;
    const name = displayNames.of(economy.iso2);
    if (name && name.toUpperCase() !== economy.iso2) return name;
  } catch {}
  return economy.name;
}

export function aggregateName(group) {
  return aggregateNames[group.code] || group.name || group.code;
}

export function economyHref(code) {
  return './world-economy-' + code.toLowerCase() + '.html';
}

export function localDetail(code) {
  const direct = {
    HKG: ['./hk-population.html', '香港完整資料'],
    CHN: ['./china.html', '中國內地完整資料'],
    USA: ['./us-economy.html', '美國完整資料'],
    JPN: ['./japan.html', '日本完整資料'],
    BRN: ['./southeast-asia-bn.html', '汶萊東南亞專頁'],
    KHM: ['./southeast-asia-kh.html', '柬埔寨東南亞專頁'],
    IDN: ['./southeast-asia-id.html', '印尼東南亞專頁'],
    LAO: ['./southeast-asia-la.html', '老撾東南亞專頁'],
    MYS: ['./southeast-asia-my.html', '馬來西亞東南亞專頁'],
    MMR: ['./southeast-asia-mm.html', '緬甸東南亞專頁'],
    PHL: ['./southeast-asia-ph.html', '菲律賓東南亞專頁'],
    SGP: ['./southeast-asia-sg.html', '新加坡東南亞專頁'],
    THA: ['./southeast-asia-th.html', '泰國東南亞專頁'],
    TLS: ['./southeast-asia-tl.html', '東帝汶東南亞專頁'],
    VNM: ['./southeast-asia-vn.html', '越南東南亞專頁']
  };
  if (direct[code]) return direct[code];
  const eu = {
    AUT: 'at', BEL: 'be', BGR: 'bg', HRV: 'hr', CYP: 'cy', CZE: 'cz', DNK: 'dk',
    EST: 'ee', FIN: 'fi', FRA: 'fr', DEU: 'de', GRC: 'el', HUN: 'hu', IRL: 'ie',
    ITA: 'it', LVA: 'lv', LTU: 'lt', LUX: 'lu', MLT: 'mt', NLD: 'nl', POL: 'pl',
    PRT: 'pt', ROU: 'ro', SVK: 'sk', SVN: 'si', ESP: 'es', SWE: 'se'
  };
  return eu[code] ? ['./eu-country-' + eu[code] + '.html', '歐盟成員國專頁'] : null;
}
