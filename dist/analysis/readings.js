function reading(id, label, unit, observations, adjustment, source) {
  const rows = observations.map(row => ({
    period: String(row.period), value: row.value, flag: row.flag || '', status: row.status || '',
    note: row.note || '', missingReason: row.missingReason || '', releaseDate: row.releaseDate || ''
  }));
  return {id, label, unit, observations: rows, adjustment, source};
}

export function readingFingerprint(series) {
  const value = JSON.stringify([series.unit, series.adjustment, series.source,
    series.observations.map(row => [row.period, row.value, row.flag, row.status, row.note, row.missingReason, row.releaseDate])]);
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
  if (region === 'world' && (theme === 'population' || theme === 'economy')) {
    const module = await import(`../world-economy-data/${theme}.js`);
    const series = module.worldEconomyTopics.series;
    const ids = theme === 'population' ? ['population'] : ['gdp', 'gdp-per-capita'];
    return ids.map(id => {
      const item = series[id];
      const divisor = id === 'population' ? 1e8 : id === 'gdp' ? 1e12 : 1;
      const unit = id === 'population' ? '億人' : id === 'gdp' ? '萬億美元' : item.unit;
      return reading(id, item.label, unit, (item.data.WLD || []).map(([period, value, status, note]) => ({period, value: value === null ? null : value / divisor, status, note})), 'unknown', item.source);
    });
  }
  return [];
}
