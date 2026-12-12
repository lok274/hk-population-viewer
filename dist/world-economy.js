import {continentName, dataCheckedAt, economies, economyName, localDetail} from './world/catalog.js?v=20261211-phase3-format';
import {mountEconomyChapters} from './world/chapters.js?v=20261212-primary-source-fix';
import {renderWorldHighlights} from './world/highlights.js?v=20261212-primary-source';

const code = document.body.dataset.economyCode;
const economy = economies.find(item => item.code === code);
const main = document.querySelector('#main');
const errorNotice = main.querySelector('#data-error');

if (!economy) {
  errorNotice.hidden = false;
} else {
  const name = economyName(code);
  document.title = name + '｜全球經濟體數據';
  main.querySelector('#page-title').textContent = name + '數據';
  main.querySelector('#snapshot-date').textContent = '數值快照核對：' + dataCheckedAt + ' · ' + continentName(economy.continent);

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
