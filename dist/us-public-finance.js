(() => {
  const data = window.US_PUBLIC_FINANCE;
  const select = document.querySelector('#local-finance-series');
  const target = document.querySelector('#local-finance-chart');
  if (!data?.series?.length || !select || !target) {
    if (target) target.textContent = '州及地方財政數據暫未能載入。';
    if (select) select.disabled = true;
    return;
  }
  const fmt = new Intl.NumberFormat('en-US');
  for (const series of data.series) select.add(new Option(series.label, series.id));
  function render() {
    const series = data.series.find(item => item.id === select.value);
    if (!series?.observations?.length || series.observations.some(row => !Number.isFinite(row.value) || row.value < 0 || !Number.isFinite(row.cv))) {
      target.textContent = '該項目數據暫缺。';
      return;
    }
    const max = Math.max(...series.observations.map(row => row.value));
    const intro = document.createElement('p');
    intro.textContent = `${series.label} · 單位：千美元 · 數據核對日期：${data.checkedAt}`;
    const bars = document.createElement('ul'); bars.className = 'society-bars'; bars.setAttribute('aria-label', `${series.label}歷年數據`);
    for (const row of series.observations) {
      const li = document.createElement('li');
      const label = document.createElement('div'); label.className = 'society-bar-label';
      const year = document.createElement('span'); year.textContent = `${row.year} 財政年度`;
      const value = document.createElement('strong'); value.textContent = `${fmt.format(row.value)} 千美元`;
      const track = document.createElement('div'); track.className = 'society-track'; track.setAttribute('aria-hidden', 'true');
      const fill = document.createElement('div'); fill.className = 'society-fill'; fill.style.setProperty('--width', `${max ? row.value / max * 100 : 0}%`);
      track.append(fill); label.append(year, value); li.append(label, track); bars.append(li);
    }
    const details = document.createElement('details');
    const summary = document.createElement('summary'); summary.textContent = '查看完整數據表及估計誤差'; details.append(summary);
    const wrap = document.createElement('div'); wrap.className = 'society-table-wrap'; wrap.tabIndex = 0;
    wrap.setAttribute('role', 'region'); wrap.setAttribute('aria-label', '州及地方財政數據表');
    const table = document.createElement('table'); table.createCaption().textContent = `${series.label}（千美元）`;
    const headers = table.createTHead().insertRow();
    for (const title of ['財政年度', '金額（千美元）', '變異係數（%）']) { const th = document.createElement('th'); th.scope = 'col'; th.textContent = title; headers.append(th); }
    const body = table.createTBody();
    for (const row of series.observations) {
      const tr = body.insertRow(); const year = document.createElement('th'); year.scope = 'row'; year.textContent = row.year; tr.append(year);
      tr.insertCell().textContent = fmt.format(row.value); tr.insertCell().textContent = row.cv.toFixed(2);
    }
    wrap.append(table); details.append(wrap);
    const source = document.createElement('p');
    const link = document.createElement('a'); link.href = 'https://data.census.gov/table/GOVSLOCALFINTIMESERIES.GS00LOCALFIN'; link.textContent = '美國人口普查局 · 州及地方政府財政表';
    source.append(link); target.replaceChildren(intro, bars, details, source);
  }
  select.addEventListener('change', render);
  render();
})();
