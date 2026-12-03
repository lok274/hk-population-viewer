import {continentName, indicatorTopics} from './catalog.js?v=20261203-modules';
import {loadChapterSources} from './snapshots.js?v=20261203-modules';
import {createSeriesCard} from '../world-economy-ui.js?v=20261203-modules';

const chapterTopics = [...indicatorTopics.filter(([topic]) => topic !== 'geography'), ['governance', '治理']];

function governanceIntro(hasEvents) {
  const intro = document.createElement('p');
  intro.textContent = '分數綜合調查和專家評估。信賴區間反映估計的不確定性，分數的小幅變動未必足以判斷治理表現有變。';
  if (hasEvents) {
    const link = document.createElement('a');
    link.href = '#major-events';
    link.textContent = '查看近期重大事件與政策影響';
    intro.append(' ', link);
  }
  return intro;
}

export function mountEconomyChapters(root, economy) {
  const nav = root.querySelector('#country-chapters');
  const content = root.querySelector('#country-topics');
  const errorNotice = root.querySelector('#data-error');
  const snapshotDate = root.querySelector('#snapshot-date');
  const geography = root.querySelector('#geography-indicators');

  async function renderChapter(topic, label, details, panel) {
    if (details.dataset.loaded === 'true' || details.dataset.loading === 'true') return;
    details.dataset.loading = 'true';
    panel.textContent = '正在載入 ' + label + ' 指標…';

    const grid = document.createElement('div');
    grid.className = 'state-grid';
    const messages = [];

    function reportFailure(text, error) {
      const notice = document.createElement('p');
      notice.className = 'us-notice';
      notice.textContent = text;
      messages.push(notice);
      errorNotice.hidden = false;
      console.error(error);
    }

    for (const result of await loadChapterSources(topic)) {
      const {provider} = result;
      if (result.status === 'rejected') {
        reportFailure(provider + ' 部分指標暫時未能載入。', result.reason);
        continue;
      }
      const {series, databaseUpdatedAt} = result.value;
      for (const item of series) {
        try {
          grid.append(createSeriesCard(item, economy.code, provider));
        } catch (error) {
          reportFailure(item.label + '暫時未能載入。', error);
        }
      }
      if (provider === 'WDI') {
        snapshotDate.textContent = 'WDI 資料庫版本：' + databaseUpdatedAt + ' · 本經濟體位於' + continentName(economy.continent);
      }
    }
    panel.replaceChildren(...messages, grid);
    if (topic === 'governance') panel.prepend(governanceIntro(Boolean(root.querySelector('#major-events'))));
    details.dataset.loaded = String(messages.length === 0);
    details.dataset.loading = 'false';
  }

  function bindChapter(topic, label, details, panel) {
    const renderIfOpen = () => {
      if (details.open) renderChapter(topic, label, details, panel);
    };
    details.addEventListener('toggle', renderIfOpen);
    renderIfOpen();
  }

  if (geography) bindChapter('geography', '地理', geography, geography.querySelector('.world-topic-panel'));
  for (const [topic, label] of chapterTopics) {
    const details = document.createElement('details');
    details.className = 'world-topic-details';
    details.id = topic;
    const summary = document.createElement('summary');
    summary.textContent = label;
    const panel = document.createElement('div');
    panel.className = 'world-topic-panel';
    panel.textContent = '展開以載入本主題的十年趨勢、數據表及官方來源。';
    details.append(summary, panel);
    bindChapter(topic, label, details, panel);
    content.append(details);
    const link = document.createElement('a');
    link.href = '#' + topic;
    link.textContent = label;
    link.addEventListener('click', () => { details.open = true; });
    nav.append(link);
  }

  function openTopicFromHash() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target?.matches('details.world-topic-details')) return;
    target.open = true;
    return target;
  }
  openTopicFromHash()?.scrollIntoView();
  window.addEventListener('hashchange', openTopicFromHash);
}
