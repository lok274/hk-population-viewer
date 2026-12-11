import {economies, economyName} from './world/catalog.js?v=20261211-phase3-format';

const byCode = new Map(economies.map(item => [item.code, item]));
const cache = new Map();
const snapshotVersion = Date.now();
const number = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});
const short = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});
const mainLabels = {
  SA: '代客加工', SB: '維修', SC: '運輸', SD: '旅遊', SE: '建造',
  SF: '保險與退休金', SG: '金融', SH: '知識產權使用', SI: '電訊、電腦與資訊',
  SJ: '其他商業服務', SK: '文化與娛樂', SL: '政府服務'
};
const output = document.querySelector('#trade-services');
const periodSelect = document.querySelector('#trade-services-year');
const status = document.querySelector('#trade-services-status');
let active = null;
let activeCode = '';
let request = 0;

function node(tag, content, className) {
  const element = document.createElement(tag);
  if (content !== undefined) element.textContent = content;
  if (className) element.className = className;
  return element;
}

function money(millions) {
  if (!Number.isFinite(millions)) return '缺數';
  if (millions >= 100) return `${short.format(millions / 100)} 億美元`;
  return `${short.format(millions)} 百萬美元`;
}

async function load(code) {
  const continent = byCode.get(code)?.continent;
  if (!continent) return null;
  if (!cache.has(continent)) {
    cache.set(continent, import('./world-trade-services/' + continent + '.js?v=' + snapshotVersion)
      .then(module => module.worldTradeServices.countries));
  }
  return (await cache.get(continent))[code] || null;
}

function barList(entries, max, total, aria) {
  const list = node('ol', undefined, 'trade-flow-list');
  list.setAttribute('aria-label', aria);
  for (const entry of entries) {
    const li = node('li');
    const track = node('span', undefined, 'trade-track');
    const fill = node('i');
    fill.style.width = `${Math.min(100, Math.max(0, entry.millionUsd / max * 100))}%`;
    track.append(fill);
    li.append(node('span', entry.name), node('strong', money(entry.millionUsd)), track,
      node('small', total > 0 ? `${short.format(entry.millionUsd / total * 100)}%` : '佔比缺數'));
    list.append(li);
  }
  return list;
}

function sectorDetails(items, flow, year, sourceUrl) {
  const details = node('details');
  details.append(node('summary', '查看所有服務類別、原值及旗標'));
  const wrapper = node('div', undefined, 'trade-table-wrap');
  wrapper.tabIndex = 0;
  wrapper.setAttribute('role', 'region');
  wrapper.setAttribute('aria-label', `${year} 年${flow === 'exports' ? '出口' : '進口'}服務原值表`);
  const table = node('table');
  table.append(node('caption', `${year} 年 BaTiS 平衡後服務金額；百萬美元。父類和子類不可直接相加。`));
  const head = node('thead'), row = node('tr');
  for (const label of ['EBOPS 類別', '百萬美元', '原始狀態']) {
    const cell = node('th', label);
    cell.scope = 'col';
    row.append(cell);
  }
  head.append(row);
  table.append(head);
  const body = node('tbody');
  for (const item of items) {
    const tr = node('tr'), label = node('th', `${item.code} · ${item.label}`);
    label.scope = 'row';
    tr.append(label, node('td', item.millionUsd === null ? '缺數' : number.format(item.millionUsd)),
      node('td', item.status === 'I' ? 'I · OECD 估算' : item.status || '—'));
    body.append(tr);
  }
  table.append(body);
  wrapper.append(table);
  details.append(wrapper);
  const source = node('a', 'OECD／WTO 官方原表 ↗');
  source.href = sourceUrl;
  details.append(source);
  return details;
}

function flowCard(flow, year) {
  const datum = active.byYear[year]?.[flow];
  const heading = flow === 'exports' ? '服務出口' : '服務進口';
  const card = node('article', undefined, 'trade-flow ' + flow);
  card.append(node('h3', heading));
  if (!datum || !Number.isFinite(datum.worldTotalMillionUsd)) {
    card.append(node('p', '此年度沒有已核對的服務總額。'));
    return card;
  }
  const total = datum.worldTotalMillionUsd;
  card.append(node('p', `${year} 年 · BaTiS 平衡後估算 · 百萬美元 · ${active.checkedAt} 核對`, 'trade-period'));
  const headline = node('div', undefined, 'trade-flow-total');
  headline.append(node('span', '服務總額'), node('strong', money(total)),
    node('small', datum.worldStatus === 'I' ? 'OECD 旗標 I：估算值' : `OECD 旗標：${datum.worldStatus || '未列'}`));
  card.append(headline);
  const sectors = Object.values(datum.sectors).filter(item => mainLabels[item.code] &&
    Number.isFinite(item.millionUsd)).map(item => ({...item, name: mainLabels[item.code]}))
    .sort((a, b) => b.millionUsd - a.millionUsd);
  card.append(node('h4', '主要服務類別'));
  if (sectors.length) card.append(barList(sectors.slice(0, 8), sectors[0].millionUsd || 1, total,
    `${year} 年${heading}主要類別`));
  if (year === active.latestPeriod) {
    const partners = active.partners[flow].map(item => ({...item,
      name: byCode.has(item.code) ? economyName(item.code) : item.label}));
    const details = node('details', undefined, 'trade-service-partners');
    details.append(node('summary', '查看十大服務貿易夥伴'));
    details.append(barList(partners, partners[0]?.millionUsd || 1, total,
      `${year} 年${heading}主要夥伴`));
    const source = node('a', 'OECD／WTO 雙邊原表 ↗');
    source.href = active.partnerQuery;
    details.append(source);
    card.append(details);
  }
  card.append(sectorDetails(Object.values(datum.sectors).sort((a, b) => a.code.localeCompare(b.code)),
    flow, year, active.sectorQuery));
  return card;
}

function render() {
  if (!active) return;
  const year = periodSelect.value;
  output.replaceChildren(flowCard('exports', year), flowCard('imports', year));
  status.textContent = `${economyName(activeCode)} · ${year} 年 · 服務類別及雙邊夥伴均為 OECD／WTO 平衡後數字，可能含估算；與上方 WDI 或 Comtrade 商品金額口徑不同。`;
}

export function mountTradeServices() {
  periodSelect.addEventListener('change', render);
  return async code => {
    const version = ++request;
    active = null;
    activeCode = code;
    output.replaceChildren();
    status.textContent = '正在載入服務貿易資料…';
    periodSelect.replaceChildren(new Option('待載入', '')); periodSelect.disabled = true;
    try {
      const profile = await load(code);
      if (version !== request) return;
      if (!profile || profile.status !== 'available') {
        status.textContent = `${economyName(code)}暫未有已核對的 BaTiS 細項；上方 WDI 總額仍可查閱。`;
        periodSelect.replaceChildren(new Option('未有資料', ''));
        periodSelect.disabled = true;
        return;
      }
      active = profile;
      periodSelect.replaceChildren(...profile.years.slice().reverse().map(year => new Option(year, year)));
      periodSelect.value = profile.latestPeriod;
      periodSelect.disabled = false;
      render();
    } catch (error) {
      if (version === request) { status.textContent = '服務快照暫時未能載入；其他貿易數據仍可使用。'; periodSelect.replaceChildren(new Option('未有資料', '')); periodSelect.disabled = true; }
      console.error(error);
    }
  };
}
