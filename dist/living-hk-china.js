(() => {
  const data = window.LIVING_SNAPSHOT;
  const create = (tag, value, className) => {
    const node = document.createElement(tag);
    if (value !== undefined) node.textContent = value;
    if (className) node.className = className;
    return node;
  };
  if (!data || !data.income || !data.housing) {
    document.getElementById('living-error').hidden = false;
    return;
  }
  document.getElementById('checked').textContent = `數據核對日期：${data.checkedAt}。各指標以各自統計期間為準。`;
  for (const id of ['income', 'housing', 'income-sources', 'consumption', 'regional-income', 'regional-spending']) {
    const item = data[id];
    if (!item || !document.getElementById(id)) continue;
    if (!Array.isArray(item.rows) || !item.rows.length || item.rows.some(row => !Number.isFinite(row.value) || row.value < 0)) {
      document.getElementById('living-error').hidden = false;
      continue;
    }
    const section = document.getElementById(id);
    const heading = section.querySelector('h2').textContent;
    const commonStatus = item.rows.every(row => row.status === item.rows[0].status) ? item.rows[0].status : '各項狀態見詳細表';
    const meta = create('p', `${item.period} · ${item.unit} · ${commonStatus}`);
    section.append(meta);
    const chart = create('ul', undefined, 'living-bars');
    chart.setAttribute('aria-label', `${heading}數據`);
    const max = Math.max(...item.rows.map(row => row.value));
    const benchmark = id === 'income' || id === 'housing' ? item.rows[0] : null;
    if (benchmark) {
      const legend = create('p', `短線＝${benchmark.label}（同一統計期間及來源）`, 'living-benchmark-note');
      section.append(legend);
    }
    for (const row of item.rows) {
      const li = create('li');
      const label = create('span', row.label);
      const track = create('span', undefined, 'living-track');
      track.setAttribute('aria-hidden', 'true');
      const bar = create('span', undefined, 'living-bar');
      bar.style.width = `${max ? row.value / max * 100 : 0}%`;
      track.append(bar);
      if (benchmark) {
        const mark = create('span', undefined, 'living-benchmark');
        mark.style.left = `${max ? benchmark.value / max * 100 : 0}%`;
        track.append(mark);
      }
      li.append(label, track, create('strong', row.value.toLocaleString('zh-HK')));
      chart.append(li);
    }
    section.append(chart);
    const details = create('details');
    details.append(create('summary', '查看數據表及資料來源'));
    const wrapper = create('div', undefined, 'living-table-scroll');
    wrapper.setAttribute('role', 'region');
    wrapper.setAttribute('tabindex', '0');
    wrapper.setAttribute('aria-label', `${heading}數據表`);
    const table = create('table');
    table.append(create('caption', `${heading}：${item.period}，${item.unit}`));
    const head = create('thead');
    const headings = create('tr');
    for (const name of ['類別', '數值', '狀態']) {
      const th = create('th', name);
      th.scope = 'col';
      headings.append(th);
    }
    head.append(headings);
    table.append(head);
    const body = create('tbody');
    for (const row of item.rows) {
      const tr = create('tr');
      const th = create('th', row.label);
      th.scope = 'row';
      tr.append(th, create('td', row.value.toLocaleString('zh-HK')), create('td', row.status));
      body.append(tr);
    }
    table.append(body);
    wrapper.append(table);
    details.append(wrapper);
    const source = create('a', '查閱官方資料');
    source.href = item.source;
    const sourceFoot = create('p', undefined, 'living-source-foot');
    sourceFoot.append(source);
    section.append(sourceFoot, details);
  }
})();
