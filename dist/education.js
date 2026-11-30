const escapeHtml = value => String(value).replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[character]));
const fixed = value => value.toLocaleString('en-HK', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const integer = value => value.toLocaleString('en-HK');
const money = value => (value / 100).toLocaleString('en-HK', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const status = value => `<span class="status-pill${value === '臨時數字' ? ' provisional' : ['修訂數字', '修訂預算'].includes(value) ? ' revised' : ''}">${escapeHtml(value)}</span>`;
const sourceLink = source => `<a class="source-link" href="${escapeHtml(source.url)}" target="_blank" rel="noreferrer">${escapeHtml(source.title)} · ${escapeHtml(source.table)} · ${escapeHtml(source.page)} ↗</a>`;
const observationRows = series => series.flatMap(item => item.observations.map(observation => ({ label: item.label, observation })));

function dataDetails(caption, rows) {
  return `<details class="data-details"><summary>詳細數據與來源（${rows.length} 項觀測）</summary><div class="table-scroll" role="region" aria-label="${escapeHtml(caption)}，可橫向捲動" tabindex="0"><table class="data-table"><caption>${escapeHtml(caption)}</caption><thead><tr><th scope="col">分類</th><th scope="col">期間</th><th scope="col">數值</th><th scope="col">單位</th><th scope="col">狀態</th><th scope="col">範圍及基準</th><th scope="col">官方來源</th></tr></thead><tbody>${rows.map(({ label, observation: row }) => `<tr data-observation="${escapeHtml(label)}-${escapeHtml(row.period.label)}"><th scope="row">${escapeHtml(label)}</th><td>${escapeHtml(row.period.label)}${row.period.kind === 'school-year' ? ' 學年' : row.period.kind === 'fiscal-year' ? ' 財政年度' : ' 年'}</td><td>${['所', '百萬港元'].includes(row.unit) ? integer(row.value) : fixed(row.value)}</td><td>${escapeHtml(row.unit)}</td><td>${status(row.status)}</td><td class="table-basis">${escapeHtml(row.scope)}<br>${escapeHtml(row.basis)}</td><td>${sourceLink(row.source)}</td></tr>`).join('')}</tbody></table></div></details>`;
}

function renderStudents(series) {
  const maximum = Math.ceil(Math.max(...series.flatMap(item => item.observations.map(row => row.value))) / 100) * 100;
  const firstPeriod = series[0].observations[0].period.label;
  return `<p class="education-chart-note">四個學段共用 0 至 ${maximum} 千人刻度，柱高可直接比較。每個學年獨立顯示。</p><div class="education-student-grid">${series.map(item => {
    const first = item.observations[0];
    const latest = item.observations.at(-1);
    const change = latest.value - first.value;
    return `<article class="education-student-card"><h3>${escapeHtml(item.label)}</h3><p class="education-comparison">${escapeHtml(latest.period.label)} 較 ${escapeHtml(firstPeriod)} <strong>${change < 0 ? '少' : '多'} ${fixed(Math.abs(change))} 千人</strong></p><div class="education-columns"><div class="education-column-grid" aria-hidden="true">${[maximum, maximum * .75, maximum * .5, maximum * .25, 0].map(value => `<span><i>${integer(value)}</i></span>`).join('')}</div>${item.observations.map((row, index) => `<div class="education-column education-year-${index}"><div class="education-column-plot"><div class="education-column-fill" style="height:${row.value / maximum * 100}%"><strong>${fixed(row.value)}</strong></div></div><p class="education-column-period">${escapeHtml(row.period.label)}<small>學年</small></p><div class="education-column-status">${status(row.status)}</div></div>`).join('')}</div></article>`;
  }).join('')}</div><p class="education-chart-note">學生統計包括普通學校以外的部分課程及特殊教育。專上教育一般以該年 12 月底計，其他學段一般以學年開始時計，並非同一天的總人數。</p><div class="source-foot">${sourceLink(series[0].observations[0].source)}</div>${dataDetails('各學段學生人數，單位為千人', observationRows(series))}`;
}

function renderSchools(series) {
  const maximum = Math.ceil(Math.max(...series.map(item => item.observations.at(-1).value)) / 200) * 200;
  const latestPeriod = series[0].observations.at(-1).period.label;
  return `<p class="education-highlight">按註冊學校計算。部分學校同時設有小學和中學，所以各類數目不相加成全港學校總數。</p><div class="education-school-bars">${series.map(item => {
    const latest = item.observations.at(-1);
    return `<div class="education-school-row"><h3>${escapeHtml(item.label)}</h3><div class="education-school-track" aria-hidden="true"><span style="width:${latest.value / maximum * 100}%"></span></div><p><strong>${integer(latest.value)}</strong> 所</p></div>`;
  }).join('')}<div class="education-school-axis" aria-hidden="true"><span>0</span><span>${maximum / 2}</span><span>${maximum} 所</span></div></div><p class="education-chart-note">${escapeHtml(latestPeriod)} 學年，全部為表列數字。特殊學校數目不代表所有有特殊教育需要學生的教育安排。</p><div class="education-school-history">${series.map(item => `<article><h3>${escapeHtml(item.label)}</h3><dl>${item.observations.map(row => `<div><dt>${escapeHtml(row.period.label)} 學年</dt><dd>${integer(row.value)} <small>所</small></dd></div>`).join('')}</dl></article>`).join('')}</div><p class="education-chart-note">幼稚園統計不包括社會福利署特殊幼兒中心。學校數目與上方學生統計的涵蓋範圍不同，不能直接相除。</p><div class="source-foot">${sourceLink(series[0].observations[0].source)}</div>${dataDetails('各類註冊學校數目，單位為所', observationRows(series))}`;
}

function renderAttainment(distribution) {
  const { categories, periods } = distribution;
  const degreeIndex = categories.findIndex(item => item.id === 'degree');
  const first = periods[0];
  const latest = periods.at(-1);
  const change = latest.shares[degreeIndex].value - first.shares[degreeIndex].value;
  const rows = periods.flatMap(item => item.shares.map((observation, index) => ({ label: categories[index].label, observation })));
  return `<div class="education-definition"><h3>「讀過」與「畢業」有分別</h3><p>這裏統計 15 歲及以上陸上非住院人口，即不包括院舍住院人士及水上居民。數字表示最高曾就讀哪一級正式課程，包括未完成的課程。讀過大學但未完成課程，也可能列入學位課程組別；學位課程包括本地及非本地院校的學士及研究生課程。</p><a class="source-link" href="https://www.census2021.gov.hk/tc/terms_and_definitions.html" target="_blank" rel="noreferrer">人口普查教育程度定義 ↗</a><a class="source-link" href="https://www.censtatd.gov.hk/en/web_table.html?id=110-06812" target="_blank" rel="noreferrer">綜合住戶統計調查及人口範圍 ↗</a></div><p class="education-attainment-insight">最高曾就讀學位課程的比例，由 ${first.period.year} 年的 <strong>${fixed(first.shares[degreeIndex].value)}%</strong> 變為 ${latest.period.year} 年的 <strong>${fixed(latest.shares[degreeIndex].value)}%</strong>，${change < 0 ? '減少' : '增加'} <strong>${fixed(Math.abs(change))} 個百分點</strong>。</p><div class="education-attainment-legend">${categories.map((item, index) => `<span><i class="education-category-${index}" aria-hidden="true"></i>${escapeHtml(item.label)}</span>`).join('')}</div><div class="education-attainment-grid">${periods.map(({ period, shares }) => {
    const sum = shares.reduce((total, row) => total + row.value, 0);
    return `<article class="education-attainment-card"><h3>${period.year} 年 <small>15 歲及以上人口</small></h3><div class="education-stacked-bar" aria-hidden="true">${shares.map((row, index) => `<span class="education-category-${index}" style="width:${row.value / sum * 100}%"></span>`).join('')}</div><dl>${shares.map((row, index) => `<div><dt><i class="education-category-${index}" aria-hidden="true"></i>${escapeHtml(categories[index].label)}</dt><dd>${fixed(row.value)}%</dd></div>`).join('')}</dl></article>`;
  }).join('')}</div><p class="education-chart-note">比例保留官方的一位小數。分項四捨五入後相加可能不等於 100%；色帶按各年分項總和換算寬度以填滿整條，標示數值保持不變。所有年份均為表列數字。</p><div class="source-foot">${sourceLink(rows[0].observation.source)}</div>${dataDetails('15歲及以上人口最高就讀程度，單位為百分比', rows)}`;
}

function renderTeacherRatios(series) {
  const maximum = Math.max(14, Math.ceil(Math.max(...series.flatMap(item => item.observations.map(row => row.value)))));
  return `<p class="education-highlight">師生比例指每 1 位教師對應多少名學生，不是每班人數。以下直接使用教育局公布的比例；數字較低，只表示平均每名教師對應較少學生，不能單憑它判斷教學質素或人手分配。</p><p class="education-chart-note">四類學校的統計範圍和教師計法有別，請以同類學校的歷年數字作比較。每張圖由 0 起，橫條滿格代表 ${maximum} 名學生／教師。</p><div class="education-ratio-grid">${series.map(item => {
    const latest = item.observations.at(-1);
    return `<article class="education-ratio-card"><h3>${escapeHtml(item.label)}</h3><p class="education-ratio-latest">${escapeHtml(latest.period.label)} 學年：<strong>1 位教師對應 ${fixed(latest.value)} 名學生</strong> ${status(latest.status)}</p><div class="education-ratio-rows">${item.observations.map(row => `<div class="education-ratio-row"><span>${escapeHtml(row.period.label)}</span><div class="education-ratio-track" aria-hidden="true"><i style="width:${row.value / maximum * 100}%"></i></div><strong>${fixed(row.value)}</strong></div>`).join('')}</div></article>`;
  }).join('')}</div><p class="education-chart-note">本地幼稚園按半日制等值計算；本地普通中小學不包括國際及特殊學校；特殊學校不包括英基特殊學校。修訂狀態依各教育局資料表標示。</p>${dataDetails('各類學校師生比例，單位為學生／教師', observationRows(series))}`;
}

function renderExpenditure(expenditure) {
  const { total, recurrent, governmentShare, originalBudget } = expenditure;
  const rows = total.flatMap((row, index) => [{ label: '政府教育開支總額', observation: row }, { label: '其中：經常開支', observation: recurrent[index] }]);
  rows.push({ label: '佔政府開支總額', observation: governmentShare });
  const maximum = Math.max(120000, Math.ceil(Math.max(...total.map(row => row.value)) / 20000) * 20000);
  const actual = total.map((row, index) => ({ row, recurring: recurrent[index] })).filter(item => item.row.status === '實際開支');
  const estimates = total.map((row, index) => ({ row, recurring: recurrent[index] })).filter(item => item.row.status !== '實際開支');
  const originalShown = total.some(row => row.period.startYear === originalBudget.year && row.status === '預算' && row.source.url === originalBudget.sourceTotal.url);
  return `<p class="education-highlight">這裏是政府教育開支，並非全港所有教育投資。金額按當時價格計算，未扣除通脹。經常開支已包含在總額之內，兩者不可相加。</p><p class="education-chart-note">財政年度由 4 月 1 日至翌年 3 月 31 日，與學年不同。圖表的橫條由 0 起，滿格代表 ${money(maximum)} 億港元。</p><div class="education-spending-history">${actual.map(({ row, recurring }) => `<article class="education-spending-year"><h3>${escapeHtml(row.period.label)} <small>財政年度 · ${escapeHtml(row.status)}</small></h3><div class="education-spending-line"><span>總額</span><div class="education-spending-track" aria-hidden="true"><i style="width:${row.value / maximum * 100}%"></i></div><strong>${money(row.value)} 億</strong></div><div class="education-spending-line recurrent"><span>其中經常</span><div class="education-spending-track" aria-hidden="true"><i style="width:${recurring.value / maximum * 100}%"></i></div><strong>${money(recurring.value)} 億</strong></div></article>`).join('')}</div>${estimates.length ? `<h3 class="education-spending-subtitle">修訂預算與預算（與實際開支分開）</h3><div class="education-estimate-grid">${estimates.map(({row, recurring}) => `<article class="education-estimate-card"><h4>${escapeHtml(row.period.label)} 財政年度 ${status(row.status)}</h4><p>教育開支總額 <strong>${money(row.value)} 億港元</strong></p><p>其中經常開支 <strong>${money(recurring.value)} 億港元</strong></p></article>`).join('')}</div>` : ''}<p class="education-share"><strong>${fixed(governmentShare.value)}%</strong>：${escapeHtml(governmentShare.period.label)} 財政年度，教育開支佔<strong>政府開支總額</strong>的比例。${status(governmentShare.status)} ${sourceLink(governmentShare.source)}</p>${originalShown ? '' : `<p class="education-chart-note">參考：2026/27 年度原預算教育開支總額 ${money(originalBudget.total)} 億港元，經常開支 ${money(originalBudget.recurrent)} 億港元，佔政府開支 ${fixed(originalBudget.share)}%。這是最初預算，與官方後來公布的修訂預算或實際開支屬不同版本。${sourceLink(originalBudget.sourceTotal)} ${sourceLink(originalBudget.sourceRecurrent)} ${sourceLink(originalBudget.source)}</p>`}<p class="education-chart-note">修訂預算和原來預算屬預計數字，不能當成已核實的實際支出。金額圖以億港元顯示至小數點後兩位；下方明細保留官方原值，單位為百萬港元。</p>${dataDetails('政府教育開支及佔比', rows)}`;
}

function renderEducation(education) {
  document.querySelector('#students-chart').innerHTML = renderStudents(education.students);
  document.querySelector('#schools-chart').innerHTML = renderSchools(education.schools);
  document.querySelector('#attainment-chart').innerHTML = renderAttainment(education.attainment);
  document.querySelector('#teacher-ratios-chart').innerHTML = renderTeacherRatios(education.teacherRatios);
  document.querySelector('#expenditure-chart').innerHTML = renderExpenditure(education.expenditure);
  document.querySelector('#education-version').textContent = `教育局資料定期檢查，經審核後發布；2026/27 原預算保留獨立來源`;
}

function showLoadError(error) {
  console.error('教育資料載入失敗', error);
  for (const id of ['students-chart', 'schools-chart', 'attainment-chart', 'teacher-ratios-chart', 'expenditure-chart']) document.querySelector(`#${id}`).innerHTML = '';
  const target = document.querySelector('#education-error');
  target.hidden = false;
  target.className = 'education-error';
  target.innerHTML = '<h2>教育資料暫時未能載入</h2><p>請檢查網絡後<a href="./education.html">重新載入教育概覽</a>。</p>';
  document.querySelector('#education-version').textContent = '資料未能載入';
}

import('./education-data.js?v=20261130-auto')
  .then(({ education }) => renderEducation(education))
  .catch(showLoadError);
