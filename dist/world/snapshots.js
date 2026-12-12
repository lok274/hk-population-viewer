const snapshotCache = new Map();
const sdgTopics = new Set(['labour', 'living', 'education', 'health', 'environment']);

export async function loadWorldTopic(topic) {
  if (!snapshotCache.has(topic)) {
    const pending = import('../world-economy-data/' + topic + '.js?v=20261210-outcomes')
      .then(module => {
        const snapshot = module.worldEconomyTopics;
        if (!snapshot || !snapshot.series || !snapshot.databaseUpdatedAt) throw new Error('Invalid topic snapshot: ' + topic);
        return snapshot;
      })
      .catch(error => {
        snapshotCache.delete(topic);
        throw error;
      });
    snapshotCache.set(topic, pending);
  }
  return snapshotCache.get(topic);
}

function defaultBundles(topic) {
  if (topic === 'logistics') return [['development-lpi-logistics', '世界銀行 LPI 2.0']];
  if (topic === 'financial-access') return [['development-findex-financial-access', '世界銀行 Global Findex']];
  const bundles = topic === 'governance' ? [['development-wgi-governance', 'WGI']] : [[topic, 'WDI']];
  if (sdgTopics.has(topic)) bundles.push(['development-sdg-' + topic, '聯合國 SDG']);
  if (topic === 'living') bundles.push(['development-fao-living', 'FAO']);
  if (topic === 'health') bundles.push(['development-who-health', 'WHO']);
  if (topic === 'industry') bundles.push(['development-enterprise-obstacles-industry', 'World Bank Enterprise Surveys']);
  if (topic === 'technology') bundles.push(['development-itu-technology', 'ITU']);
  return bundles;
}

export async function loadChapterSources({id: topic, bundles = defaultBundles(topic)}) {
  const results = await Promise.allSettled(bundles.map(async ([bundle, , filter]) => {
    const snapshot = await loadWorldTopic(bundle);
    const series = Object.values(snapshot.series).filter(filter ?? (item => item.topic === topic))
      .map(item => ({...item, snapshotCheckedAt: snapshot.checkedAt || null}));
    if (!series.length) throw new Error('Topic has no series: ' + topic);
    if (topic === 'geography') {
      const population = loadWorldTopic('population').then(data =>
        ({...data.series['pop-urban'], snapshotCheckedAt: data.checkedAt || null}));
      const environment = loadWorldTopic('environment').then(data =>
        ({...data.series.forest, snapshotCheckedAt: data.checkedAt || null}));
      series.push(...await Promise.all([population, environment]));
    }
    return {series, checkedAt: snapshot.checkedAt || null, databaseUpdatedAt: snapshot.databaseUpdatedAt};
  }));
  return results.map((result, index) => ({...result, provider: bundles[index][1]}));
}

export async function loadIndicator(meta) {
  const snapshot = await loadWorldTopic(meta.snapshot ?? meta.topic);
  const item = snapshot.series[meta.id];
  if (!item) throw new Error('Series missing: ' + meta.id);
  return {item, databaseUpdatedAt: item.databaseUpdatedAt || snapshot.databaseUpdatedAt};
}
