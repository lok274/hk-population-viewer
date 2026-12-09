import {economies, economyName} from './world/catalog.js?v=20261203-development-depth';

const byCode = new Map(economies.map(item => [item.code, item]));
const cache = new Map();
const snapshotVersion = Date.now();
const number = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});
const euMembers = new Set('AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE'.split(' '));
const panel = document.querySelector('#trade-tariffs');
const status = document.querySelector('#trade-tariffs-status');
let request = 0;

function node(tag, content, className) {
  const element = document.createElement(tag);
  if (content !== undefined) element.textContent = content;
  if (className) element.className = className;
  return element;
}

async function load(code) {
  const continent = byCode.get(code)?.continent;
  if (!continent) return null;
  if (!cache.has(continent)) {
    cache.set(continent, import('./world-trade-tariffs/' + continent + '.js?v=' + snapshotVersion)
      .then(module => module.worldTradeTariffs.countries));
  }
  return (await cache.get(continent))[code] || null;
}

function rateLabel(item) {
  if (Number.isFinite(item.ratePercent)) return `${number.format(item.ratePercent)}%`;
  if (item.nonAdValoremLines) return '非從價稅；無可比百分比';
  return '未列百分比';
}

function render(profile) {
  const eu = profile.customsTerritory === 'EUN';
  const max = Math.max(1, ...profile.examples.map(item => item.ratePercent || 0));
  const card = node('article', undefined, 'trade-flow');
  card.append(node('h3', `${profile.period} 年${eu ? '歐盟共同' : ''} MFN 稅率示例`));
  card.append(node('p', `HS ${profile.classification} · ${eu ? '歐盟共同對外關稅 · ' : ''}只計有百分比的從價稅目簡單平均 · ${profile.checkedAt} 核對`, 'trade-period'));
  const list = node('ol', undefined, 'trade-flow-list trade-tariff-list');
  list.setAttribute('aria-label', `${profile.period} 年十種 HS6 貨品最惠國稅率示例`);
  for (const item of profile.examples) {
    const li = node('li');
    const track = node('span', undefined, 'trade-track');
    const fill = node('i');
    fill.style.width = Number.isFinite(item.ratePercent)
      ? `${Math.max(0, Math.min(100, item.ratePercent / max * 100))}%` : '0%';
    track.append(fill);
    li.append(node('span', `${item.code} · ${item.labelZh}`),
      node('strong', rateLabel(item)), track,
      node('small', `${item.adValoremLines} 條從價；${item.nonAdValoremLines} 條非從價`));
    list.append(li);
  }
  card.append(list);
  const details = node('details');
  details.append(node('summary', '查看百分比範圍與官方原表'));
  const wrap = node('div', undefined, 'trade-table-wrap');
  wrap.tabIndex = 0;
  wrap.setAttribute('role', 'region');
  wrap.setAttribute('aria-label', `${profile.period} 年 HS6 最惠國稅率原值表`);
  const table = node('table');
  table.append(node('caption', `${profile.period} 年 WITS／UNCTAD TRAINS 最惠國從價稅率示例；非現行報關稅率`));
  const head = node('thead'), tr = node('tr');
  for (const title of ['HS6 貨品', '平均', '最低', '最高', '從價稅目', '非從價稅目']) {
    const th = node('th', title);
    th.scope = 'col';
    tr.append(th);
  }
  head.append(tr); table.append(head);
  const body = node('tbody');
  for (const item of profile.examples) {
    const row = node('tr'), th = node('th', `${item.code} · ${item.labelZh}`);
    th.scope = 'row';
    const percent = value => Number.isFinite(value) ? `${number.format(value)}%` : '—';
    row.append(th, node('td', percent(item.ratePercent)), node('td', percent(item.minPercent)),
      node('td', percent(item.maxPercent)), node('td', String(item.adValoremLines)),
      node('td', String(item.nonAdValoremLines)));
    body.append(row);
  }
  table.append(body); wrap.append(table); details.append(wrap);
  const link = node('a', 'WITS 官方原表 ↗');
  link.href = profile.sourceUrl;
  details.append(link);
  card.append(details);
  panel.replaceChildren(card);
}

export function mountTradeTariffs() {
  return async code => {
    const version = ++request;
    panel.replaceChildren();
    status.textContent = '正在載入歷史關稅資料…';
    try {
      const profile = await load(code);
      if (version !== request) return;
      if (euMembers.has(code) && profile?.customsTerritory !== 'EUN') {
        status.textContent = `${economyName(code)}的關稅須按歐盟共同對外關稅核對；舊成員國歷史檔暫不顯示。`;
        return;
      }
      if (!profile || profile.status !== 'available') {
        status.textContent = `${economyName(code)}暫未有已核對的 TRAINS 稅率示例。可從 WTO 查閱其他官方關稅資料。`;
        return;
      }
      status.textContent = `${economyName(code)} · ${profile.period} 年 · ${profile.customsTerritory === 'EUN' ? '採歐盟共同對外關稅；成員國之間不徵收關稅。' : ''}這是歷史 MFN 稅率示例，不代表今天對任何夥伴的實際應繳稅。FTA 優惠取決於協定、貨品和原產地規則。`;
      render(profile);
    } catch (error) {
      if (version === request) status.textContent = '關稅快照暫時未能載入；其他貿易數據仍可使用。';
      console.error(error);
    }
  };
}
