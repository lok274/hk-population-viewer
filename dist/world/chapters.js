import {continentName, indicatorTopics} from './catalog.js?v=20261203-development-depth';
import {loadChapterSources} from './snapshots.js?v=20261203-development-depth';
import {resourceChapter} from './resource-sections.js?v=20261203-development-depth';
import {createYearReadings, developmentChapters} from './development-chapters.js?v=20261203-more-survival';
import {createSeriesCard} from '../world-economy-ui.js?v=20261203-more-survival';

import {developmentDepthChapters} from './development-depth.js?v=20261203-more-survival';

const standardChapters = [
  ...indicatorTopics.filter(([id]) => id !== 'geography')
    .map(([id, label]) => id === resourceChapter.id ? resourceChapter : {id, label}),
  {id: 'governance', label: '治理'}
];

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

  async function renderChapter(chapter, details, panel) {
    const {id: topic, label, groupMissing, description, showYearReadings} = chapter;
    if (details.dataset.loaded === 'true' || details.dataset.loading === 'true') return;
    details.dataset.loading = 'true';
    panel.textContent = '正在載入 ' + label + ' 指標…';

    const grid = document.createElement('div');
    grid.className = 'state-grid';
    const messages = [];
    const readingSeries = [];
    const withoutValue = document.createElement('div');
    withoutValue.className = 'state-grid';

    function reportFailure(text, error) {
      const notice = document.createElement('p');
      notice.className = 'us-notice';
      notice.textContent = text;
      messages.push(notice);
      errorNotice.hidden = false;
      console.error(error);
    }

    for (const result of await loadChapterSources(chapter)) {
      const {provider} = result;
      if (result.status === 'rejected') {
        reportFailure(provider + ' 部分指標暫時未能載入。', result.reason);
        continue;
      }
      const {series, databaseUpdatedAt} = result.value;
      for (const item of series) {
        try {
          const hasValue = !groupMissing || item.data?.[economy.code]?.some(row => row[1] !== null);
          const target = hasValue ? grid : withoutValue;
          target.append(createSeriesCard(item, economy.code, provider));
          if (showYearReadings) readingSeries.push(item);
        } catch (error) {
          reportFailure(item.label + '暫時未能載入。', error);
        }
      }
      if (provider === 'WDI') {
        snapshotDate.textContent = 'WDI 資料庫版本：' + databaseUpdatedAt + ' · 本經濟體位於' + continentName(economy.continent);
      }
    }
    const readings = showYearReadings
      ? createYearReadings(readingSeries, economy.code, label, chapter.readingsLabel) : null;
    panel.replaceChildren(...messages);
    if (readings) panel.append(readings);
    panel.append(grid);
    if (withoutValue.childElementCount) {
      if (!grid.childElementCount) {
        const noValues = document.createElement('p');
        noValues.textContent = '所列期間暫無這個經濟體的數值。';
        panel.append(noValues);
      }
      const disclosure = document.createElement('details');
      disclosure.className = 'world-topic-details';
      const summary = document.createElement('summary');
      summary.textContent = '查看缺數項目（' + withoutValue.childElementCount + '）';
      disclosure.append(summary, withoutValue);
      panel.append(disclosure);
    }
    if (topic === 'governance') panel.prepend(governanceIntro(Boolean(root.querySelector('#major-events'))));
    if (description) {
      const intro = document.createElement('p');
      intro.textContent = description;
      panel.prepend(intro);
    }
    details.dataset.loaded = String(messages.length === 0);
    details.dataset.loading = 'false';
  }

  function bindChapter(chapter, details, panel) {
    const renderIfOpen = () => {
      if (details.open) renderChapter(chapter, details, panel);
    };
    details.addEventListener('toggle', renderIfOpen);
    renderIfOpen();
  }

  if (geography) {
    bindChapter({id: 'geography', label: '地理'}, geography, geography.querySelector('.world-topic-panel'));
  }

  function createChapter(chapter) {
    const {id, label, description, sections, createCase, createSupplement} = chapter;
    const details = document.createElement('details');
    details.className = 'world-topic-details';
    details.id = id;
    const summary = document.createElement('summary');
    summary.textContent = label;
    const panel = document.createElement('div');
    panel.className = 'world-topic-panel';
    details.append(summary);
    const supplement = createSupplement?.();
    if (supplement) details.append(supplement);
    details.append(panel);
    if (sections) {
      const intro = document.createElement('p');
      intro.textContent = description;
      panel.append(intro);
      const example = createCase?.(economy.code);
      if (example) panel.append(example);
      panel.append(...sections.map(createChapter));
    } else {
      panel.textContent = '展開以載入走勢、數據表及官方來源。';
      bindChapter(chapter, details, panel);
    }
    return details;
  }

  const chapterTopics = [...developmentChapters, ...developmentDepthChapters(economy.code), ...standardChapters];
  for (const chapter of chapterTopics) {
    const details = createChapter(chapter);
    content.append(details);
    const link = document.createElement('a');
    link.href = '#' + chapter.id;
    link.textContent = chapter.label;
    link.addEventListener('click', () => { details.open = true; });
    nav.append(link);
  }

  function openTopicFromHash() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target?.matches('details.world-topic-details')) return;
    for (let chapter = target; chapter; chapter = chapter.parentElement.closest('details.world-topic-details')) {
      chapter.open = true;
    }
    target.scrollIntoView();
  }
  openTopicFromHash();
  window.addEventListener('hashchange', openTopicFromHash);
}
