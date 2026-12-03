export function isIncomeDistribution(series) {
  return series.id === 'income-share-bottom-20' || series.id === 'income-share-top-20';
}

export function createLineChart(series, rows, label = series.label) {
  const valid = rows.filter(row => row[1] !== null);
  if (!valid.length) return null;
  const values = valid.map(row => row[1]);
  const min = Math.min(...values, 0), max = Math.max(...values, series.bounds ? 100 : 0), range = max - min || 1;
  const svgNs = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(svgNs, 'svg');
  svg.setAttribute('class', 'state-chart aggregate-chart');
  svg.setAttribute('viewBox', '0 0 300 110');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', label + '走勢；完整數值見下方數據表');
  const path = document.createElementNS(svgNs, 'path');
  const dots = [];
  const commands = [];
  const distribution = isIncomeDistribution(series);
  const yearStep = series.yearStep ?? 1;
  let previous = null;
  let previousBasis;
  rows.forEach(([period, value, status, note], index) => {
    if (value === null) {
      previous = null;
      return;
    }
    const x = 9 + index * 282 / Math.max(rows.length - 1, 1);
    const y = 82 - (value - min) * 64 / range;
    const basis = distribution ? /unit-record (income|consumption) data/i.exec(note)?.[1] : undefined;
    const basisChanged = distribution && (!basis || basis !== previousBasis);
    const sourceBreak = /(^|[;, ])B($|[;, ])|統計斷點|時間序列斷點/.test(status || '');
    const broken = previous === null || Number(period) - Number(previous) !== yearStep || sourceBreak || basisChanged;
    commands.push((broken ? 'M' : 'L') + x.toFixed(1) + ' ' + y.toFixed(1));
    previous = period;
    previousBasis = basis;
    const dot = document.createElementNS(svgNs, 'circle');
    dot.setAttribute('cx', x.toFixed(1));
    dot.setAttribute('cy', y.toFixed(1));
    dot.setAttribute('r', '2.7');
    dots.push(dot);
  });
  path.setAttribute('d', commands.join(' '));
  svg.append(path, ...dots);
  const start = document.createElementNS(svgNs, 'text');
  start.setAttribute('x', '8');
  start.setAttribute('y', '104');
  start.textContent = rows[0][0];
  const end = document.createElementNS(svgNs, 'text');
  end.setAttribute('x', '292');
  end.setAttribute('y', '104');
  end.setAttribute('text-anchor', 'end');
  end.textContent = rows.at(-1)[0];
  svg.append(start, end);
  return svg;
}
