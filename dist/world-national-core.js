const pageStamp = Date.now().toString(36);
const modules = {
  GBR: () => import(`./world-national-core-gbr.js?v=${pageStamp}`),
  CAN: () => import(`./world-national-core-can.js?v=${pageStamp}`),
  AUS: () => import(`./world-national-core-aus.js?v=${pageStamp}`),
  BRA: () => import(`./world-national-core-bra.js?v=${pageStamp}`)
};

const sourceHosts = {
  GBR: ['www.ons.gov.uk'],
  CAN: ['www150.statcan.gc.ca'],
  AUS: ['www.abs.gov.au', 'data.api.abs.gov.au'],
  BRA: ['sidra.ibge.gov.br', 'apisidra.ibge.gov.br']
};
const periodPatterns = {
  annual: /^\d{4}$/,
  quarterly: /^\d{4}-Q[1-4]$/,
  monthly: /^\d{4}-(0[1-9]|1[0-2])$/
};
const statuses = new Set(['published', 'revised', 'preliminary', 'provisional', 'final', 'unspecified']);
const adjustments = new Set(['seasonally-adjusted', 'not-seasonally-adjusted', 'unknown']);

function officialUrl(value, economyCode) {
  if (typeof value !== 'string') return false;
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && !url.username && !url.password && sourceHosts[economyCode].includes(url.hostname);
  } catch {
    return false;
  }
}

function validateTopic(snapshot, economyCode, topic) {
  if (snapshot?.economyCode !== economyCode || !/^\d{4}-\d{2}-\d{2}$/.test(snapshot.checkedAt)) {
    throw new Error(`Invalid national core snapshot: ${economyCode}`);
  }
  const series = snapshot.topics?.[topic];
  if (!Array.isArray(series) || !series.length) return null;
  const ids = new Set();
  for (const item of series) {
    if (!item || typeof item.id !== 'string' || ids.has(item.id) || !item.labelZh || !item.geography ||
        !item.unit || !item.definition || !periodPatterns[item.frequency] || !adjustments.has(item.seasonalAdjustment) ||
        typeof item.priceBasis !== 'string' || !item.priceBasis || typeof item.annualization !== 'string' ||
        !item.annualization || !item.source?.agency || !item.source.code ||
        !officialUrl(item.source.url, economyCode) || !officialUrl(item.source.dataUrl, economyCode) ||
        (item.source.statusUrl && !officialUrl(item.source.statusUrl, economyCode)) ||
        !Array.isArray(item.observations) || !item.observations.length) {
      throw new Error(`Invalid national core series: ${economyCode}/${topic}`);
    }
    ids.add(item.id);
    let previous = '';
    for (const row of item.observations) {
      if (!row || typeof row.period !== 'string' || !periodPatterns[item.frequency].test(row.period) ||
          row.period <= previous || (row.value !== null && !Number.isFinite(row.value)) ||
          !statuses.has(row.status) || (row.releaseDate !== null && !/^\d{4}-\d{2}-\d{2}$/.test(row.releaseDate)) ||
          (row.value === null && !row.missingReason) ||
          (row.missingReason !== null && typeof row.missingReason !== 'string')) {
        throw new Error(`Invalid national core observation: ${economyCode}/${item.id}`);
      }
      previous = row.period;
    }
  }
  return {checkedAt: snapshot.checkedAt, economyCode, topic, series};
}

export async function getNationalCore(economyCode, topic) {
  const loader = modules[economyCode];
  if (!loader || !['population', 'economy', 'prices', 'labour'].includes(topic)) return null;
  const {nationalCoreSnapshot} = await loader();
  return validateTopic(nationalCoreSnapshot, economyCode, topic);
}
