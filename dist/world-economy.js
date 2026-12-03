import {worldEconomyCatalog} from './world-economies-catalog.js?v=20261203-development';
import {continentName, createSeriesCard, economyName, loadWorldTopic} from './world-economy-ui.js?v=20261203-development';

const code = document.body.dataset.economyCode;
const economy = worldEconomyCatalog.economies.find(item => item.code === code);
const errorNotice = document.querySelector('#data-error');
const topicList = [
  ['population', '人口'], ['economy', '經濟'], ['prices', '物價'], ['labour', '就業'],
  ['living', '民生'], ['education', '教育'], ['health', '健康'], ['fiscal', '公共財政'],
  ['industry', '行業'], ['technology', '科技'], ['environment', '環境'], ['energy', '能源'], ['governance', '治理']
];
const sdgTopics = new Set(['labour', 'living', 'education', 'health', 'environment']);

function localDetail(code) {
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

async function renderTopic(topic, label, section, details) {
  if (details.dataset.loaded === 'true' || details.dataset.loading === 'true') return;
  details.dataset.loading = 'true';
  section.textContent = '正在載入 ' + label + ' 指標…';
  const bundles = topic === 'governance' ? [['development-wgi-governance', 'WGI']] : [[topic, 'WDI']];
  if (sdgTopics.has(topic)) bundles.push(['development-sdg-' + topic, '聯合國 SDG']);
  const snapshots = await Promise.allSettled(bundles.map(([bundle]) => loadWorldTopic(bundle)));
  const grid = document.createElement('div');
  grid.className = 'state-grid';
  const messages = [];

  for (const [index, snapshot] of snapshots.entries()) {
    const provider = bundles[index][1];
    try {
      if (snapshot.status === 'rejected') throw snapshot.reason;
      const items = Object.values(snapshot.value.series).filter(item => item.topic === topic);
      if (!items.length) throw new Error('Topic has no series: ' + topic);
      if (topic === 'geography') {
        const population = loadWorldTopic('population').then(data => data.series['pop-urban']);
        const environment = loadWorldTopic('environment').then(data => data.series.forest);
        items.push(...await Promise.all([population, environment]));
      }
      for (const item of items) {
        try {
          grid.append(createSeriesCard(item, code, provider));
        } catch (error) {
          const notice = document.createElement('p');
          notice.className = 'us-notice';
          notice.textContent = item.label + '暫時未能載入。';
          messages.push(notice);
          errorNotice.hidden = false;
          console.error(error);
        }
      }
      if (provider === 'WDI') {
        document.querySelector('#snapshot-date').textContent = 'WDI 資料庫版本：' + snapshot.value.databaseUpdatedAt + ' · 本經濟體位於' + continentName(economy.continent);
      }
    } catch (error) {
      const notice = document.createElement('p');
      notice.className = 'us-notice';
      notice.textContent = provider + ' 部分指標暫時未能載入。';
      messages.push(notice);
      errorNotice.hidden = false;
      console.error(error);
    }
  }
  section.replaceChildren(...messages, grid);
  if (topic === 'governance') {
    const intro = document.createElement('p');
    intro.textContent = '分數綜合調查和專家評估。信賴區間反映估計的不確定性，分數的小幅變動未必足以判斷治理表現有變。';
    if (document.getElementById('major-events')) {
      const link = document.createElement('a');
      link.href = '#major-events';
      link.textContent = '查看近期重大事件與政策影響';
      intro.append(' ', link);
    }
    section.prepend(intro);
  }
  details.dataset.loaded = String(messages.length === 0);
  details.dataset.loading = 'false';
}

if (!economy) {
  errorNotice.hidden = false;
} else {
  const name = economyName(code);
  document.title = name + '｜全球經濟體數據';
  document.querySelector('#page-title').textContent = name + '數據';
  document.querySelector('#snapshot-date').textContent = '經濟體代碼：' + code + ' · ' + continentName(economy.continent) + ' · WDI 各指標按實際期間顯示';
  const crumb = document.querySelector('.level-breadcrumb');
  if (crumb) crumb.textContent = '所在位置：各地總覽 / 全球 / 世界與七大洲 / ' + name;
  const detail = localDetail(code);
  const detailSlot = document.querySelector('#regional-detail-link');
  if (detail) {
    const link = document.createElement('a');
    link.href = detail[0];
    link.textContent = '前往' + detail[1] + ' ↗';
    detailSlot.append(link);
    detailSlot.hidden = false;
  }
  const nav = document.querySelector('#country-chapters');
  const content = document.querySelector('#country-topics');
  const geography = document.querySelector('#geography-indicators');
  if (geography) {
    const panel = geography.querySelector('.world-topic-panel');
    geography.addEventListener('toggle', () => {
      if (geography.open) renderTopic('geography', '地理', panel, geography);
    });
    if (geography.open) renderTopic('geography', '地理', panel, geography);
  }
  for (const [topic, label] of topicList) {
    const details = document.createElement('details');
    details.className = 'world-topic-details';
    details.id = topic;
    const summary = document.createElement('summary');
    summary.textContent = label;
    const panel = document.createElement('div');
    panel.className = 'world-topic-panel';
    panel.textContent = '展開以載入本主題的十年趨勢、數據表及官方來源。';
    details.append(summary, panel);
    details.addEventListener('toggle', () => {
      if (details.open) renderTopic(topic, label, panel, details);
    });
    content.append(details);
    const link = document.createElement('a');
    link.href = '#' + topic;
    link.textContent = label;
    link.addEventListener('click', () => { details.open = true; });
    nav.append(link);
  }
  function openTopicFromHash() {
    const target = document.getElementById(location.hash.slice(1));
    if (target?.matches('details.world-topic-details')) target.open = true;
    return target;
  }
  const initialTopic = openTopicFromHash();
  if (initialTopic?.matches('details.world-topic-details')) initialTopic.scrollIntoView();
  window.addEventListener('hashchange', openTopicFromHash);
}
