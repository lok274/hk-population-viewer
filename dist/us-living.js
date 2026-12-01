(() => {
  const snapshot = window.US_LIVING_SNAPSHOT;
  const select = document.querySelector('#living-year');
  if (!snapshot || !Array.isArray(snapshot.observations) || !snapshot.observations.length) {
    document.querySelector('#snapshot-date').textContent = '數據暫時無法載入';
    select.disabled = true;
    return;
  }
  const number = new Intl.NumberFormat('en-US');
  const pct = (part, total) => `${(part / total * 100).toFixed(1)}%`;
  const labels = ['少於 $10,000', '$10,000–14,999', '$15,000–19,999', '$20,000–24,999', '$25,000–29,999', '$30,000–34,999', '$35,000–39,999', '$40,000–44,999', '$45,000–49,999', '$50,000–59,999', '$60,000–74,999', '$75,000–99,999', '$100,000–124,999', '$125,000–149,999', '$150,000–199,999', '$200,000 或以上'];
  const groups = [
    { label: '少於 $35,000', start: 0, end: 6 },
    { label: '$35,000–74,999', start: 6, end: 11 },
    { label: '$75,000–149,999', start: 11, end: 14 },
    { label: '$150,000 或以上', start: 14, end: 16 }
  ];
  const byYear = new Map(snapshot.observations.map(row => [String(row.year), row]));
  const latest = snapshot.observations[snapshot.observations.length - 1];
  document.querySelector('#snapshot-date').textContent = `數據核對日期：${snapshot.checkedAt}`;
  for (const row of [...snapshot.observations].reverse()) {
    const option = document.createElement('option');
    option.value = row.year;
    option.textContent = row.period;
    select.append(option);
  }
  select.value = latest.year;

  function setText(id, value) { document.querySelector(id).textContent = value; }
  function setSource(id, row, table) {
    const container = document.querySelector(id);
    if (!row.sources?.[table]) { container.textContent = '該期間來源暫缺。'; return; }
    container.replaceChildren('來源：');
    const link = document.createElement('a');
    link.href = `https://data.census.gov/table/ACSDT5Y${row.year}.${table}?g=010XX00US`;
    link.textContent = `美國人口普查局 ${table} 表（${row.period}）`;
    const download = document.createElement('a');
    download.href = row.sources[table];
    download.textContent = '原始資料下載（大型檔案）';
    container.append(link, ' · ', download);
  }
  function breakdown(id, period, entries) {
    const container = document.querySelector(id);
    if (!entries || entries.some(entry => !Number.isFinite(entry.count) || !(entry.total > 0) || entry.count < 0 || entry.count > entry.total)) {
      container.textContent = '該期間資料暫缺。';
      return;
    }
    const list = document.createElement('ul');
    list.className = 'society-bars';
    for (const entry of entries) {
      const li = document.createElement('li');
      const label = document.createElement('div'); label.className = 'society-bar-label';
      const name = document.createElement('span'); name.textContent = entry.label;
      const value = document.createElement('strong'); value.textContent = pct(entry.count, entry.total);
      const track = document.createElement('div'); track.className = 'society-track'; track.setAttribute('aria-hidden', 'true');
      const fill = document.createElement('div'); fill.className = 'society-fill'; fill.style.setProperty('--width', pct(entry.count, entry.total));
      track.append(fill); label.append(name, value); li.append(label, track); list.append(li);
    }
    const details = document.createElement('details');
    const summary = document.createElement('summary'); summary.textContent = '查看估計數據表'; details.append(summary);
    const wrap = document.createElement('div'); wrap.className = 'society-table-wrap'; wrap.tabIndex = 0;
    wrap.setAttribute('role', 'region'); wrap.setAttribute('aria-label', '細分數據表，可水平捲動');
    const table = document.createElement('table'); table.createCaption().textContent = `${period} 年五年期估計`;
    const header = table.createTHead().insertRow();
    for (const text of ['類別', '估計數', '分母', '比例']) { const th = document.createElement('th'); th.scope = 'col'; th.textContent = text; header.append(th); }
    const body = table.createTBody();
    for (const entry of entries) {
      const tr = body.insertRow(); const th = document.createElement('th'); th.scope = 'row'; th.textContent = entry.label; tr.append(th);
      for (const value of [number.format(entry.count), number.format(entry.total), pct(entry.count, entry.total)]) tr.insertCell().textContent = value;
    }
    wrap.append(table); details.append(wrap); container.replaceChildren(list, details);
  }
  function render() {
    const row = byYear.get(select.value);
    if (!row) return;
    const eligible = row.renterTotal - row.renterNotComputed;
    setText('#median', `$${number.format(row.medianIncome)}`);
    setText('#income-period', `${row.period} 年 ACS 五年期估計，${row.year} 年美元。`);
    setSource('#median-source', row, 'B19013');
    setSource('#income-source', row, 'B19001');
    const chart = document.querySelector('#income-chart');
    const list = document.createElement('ul');
    list.className = 'society-bars';
    for (const group of groups) {
      const value = row.incomeBands.slice(group.start, group.end).reduce((a, b) => a + b, 0);
      const li = document.createElement('li');
      const title = document.createElement('div');
      title.className = 'society-bar-label';
      const name = document.createElement('span');
      name.textContent = group.label;
      const share = document.createElement('strong');
      share.textContent = pct(value, row.households);
      title.append(name, share);
      const track = document.createElement('div');
      track.className = 'society-track';
      track.setAttribute('aria-hidden', 'true');
      const fill = document.createElement('div');
      fill.className = 'society-fill';
      fill.style.setProperty('--width', pct(value, row.households));
      track.append(fill);
      li.append(title, track);
      list.append(li);
    }
    chart.replaceChildren(list);
    const table = document.createElement('table');
    const caption = table.createCaption();
    caption.textContent = `${row.period} 住戶收入組別（${row.year} 年美元）`;
    const head = table.createTHead().insertRow();
    for (const label of ['住戶收入', '住戶數目（估計）', '佔全部住戶']) {
      const cell = document.createElement('th');
      cell.scope = 'col'; cell.textContent = label; head.append(cell);
    }
    const body = table.createTBody();
    labels.forEach((label, i) => {
      const tr = body.insertRow();
      const th = document.createElement('th'); th.scope = 'row'; th.textContent = label; tr.append(th);
      tr.insertCell().textContent = number.format(row.incomeBands[i]);
      tr.insertCell().textContent = pct(row.incomeBands[i], row.households);
    });
    const wrap = document.createElement('div');
    wrap.className = 'society-table-wrap'; wrap.setAttribute('role', 'region');
    wrap.setAttribute('aria-label', '收入組別數據表，可水平捲動'); wrap.tabIndex = 0; wrap.append(table);
    document.querySelector('#income-table').replaceChildren(wrap);
    setText('#poverty-rate', pct(row.povertyCount, row.povertyUniverse));
    setText('#poverty-detail', `${row.period} 年：約 ${number.format(row.povertyCount)} 人低於門檻；可判定貧窮狀況的人口約 ${number.format(row.povertyUniverse)} 人。`);
    setSource('#poverty-source', row, 'B17001');
    setText('#rent-rate', pct(row.renterBurdened, eligible));
    setText('#rent-detail', `${row.period} 年：可計算的租住單位 ${number.format(eligible)} 個，其中 ${number.format(row.renterBurdened)} 個租金佔收入至少 30%；另有 ${number.format(row.renterNotComputed)} 個單位未能計算比例。`);
    setText('#rent-severe', `其中租金佔收入至少 50%：${pct(row.renterSeverelyBurdened, eligible)}。這是上面 30% 或以上的子集，不應相加。`);
    setSource('#rent-source', row, 'B25070');
    setText('#gini', Number.isFinite(row.gini) ? row.gini.toFixed(4) : '該期間資料暫缺');
    setSource('#gini-source', row, 'B19083');
    const povertyLabels = ['18 歲以下', '65 歲或以上'];
    breakdown('#poverty-age-chart', row.period, row.povertyAges?.map((item, i) => ({label: povertyLabels[i], count: item.below, total: item.universe})));
    setSource('#poverty-age-source', row, 'B17001');
    const ownerLabels = ['有按揭，住屋開支佔收入至少 30%', '無按揭，住屋開支佔收入至少 30%'];
    const ownerRows = row.owners?.map((item, i) => ({label: ownerLabels[i], count: item.burdened, total: item.total - item.notComputed}));
    const hasSevere = row.owners?.every(item => Number.isFinite(item.severelyBurdened));
    if (hasSevere) row.owners.forEach((item, i) => ownerRows.push({label: `${i ? '無按揭' : '有按揭'}，住屋開支佔收入至少 50%`, count: item.severelyBurdened, total: item.total - item.notComputed}));
    breakdown('#owner-chart', row.period, ownerRows);
    setText('#owner-severe-note', hasSevere ? '' : '此期間住屋開支佔收入至少 50% 的資料暫缺。');
    setSource('#owner-source', row, 'B25091');
    const healthLabels = ['19 歲以下', '19–34 歲', '35–64 歲', '65 歲或以上'];
    breakdown('#health-chart', row.period, row.healthGroups?.map((item, i) => ({label: healthLabels[i], count: item.uninsured, total: item.total})));
    setSource('#health-source', row, 'B27010');
    const benefitLabels = ['社會安全金', '補充保障收入（SSI）', '現金公共援助', '食物補助（SNAP）'];
    breakdown('#benefits-chart', row.period, row.benefitGroups?.map((item, i) => ({label: benefitLabels[i], count: item.received, total: item.total})));
    ['B19055', 'B19056', 'B19057', 'B22003'].forEach((table, i) => setSource(`#benefits-source-${i}`, row, table));
    breakdown('#internet-chart', row.period, row.internet && [
      {label: '有任何寬頻訂閱', count: row.internet.broadband, total: row.internet.total},
      {label: '沒有網絡接入', count: row.internet.noAccess, total: row.internet.total}
    ]);
    setSource('#internet-source', row, 'B28002');
    const commuteLabels = ['獨自駕駛', '共乘車輛', '公共交通', '單車', '步行', '的士、電單車及其他', '在家工作'];
    breakdown('#commute-chart', row.period, row.commute?.groups.map((count, i) => ({label: commuteLabels[i], count, total: row.commute.total})));
    setSource('#commute-source', row, 'B08006');
    const educationLabels = ['未高中畢業', '高中畢業', '部分大專或副學士', '學士或以上'];
    breakdown('#education-work-chart', row.period, row.educationGroups?.map((item, i) => ({label: educationLabels[i], count: item.unemployed, total: item.labourForce})));
    setSource('#education-work-source', row, 'B23006');
    const workLabels = ['16–19 歲', '20–24 歲', '25–44 歲', '45–54 歲', '55–64 歲', '65–69 歲', '70 歲或以上'];
    breakdown('#full-work-chart', row.period, row.workGroups?.map((item, i) => ({label: workLabels[i], count: item.fullYearFullTime, total: item.total})));
    setSource('#full-work-source', row, 'B23027');
  }
  const history = document.querySelector('#history-rows');
  for (const row of [...snapshot.observations].reverse()) {
    const tr = history.insertRow();
    const th = document.createElement('th'); th.scope = 'row'; th.textContent = row.period; tr.append(th);
    const eligible = row.renterTotal - row.renterNotComputed;
    for (const value of [`$${number.format(row.medianIncome)}`, pct(row.povertyCount, row.povertyUniverse), pct(row.renterBurdened, eligible), pct(row.renterSeverelyBurdened, eligible)]) tr.insertCell().textContent = value;
  }
  select.addEventListener('change', render);
  render();
})();
