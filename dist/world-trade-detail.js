import {economies, economyName} from './world/catalog.js?v=20261211-phase3-format';

const economyByCode = new Map(economies.map(item => [item.code, item]));
const dollars = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 0});
const short = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});
const cache = new Map();
const snapshotVersion = Date.now();
let request = 0;
let activeProfile = null;
let activeCode = '';

const partnerSelect = document.querySelector('#trade-detail-partner');
const yearSelect = document.querySelector('#trade-detail-year');
const panels = document.querySelector('#trade-detail-flows');
const trendFlow = document.querySelector('#trade-detail-trend-flow');
const trendProduct = document.querySelector('#trade-detail-trend-product');
const trendPanel = document.querySelector('#trade-detail-trend');
const status = document.querySelector('#trade-detail-status');

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function money(value) {
  if (!Number.isFinite(value)) return '缺數';
  if (value >= 100_000_000) return `${short.format(value / 100_000_000)} 億美元`;
  if (value >= 1_000_000) return `${short.format(value / 1_000_000)} 百萬美元`;
  return `${dollars.format(value)} 美元`;
}

function itemLabel(item) {
  return `${item.code} · ${item.code === '999999' ? '未按種類分類的商品' : item.label}`;
}

function reportingLabel(item) {
  return item.isReported === false ? '非該地直接申報' : '';
}

function sourceUrl(profile, period, flow, partner = 0, code = 'TOTAL') {
  const url = new URL('https://comtrade.un.org/en/trade-statistics');
  url.search = new URLSearchParams({
    type: 'C', freq: 'A', cl: 'HS', cmd: code,
    period, reporter: profile.reporterCode, partner,
    flow: flow === 'exports' ? 'X' : 'M'
  });
  url.hash = 'result';
  return url.href;
}

async function load(code) {
  const continent = economyByCode.get(code)?.continent;
  if (!continent) return null;
  if (!cache.has(continent)) {
    cache.set(continent, import('./world-trade-detail/' + continent + '.js?v=' + snapshotVersion)
      .then(module => module.worldTradeDetail.countries));
  }
  return (await cache.get(continent))[code] || null;
}

function setOptions(profile) {
  const params = new URL(location.href).searchParams;
  const requestedPartner = params.get('partner') || '0';
  const partners = new Map();
  for (const flow of ['exports', 'imports']) {
    for (const partner of (profile.partners?.[flow] || []).slice(0, 5)) {
      partners.set(String(partner.code), partner);
    }
  }
  partnerSelect.replaceChildren(new Option('全世界', '0'));
  for (const partner of [...partners.values()].sort((a, b) => a.name.localeCompare(b.name))) {
    const local = economyByCode.get(partner.iso);
    partnerSelect.add(new Option(local ? economyName(local.code) : partner.name, String(partner.code)));
  }
  partnerSelect.value = [...partnerSelect.options].some(option => option.value === requestedPartner)
    ? requestedPartner : '0';
  const requestedYear = params.get('year') || profile.latestPeriod;
  yearSelect.replaceChildren(...profile.years.slice().reverse().map(year => new Option(year, year)));
  yearSelect.value = profile.years.includes(requestedYear) ? requestedYear : profile.latestPeriod;
  yearSelect.disabled = partnerSelect.value !== '0';
}

function table(flow, items, profile, period, partner) {
  const details = node('details');
  details.append(node('summary', '查看原值、重量及狀態'));
  const wrap = node('div', undefined, 'trade-table-wrap');
  wrap.tabIndex = 0;
  wrap.setAttribute('role', 'region');
  wrap.setAttribute('aria-label', `${period} 年${flow === 'exports' ? '出口' : '進口'} HS6 原值表`);
  const table = node('table');
  table.append(node('caption', `${period} 年 HS6 貨品；金額美元，淨重公斤`));
  const thead = node('thead'), row = node('tr');
  for (const title of ['HS6 商品', '美元原值', '淨重（公斤）', '資料旗標']) {
    const th = node('th', title);
    th.scope = 'col';
    row.append(th);
  }
  thead.append(row);
  table.append(thead);
  const body = node('tbody');
  for (const item of items) {
    const tr = node('tr'), th = node('th', itemLabel(item));
    th.scope = 'row';
    const weight = Number.isFinite(item.netWeightKg)
      ? `${dollars.format(item.netWeightKg)}${item.weightEstimated ? '（估算）' : ''}` : '—';
    tr.append(th, node('td', dollars.format(item.value)), node('td', weight),
      node('td', `${reportingLabel(item) || '該地直接申報'}；isReported=${item.isReported}; estimationFlag=${item.estimationFlag ?? '—'}`));
    body.append(tr);
  }
  table.append(body); wrap.append(table); details.append(wrap);
  const source = node('p', undefined, 'trade-source'), link = node('a', 'UN Comtrade 官方查詢 ↗');
  link.href = sourceUrl(profile, period, flow, partner);
  source.append(link);
  details.append(source);
  return details;
}

function flowCard(flow, profile, period, partner) {
  const title = flow === 'exports' ? '商品出口' : '商品進口';
  const card = node('article', undefined, 'trade-flow ' + flow);
  card.append(node('h4', partner === '0' ? title + '前 20 項' : title + '對該夥伴前 10 項'));
  const world = profile.world?.[flow]?.[period];
  const partnerRow = profile.partners?.[flow]?.find(item => String(item.code) === partner);
  const items = partner === '0' ? world?.items : profile.bilateral?.[flow]?.[partner];
  if (!items?.length) {
    card.append(node('p', partner === '0' ? '此年度沒有已核對細項。' : '該夥伴未列入此方向的前五個細分對象；不能當作零。'));
    return card;
  }
  const total = partner === '0' ? world.worldTotal : partnerRow?.value;
  const classification = partner === '0' ? world.classification
    : profile.world?.[flow]?.[profile.latestPeriod]?.classification;
  card.append(node('p', `${period} 年 · HS6 ${classification} · 美元 · 快照核對 ${profile.checkedAt}`, 'trade-period'));
  const list = node('ol', undefined, 'trade-flow-list');
  list.setAttribute('aria-label', `${period} 年${title} HS6 排名`);
  for (const item of items) {
    const li = node('li'), label = node('span', itemLabel(item));
    if (reportingLabel(item)) label.append(node('small', ` · ${reportingLabel(item)}`));
    const bar = node('span', undefined, 'trade-track'), fill = node('i');
    const share = total > 0 ? item.value / total * 100 : null;
    fill.style.width = `${Math.min(100, Math.max(0, share || 0))}%`;
    bar.append(fill);
    li.append(label, node('strong', money(item.value)), bar,
      node('small', share === null ? '佔比缺數' : `${short.format(share)}%`));
    list.append(li);
  }
  card.append(list, table(flow, items, profile, period, partner));
  return card;
}

function renderTrend() {
  if (!activeProfile || partnerSelect.value !== '0') {
    trendPanel.hidden = true;
    return;
  }
  trendPanel.hidden = false;
  const flow = trendFlow.value;
  const latest = activeProfile.world?.[flow]?.[activeProfile.latestPeriod];
  const top = latest?.items?.slice(0, 10) || [];
  const selected = trendProduct.value;
  trendProduct.replaceChildren(...top.map(item => { const option = new Option(itemLabel(item), item.code); option.title = itemLabel(item); return option; }));
  trendProduct.value = top.some(item => item.code === selected) ? selected : top[0]?.code || '';
  const code = trendProduct.value;
  const values = latest?.trends?.[code] || [];
  const current = top.find(item => item.code === code);
  const max = Math.max(1, ...values.map(([, value]) => value || 0));
  const title = trendPanel.querySelector('h4');
  title.textContent = current ? itemLabel(current) : '貨品走勢';
  title.title = title.textContent;
  trendProduct.title = current ? itemLabel(current) : '';
  const list = trendPanel.querySelector('.trade-trend-list');
  list.replaceChildren();
  for (const [year, value] of values) {
    const row = node('li'), bar = node('span', undefined, 'trade-trend-track');
    const fill = node('i');
    fill.style.width = `${value === null ? 0 : value / max * 100}%`;
    bar.append(fill);
    row.append(node('span', year), bar,
      node('strong', value === null ? '缺同分類數字' : money(value)));
    list.append(row);
  }
  trendPanel.querySelector('.trade-trend-note').textContent =
    `最新商品分類：${latest?.classification || '缺數'}；不同 HS 版本的年份留空，不把缺數當作零。`;
}

function renderSelection() {
  if (!activeProfile) return;
  const partner = partnerSelect.value;
  const period = partner === '0' ? yearSelect.value : activeProfile.latestPeriod;
  yearSelect.disabled = partner !== '0';
  panels.replaceChildren(...['exports', 'imports'].map(flow =>
    flowCard(flow, activeProfile, period, partner)));
  const url = new URL(location.href);
  if (partner === '0') url.searchParams.delete('partner');
  else url.searchParams.set('partner', partner);
  if (period === activeProfile.latestPeriod) url.searchParams.delete('year');
  else url.searchParams.set('year', period);
  history.replaceState(null, '', url);
  status.textContent = `${economyName(activeCode)} · ${period} 年 · 進出口分開顯示；夥伴和全世界金額均來自 UN Comtrade，與上方 WITS 年份可能不同。${partner !== '0' ? '雙邊流向只提供最新年度，選「全世界」才可換年。' : ''}`;
  renderTrend();
}

export function mountTradeDetail() {
  partnerSelect.addEventListener('change', renderSelection);
  yearSelect.addEventListener('change', renderSelection);
  trendFlow.addEventListener('change', renderTrend);
  trendProduct.addEventListener('change', () => {
    const code = trendProduct.value;
    renderTrend();
    trendProduct.value = code;
  });
  return async code => {
    const version = ++request;
    activeCode = code;
    activeProfile = null;
    status.textContent = '正在載入已核對的商品細項…';
    yearSelect.replaceChildren(new Option('待載入', '')); yearSelect.disabled = true;
    panels.replaceChildren();
    trendPanel.hidden = true;
    try {
      const profile = await load(code);
      if (version !== request) return;
      if (!profile || profile.status !== 'available') {
        status.textContent = `${economyName(code)}的 Comtrade 細項尚待分批核對；上方 WITS 商品大類與夥伴仍可查閱。`;
        yearSelect.replaceChildren(new Option('未有資料', '')); yearSelect.disabled = true;
        return;
      }
      activeProfile = profile;
      setOptions(profile);
      renderSelection();
    } catch (error) {
      if (version === request) { status.textContent = '商品細項快照暫時未能載入；上方資料仍可使用。'; yearSelect.replaceChildren(new Option('未有資料', '')); yearSelect.disabled = true; }
      console.error(error);
    }
  };
}
