import {continentName, dataCheckedAt, economies, economyName, localDetail} from './world/catalog.js?v=20261203-development-depth';
import {mountEconomyChapters} from './world/chapters.js?v=20261209-visual';
import {renderWorldHighlights} from './world/highlights.js?v=20261209';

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
  main.querySelector('#snapshot-date').textContent = '資料核對：' + dataCheckedAt + ' · ' + continentName(economy.continent);
  const crumb = document.querySelector('.level-breadcrumb');
  if (crumb) crumb.textContent = '各地總覽 / 全球 / 世界與七大洲 / ' + name;
  const detail = localDetail(code);
  const detailSlot = main.querySelector('#regional-detail-link');
  if (detail) {
    const link = document.createElement('a');
    const [url, label] = detail;
    link.href = url;
    link.textContent = '前往' + label + ' ↗';
    detailSlot.append(link);
    detailSlot.hidden = false;
  }
  mountEconomyChapters(main, economy);
  renderWorldHighlights(main.querySelector('#world-highlights'), code);
}
