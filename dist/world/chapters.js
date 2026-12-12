import {indicatorTopics} from './catalog.js?v=20261210-world-five';
import {loadChapterSources} from './snapshots.js?v=20261212-reading-ui';
import {resourceChapter} from './resource-sections.js?v=20261203-development-depth';
import {createYearReadings, developmentChapters} from './development-chapters.js?v=20261212-reading-ui';
import {createSeriesCard} from '../world-economy-ui.js?v=20261212-reading-ui';
import {createWorldReadingGuide} from './reading-guide.js?v=20261212-reading-ui';
import {createNationalOfficialPanel} from './national-official.js?v=20261212-national-core';

import {developmentDepthChapters} from './development-depth.js?v=20261212-reading-ui';
import {paymentChapter} from './fast-payments.js?v=20261208';
import {migrationChapter} from './migration-chapter.js?v=20261210-world-five';
import {ethnicityChapter} from './ethnicity.js?v=20261210-outcomes';

const standardChapters = [
  ...indicatorTopics.filter(([id]) => id !== 'geography')
    .map(([id, label]) => id === resourceChapter.id ? resourceChapter : {id, label}),
  {id: 'financial-access', label: '金融服務與付款'},
  {id: 'governance', label: '治理'},
  {id: 'logistics', label: '物流與供應鏈'}
];

const featuredSeries = {
  population: ['population', 'pop-growth', 'age-young', 'age-older'],
  economy: ['gdp', 'gdp-growth', 'gdp-per-capita', 'trade'],
  prices: ['inflation', 'cpi-index'],
  labour: ['unemployment', 'participation', 'employment-to-population', 'unemployment-youth'],
  living: ['gini', 'poverty-international', 'food-insecurity-moderate-severe', 'intentional-homicides'],
  'financial-access': ['findex-account-all', 'findex-digital-payment-all', 'findex-emergency-funds-all', 'findex-account-women'],
  health: ['life-expectancy', 'healthy-life-expectancy', 'infant-mortality', 'health-spending'],
  education: ['primary-enrolment', 'secondary-enrolment', 'lower-secondary-reading-proficiency', 'lower-secondary-math-proficiency'],
  industry: ['agriculture', 'industry', 'manufacturing', 'services'],
  fiscal: ['fiscal-revenue', 'fiscal-expense', 'fiscal-debt', 'tax-revenue'],
  environment: ['emissions', 'emissions-per-capita', 'forest', 'pm25'],
  energy: ['renewable', 'electricity', 'fossil-electricity', 'clean-cooking'],
  resources: ['total-natural-resource-rents', 'oil-rents', 'mineral-rents', 'renewable-freshwater'],
  technology: ['internet', 'rd', 'broadband', 'resident-patents']
};

function governanceIntro(hasEvents) {
  const intro = document.createElement('p');
  intro.textContent = '分數綜合調查和專家評估。信賴區間反映估計的不確定性，分數的小幅變動未必足以判斷治理表現有變。';
  if (hasEvents) {
    const link = document.createElement('a');
    link.href = '#major-events';
    link.textContent = '查看發展事件選例';
    intro.append(' ', link);
  }
  return intro;
}

export function mountEconomyChapters(root, economy) {
  const nav = root.querySelector('#country-chapters');
  const content = root.querySelector('#country-topics');
  const errorNotice = root.querySelector('#data-error');
  const geography = root.querySelector('#geography-indicators');

  async function renderChapter(chapter, details, panel) {
    const {id: topic, label, description, showYearReadings} = chapter;
    if (details.dataset.loaded === 'true' || details.dataset.loading === 'true') return;
    details.dataset.loading = 'true';
    panel.textContent = '正在載入 ' + label + ' 指標…';

    const messages = [];
    const readingSeries = [];
    const entries = [];
    const grid = document.createElement('div');
    grid.className = 'state-grid';
    const moreGrid = document.createElement('div');
    moreGrid.className = 'state-grid';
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
      const {series} = result.value;
      for (const item of series) {
        entries.push({item, provider, hasValue: item.data?.[economy.code]?.some(row => row[1] !== null)});
        if (showYearReadings) readingSeries.push(item);
      }
    }
    const available = entries.filter(entry => entry.hasValue);
    const preferred = featuredSeries[topic] || [];
    const featured = preferred.map(id => available.find(entry => entry.item.id === id)).filter(Boolean);
    for (const entry of available) {
      if (featured.length === 4) break;
      if (!featured.includes(entry)) featured.push(entry);
    }
    function addCard(entry, target) {
      try {
        const localLabel = entry.item.labelsByEconomy?.[economy.code];
        target.append(createSeriesCard(localLabel ? {...entry.item, label: localLabel} : entry.item, economy.code, entry.provider));
      } catch (error) {
        reportFailure(entry.item.label + '暫時未能載入。', error);
      }
    }
    for (const entry of featured) addCard(entry, grid);
    for (const entry of available) if (!featured.includes(entry)) addCard(entry, moreGrid);
    for (const entry of entries) if (!entry.hasValue) addCard(entry, withoutValue);
    const readings = showYearReadings
      ? createYearReadings(readingSeries, economy.code, label, chapter.readingsLabel) : null;
    panel.replaceChildren(...messages);
    if (readings) panel.append(readings);
    const officialAnchor = document.createComment('national-official');
    panel.append(officialAnchor);
    void createNationalOfficialPanel(topic, economy.code)
      .then(officialPanel => {
        if (!officialAnchor.parentNode) return;
        if (officialPanel) officialAnchor.replaceWith(officialPanel);
        else officialAnchor.remove();
      })
      .catch(error => {
        if (officialAnchor.parentNode) {
          const notice = document.createElement('p');
          notice.className = 'us-notice';
          notice.textContent = '本地官方資料暫時未能載入；下方仍可查看其他來源的指標。';
          officialAnchor.replaceWith(notice);
        }
        errorNotice.hidden = false;
        console.error('當地官方數據暫時未能載入。', error);
      });
    const guide = createWorldReadingGuide(topic, entries, economy.code);
    if (guide) panel.append(guide);
    if (grid.childElementCount) {
      const count = document.createElement('p');
      count.className = 'world-featured-count';
      count.textContent = `先看 ${grid.childElementCount} 項 · 本主題 ${available.length} / ${entries.length} 項有數值`;
      panel.append(count, grid);
    }
    if (moreGrid.childElementCount) {
      const more = document.createElement('details');
      more.className = 'world-more-indicators';
      const summary = document.createElement('summary');
      summary.textContent = '查看更多指標（' + moreGrid.childElementCount + '）';
      more.append(summary, moreGrid);
      panel.append(more);
    }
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
    if (details.dataset.hashScrollPending === 'true' && location.hash === '#' + details.id) {
      delete details.dataset.hashScrollPending;
      requestAnimationFrame(() => details.scrollIntoView());
    }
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
    const {id, label, description, sections, createCase, createSupplement, render} = chapter;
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
    if (render) {
      panel.append(render(economy.code));
    } else if (sections) {
      const intro = document.createElement('p');
      intro.textContent = description;
      panel.append(intro);
      const example = createCase?.(economy.code);
      if (example) panel.append(example);
      panel.append(...sections.map(createChapter));
    } else {
      panel.textContent = '展開以載入走勢、數據表及各項來源。';
      bindChapter(chapter, details, panel);
    }
    return details;
  }

  const chaptersWithMigration = standardChapters.flatMap(chapter => chapter.id === 'population'
    ? [chapter, ethnicityChapter(economy.code), migrationChapter].filter(Boolean) : [chapter]);
  const chapterTopics = [...developmentChapters, ...developmentDepthChapters(economy.code), ...chaptersWithMigration, paymentChapter];
  for (const chapter of chapterTopics) {
    const details = createChapter(chapter);
    content.append(details);
    const link = document.createElement('a');
    link.href = '#' + chapter.id;
    link.textContent = chapter.label;
    link.addEventListener('click', () => { details.open = true; });
    const firstContextLink = nav.querySelector('a[href="#geography-development"], a[href="#major-events"], a[href="#industry-profile"], a[href="#culture-development"]');
    const before = firstContextLink?.parentElement === nav ? firstContextLink : nav.querySelector(':scope > details');
    nav.insertBefore(link, before);
  }

  function openTopicFromHash() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target?.matches('details.world-topic-details')) return;
    if (target.dataset.loaded !== 'true') target.dataset.hashScrollPending = 'true';
    for (let chapter = target; chapter; chapter = chapter.parentElement.closest('details.world-topic-details')) {
      chapter.open = true;
    }
    target.scrollIntoView();
  }
  openTopicFromHash();
  window.addEventListener('hashchange', openTopicFromHash);
}
