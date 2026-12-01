const metricInfo = {
  valueAdded: {label: '現價行業增加值', unit: '百萬美元', source: 'bea', note: '現價金額；不是營收或利潤。'},
  share: {label: '增加值佔 GDP 比例', unit: '%', source: 'bea', note: '由同期 BEA 現價行業增加值除以全國 GDP 計算，並非實質增長。'},
  realGrowth: {label: '實質增加值按年增長', unit: '%', source: 'growth', note: '扣除價格變動；負數表示實質產出下降。使用 BEA 同一版本的官方表列數字，保留最近十年。'},
  employment: {label: '年度平均受保障職位', unit: '個職位', source: 'bls', note: '私營按行業分類；政府按僱主計算所有行業，包括公立學校及醫院，不包括軍人及部分人員。與 BEA 政府行業口徑不同；分類及僱主歸類會影響跨年比較。'},
  annualPay: {label: '平均年薪（名義）', unit: '美元／年', source: 'bls', note: '名義平均工資並非中位數或個人實際薪金。私營按行業分類；政府按僱主計算所有行業，包括公立學校及醫院，不包括軍人及部分人員，與 BEA 政府行業口徑不同。'}
};

function detailMetric(key, id) {
  const metric = metricInfo[key];
  if (!['employment', 'annualPay'].includes(key)) return metric;
  if (id === 'government') return {...metric, source: 'blsGovernment',
    label: key === 'employment' ? '政府僱主年度平均受保障職位' : '政府僱主平均年薪（名義）',
    note: 'BLS 按聯邦、州及地方政府僱主統計所有行業，包括公立學校及醫院；不包括軍人及部分人員。這不是 BEA 政府行業的相同口徑；平均年薪並非中位數或個人實際薪金。'};
  return {...metric,
    label: key === 'employment' ? '私營行業年度平均職位' : '私營行業平均年薪（名義）',
    note: 'BLS 按私營僱主的行業統計，不包括自僱人士；一人可佔多個職位。平均年薪並非中位數或個人實際薪金。行業分類及僱主歸類可能隨時間改變。'};
}

const introductions = {
  agriculture: '種植、畜牧、林業、漁業及相關活動提供食品和原材料。',
  mining: '採礦和能源開採提供燃料、礦石及其他原材料。',
  utilities: '公用事業提供電力、天然氣及供水等基本服務。',
  construction: '建造業興建、維修及改建住宅、商用建築和基建。',
  manufacturing: '製造業把材料加工成機械、食品、藥品和其他產品。',
  wholesale: '批發業把商品從生產商分銷給零售商及其他機構。',
  retail: '零售業直接向消費者銷售商品，涵蓋多種商店和銷售方式。',
  transport: '運輸及倉儲業負責貨物、乘客運送及物流儲存。',
  information: '資訊業包括出版、電訊、媒體及相關資訊服務。',
  finance: '金融和保險業提供借貸、投資、支付及風險保障服務。',
  realestate: '房地產及租賃業提供物業、設備租用和相關服務。',
  professional: '專業、科學及技術服務包括顧問、法律、工程和研發。',
  management: '企業管理行業包括控股公司及管理企業的總部。',
  administration: '行政支援和廢物管理服務協助機構營運及處理廢物。',
  education: '教育服務提供學校、培訓及其他教學活動。',
  health: '醫療及社會援助提供醫療護理及社會支援服務。',
  arts: '藝術、娛樂及康樂業提供表演、展覽及休閒活動。',
  hospitality: '住宿及餐飲服務包括旅館、餐館及其他食宿服務。',
  other: '其他服務包括維修、個人服務及多類會員組織。',
  government: '政府部門提供公共行政和公共服務；其統計範圍與私營行業有別。'
};

const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]));
const number = value => Number.isFinite(value) ? new Intl.NumberFormat('en-US', {maximumFractionDigits: 4}).format(value) : '—';
const valueText = (value, unit) => Number.isFinite(value) ? `${number(value)} ${unit}` : '—';
const cellStatus = value => ({calculated: '根據官方數值計算', published: '官方表列', reported: '官方表列', revised: '修訂數字', preliminary: '初步數字', N: '保密未公布'}[value] || (value == null || value === '' ? '—' : String(value)));
const validSeries = list => Array.isArray(list) ? list.filter(row => Array.isArray(row) && /^\d{4}$/.test(String(row[0])) && (row[1] === null || Number.isFinite(row[1]))) : [];
const chartData = rows => rows.filter(row => Number.isFinite(row.value));

function bars(rows, unit, linking = false) {
  const values = chartData(rows).map(row => row.value);
  if (!values.length) return '<p>這項資料暫時沒有可顯示數字。</p>';
  const min = Math.min(0, ...values), max = Math.max(0, ...values);
  const range = max - min || 1, zero = -min / range * 100;
  const items = rows.map(row => {
    const label = linking ? `<a href="#${escapeHtml(row.id)}">${escapeHtml(row.label)}</a>` : escapeHtml(row.label);
    const valid = Number.isFinite(row.value);
    const position = valid ? (row.value - min) / range * 100 : zero;
    const fill = valid ? `<span class="${row.value < 0 ? 'negative' : ''}" style="--start:${Math.min(zero, position)}%;--width:${Math.abs(position - zero)}%"></span>` : '';
    return `<li><span>${label}</span><span class="industry-bar-track" aria-hidden="true" style="--zero:${zero}%">${fill}</span><strong class="industry-bar-value">${escapeHtml(valueText(row.value, unit))}</strong></li>`;
  }).join('');
  return `<ul class="industry-bars">${items}</ul>`;
}

function table(title, rows, unit) {
  const body = rows.map(row => `<tr><th scope="row">${escapeHtml(row.label)}</th><td>${escapeHtml(valueText(row.value, unit))}</td><td>${escapeHtml(cellStatus(row.status))}</td></tr>`).join('');
  return `<div class="industry-table" role="region" tabindex="0" aria-label="${escapeHtml(title)}數據表"><table><caption>${escapeHtml(title)}</caption><thead><tr><th scope="col">項目</th><th scope="col">數值</th><th scope="col">狀態</th></tr></thead><tbody>${body}</tbody></table></div>`;
}

function sourceLink(snapshot, metric) {
  const source = snapshot.sources?.[metric.source];
  if (!source) return '來源資料待核對。';
  let url;
  try { url = new URL(source.url); } catch { return '來源資料待核對。'; }
  if (url.protocol !== 'https:') return '來源資料待核對。';
  return `<a href="${escapeHtml(url.href)}" target="_blank" rel="noopener noreferrer">${escapeHtml(source.name)} ↗</a>${source.notes ? ` · ${escapeHtml(source.notes)}` : ''}`;
}

function renderMetric(snapshot, industry, key, id, override = null) {
  const metric = override || detailMetric(key, id);
  const data = validSeries(industry.series?.[key]);
  const rows = data.map(([year, value, status]) => ({label: `${year} 年`, value, status})).reverse();
  const latest = rows[0];
  const title = `${industry.nameZh}：${metric.label}`;
  const summary = latest ? `${latest.label} · ${valueText(latest.value, metric.unit)} · ${cellStatus(latest.status)}` : '暫無已核對數據';
  return `<section class="industry-chart"><h4>${escapeHtml(metric.label)}</h4><p>${escapeHtml(metric.note)}</p><p class="industry-latest">${escapeHtml(summary)}</p>${bars(rows, metric.unit)}<details><summary>查看${escapeHtml(metric.label)}數據表</summary>${table(title, rows, metric.unit)}<p>${sourceLink(snapshot, metric)}</p></details></section>`;
}

function renderGovernmentBreakdown(snapshot, industry) {
  const groups = [['federal', '聯邦政府'], ['state', '州政府'], ['local', '地方政府']];
  const charts = groups.flatMap(([id, label]) => ['employment', 'annualPay'].map(key => {
    const metric = {...detailMetric(key, 'government'),
      label: key === 'employment' ? `${label}年度平均受保障職位` : `${label}平均年薪（名義）`,
      note: key === 'employment' ? '按僱主所屬政府層級統計所有行業的受保障職位；聯邦數據不包括現役軍人。'
        : '按僱主所屬政府層級統計所有行業的名義平均年薪；不是工資中位數，不應將各層級平均數相加。'};
    return renderMetric(snapshot, {nameZh: '政府僱主分項', series: industry.breakdown?.[id]}, key, 'government', metric);
  })).join('');
  return `<section><p><strong>按政府層級細分</strong></p><p>聯邦、州和地方政府分別按僱主分類，涵蓋各自行業；州及地方政府數字分別是各州或各地方政府僱主合計，並非逐個州份或地方的數據。BLS 全國數字不包括波多黎各及美屬維京群島。職位屬年度平均；分項四捨五入後相加可能與官方總計相差一個職位，總計採官方表列。年薪為名義平均數，各層級平均薪金不可相加。</p><div class="industry-metrics">${charts}</div></section>`;
}

function renderCase(id) {
  const example = window.usIndustryCases?.[id];
  if (!example) return '<section class="industry-case"><h4>機構案例</h4><p>案例資料待核對。</p></section>';
  let url;
  try { url = new URL(example.sourceUrl); } catch { return '<section class="industry-case"><h4>機構案例</h4><p>案例來源待核對。</p></section>'; }
  if (url.protocol !== 'https:') return '<section class="industry-case"><h4>機構案例</h4><p>案例來源待核對。</p></section>';
  const financials = Array.isArray(example.financials) ? example.financials : [];
  const rows = financials.map(item => {
    let source = '來源待核對';
    try {
      const link = new URL(item.sourceUrl);
      if (link.protocol === 'https:') source = `<a href="${escapeHtml(link.href)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.sourceLabel || '官方來源')} ↗</a>`;
    } catch {}
    return [escapeHtml(item.label || '—'), escapeHtml(item.period || '—'), escapeHtml(item.value ?? '—'), escapeHtml(item.unit || ''), escapeHtml(item.note || '—'), source];
  });
  const financialTable = rows.length ? `<details><summary>查看案例財務及營運資料與來源</summary><div class="industry-table industry-financial-table" role="region" tabindex="0" aria-label="案例財務及營運數據表"><table><caption>案例財務及營運數據</caption><thead><tr><th scope="col">指標</th><th scope="col">財政期間</th><th scope="col">數值</th><th scope="col">單位</th><th scope="col">口徑</th><th scope="col">來源</th></tr></thead><tbody>${rows.map(row => `<tr><th scope="row">${row[0]}</th>${row.slice(1).map(value => `<td>${value}</td>`).join('')}</tr>`).join('')}</tbody></table></div></details>` : id === 'government' ? '<p>國家公園管理局是政府部門，並非企業，沒有可直接對應的企業收入及淨利表。</p>' : '<p>財務數字待核對。</p>';
  return `<section class="industry-case"><h4>案例：${escapeHtml(example.name)}</h4><p>${escapeHtml(example.description)}</p><p>${escapeHtml(example.scope)} ${escapeHtml(example.period)}</p><p><a href="${escapeHtml(url.href)}" target="_blank" rel="noopener noreferrer">${escapeHtml(example.sourceLabel)} ↗</a></p><p>案例資料反映個別機構，不是行業總量。</p>${financialTable}</section>`;
}

function renderPrivateHouseholds(snapshot) {
  const metrics = [
    ['establishments', '受保障家庭僱主機構', '個機構'],
    ['employment', '年度平均受保障職位', '個職位'],
    ['annualPay', '受保障職位平均年薪（名義）', '美元／年']
  ];
  const note = 'BLS QCEW 按 NAICS 814110 統計有受保障僱員的家庭僱主，不包括部分家庭僱工；職位不等於獨立人數。薪金為名義平均數，並非中位數。';
  const charts = metrics.map(([key, label, unit]) => renderMetric(snapshot,
    {nameZh:'家庭住戶僱工', series:snapshot.privateHouseholds}, key, 'private-households',
    {label, unit, source:'blsHouseholds', note})).join('');
  return `<article class="industry-item" id="private-households"><h3>家庭住戶僱工</h3><p>家庭直接僱用照顧、家務或園藝等人員。</p><details><summary>查看家庭住戶僱工數據</summary><div class="industry-detail"><p>此分項屬於「其他服務」的一部分，與其他服務總數重疊，不可相加；其範圍亦不等於全部家庭僱工。沒有獨立的 BEA 增加值及實質增長數字。</p><div class="industry-metrics">${charts}</div></div></details></article>`;
}

function renderComparison(snapshot, key) {
  const metric = metricInfo[key];
  const entries = Object.entries(snapshot.industries);
  const available = entries.flatMap(([, industry]) => validSeries(industry.series?.[key]));
  const years = available.map(row => Number(row[0]));
  const year = years.length ? Math.max(...years) : null;
  const rows = entries.map(([id, industry]) => {
    const observation = validSeries(industry.series?.[key]).find(row => Number(row[0]) === year);
    const label = id === 'government' && ['employment', 'annualPay'].includes(key) ? '政府僱主（所有行業）' : industry.nameZh;
    return {id, label, value: observation?.[1] ?? null, status: observation?.[2] ?? '該年缺數'};
  }).sort((a, b) => (Number.isFinite(b.value) ? b.value : -Infinity) - (Number.isFinite(a.value) ? a.value : -Infinity));
  document.querySelector('#comparison-title').textContent = `${metric.label} · ${year ? year + ' 年' : '暫無數據'}`;
  document.querySelector('#comparison-description').textContent = `${metric.note} ${year ? '只比較同一年。' : ''}`;
  document.querySelector('#comparison-chart').innerHTML = bars(rows, metric.unit, true);
  document.querySelector('#comparison-table').innerHTML = table(`${metric.label} ${year ?? ''}年`, rows, metric.unit);
  document.querySelector('#comparison-source').innerHTML = sourceLink(snapshot, metric) + (['employment', 'annualPay'].includes(key) ? `<br>${sourceLink(snapshot, detailMetric(key, 'government'))}` : '');
}

function openHash() {
  let id;
  try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
  const article = document.getElementById(id);
  if (article?.classList.contains('industry-item')) {
    const disclosure = article.querySelector('details');
    if (disclosure) disclosure.open = true;
    requestAnimationFrame(() => article.scrollIntoView({block: 'start'}));
  }
}

async function main() {
  try {
    const {default: snapshot} = await import('./us-industry-snapshot.js?v=20261130-government-levels');
    if (!snapshot || !snapshot.industries || !Object.keys(snapshot.industries).length) throw new Error('missing industry data');
    document.querySelector('#industry-snapshot-date').textContent = `固定快照 · 數據核對日期：${snapshot.checkedAt || '見資料來源'}`;
    const entries = Object.entries(snapshot.industries);
    const select = document.querySelector('#industry-metric');
    for (const [key, metric] of Object.entries(metricInfo)) select.add(new Option(metric.label, key));
    renderComparison(snapshot, select.value);
    select.addEventListener('change', () => renderComparison(snapshot, select.value));
    document.querySelector('#industry-index').innerHTML = entries.map(([id, item]) => `<a href="#${escapeHtml(id)}">${escapeHtml(item.nameZh)}</a>`).join('');
    const list = document.querySelector('#industry-list');
    list.innerHTML = entries.map(([id, item]) => `<article class="industry-item" id="${escapeHtml(id)}"><h3>${escapeHtml(item.nameZh)}</h3><p>${escapeHtml(introductions[id] || '查看該行業的官方數據及案例。')}</p><details><summary>查看${escapeHtml(item.nameZh)}發展及案例</summary><div class="industry-detail"></div></details></article>`).join('');
    if (snapshot.privateHouseholds) {
      document.querySelector('#industry-index').insertAdjacentHTML('beforeend', '<a href="#private-households">家庭住戶僱工</a>');
      list.insertAdjacentHTML('beforeend', renderPrivateHouseholds(snapshot));
    }
    list.addEventListener('toggle', event => {
      if (!(event.target instanceof HTMLDetailsElement) || !event.target.open) return;
      const detail = event.target.querySelector(':scope > .industry-detail');
      if (!detail || detail.childElementCount) return;
      const id = event.target.closest('.industry-item').id;
      const industry = snapshot.industries[id];
      detail.innerHTML = `<div class="industry-metrics">${Object.keys(metricInfo).map(key => renderMetric(snapshot, industry, key, id)).join('')}</div>${id === 'government' ? renderGovernmentBreakdown(snapshot, industry) : ''}${renderCase(id)}`;
    }, true);
    window.addEventListener('hashchange', openHash);
    openHash();
  } catch (error) {
    document.querySelector('#industry-list').textContent = '行業數據暫時未能載入，請稍後再試。';
    document.querySelector('#comparison-description').textContent = '行業比較暫時未能載入。';
    console.error('Industry snapshot unavailable:', error);
  }
}

main();
