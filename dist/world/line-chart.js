export function isIncomeDistribution(series) {
  return series.id === 'income-share-bottom-20' || series.id === 'income-share-top-20';
}

const compactFmt = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});

function formatTick(value) {
  const abs = Math.abs(value);
  if (abs >= 1e9) return compactFmt.format(value / 1e8) + '億';
  if (abs >= 1e6) return compactFmt.format(value / 1e4) + '萬';
  return compactFmt.format(value);
}

export function createLineChart(series, rows, label = series.label, {wide = false} = {}) {
  const valid = rows.filter(row => row[1] !== null);
  if (!valid.length) return null;
  const values = valid.map(row => row[1]);
  const rawMin = Math.min(...values, 0);
  const rawMax = Math.max(...values, series.bounds ? 100 : 0);
  const range = rawMax - rawMin || 1;
  const W = wide ? 560 : 340;
  const H = wide ? 210 : 126;
  const padL = wide ? 54 : 10;
  const padR = wide ? 22 : 10;
  const padT = wide ? 22 : 16;
  const padB = wide ? 28 : 24;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;

  const svgNs = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNs, 'svg');
  svg.setAttribute('class', wide ? 'state-chart aggregate-chart aggregate-chart-wide' : 'state-chart aggregate-chart');
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', label + '走勢；完整數值見數據表');

  // Subtle horizontal gridlines
  const gridGroup = document.createElementNS(svgNs, 'g');
  gridGroup.setAttribute('class', 'chart-grid');
  const ticks = wide ? [rawMax, rawMin + range / 2, rawMin] : [rawMax, rawMin];
  for (const tickVal of ticks) {
    const y = padT + (1 - (tickVal - rawMin) / range) * plotH;
    const line = document.createElementNS(svgNs, 'line');
    line.setAttribute('x1', String(padL));
    line.setAttribute('x2', String(W - padR));
    line.setAttribute('y1', y.toFixed(1));
    line.setAttribute('y2', y.toFixed(1));
    gridGroup.append(line);
    if (wide) {
      const t = document.createElementNS(svgNs, 'text');
      t.setAttribute('x', String(padL - 8));
      t.setAttribute('y', (y + 3.5).toFixed(1));
      t.setAttribute('text-anchor', 'end');
      t.setAttribute('class', 'chart-axis-label');
      t.textContent = formatTick(tickVal);
      gridGroup.append(t);
    }
  }
  if (rawMin < 0 && rawMax > 0) {
    const zeroY = padT + (1 - (0 - rawMin) / range) * plotH;
    const zeroLine = document.createElementNS(svgNs, 'line');
    zeroLine.setAttribute('x1', String(padL));
    zeroLine.setAttribute('x2', String(W - padR));
    zeroLine.setAttribute('y1', zeroY.toFixed(1));
    zeroLine.setAttribute('y2', zeroY.toFixed(1));
    zeroLine.setAttribute('class', 'chart-zero-line');
    gridGroup.append(zeroLine);
  }
  svg.append(gridGroup);

  const path = document.createElementNS(svgNs, 'path');
  const dots = [];
  const commands = [];
  const distribution = isIncomeDistribution(series);
  const yearStep = series.yearStep ?? 1;
  let previous = null;
  let previousBasis;
  let lastPoint = null;

  rows.forEach(([period, value, status, note], index) => {
    if (value === null) {
      previous = null;
      return;
    }
    const x = padL + index * plotW / Math.max(rows.length - 1, 1);
    const y = padT + (1 - (value - rawMin) / range) * plotH;
    const basis = distribution ? /unit-record (income|consumption) data/i.exec(note)?.[1] : undefined;
    const basisChanged = distribution && (!basis || basis !== previousBasis);
    const sourceBreak = /(^|[;, ])B($|[;, ])|統計斷點|時間序列斷點/.test(status || '');
    const broken = previous === null || Number(period) - Number(previous) !== yearStep || sourceBreak || basisChanged;
    commands.push((broken ? 'M' : 'L') + x.toFixed(1) + ' ' + y.toFixed(1));
    previous = period;
    previousBasis = basis;
    lastPoint = {x, y, period, value};

    const dot = document.createElementNS(svgNs, 'circle');
    dot.setAttribute('cx', x.toFixed(1));
    dot.setAttribute('cy', y.toFixed(1));
    dot.setAttribute('r', wide ? '3.5' : '2.7');
    const title = document.createElementNS(svgNs, 'title');
    title.textContent = `${period}：${compactFmt.format(value)} ${series.unit || ''}`.trim();
    dot.append(title);
    dots.push(dot);
  });

  path.setAttribute('d', commands.join(' '));
  svg.append(path, ...dots);

  if (lastPoint && wide) {
    const endVal = document.createElementNS(svgNs, 'text');
    endVal.setAttribute('x', Math.min(W - padR, lastPoint.x).toFixed(1));
    endVal.setAttribute('y', Math.max(17, lastPoint.y - 9).toFixed(1));
    endVal.setAttribute('text-anchor', 'end');
    endVal.setAttribute('class', 'chart-latest-label');
    endVal.textContent = `${lastPoint.period}：${formatTick(lastPoint.value)}`;
    svg.append(endVal);
  }

  const start = document.createElementNS(svgNs, 'text');
  start.setAttribute('x', String(padL));
  start.setAttribute('y', String(H - 6));
  start.setAttribute('class', 'chart-axis-label');
  start.textContent = rows[0][0];

  const end = document.createElementNS(svgNs, 'text');
  end.setAttribute('x', String(W - padR));
  end.setAttribute('y', String(H - 6));
  end.setAttribute('text-anchor', 'end');
  end.setAttribute('class', 'chart-axis-label');
  end.textContent = rows.at(-1)[0];
  svg.append(start, end);

  if (wide && rows.length >= 5) {
    const midIdx = Math.floor(rows.length / 2);
    const mid = document.createElementNS(svgNs, 'text');
    mid.setAttribute('x', (padL + midIdx * plotW / Math.max(rows.length - 1, 1)).toFixed(1));
    mid.setAttribute('y', String(H - 6));
    mid.setAttribute('text-anchor', 'middle');
    mid.setAttribute('class', 'chart-axis-label');
    mid.textContent = rows[midIdx][0];
    svg.append(mid);
  }
  return svg;
}
