const snapshotCache = new Map();
const sdgTopics = new Set(['labour', 'living', 'education', 'health', 'environment']);

export async function loadWorldTopic(topic) {
  if (!snapshotCache.has(topic)) {
    const pending = import('../world-economy-data/' + topic + '.js?v=20261203-development-depth')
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
  const bundles = topic === 'governance' ? [['development-wgi-governance', 'WGI']] : [[topic, 'WDI']];
  if (sdgTopics.has(topic)) bundles.push(['development-sdg-' + topic, '聯合國 SDG']);
  return bundles;
}

export async function loadChapterSources({id: topic, bundles = defaultBundles(topic)}) {
  const results = await Promise.allSettled(bundles.map(async ([bundle, , filter]) => {
    const snapshot = await loadWorldTopic(bundle);
    const series = Object.values(snapshot.series).filter(filter ?? (item => item.topic === topic));
    if (!series.length) throw new Error('Topic has no series: ' + topic);
    if (topic === 'geography') {
      const population = loadWorldTopic('population').then(data => data.series['pop-urban']);
      const environment = loadWorldTopic('environment').then(data => data.series.forest);
      series.push(...await Promise.all([population, environment]));
    }
    return {series, databaseUpdatedAt: snapshot.databaseUpdatedAt};
  }));
  return results.map((result, index) => ({...result, provider: bundles[index][1]}));
}

export async function loadIndicator(meta) {
  const snapshot = await loadWorldTopic(meta.snapshot ?? meta.topic);
  const item = snapshot.series[meta.id];
  if (!item) throw new Error('Series missing: ' + meta.id);
  return {item, databaseUpdatedAt: item.databaseUpdatedAt || snapshot.databaseUpdatedAt};
}
