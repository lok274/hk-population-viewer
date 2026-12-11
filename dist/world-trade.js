import {economies, economyHref, economyName, continentName} from './world/catalog.js?v=20261211-phase3-format';
import {loadIndicator} from './world/snapshots.js?v=20261203-development-depth';
import {worldTradeAgreements} from './world-trade-agreements.js?v=20261208-trade';
import {mountTradeDetail} from './world-trade-detail.js?v=20261211-phase3-format';
import {mountTradeServices} from './world-trade-services.js?v=20261211-phase3-format';
import {mountTradeTariffs} from './world-trade-tariffs.js?v=20261209-fresh';

// The snapshot files change independently of this page when reviewed data PRs merge.
const snapshotVersion = Date.now();

const select = document.querySelector('#trade-economy');
const economySearch = document.querySelector('#trade-economy-search');
const selectionStatus = document.querySelector('#trade-selection-status');
const wdiPanel = document.querySelector('#trade-wdi');
const flowGrid = document.querySelector('#trade-flows');
const productGrid = document.querySelector('#trade-products');
const agreementSearch = document.querySelector('#agreement-search');
const agreementType = document.querySelector('#agreement-type');
const agreementStatus = document.querySelector('#agreement-status');
const agreementList = document.querySelector('#agreement-list');
const more = document.querySelector('#agreement-more');
const number = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});
const smallNumber = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});
const economyByCode = new Map(economies.map(item => [item.code, item]));
const witsToWorld = {ZAR:'COD', MNT:'MNE', ROM:'ROU', TMP:'TLS'};
const wtoAliases = {HKG:'Hong Kong, China', USA:'United States of America', KOR:'Korea, Republic of', CHN:'China', JPN:'Japan'};
const countryCache = new Map();
const productCache = new Map();
let currentRequest = 0;
let selectedCode = 'HKG';
let initialAnchorPending = true;
const renderTradeDetail = mountTradeDetail();
const renderTradeServices = mountTradeServices();
const renderTradeTariffs = mountTradeTariffs();

function create(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function moneyFromThousands(value) {
  if (value >= 100_000) return `${smallNumber.format(value / 100_000)} 億美元`;
  if (value >= 1_000) return `${smallNumber.format(value / 1_000)} 百萬美元`;
  return `${number.format(value)} 千美元`;
}

function moneyFromDollars(value) {
  if (value >= 100_000_000) return `${smallNumber.format(value / 100_000_000)} 億美元`;
  if (value >= 1_000_000) return `${smallNumber.format(value / 1_000_000)} 百萬美元`;
  return `${number.format(value)} 美元`;
}

function percent(value, total) {
  const share = value / total * 100;
  return share > 0 && share < .1 ? '<0.1%' : `${smallNumber.format(share)}%`;
}

function fillEconomies(query = '') {
  const normalized = query.trim().toLocaleLowerCase('zh-Hant-HK');
  const current = selectedCode;
  select.replaceChildren();
  let count = 0;
  for (const continent of ['africa','asia','europe','north-america','south-america','oceania']) {
    const group = document.createElement('optgroup');
    group.label = continentName(continent);
    for (const economy of economies.filter(item => item.continent === continent)) {
      const label = economyName(economy.code);
      if (normalized && !`${label} ${economy.name} ${economy.code}`.toLocaleLowerCase('zh-Hant-HK').includes(normalized)) continue;
      group.append(new Option(`${label} · ${economy.code}`, economy.code));
      count++;
    }
    if (group.children.length) select.append(group);
  }
  if (!count) select.append(new Option('沒有相符經濟體', '', true, true));
  else if ([...select.options].some(option => option.value === current)) select.value = current;
  else select.selectedIndex = 0;
  select.disabled = !count;
  selectionStatus.textContent = normalized ? `找到 ${count} 個經濟體；請在清單選擇。` : '';
}

async function loadCountry(code) {
  const economy = economyByCode.get(code);
  if (!economy) throw new Error('Unknown economy');
  const continent = economy.continent;
  if (!countryCache.has(continent)) {
    countryCache.set(continent, import('./world-trade-data/' + continent + '.js?v=' + snapshotVersion)
      .then(module => module.worldTradePartners.countries));
  }
  return (await countryCache.get(continent))[code];
}

async function loadProducts(code) {
  const economy = economyByCode.get(code);
  if (!economy) throw new Error('Unknown economy');
  const continent = economy.continent;
  if (!productCache.has(continent)) {
    productCache.set(continent, import('./world-trade-products/' + continent + '.js?v=' + snapshotVersion)
      .then(module => module.worldTradeProducts.countries));
  }
  return (await productCache.get(continent))[code];
}

function partnerName(partner) {
  const code = witsToWorld[partner.code] || partner.code;
  return economyByCode.has(code) ? economyName(code) : partner.name;
}

function renderFlow(flow, snapshot) {
  const card = create('article', undefined, 'trade-flow ' + flow);
  card.append(create('h3', flow === 'exports' ? '商品出口目的地' : '商品進口來源地'));
  if (snapshot?.status !== 'available') {
    const reason = snapshot?.status === 'not-reporter' ? 'WITS 沒有將此地列為商品貿易申報者。'
      : snapshot?.status === 'no-data' ? 'WITS 沒有此地的可用年度資料。'
        : '官方夥伴資料暫未能核實。';
    card.append(create('p', reason));
    return card;
  }
  card.append(create('p', `${snapshot.period} 年 · WITS／UN Comtrade · 當年千美元 · ${snapshot.checkedAt} 核對`, 'trade-period'));
  const total = create('div', undefined, 'trade-flow-total');
  total.append(create('span', '官方世界夥伴商品總額'),
    create('strong', moneyFromThousands(snapshot.worldTotal)),
    create('small', flow === 'exports' ? '出口申報額；一般按 FOB' : '進口申報額；一般按 CIF，個別地區有例外'),
    create('small', `來源狀態：${snapshot.worldStatus || 'WITS 未列旗標'}`));
  card.append(total);
  const list = create('ol', undefined, 'trade-flow-list');
  list.setAttribute('aria-label', `${snapshot.period} 年${flow === 'exports' ? '出口' : '進口'}主要十個已公布夥伴`);
  for (const partner of snapshot.partners) {
    const li = create('li');
    const code = witsToWorld[partner.code] || partner.code;
    const label = economyByCode.has(code) ? create('a', partnerName(partner)) : create('span', partnerName(partner));
    if (label.tagName === 'A') label.href = economyHref(code);
    const amount = create('strong', moneyFromThousands(partner.value));
    const track = create('span', undefined, 'trade-track');
    const fill = create('i');
    fill.style.width = `${Math.max(0, Math.min(100, partner.value / snapshot.worldTotal * 100))}%`;
    track.append(fill);
    li.append(label, amount, track, create('small', percent(partner.value, snapshot.worldTotal)));
    list.append(li);
  }
  card.append(list);
  const source = create('p', undefined, 'trade-source');
  const link = create('a', 'WITS 官方查詢 ↗'); link.href = snapshot.sourceUrl; source.append(link);
  card.append(source);
  const details = create('details');
  details.append(create('summary', `完整十項數值及狀態 · 共 ${snapshot.reportedPartnerCount} 個可識別夥伴`));
  details.append(create('p', `官方世界總額原值：${snapshot.worldTotal} 千美元；來源狀態：${snapshot.worldStatus || 'WITS 未列旗標'}；來源註記：${Object.entries(snapshot.worldNotes || {}).map(([key, value]) => `${key}: ${value}`).join('；') || '—'}`));
  const wrapper = create('div', undefined, 'trade-table-wrap');
  wrapper.tabIndex = 0;
  wrapper.setAttribute('role', 'region');
  wrapper.setAttribute('aria-label', '商品貿易夥伴原值表');
  const table = create('table');
  const caption = create('caption', `${snapshot.period} 年主要十個商品貿易夥伴；單位千美元`);
  const head = create('thead'), headRow = create('tr');
  for (const name of ['夥伴', '千美元', '佔世界總額', '來源狀態', '來源註記']) {
    const th = create('th', name); th.scope = 'col'; headRow.append(th);
  }
  head.append(headRow); table.append(caption, head);
  const body = create('tbody');
  for (const partner of snapshot.partners) {
    const tr = create('tr'), th = create('th', partnerName(partner)); th.scope = 'row';
    tr.append(th, create('td', String(partner.value)),
      create('td', percent(partner.value, snapshot.worldTotal)),
      create('td', partner.status || 'WITS 未列旗標'),
      create('td', Object.entries(partner.notes).map(([key, value]) => `${key}: ${value}`).join('；') || '—'));
    body.append(tr);
  }
  table.append(body); wrapper.append(table); details.append(wrapper); card.append(details);
  return card;
}

function renderProductCard(flow, snapshot) {
  const card = create('article', undefined, 'trade-flow ' + flow);
  card.append(create('h3', flow === 'exports' ? '商品出口類別' : '商品進口類別'));
  if (snapshot?.status !== 'available') {
    const reason = snapshot?.status === 'not-reporter' ? 'WITS 沒有將此地列為商品貿易申報者。'
      : snapshot?.status === 'no-data' ? 'WITS 沒有此地的可用年度商品分類。'
        : '官方商品分類暫未能核實。';
    card.append(create('p', reason));
    return card;
  }
  card.append(create('p', `${snapshot.period} 年 · WITS／UN Comtrade · 當年千美元 · ${snapshot.checkedAt} 核對`, 'trade-period'));
  const total = create('div', undefined, 'trade-flow-total');
  total.append(create('span', '官方全商品總額'), create('strong', moneyFromThousands(snapshot.worldTotal)),
    create('small', `已公布 ${snapshot.reportedCategoryCount}／16 類；${flow === 'exports' ? '出口一般按 FOB' : '進口一般按 CIF，個別地區有例外'}`));
  card.append(total);
  const ranked = snapshot.items.filter(item => Number.isFinite(item.value))
    .sort((a, b) => b.value - a.value).slice(0, 10);
  const list = create('ol', undefined, 'trade-flow-list');
  list.setAttribute('aria-label', `${snapshot.period} 年${flow === 'exports' ? '出口' : '進口'}主要商品大類`);
  for (const item of ranked) {
    const li = create('li'), track = create('span', undefined, 'trade-track'), fill = create('i');
    fill.style.width = `${Math.max(0, Math.min(100, item.value / snapshot.worldTotal * 100))}%`;
    track.append(fill);
    li.append(create('span', item.labelZh), create('strong', moneyFromThousands(item.value)),
      track, create('small', percent(item.value, snapshot.worldTotal)));
    list.append(li);
  }
  card.append(list);
  const source = create('p', undefined, 'trade-source'), link = create('a', 'WITS 官方查詢 ↗');
  link.href = snapshot.sourceUrl; source.append(link); card.append(source);
  const details = create('details');
  details.append(create('summary', '查看 16 類原值及來源'));
  details.append(create('p', `官方全商品總額原值：${snapshot.worldTotal} 千美元；來源狀態：${snapshot.worldStatus || 'WITS 未列旗標'}；來源註記：${Object.entries(snapshot.worldNotes || {}).map(([key, value]) => `${key}: ${value}`).join('；') || '—'}`));
  const wrapper = create('div', undefined, 'trade-table-wrap');
  wrapper.tabIndex = 0;
  wrapper.setAttribute('role', 'region');
  wrapper.setAttribute('aria-label', '進出口商品分類原值表');
  const table = create('table'), head = create('thead'), headRow = create('tr');
  table.append(create('caption', `${snapshot.period} 年${flow === 'exports' ? '出口' : '進口'}商品大類；單位千美元`));
  for (const name of ['商品類別', '千美元', '佔全商品總額', '來源狀態', '來源註記']) {
    const th = create('th', name); th.scope = 'col'; headRow.append(th);
  }
  head.append(headRow); table.append(head);
  const body = create('tbody');
  for (const item of snapshot.items) {
    const tr = create('tr'), th = create('th', item.labelZh); th.scope = 'row';
    tr.append(th, create('td', item.value === null ? '缺數' : String(item.value)),
      create('td', item.value === null ? '—' : percent(item.value, snapshot.worldTotal)),
      create('td', item.value === null ? '未公布' : (item.status || 'WITS 未列旗標')),
      create('td', Object.entries(item.notes).map(([key, value]) => `${key}: ${value}`).join('；') || '—'));
    body.append(tr);
  }
  table.append(body); wrapper.append(table); details.append(wrapper); card.append(details);
  return card;
}

async function renderProducts(code, version) {
  try {
    const profile = await loadProducts(code);
    if (version !== currentRequest) return;
    if (!profile) throw new Error('Country missing from product snapshot');
    productGrid.replaceChildren(renderProductCard('exports', profile.exports),
      renderProductCard('imports', profile.imports));
  } catch (error) {
    if (version === currentRequest) productGrid.textContent = '商品分類快照暫時未能載入。';
    console.error(error);
  }
}

async function renderWdi(code, version) {
  try {
    const series = await Promise.all(['exports', 'imports'].map(id => loadIndicator({id, topic:'economy'})));
    if (version !== currentRequest) return;
    const cards = series.map(({item}, index) => {
      const latest = (item.data[code] || []).filter(row => Number.isFinite(row[1])).at(-1);
      const card = create('article', undefined, 'trade-wdi-card');
      card.append(create('h3', index ? '商品及服務進口' : '商品及服務出口'));
      card.append(create('strong', latest ? moneyFromDollars(latest[1]) : '缺數'));
      card.append(create('small', latest ? `${latest[0]} 年 · WDI · ${item.unit}` : 'WDI 未有可用年度'));
      const source = create('a', '世界銀行 WDI ↗'); source.href = item.source;
      card.append(source);
      if (latest) {
        const details = create('details');
        details.append(create('summary', '原值與來源註記'));
        details.append(create('p', `原值：${latest[1]} ${item.unit}；狀態：${latest[2] || 'WDI 未列旗標'}；註記：${latest[3] || '—'}`));
        if (item.sourceNote) details.append(create('p', `官方定義：${item.sourceNote}`));
        if (item.sourceOrganization) details.append(create('p', `上游來源：${item.sourceOrganization}`));
        card.append(details);
      }
      return card;
    });
    wdiPanel.replaceChildren(...cards);
  } catch (error) {
    if (version === currentRequest) wdiPanel.textContent = '商品及服務總額暫時未能載入。';
    console.error(error);
  }
}

async function renderEconomy() {
  const code = select.value;
  if (!economyByCode.has(code)) return;
  selectedCode = code;
  document.querySelector('#trade-value-chain-link').href = economyHref(code) + '#trade-value-chain';
  const version = ++currentRequest;
  const name = economyName(code);
  const url = new URL(location.href); url.searchParams.set('economy', code);
  history.replaceState(null, '', url);
  selectionStatus.textContent = `${name} · 夥伴資料按申報者實際年份顯示。${usedDefaultEconomy && code === 'HKG' ? '未指定經濟體，預設顯示香港，可在上方搜尋更改。' : ''}`;
  wdiPanel.textContent = '正在載入商品及服務總額…';
  flowGrid.textContent = '正在載入商品夥伴…';
  productGrid.textContent = '正在載入商品分類…';
  const wdi = renderWdi(code, version);
  const products = renderProducts(code, version);
  renderTradeDetail(code);
  renderTradeServices(code);
  renderTradeTariffs(code);
  try {
    const profile = await loadCountry(code);
    if (version !== currentRequest) return;
    if (!profile) throw new Error('Country missing from trade snapshot');
    flowGrid.replaceChildren(renderFlow('exports', profile.exports), renderFlow('imports', profile.imports));
  } catch (error) {
    if (version === currentRequest) flowGrid.textContent = '貿易夥伴快照暫時未能載入；仍可使用上方 WDI 總額。';
    console.error(error);
  }
  await Promise.all([wdi, products]);
  if (version === currentRequest && initialAnchorPending) {
    initialAnchorPending = false;
    const target = ['#partners', '#products', '#services', '#tariffs', '#agreements', '#trade-sources'].includes(location.hash)
      ? document.querySelector(location.hash) : null;
    if (target) requestAnimationFrame(() => target.scrollIntoView({behavior:'instant', block:'start'}));
  }
}

const agreements = worldTradeAgreements.agreements;
let visibleAgreements = 24;
function searchTerms(query) {
  const normalized = query.trim().toLocaleLowerCase('zh-Hant-HK');
  if (!normalized) return [];
  const terms = [normalized];
  for (const economy of economies) {
    if (economyName(economy.code).toLocaleLowerCase('zh-Hant-HK') === normalized) {
      terms.push(economy.name.toLowerCase());
      if (wtoAliases[economy.code]) terms.push(wtoAliases[economy.code].toLowerCase());
    }
  }
  return terms;
}

function renderAgreements() {
  const terms = searchTerms(agreementSearch.value);
  const type = agreementType.value;
  const filtered = agreements.filter(item => (type === 'all' || item.type.includes(type)) &&
    (!terms.length || terms.some(term => `${item.name} ${item.parties.join(' ')}`.toLowerCase().includes(term))));
  agreementStatus.textContent = `WTO 清單共 ${agreements.length} 份在生效清單的協定；符合搜尋 ${filtered.length} 份，顯示 ${Math.min(visibleAgreements, filtered.length)} 份。快照核對：${worldTradeAgreements.checkedAt}。`;
  agreementList.replaceChildren();
  for (const item of filtered.slice(0, visibleAgreements)) {
    const li = create('li');
    const heading = create('h3'), link = create('a', item.name); link.href = item.sourceUrl;
    heading.append(link); li.append(heading);
    li.append(create('p', `${item.type} · ${item.coverage}${item.status === 'In Force' ? '' : ' · 至少一方生效'}`));
    const dates = [item.goodsDate && `商品：${item.goodsDate}`, item.servicesDate && `服務：${item.servicesDate}`].filter(Boolean);
    li.append(create('p', `生效日期 · ${dates.join(' · ')}`, 'agreement-date'));
    const details = create('details');
    details.append(create('summary', `參與方（${item.parties.length}）與變更`));
    details.append(create('p', item.parties.join('；')));
    if (item.partyDates) details.append(create('p', `個別加入／退出日期：${item.partyDates}`));
    if (item.latestChange) details.append(create('p', `WTO 最近記錄變更：${item.latestChange.date} · ${item.latestChange.scope}`));
    li.append(details); agreementList.append(li);
  }
  more.hidden = filtered.length <= visibleAgreements;
}

fillEconomies();
const requested = new URL(location.href).searchParams.get('economy')?.toUpperCase();
const usedDefaultEconomy = !economyByCode.has(requested);
selectedCode = usedDefaultEconomy ? 'HKG' : requested;
select.value = selectedCode;
economySearch.addEventListener('input', () => fillEconomies(economySearch.value));
select.addEventListener('change', renderEconomy);
agreementSearch.addEventListener('input', () => {visibleAgreements = 24; renderAgreements();});
agreementType.addEventListener('change', () => {visibleAgreements = 24; renderAgreements();});
more.addEventListener('click', () => {visibleAgreements += 24; renderAgreements();});
renderEconomy();
renderAgreements();
