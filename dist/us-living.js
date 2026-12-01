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
    container.replaceChildren('來源：');
    const link = document.createElement('a');
    link.href = `https://data.census.gov/table/ACSDT5Y${row.year}.${table}?g=010XX00US`;
    link.textContent = `美國人口普查局 ${table} 表（${row.period}）`;
    const download = document.createElement('a');
    download.href = row.sources[table];
    download.textContent = '原始資料下載（大型檔案）';
    container.append(link, ' · ', download);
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
    setSource('#rent-source', row, 'B25070');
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
