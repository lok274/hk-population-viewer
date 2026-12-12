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

async function societyCard(region, title, bars = false) {
  let html = typeof document === 'undefined'
    ? await (await import('node:fs/promises')).readFile(new URL(`../${region}-society.html`, import.meta.url), 'utf8')
    : document.documentElement.outerHTML;
  const marker = `<h3>${title}</h3>`;
  if (typeof document !== 'undefined' && !html.includes(marker)) {
    const response = await fetch(new URL(`../${region}-society.html`, import.meta.url), {cache: 'no-cache'});
    if (!response.ok) throw new Error(`Society page unavailable: ${region} (${response.status})`);
    html = await response.text();
  }
  const index = html.indexOf(marker);
  const start = html.lastIndexOf('<article', index);
  const end = html.indexOf('</article>', index);
  if (index < 0 || start < 0 || end < 0) throw new Error(`Society card not found: ${region}/${title}`);
  const card = html.slice(start, end);
  const source = /<a href="(https:[^"]+)"/.exec(card)?.[1];
  if (!source) throw new Error(`Society source missing: ${region}/${title}`);
  const scope = [...card.matchAll(/<p(?:\s[^>]*)?>([\s\S]*?)<\/p>/g)]
    .map(match => match[1].replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim())
    .filter(Boolean).slice(0, 2).join('；');
  const status = /最終/.test(scope) ? '官方最終數字' : /估算|估計/.test(scope) ? '官方估算' : '來源未列發布狀態';
  if (bars) {
    const sex = bars === 'sex';
    const period = sex ? /data-observed-period="(\d{4})"/.exec(card)?.[1] : null;
    const observations = [...card.matchAll(sex
      ? /<span>(男性|女性)<\/span>\s*<strong>([\d,.]+)/g
      : /<span>(\d{4})<\/span>\s*<strong>([\d,.]+)/g)]
      .map(match => ({period: sex ? period : match[1], label: sex ? match[1] : '',
        value: Number(match[2].replaceAll(',', '')), status, note: scope}));
    if (sex && (!period || observations.length !== 2)) throw new Error(`Society sex observations missing: ${region}/${title}`);
    if (!observations.length) throw new Error(`Society observations missing: ${region}/${title}`);
    return {source, observations};
  }
  const period = /data-observed-period="(\d{4})"/.exec(card)?.[1];
  const value = /class="society-stat"[^>]*>\s*([\d,.]+)/.exec(card)?.[1];
  if (!period || !value) throw new Error(`Society observation missing: ${region}/${title}`);
  return {source, observations: [{period, value: Number(value.replaceAll(',', '')), status, note: scope}]};
}

export async function getAnalysisReadings(region, theme) {
  if (region === 'hk' && theme === 'population') {
    const {records} = await import('../population-data.js');
    const source = records.at(-1).total.source.url;
    return [reading('population', '年中總人口', '人', records.map(row => ({period: row.year, value: row.total.thousands * 1000, status: row.total.status})), 'unknown', source),
      reading('age-65-plus', '65 歲或以上人口', '人', records.map(row => ({period: row.year, value: row.age.age65plus * 1000, status: row.age.status})), 'unknown', source)];
  }
  if (region === 'hk' && theme === 'economy') {
    const {economy} = await import('../economic-data.js');
    return [reading('gdp-growth', '全年實質 GDP 增長率', '%', economy.annualRealGrowth.map(row => ({period: row.year, value: row.percent, status: row.status})), 'unknown', economy.annualRealGrowth.at(-1).source.url),
      reading('gdp-nominal', '全年現價 GDP', economy.annualSnapshot.currentPriceGdp.unit,
        [{period: economy.annualSnapshot.year, value: economy.annualSnapshot.currentPriceGdp.value, status: economy.annualSnapshot.currentPriceGdp.status}],
        'unknown', economy.annualSnapshot.currentPriceGdp.source.url)];
  }
  if (region === 'hk' && theme === 'prices') {
    const {getIndicator} = await import('../indicator-data.js');
    const prices = getIndicator('inflation');
    return [reading('cpi-annual', '全年綜合消費物價變動', '%', prices.annual.map(row => ({
      period: row.period.year, value: row.value, status: row.status, note: row.basis
    })), 'not-seasonally-adjusted', prices.annual.at(-1).source.url),
    reading('cpi-monthly', '單月綜合消費物價按年變動', '%', [{
      period: `${prices.latestYoY.period.year}-${String(prices.latestYoY.period.month).padStart(2, '0')}`,
      value: prices.latestYoY.value, status: prices.latestYoY.status, note: prices.latestYoY.basis
    }], 'not-seasonally-adjusted', prices.latestYoY.source.url)];
  }
  if (region === 'hk' && theme === 'income') {
    globalThis.window ||= globalThis;
    await import('../hk-living-snapshot.js');
    const income = window.LIVING_SNAPSHOT.income;
    return income.rows.filter(row => ['全部家庭住戶', '公營租住房屋', '私人永久性房屋'].includes(row.label))
      .map(row => reading(row.label === '全部家庭住戶' ? 'household-income' : `household-income-${row.label}`,
        `${row.label}每月入息中位數`, income.unit,
        [{period: income.period, value: row.value, status: row.status}], 'unknown', income.source));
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
    const privateHousing = housing.rows.find(row => row.label === '私人房屋');
    return [reading('housing-outlay', '全部住戶平均每月住屋開支', housing.unit,
      [{period: housing.period, value: all?.value ?? null, status: all?.status}], 'unknown', housing.source),
      reading('private-housing-outlay', '私人房屋平均每月住屋開支', housing.unit,
        [{period: housing.period, value: privateHousing?.value ?? null, status: privateHousing?.status}], 'unknown', housing.source)];
  }
  if (region === 'hk' && theme === 'industry') {
    const {getIndicator} = await import('../indicator-data.js');
    const trade = getIndicator('trade');
    return ['exports', 'imports'].map(id => reading(id, id === 'exports' ? '商品整體出口（離岸價）' : '商品進口（到岸價）',
      '百萬港元', trade.monthly.map(row => ({period: `${row[id].period.year}-${String(row[id].period.month).padStart(2, '0')}`,
        value: row[id].value, status: row[id].status, note: row[id].basis})), 'unknown', trade.monthly.at(-1)[id].source.url));
  }
  if (region === 'hk' && theme === 'environment') {
    const emissions = await societyCard('hk', '溫室氣體排放總量');
    const infant = await societyCard('hk', '嬰兒死亡率');
    return [reading('emissions', '溫室氣體排放總量', '千公噸 CO₂ 當量', emissions.observations, 'unknown', emissions.source),
      reading('infant-mortality', '嬰兒死亡率', '每千名登記活產', infant.observations, 'unknown', infant.source)];
  }
  if (region === 'hk' && theme === 'health') {
    const life = await societyCard('hk', '出生時預期壽命', 'sex');
    const infant = await societyCard('hk', '嬰兒死亡率');
    return [...life.observations.map(row => reading(`life-expectancy-${row.label}`, `${row.label}出生時預期壽命`, '歲', [row],
      'unknown', life.source)),
    reading('infant-mortality', '嬰兒死亡率', '每千名登記活產', infant.observations, 'unknown', infant.source)];
  }
  if (region === 'us' && theme === 'population') {
    globalThis.window ||= globalThis;
    await import('../us-population-snapshot.js');
    const population = window.US_POPULATION_SNAPSHOT.population;
    return [reading('population', '7 月 1 日居住人口估計', '人', population.observations.map(row => ({period: row.year, value: row.total})), 'unknown', population.sourceUrl),
      reading('age-65-plus', '65 歲或以上人口', '人', population.observations.map(row => ({
        period: row.year, value: row.age.find(group => group.label === '65 歲或以上')?.value ?? null
      })), 'unknown', population.sourceUrl)];
  }
  if (region === 'us' && theme === 'economy') {
    const {getTopic} = await import('../us-economy-data.js');
    const gdp = getTopic('output').series.gdpAnnual;
    const nominal = getTopic('output').series.gdpNominal;
    return [reading('gdp-growth', gdp.labelZh, gdp.unit, gdp.observations, 'unknown', gdp.source.url),
      reading('gdp-nominal', nominal.labelZh, nominal.unit, nominal.observations, 'unknown', nominal.source.url)];
  }
  if (region === 'us' && theme === 'prices') {
    const {getTopic} = await import('../us-economy-data.js');
    const {cpi, coreCpi} = getTopic('prices').series;
    return [cpi, coreCpi].map(item => reading(item.id, item.labelZh, item.unit,
      item.observations, item.seasonalAdjustment, item.source.url,
      `${item.source.code}|${item.source.dataUrl}`));
  }
  if (region === 'us' && theme === 'income') {
    const {getTopic} = await import('../us-economy-data.js');
    const income = getTopic('households').series.disposableIncome;
    const consumption = getTopic('households').series.consumption;
    return [reading('disposable-income', `${income.labelZh}（季調、年率水平）`, income.unit, income.observations, income.seasonalAdjustment, income.source.url),
      reading('consumption', `${consumption.labelZh}（季調、年率水平）`, consumption.unit,
        consumption.observations, consumption.seasonalAdjustment, consumption.source.url)];
  }
  if (region === 'us' && theme === 'employment') {
    const {getTopic} = await import('../us-economy-data.js');
    const series = getTopic('labour').series.unemployment;
    const participation = getTopic('labour').series.participation;
    return [reading('unemployment', series.labelZh, series.unit, series.observations,
      series.seasonalAdjustment, series.source.url, `${series.source.code}|${series.source.dataUrl}`),
      reading('participation', participation.labelZh, participation.unit, participation.observations,
        participation.seasonalAdjustment, participation.source.url,
        `${participation.source.code}|${participation.source.dataUrl}`)];
  }
  if (region === 'us' && theme === 'affordability') {
    globalThis.window ||= globalThis;
    await import('../us-living-snapshot.js');
    const rows = window.US_LIVING_SNAPSHOT.observations;
    const burden = reading('renter-burden', '租金佔收入至少 30% 的租住單位', '%', rows.map(row => ({
      period: row.period,
      value: Math.round(row.renterBurdened / (row.renterTotal - row.renterNotComputed) * 1000) / 10,
      note: `分子 ${row.renterBurdened}；可計算比例的分母 ${row.renterTotal - row.renterNotComputed}；來源 ${row.sources.B25070}`
    })), 'overlapping-five-year', rows.at(-1).sources.B25070);
    return [burden, reading('renter-computable', '可計算租金收入比例的租住單位', '個租住單位',
      rows.map(row => ({period: row.period, value: row.renterTotal - row.renterNotComputed})),
      'overlapping-five-year', rows.at(-1).sources.B25070)];
  }
  if (region === 'us' && theme === 'industry') {
    const {getTopic} = await import('../us-economy-data.js');
    const exports = getTopic('trade').series.exports;
    const production = getTopic('production').series.industry;
    return [exports, production].map(item => reading(item.id, item.labelZh, item.unit,
      item.observations, item.seasonalAdjustment, item.source.url, `${item.source.code}|${item.source.dataUrl}`));
  }
  if (region === 'us' && theme === 'environment') {
    const emissions = await societyCard('us', '溫室氣體排放總量', true);
    const infant = await societyCard('us', '嬰兒死亡率');
    return [reading('emissions', '溫室氣體排放總量', '百萬公噸 CO₂ 當量', emissions.observations, 'unknown', emissions.source),
      reading('infant-mortality', '嬰兒死亡率', '每十萬活產', infant.observations, 'unknown', infant.source)];
  }
  if (region === 'us' && theme === 'health') {
    const life = await societyCard('us', '出生時預期壽命', 'sex');
    const infant = await societyCard('us', '嬰兒死亡率');
    return [...life.observations.map(row => reading(`life-expectancy-${row.label}`, `${row.label}出生時預期壽命`, '歲', [row],
      'unknown', life.source)),
    reading('infant-mortality', '嬰兒死亡率', '每十萬活產', infant.observations, 'unknown', infant.source)];
  }
  if (region === 'cn' && theme === 'population') {
    const {chinaPopulation} = await import('../china-population-snapshot.js');
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const older = chinaSnapshot.topics.find(topic => topic.id === 'population').series.find(item => item.id === 'age-60-plus');
    return [reading('population', '年末人口', '萬人', chinaPopulation.population, 'unknown', chinaPopulation.population.at(-1).sourceUrl),
      reading('age-60-plus', older.label, older.unit, [older], 'unknown', older.sourceUrl)];
  }
  if (region === 'cn' && theme === 'economy') {
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const economy = chinaSnapshot.topics.find(topic => topic.id === 'economy').series;
    const growth = economy.find(item => item.id === 'gdp-annual-growth');
    const nominal = economy.find(item => item.id === 'gdp-annual');
    return [reading('gdp-growth', growth.label, growth.unit, [growth], 'unknown', growth.sourceUrl),
      reading('gdp-nominal', nominal.label, nominal.unit, [nominal], 'unknown', nominal.sourceUrl)];
  }
  if (region === 'cn' && theme === 'prices') {
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const items = chinaSnapshot.topics.find(topic => topic.id === 'living').series;
    return ['cpi', 'cpi-core'].map(id => {
      const item = items.find(row => row.id === id);
      return reading(id, item.label, item.unit, [item], 'unknown', item.sourceUrl);
    });
  }
  if (region === 'cn' && theme === 'income') {
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const income = chinaSnapshot.topics.find(topic => topic.id === 'living').series.find(item => item.id === 'income-national');
    const median = chinaSnapshot.topics.find(topic => topic.id === 'living').series.find(item => item.id === 'income-median');
    return [reading('disposable-income', income.label, income.unit, [income], 'unknown', income.sourceUrl),
      reading('income-median', median.label, median.unit, [median], 'unknown', median.sourceUrl)];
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
    const food = window.LIVING_SNAPSHOT.consumption.rows.find(row => row.label === '食品煙酒');
    return [reading('housing-outlay', row.label, housing.unit,
      [{period: housing.period, value: row.value, status: row.status}], 'unknown', housing.source),
      reading('food-outlay', '人均食品煙酒消費支出', window.LIVING_SNAPSHOT.consumption.unit,
        [{period: window.LIVING_SNAPSHOT.consumption.period, value: food?.value ?? null, status: food?.status}],
        'unknown', window.LIVING_SNAPSHOT.consumption.source)];
  }
  if (region === 'cn' && theme === 'industry') {
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const items = chinaSnapshot.topics.find(topic => topic.id === 'economy').series;
    return ['exports', 'secondary-gdp'].map(id => {
      const item = items.find(item => item.id === id);
      return reading(id, item.label, item.unit, [item], 'unknown', item.sourceUrl);
    });
  }
  if (region === 'cn' && theme === 'environment') {
    const {chinaSnapshot} = await import('../china-snapshot.js');
    const items = ['environment', 'health'].map(id => chinaSnapshot.topics.find(topic => topic.id === id).series);
    return ['pm25', 'life-expectancy'].map((id, index) => {
      const item = items[index].find(item => item.id === id);
      return reading(id, item.label, item.unit, [item], 'unknown', item.sourceUrl);
    });
  }
  if (region === 'jp' && theme === 'population') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const item = japanSnapshot.topics.find(topic => topic.id === 'population').items.find(row => row.id === 'population');
    const older = japanSnapshot.topics.find(topic => topic.id === 'population').items.find(row => row.id === 'population-elderly');
    return [reading('population', item.label, item.unit, item.observations, 'unknown', item.sourceUrl),
      reading('age-65-plus', older.label, older.unit, older.observations, 'unknown', older.sourceUrl)];
  }
  if (region === 'jp' && theme === 'economy') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const topics = japanSnapshot.topics;
    const gdp = topics.find(topic => topic.id === 'economy').items.find(item => item.id === 'gdp-nominal');
    const growth = topics.find(topic => topic.id === 'economy').items.find(item => item.id === 'gdp-growth');
    return [reading('gdp', gdp.label, gdp.unit, gdp.observations, 'unknown', gdp.sourceUrl),
      reading('gdp-growth', growth.label, growth.unit, growth.observations, 'unknown', growth.sourceUrl)];
  }
  if (region === 'jp' && theme === 'prices') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const item = japanSnapshot.topics.find(topic => topic.id === 'economy').items.find(row => row.id === 'cpi');
    return [reading('cpi', item.label, item.unit, item.observations, 'unknown', item.sourceUrl,
      `${item.statCode}|${item.dataUrl}`)];
  }
  if (region === 'jp' && theme === 'income') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const topics = japanSnapshot.topics;
    const wages = topics.find(topic => topic.id === 'living').items.find(item => item.id === 'earnings');
    const cpi = japanSnapshot.topics.find(topic => topic.id === 'economy').items.find(item => item.id === 'cpi');
    return [reading('earnings', wages.label, wages.unit, wages.observations, 'unknown', wages.sourceUrl),
      reading('cpi', cpi.label, cpi.unit, cpi.observations, 'unknown', cpi.sourceUrl)];
  }
  if (region === 'jp' && theme === 'employment') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const item = japanSnapshot.topics.find(topic => topic.id === 'economy').items.find(item => item.id === 'unemployment');
    const employed = japanSnapshot.topics.find(topic => topic.id === 'economy').items.find(row => row.id === 'employed');
    return [reading('unemployment', '完全失業率（季節調整値）', item.unit, item.observations,
      'unknown', item.sourceUrl, `${item.statCode}|${item.dataUrl}`),
      reading('employed', employed.label, employed.unit, employed.observations, 'unknown', employed.sourceUrl,
        `${employed.statCode}|${employed.dataUrl}`)];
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
  if (region === 'jp' && theme === 'industry') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const items = japanSnapshot.topics.find(topic => topic.id === 'economy').items;
    return ['exports', 'imports'].map(id => {
      const item = items.find(item => item.id === id);
      return reading(id, item.label, item.unit, item.observations, 'unknown', item.sourceUrl,
        `${item.statCode}|${item.dataUrl}`);
    });
  }
  if (region === 'jp' && theme === 'environment') {
    const {japanSnapshot} = await import('../japan-snapshot.js');
    const topics = japanSnapshot.topics;
    return [['environment', 'emissions'], ['health', 'physicians']].map(([topic, id]) => {
      const item = topics.find(row => row.id === topic).items.find(row => row.id === id);
      return reading(id, item.label, item.unit, item.observations, 'unknown', item.sourceUrl,
        `${item.statCode}|${item.dataUrl}`);
    });
  }
  if (region === 'world' && (theme === 'industry' || theme === 'environment')) {
    const specs = theme === 'industry' ? [['economy', 'trade'], ['industry', 'manufacturing']]
      : [['environment', 'emissions'], ['health', 'life-expectancy']];
    return Promise.all(specs.map(async ([moduleName, id]) => {
      const module = await import(`../world-economy-data/${moduleName}.js`);
      const item = module.worldEconomyTopics.series[id];
      const series = reading(id, theme === 'industry' ? `${item.label}（佔 GDP）` : item.label,
        theme === 'industry' ? '%' : item.unit, (item.data.WLD || []).map(([period, value, status, note]) =>
          ({period, value, status, note})), 'unknown', item.source);
      if (theme === 'industry') series.comparisonAllowed = false;
      return series;
    }));
  }
  if (region === 'world' && ['population', 'economy', 'employment', 'affordability'].includes(theme)) {
    const moduleName = {employment: 'labour', affordability: 'living'}[theme] || theme;
    const module = await import(`../world-economy-data/${moduleName}.js`);
    const series = module.worldEconomyTopics.series;
    const ids = {population: ['population', 'age-older'], economy: ['gdp', 'gdp-per-capita'],
      employment: ['unemployment', 'participation'], affordability: ['food-insecurity-moderate-severe']}[theme];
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
