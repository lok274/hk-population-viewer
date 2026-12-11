const gridSelector = '.society-grid, .state-grid, .metric-cards, .industry-stat-cards, .us-chart-grid';
const enhanced = new WeakMap();
const number = new Intl.NumberFormat('zh-Hant-HK', {maximumSignificantDigits: 4});

function previousPeriod(period, adjustment) {
  if (/^\d{4}$/.test(period)) return String(Number(period) - 1);
  if (/^\d{4}-FY$/.test(period)) return `${Number(period.slice(0, 4)) - 1}-FY`;
  const quarter = /^(\d{4})-Q([1-4])$/.exec(period);
  if (quarter) {
    if (adjustment === 'seasonally-adjusted') {
      const q = Number(quarter[2]);
      return q === 1 ? `${Number(quarter[1]) - 1}-Q4` : `${quarter[1]}-Q${q - 1}`;
    }
    return adjustment === 'not-seasonally-adjusted' ? `${Number(quarter[1]) - 1}-Q${quarter[2]}` : null;
  }
  const month = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(period);
  if (month) {
    if (adjustment === 'seasonally-adjusted') {
      const m = Number(month[2]);
      return m === 1 ? `${Number(month[1]) - 1}-12` : `${month[1]}-${String(m - 1).padStart(2, '0')}`;
    }
    return adjustment === 'not-seasonally-adjusted' ? `${Number(month[1]) - 1}-${month[2]}` : null;
  }
  return null;
}

function hasBreak(row) {
  return /[bd]/i.test(row.flag || '') || /(?:序列中斷|定義不同|口徑中斷|口徑改變)/.test(row.status || '');
}

export function comparableChange(observations, unit, adjustment = 'unknown', currentPeriod = null, formatter = number) {
  if (!Array.isArray(observations)) return null;
  const current = currentPeriod ? observations.find(row => row.period === currentPeriod) : observations.at(-1);
  if (!current || !Number.isFinite(current.value) || hasBreak(current)) return null;
  const normalizedAdjustment = adjustment === '經季節性調整' ? 'seasonally-adjusted'
    : adjustment === '未經季節性調整' ? 'not-seasonally-adjusted' : adjustment;
  const baselinePeriod = previousPeriod(current.period, normalizedAdjustment);
  if (!baselinePeriod) return null;
  const baseline = observations.find(row => row.period === baselinePeriod);
  if (!baseline || !Number.isFinite(baseline.value) || hasBreak(baseline)) return null;
  if (observations.some(row => row.period > baselinePeriod && row.period < current.period && hasBreak(row))) return null;
  const difference = current.value - baseline.value;
  const direction = difference > 0 ? '上升' : difference < 0 ? '下降' : '持平';
  const isPercentage = /%|百分比|百分率/.test(unit);
  const amount = difference === 0 ? '' : ` ${formatter.format(Math.abs(difference))} ${isPercentage ? '個百分點' : unit}`;
  return `較 ${baselinePeriod} ${direction}${amount}`;
}

export function appendMetricChange(card, observations, unit, adjustment = 'unknown', currentPeriod = null) {
  const label = comparableChange(observations, unit, adjustment, currentPeriod);
  if (!label) return;
  const note = document.createElement('p');
  note.className = 'metric-change';
  note.textContent = label;
  const value = card.querySelector(':scope > .society-stat, :scope > .state-value, :scope > .us-chart-value');
  if (value) value.after(note);
  else card.append(note);
}

function cardAvailable(card) {
  if (card.dataset.metricAvailable) return card.dataset.metricAvailable === 'true';
  const value = card.querySelector(':scope > .society-stat, :scope > .state-value, :scope > .metric-card-value');
  return !value || !/^(?:缺數|未有數字|—|暫無)/.test(value.textContent.trim());
}

function openHashTarget() {
  if (!location.hash) return;
  let id;
  try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
  const target = document.getElementById(id);
  if (!target) return;
  let parent = target.parentElement;
  let opened = false;
  while (parent) {
    if (parent instanceof HTMLDetailsElement && !parent.open) { parent.open = true; opened = true; }
    parent = parent.parentElement;
  }
  if (opened) requestAnimationFrame(() => target.scrollIntoView());
}

function enhanceGrid(grid) {
  if (grid.closest('[data-metric-remaining]')) return;
  const old = enhanced.get(grid);
  const direct = [...grid.children].filter(child => child !== old?.empty);
  const chartGrid = grid.classList.contains('us-chart-grid');
  const selector = chartGrid ? '.us-chart' : 'article';
  if (!direct.length || direct.some(child => !child.matches(selector))) return;
  if (old && direct.length === old.visible.length && direct.every((node, i) => node === old.visible[i])) return;
  const appended = old && old.visible.every(node => direct.includes(node));
  const all = appended ? [...old.all, ...direct.filter(node => !old.all.includes(node))] : direct;
  old?.more.remove();
  old?.empty?.remove();
  if (all.length <= 4) { enhanced.delete(grid); return; }
  const visible = all.filter(cardAvailable).slice(0, 4);
  const remaining = all.filter(card => !visible.includes(card));
  grid.replaceChildren(...visible);
  const more = document.createElement('details');
  more.className = 'metric-more';
  const summary = document.createElement('summary');
  summary.textContent = `查看其餘 ${remaining.length} ${chartGrid ? '張圖表' : '項指標'}`;
  const rest = document.createElement('div');
  rest.className = grid.className;
  rest.dataset.metricRemaining = '';
  rest.append(...remaining);
  more.append(summary, rest);
  grid.after(more);
  let empty = null;
  if (!visible.length) {
    empty = document.createElement('p');
    empty.className = 'metric-empty';
    empty.textContent = '本主題暫無可用數值。';
    grid.append(empty);
  }
  enhanced.set(grid, {visible, all, more, empty});
}

let frame = 0;
function schedule() {
  if (frame) return;
  frame = requestAnimationFrame(() => {
    frame = 0;
    observer.disconnect();
    document.querySelectorAll(gridSelector).forEach(enhanceGrid);
    observer.observe(document.body, {childList: true, subtree: true});
    openHashTarget();
  });
}
const observer = new MutationObserver(schedule);
observer.observe(document.body, {childList: true, subtree: true});
addEventListener('hashchange', openHashTarget);
schedule();
