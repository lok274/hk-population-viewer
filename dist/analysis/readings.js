function reading(id, label, unit, observations, adjustment, source, sourceIdentity = '') {
  const rows = observations.map(row => ({
    period: String(row.period), value: row.value, flag: row.flag || '', status: row.status || '',
    note: row.note || '', missingReason: row.missingReason || '', releaseDate: row.releaseDate || ''
  }));
  return {id, label, unit, observations: rows, adjustment, source, sourceIdentity};
}

export function readingFingerprint(series) {
  const value = JSON.stringify([series.unit, series.adjustment, series.source,
    series.observations.map(row => [row.period, row.value, row.flag, row.status, row.note, row.missingReason, row.releaseDate]),
    ...(series.sourceIdentity ? [series.sourceIdentity] : [])]);
  let hash = 2166136261;
  for (let index = 0; index < value.length; index++) hash = Math.imul(hash ^ value.charCodeAt(index), 16777619);
  return (hash >>> 0).toString(16).padStart(8, '0');
}

export async function getAnalysisReadings(region, theme) {
  if (region === 'hk' && theme === 'population') {
    const {records} = await import('../population-data.js');
    return [reading('population', '年中總人口', '人', records.map(row => ({period: row.year, value: row.total.thousands * 1000, status: row.total.status})), 'unknown', records.at(-1).total.source.url)];
  }
  if (region === 'hk' && theme === 'economy') {
    const {economy} = await import('../economic-data.js');
    return [reading('gdp-growth', '全年實質 GDP 增長率', '%', economy.annualRealGrowth.map(row => ({period: row.year, value: row.percent, status: row.status})), 'unknown', economy.annualRealGrowth.at(-1).source.url)];
  }
  if (region === 'hk' && theme === 'income') {
    globalThis.window ||= globalThis;
    await import('../hk-living-snapshot.js');
    const income = window.LIVING_SNAPSHOT.income;
    const all = income.rows.find(row => row.label === '全部家庭住戶');
    return [reading('household-income', '家庭住戶每月入息中位數', income.unit, [{period: income.period, value: all?.value ?? null, status: all?.status}], 'unknown', income.source)];
  }
  if (region === 'hk' && theme === 'employment') {
    const {getIndicator} = await import('../indicator-data.js');
    const rows = getIndicator('unemployment').rolling;
    return [reading('unemployment', '經季節調整失業率（三個月期間）', '%', rows.map(row => ({
      period: `${row.period.startYear}-${String(row.period.startMonth).padStart(2, '0')}–${row.period.year}-${String(row.period.endMonth).padStart(2, '0')}`,
      value: row.value, status: row.status, note: row.basis
    })), 'rolling-quarter', rows.at(-1).source.url)];
  }
  if (region === 'hk' && theme === 'affordability') {
    globalThis.window ||= globalThis;
    await import('../hk-living-snapshot.js');
    const housing = window.LIVING_SNAPSHOT.housing;
    const all = housing.rows.find(row => row.label === '全部住戶');
    return [reading('housing-outlay', '全部住戶平均每月住屋開支', housing.unit,
      [{period: housing.period, value: all?.value ?? null, status: all?.status}], 'unknown', housing.source)];
  }
  if (region === 'us' && theme === 'population') {
    globalThis.window ||= globalThis;
    await import('../us-population-snapshot.js');
    const population = window.US_POPULATION_SNAPSHOT.population;
    return [reading('population', '7 月 1 日居住人口估計', '人', population.observations.map(row => ({period: row.year, value: row.total})), 'unknown', population.sourceUrl)];
  }
  if (region === 'us' && theme === 'economy') {
    const {getTopic} = await import('../us-economy-data.js');
    const gdp = getTopic('output').series.gdpAnnual;
    return [reading('gdp-growth', gdp.labelZh, gdp.unit, gdp.observations, 'unknown', gdp.source.url)];
  }
  if (region === 'us' && theme === 'income') {
    const {getTopic} = await import('../us-economy-data.js');
    const income = getTopic('households').series.disposableIncome;
    return [reading('disposable-income', `${income.labelZh}（季調、年率水平）`, income.unit, income.observations, income.seasonalAdjustment, income.source.url)];
  }
  if (region === 'us' && theme === 'employment') {
    const {getTopic} = await import('../us-economy-data.js');
    const series = getTopic('labour').series.unemployment;
    return [reading('unemployment', series.labelZh, series.unit, series.observations,
      series.seasonalAdjustment, series.source.url, `${series.source.code}|${series.source.dataUrl}`)];
  }
  if (region === 'us' && theme === 'affordability') {
    globalThis.window ||= globalThis;
    await import('../us-living-snapshot.js');
    const rows = window.US_LIVING_SNAPSHOT.observations;
    return [reading('renter-burden', '租金佔收入至少 30% 的租住單位', '%', rows.map(row => ({
      period: row.period,
      value: Math.round(row.renterBurdened / (row.renterTotal - row.renterNotComputed) * 1000) / 10,
      note: `分子 ${row.renterBurdened}；可計算比例的分母 ${row.renterTotal - row.renterNotComputed}；來源 ${row.sources.B25070}`
    })), 'overlapping-five-year', rows.at(-1).sources.B25070)];
  }
  if (region === 'cn' && theme === 'population') {
    const {chinaPopulation} = await import('../china-population-snapshot.js');
    return [reading('population', '年末人口', '萬人', chinaPopulation.population, 'unknown', chinaPopulation.population.at(-1).sourceUrl)];
  }
  if (region === 'cn' && theme === 'economy') {
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const economy = chinaSnapshot.topics.find(topic => topic.id === 'economy').series;
    const growth = economy.find(item => item.id === 'gdp-annual-growth');
    return [reading('gdp-growth', growth.label, growth.unit, [growth], 'unknown', growth.sourceUrl)];
  }
  if (region === 'cn' && theme === 'income') {
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const income = chinaSnapshot.topics.find(topic => topic.id === 'living').series.find(item => item.id === 'income-national');
    return [reading('disposable-income', income.label, income.unit, [income], 'unknown', income.sourceUrl)];
  }
  if (region === 'cn' && theme === 'employment') {
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const item = chinaSnapshot.topics.find(topic => topic.id === 'economy').series.find(item => item.id === 'urban-unemployment');
    return [reading('urban-unemployment', item.label, item.unit, [item], 'unknown', item.sourceUrl)];
  }
  if (region === 'cn' && theme === 'affordability') {
    globalThis.window ||= globalThis;
    await import('../china-living-snapshot.js');
    const housing = window.LIVING_SNAPSHOT.housing;
    const row = housing.rows.find(row => row.label === '人均居住消費支出');
    return [reading('housing-outlay', row.label, housing.unit,
      [{period: housing.period, value: row.value, status: row.status}], 'unknown', housing.source)];
  }
  if (region === 'jp' && theme === 'population') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const item = japanSnapshot.topics.find(topic => topic.id === 'population').items.find(row => row.id === 'population');
    return [reading('population', item.label, item.unit, item.observations, 'unknown', item.sourceUrl)];
  }
  if (region === 'jp' && theme === 'economy') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const topics = japanSnapshot.topics;
    const gdp = topics.find(topic => topic.id === 'economy').items.find(item => item.id === 'gdp-nominal');
    return [reading('gdp', gdp.label, gdp.unit, gdp.observations, 'unknown', gdp.sourceUrl)];
  }
  if (region === 'jp' && theme === 'income') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const topics = japanSnapshot.topics;
    const wages = topics.find(topic => topic.id === 'living').items.find(item => item.id === 'earnings');
    return [reading('earnings', wages.label, wages.unit, wages.observations, 'unknown', wages.sourceUrl)];
  }
  if (region === 'jp' && theme === 'employment') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const item = japanSnapshot.topics.find(topic => topic.id === 'economy').items.find(item => item.id === 'unemployment');
    return [reading('unemployment', '完全失業率（季節調整値）', item.unit, item.observations,
      'unknown', item.sourceUrl, `${item.statCode}|${item.dataUrl}`)];
  }
  if (region === 'jp' && theme === 'affordability') {
    const {japanLiving} = await import('../japan-living-snapshot.js');
    const items = japanLiving.topics.find(topic => topic.id === 'spending').items;
    return ['food', 'housingcost'].map(id => {
      const item = items.find(item => item.id === id);
      return reading(id, `${item.label}（兩人或以上住戶，名義）`, item.unit, item.observations,
        'unknown', item.sourceUrl, `${item.statCode}|${item.dataUrl}`);
    });
  }
  if (region === 'world' && ['population', 'economy', 'employment', 'affordability'].includes(theme)) {
    const moduleName = {employment: 'labour', affordability: 'living'}[theme] || theme;
    const module = await import(`../world-economy-data/${moduleName}.js`);
    const series = module.worldEconomyTopics.series;
    const ids = {population: ['population'], economy: ['gdp', 'gdp-per-capita'],
      employment: ['unemployment'], affordability: ['food-insecurity-moderate-severe']}[theme];
    return ids.map(id => {
      const item = series[id];
      const divisor = id === 'population' ? 1e8 : id === 'gdp' ? 1e12 : 1;
      const unit = id === 'population' ? '億人' : id === 'gdp' ? '萬億美元' : item.unit;
      const label = id === 'food-insecurity-moderate-severe' ? '中度或嚴重糧食不安全人口比例' : item.label;
      return reading(id, label, unit, (item.data.WLD || []).map(([period, value, status, note]) => ({period, value: value === null ? null : value / divisor, status, note})), 'unknown', item.source);
    });
  }
  return [];
}
