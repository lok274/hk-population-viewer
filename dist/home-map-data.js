import {loadIndicator} from './world/snapshots.js?v=20261203-development-depth';

const modes = {
  population: {id: 'population', topic: 'population', label: '人口'},
  growth: {id: 'gdp-growth', topic: 'economy', label: 'GDP 增長'},
  unemployment: {id: 'unemployment', topic: 'labour', label: '失業率'},
};
const codes = {hk: 'HKG', cn: 'CHN', us: 'USA', jp: 'JPN', eu: 'EUU'};

export async function loadMapMode(mode) {
  const meta = modes[mode];
  if (!meta) throw new Error('Unknown map mode');
  const {item, databaseUpdatedAt} = await loadIndicator(meta);
  const available = Object.values(codes).map(code => new Map((item.data[code] || [])
    .filter(([year, value]) => /^\d{4}$/.test(year) && Number.isFinite(value))
    .map(([year, value]) => [year, value])));
  const years = [...available[0].keys()].filter(year => available.every(rows => rows.has(year)));
  const year = years.sort().at(-1);
  if (!year) throw new Error('No common WDI year for map');
  const values = Object.fromEntries(Object.entries(codes).map(([id], index) => [id, available[index].get(year)]));
  const ranked = Object.values(values).sort((a, b) => a - b);
  const levels = Object.fromEntries(Object.entries(values).map(([id, value]) => [id,
    Math.min(4, Math.floor(ranked.indexOf(value) / ranked.length * 4) + 1)]));
  return {meta, item, year, values, levels, databaseUpdatedAt};
}
