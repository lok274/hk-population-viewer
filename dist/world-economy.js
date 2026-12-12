import {continentName, dataCheckedAt, economies, economyName, localDetail} from './world/catalog.js?v=20261211-phase3-format';
import {mountEconomyChapters} from './world/chapters.js?v=20261212-national-core';
import {renderWorldHighlights} from './world/highlights.js?v=20261212-primary-source';

const code = document.body.dataset.economyCode;
const economy = economies.find(item => item.code === code);
const main = document.querySelector('#main');
const errorNotice = main.querySelector('#data-error');
const localOfficialOverview = new Set(['HKG', 'USA', 'CHN', 'JPN', 'GBR', 'CAN', 'AUS', 'BRA']);

if (!economy) {
  errorNotice.hidden = false;
} else {
  const name = economyName(code);
  document.title = name + '｜全球經濟體數據';
  main.querySelector('#page-title').textContent = name + '數據';
  main.querySelector('#snapshot-date').textContent =
    (dataCheckedAt ? '全球 WDI 共用快照最近更新：' + dataCheckedAt : '全球 WDI 共用快照更新日未提供') +
    ' · ' + continentName(economy.continent) + ' · 各指標核對日見數據卡';
  main.querySelector('#local-data-coverage').textContent = localOfficialOverview.has(code)
    ? '本地官方速覽：部分主題已接入，期間及核對日見各卡。'
    : '本地官方速覽：尚未接入；個別專題仍可能有當地官方數據。';

  const crumb = document.querySelector('.level-breadcrumb');
  if (crumb && typeof window.buildSiteBreadcrumb === 'function') {
    const freshCrumb = window.buildSiteBreadcrumb([
      ['總覽', './index.html#world-economies'],
      ['全球', './index.html'],
      [continentName(economy.continent), `./index.html?continent=${economy.continent}#countries`],
      [name, null]
    ]);
    crumb.replaceWith(freshCrumb);
  } else if (crumb) {
    crumb.textContent = '總覽 / 全球 / ' + continentName(economy.continent) + ' / ' + name;
  }

  const detail = localDetail(code);
  const detailSlot = main.querySelector('#regional-detail-link');
  if (detail) {
    const link = document.createElement('a');
    const [url, label] = detail;
    link.href = url;
    link.textContent = '此經濟體另有主題專頁：前往' + label + ' ↗';
    detailSlot.replaceChildren(link);
    detailSlot.hidden = false;
  }
  mountEconomyChapters(main, economy);
  renderWorldHighlights(main.querySelector('#world-highlights'), code);
  if (location.hash) requestAnimationFrame(() => document.getElementById(location.hash.slice(1))?.scrollIntoView());
}
