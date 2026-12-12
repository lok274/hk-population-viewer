import {comparableChange} from './metric-overview.js?v=20261211-phase3-format';
import {chartReader} from './chart-reader.js?v=20261212-labels';

const statusLabels = {
  published: '官方表列',
  estimate: '估算',
  advance: '初值',
  preliminary: '初步數字',
  revised: '修訂數字',
  effective: '政策生效',
  asOf: '當日結餘',
  shutdown: '缺數',
};
const percent = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 1, maximumFractionDigits: 1});
const standard = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 4});
const dollar = new Intl.NumberFormat('zh-Hant-HK', {minimumFractionDigits: 2, maximumFractionDigits: 2});
const axis = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, character => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[character]);
}

function formatted(value, unit, derived = false) {
  if (value === null) return '缺數';
  if (unit === '%') return (derived ? percent : standard).format(value) + '%';
  if (unit === '美元' || unit === '美元／小時') return dollar.format(value) + ' ' + unit;
  return standard.format(value) + ' ' + unit;
}

function periodLabel(period, frequency) {
  if (frequency === 'fiscal') return '財年 ' + period;
  if (frequency === 'quarterly') return period.slice(0, 4) + ' 年第 ' + period.at(-1) + ' 季';
  if (frequency === 'monthly') return period.slice(0, 4) + ' 年 ' + Number(period.slice(-2)) + ' 月';
  if (frequency === 'annual') return period + ' 年';
  return period;
}

function visible(series) {
  return series.observations.slice(series.context);
}

function levels(series, unit = series.unit, divisor = 1) {
  return {
    label: series.labelZh,
    unit,
    frequency: series.frequency,
    points: visible(series).map(row => ({...row, value: row.value === null ? null : row.value / divisor})),
  };
}

function changes(series, months) {
  const original = new Map(series.observations.map(row => [row.period, row]));
  const yearOnYear = months === 12;
  return {
    label: series.labelZh + (yearOnYear ? '按年變動' : '按月變化'),
    unit: yearOnYear ? '%' : series.unit,
    frequency: series.frequency,
    derived: true,
    points: visible(series).map(row => {
      const year = Number(row.period.slice(0, 4));
      const month = Number(row.period.slice(5)) - 1;
      const previousPeriod = new Date(Date.UTC(year, month - months, 1)).toISOString().slice(0, 7);
      const previous = original.get(previousPeriod)?.value ?? null;
      const value = row.value === null || previous === null
        ? null
        : yearOnYear ? (row.value / previous - 1) * 100 : row.value - previous;
      return {...row, value, previous, previousPeriod, missingReason: row.missingReason ?? (value === null ? '缺少 ' + previousPeriod + ' 的比較數字。' : null)};
    }),
  };
}

function annualChanges(series) {
  const original = new Map(series.observations.map(row => [row.period, row.value]));
  return {
    label: series.labelZh + '按年變動', unit: '%', frequency: 'annual', derived: true,
    points: visible(series).map(row => {
      const previousPeriod = String(Number(row.period) - 1);
      const previous = original.get(previousPeriod) ?? null;
      const value = row.value === null || previous === null ? null : (row.value / previous - 1) * 100;
      return {...row, previous, previousPeriod, value};
    }),
  };
}

function pairedDifference(first, second, label, unit) {
  const comparison = new Map(second.observations.map(row => [row.period, row]));
  return {
    label, unit, frequency: first.frequency, derived: true,
    points: visible(first).map(row => {
      const other = comparison.get(row.period);
      return {...row, value: row.value === null || !other || other.value === null ? null : row.value - other.value};
    }),
  };
}

function deficitShare(balance, outlays) {
  const comparison = new Map(outlays.observations.map(row => [row.period, row]));
  return {
    label: '赤字佔聯邦支出', unit: '%', frequency: balance.frequency, derived: true,
    points: visible(balance).map(row => {
      const other = comparison.get(row.period);
      return {...row, value: row.value === null || !other || !other.value ? null : -row.value / other.value * 100};
    }),
  };
}

function plotTime(period) {
  if (period.includes('-Q')) return Date.UTC(Number(period.slice(0, 4)), (Number(period.at(-1)) - 1) * 3);
  return Date.parse(period);
}

function lastValue(plot) {
  const row = plot.points.at(-1);
  return escapeHtml(periodLabel(row.period, plot.frequency)) + ' · ' + escapeHtml(formatted(row.value, plot.unit, plot.derived))
    + (row.value === null ? ' · 缺數' : ' · ' + statusLabels[row.status]);
}

function lineChart(title, plots) {
  const points = plots.flatMap(plot => plot.points);
  const times = points.map(point => plotTime(point.period));
  const start = Math.min(...times);
  const end = Math.max(...times);
  const values = points.map(point => point.value).filter(value => value !== null);
  if (!values.length) return '<p class="us-notice">這段期間沒有可用數值。</p>';
  const low = Math.min(...values);
  const high = Math.max(...values);
  const padding = (high - low) * 0.08 || Math.max(Math.abs(low) * 0.05, 0.1);
  const y = value => 154 - (value - low + padding) / (high - low + 2 * padding) * 138;
  const x = period => 62 + (plotTime(period) - start) / (end - start || 1) * 398;
  const seriesMarkup = plots.map((plot, index) => {
    let penDown = false;
    const segments = [];
    const isolated = [];
    for (const [pointIndex, point] of plot.points.entries()) {
      if (point.value === null) {
        penDown = false;
        continue;
      }
      const px = x(point.period).toFixed(2);
      const py = y(point.value).toFixed(2);
      if (!penDown && plot.points[pointIndex + 1]?.value == null) {
        isolated.push('<circle cx="' + px + '" cy="' + py + '" r="2.5"/>');
      }
      segments.push((penDown ? 'L' : 'M') + px + ' ' + py);
      penDown = true;
    }
    return '<g class="us-series-' + index + '"><path d="' + segments.join(' ') + '"/>' + isolated.join('') + '</g>';
  }).join('');
  const ticks = Array.from({length: 4}, (_, index) => {
    const value = low - padding + index / 3 * (high - low + padding * 2);
    const py = y(value).toFixed(2);
    return '<line x1="62" x2="460" y1="' + py + '" y2="' + py + '"/><text class="' + (index === 0 || index === 3 ? '' : 'mobile-secondary-label') + '" x="54" y="' + py + '" text-anchor="end" dominant-baseline="middle">' + axis.format(value) + '</text>';
  }).join('');
  const labels = [start, (start + end) / 2, end].map((time, index) => {
    const date = new Date(time);
    const label = index === 1 ? date.getUTCFullYear() : plots[0].frequency === 'monthly'
      ? date.toISOString().slice(0, 7)
      : date.getUTCFullYear();
    return '<text class="' + (index === 1 ? 'mobile-secondary-label' : '') + '" x="' + [62, 261, 460][index] + '" y="178" text-anchor="' + ['start', 'middle', 'end'][index] + '">' + label + '</text>';
  }).join('');
  const periods = [...new Set(points.map(point => point.period))].sort();
  const pointsBySeries = plots.map(plot => new Map(plot.points.map(point => [point.period, point])));
  const readings = periods.map(period => {
    const points = [];
    const value = plots.map((plot, i) => {
      const point = pointsBySeries[i].get(period);
      const reading = point ? formatted(point.value, plot.unit, plot.derived) : '該期未有數據';
      if (plots.length > 1 && Number.isFinite(point?.value)) {
        points.push({y: y(point.value), label: reading});
      }
      return plots.length === 1 ? reading : plot.label + ' · ' + reading;
    });
    const singleValue = plots.length === 1 ? pointsBySeries[0].get(period).value : null;
    return {x: x(period), y: singleValue === null ? undefined : y(singleValue), label: singleValue === null ? undefined : value[0],
      period: periodLabel(period, plots[0].frequency), value, points: plots.length > 1 ? points : undefined};
  });
  const svg = '<svg class="us-plot" viewBox="0 0 480 188" role="img" aria-label="' + escapeHtml(title) + '"><g class="us-axis">' + ticks + labels + '</g>' + seriesMarkup + '</svg>';
  return '<figure class="us-chart"><figcaption><h3>' + escapeHtml(title) + '</h3><p>單位 · ' + escapeHtml(plots[0].unit) + '</p></figcaption>'
    + chartReader(svg, readings)
    + '<ul class="us-legend">' + plots.map((plot, index) => '<li><span class="us-key us-series-' + index + '" aria-hidden="true"></span><div><strong>'
      + escapeHtml(plot.label) + '</strong><span>' + lastValue(plot) + '</span></div></li>').join('') + '</ul></figure>';
}

function signedBars(title, plot) {
  const values = plot.points.map(point => point.value).filter(value => value !== null);
  const low = Math.min(0, ...values);
  const high = Math.max(0, ...values);
  const position = value => (value - low) / (high - low || 1) * 100;
  const baseline = position(0);
  const rows = [...plot.points].reverse().map(row => {
    const end = row.value === null ? baseline : position(row.value);
    const offset = Math.min(baseline, end).toFixed(3);
    const width = Math.abs(end - baseline).toFixed(3);
    const value = row.value === null ? '缺數' : (row.value > 0 ? '+' : '') + axis.format(row.value) + (plot.unit === '%' ? '%' : '');
    return '<li><span>' + escapeHtml(periodLabel(row.period, plot.frequency)) + '</span><span class="us-bar-track" aria-hidden="true"><i class="'
      + (row.value < 0 ? 'us-negative' : '') + '" style="--offset:' + offset + '%;--extent:' + width + '%"></i></span><strong>' + value + '</strong></li>';
  }).join('');
  return '<figure class="us-chart"><figcaption><h3>' + escapeHtml(title) + '</h3><p>單位 · ' + escapeHtml(plot.unit)
    + ' · 由最近一期開始</p></figcaption><div class="us-bars" tabindex="0" role="region" aria-label="' + escapeHtml(title)
    + '" style="--baseline:' + baseline.toFixed(3) + '%"><ol>' + rows + '</ol></div></figure>';
}

function targetSteps(lowSeries, highSeries, cutoffAt) {
  const start = lowSeries.windowStart;
  const startTime = plotTime(start);
  const endTime = plotTime(cutoffAt);
  const low = lowSeries.observations;
  const high = highSeries.observations;
  const top = Math.ceil(Math.max(...high.map(row => row.value)) / 2) * 2;
  const y = value => 154 - value / top * 138;
  const x = period => 62 + (plotTime(period) - startTime) / (endTime - startTime) * 398;
  const corners = rows => {
    const positions = [[62, y(rows[0].value)]];
    for (const [index, row] of rows.slice(1).entries()) {
      positions.push([x(row.period), y(rows[index].value)], [x(row.period), y(row.value)]);
    }
    return [...positions, [460, y(rows.at(-1).value)]];
  };
  const path = positions => positions.map(point => point.map(value => value.toFixed(2)).join(',')).join(' ');
  const lows = corners(low);
  const highs = corners(high);
  const ticks = [0, top / 3, top * 2 / 3, top].map((value, index) => {
    const py = y(value).toFixed(2);
    return '<line x1="62" x2="460" y1="' + py + '" y2="' + py + '"/><text class="' + (index === 0 || index === 3 ? '' : 'mobile-secondary-label') + '" x="54" y="' + py + '" text-anchor="end" dominant-baseline="middle">' + axis.format(value) + '</text>';
  }).join('');
  const value = dollar.format(low.at(-1).value) + '–' + dollar.format(high.at(-1).value) + '%';
  const readings = low.map((row, i) => {
    const range = dollar.format(row.value) + '–' + dollar.format(high[i].value) + '%';
    return {x: i === 0 ? 62 : x(row.period), endX: low[i + 1] ? x(low[i + 1].period) : 460,
      y: y(high[i].value), label: range, period: row.period + ' 生效', value: range};
  });
  const svg = '<svg class="us-plot" viewBox="0 0 480 188" role="img" aria-label="聯邦基金目標區間"><g class="us-axis">' + ticks
    + '<text x="62" y="178">' + start + '</text><text x="460" y="178" text-anchor="end">' + cutoffAt + '</text></g>'
    + '<polygon class="us-band" points="' + path([...lows, ...highs.slice().reverse()]) + '"/>'
    + '<polyline class="us-series-0" points="' + path(lows) + '"/><polyline class="us-series-0" points="' + path(highs) + '"/></svg>';
  return '<figure class="us-chart"><figcaption><h3>聯邦基金目標區間</h3><p>單位 · % · 按生效日期</p></figcaption>'
    + chartReader(svg, readings)
    + '<p class="us-latest">最新設定 <strong>' + value + '</strong> · ' + low.at(-1).period + ' 生效</p></figure>';
}

function sourceTable(series, comparison) {
  const rows = visible(series).map((row, index) => {
    const changed = comparison?.points[index];
    const status = statusLabels[row.status] + (row.asOf ? ' · ' + row.asOf : '');
    const note = changed?.missingReason ?? row.missingReason;
    const time = row.releaseDate ?? '—';
    return '<tr><th scope="row">' + escapeHtml(periodLabel(row.period, series.frequency)) + '</th><td>' + escapeHtml(formatted(row.value, series.unit)) + '</td>'
      + (comparison ? '<td>' + escapeHtml(formatted(changed.previous, series.unit)) + '</td><td>' + escapeHtml(formatted(changed.value, comparison.unit, true)) + '</td>' : '')
      + '<td>' + escapeHtml(status) + (note ? '<br><small>' + escapeHtml(note) + '</small>' : '') + '</td><td>' + time + '</td></tr>';
  }).reverse().join('');
  const source = series.source;
  const extraSources = [...new Set(series.observations.map(row => row.sourceUrl).filter(url => url !== source.dataUrl))];
  return '<section class="us-table-section"><h3 id="us-table-' + series.id + '">' + escapeHtml(series.labelZh) + '</h3>'
    + '<p>' + [series.geography, series.unit, series.seasonalAdjustment, series.priceBasis, series.annualization].map(escapeHtml).join(' · ') + '</p>'
    + '<p class="us-sources"><a href="' + escapeHtml(source.url) + '">' + escapeHtml(source.agency) + ' 官方資料 ↗</a>'
    + '<a href="' + escapeHtml(source.dataUrl) + '">' + escapeHtml(source.code) + ' 原表 ↗</a>'
    + extraSources.map(url => '<a href="' + escapeHtml(url) + '">' + (series.source.advanceUrl === url ? 'MARTS 初值原表' : '缺數說明') + ' ↗</a>').join('')
    + '</p><p>快照核對：' + source.retrievedAt + '。未核實個別發布日期的欄位標示「缺數」。</p>'
    + '<div class="us-table-scroll" tabindex="0" role="region" aria-labelledby="us-table-' + series.id + '"><table aria-labelledby="us-table-' + series.id + '">'
    + '<thead><tr><th scope="col">統計期間</th><th scope="col">原始數值</th>'
    + (comparison ? '<th scope="col">' + (series.frequency === 'annual' ? '上年平均' : comparison.unit === '%' ? '上年同月' : '上月') + '原值</th><th scope="col">' + (comparison.unit === '%' ? '按年變動' : '按月變化') + '</th>' : '')
    + '<th scope="col">資料狀態</th><th scope="col">發布日期</th></tr></thead><tbody>' + rows + '</tbody></table></div></section>';
}

function topicContent(charts, tables) {
  return '<div class="us-chart-grid">' + charts.join('') + '</div><details class="us-details"><summary>查看完整數據、定義與來源</summary>'
    + tables.map(entry => sourceTable(...(Array.isArray(entry) ? entry : [entry]))).join('') + '</details>';
}

function headline(id, value, period, change = null) {
  document.getElementById('headline-' + id).textContent = value;
  document.getElementById('period-' + id).textContent = period;
  if (change) {
    const note = document.createElement('span');
    note.className = 'metric-change';
    note.textContent = change;
    document.getElementById('period-' + id).after(note);
  }
}

function renderOutput({gdpNominal, gdpPerCapita, gdpAnnual, gdpQuarter, gdpConsumption, gdpInvestment, gdpGovernment, gdpNetExports, contributionConsumption, contributionInvestment, contributionGovernment, contributionNetExports}) {
  const latest = gdpQuarter.observations.at(-1);
  headline('gdp', formatted(latest.value, '%'), periodLabel(latest.period, gdpQuarter.frequency) + ' · 按季年率化 · ' + statusLabels[latest.status], comparableChange(gdpQuarter.observations, '%', gdpQuarter.seasonalAdjustment, latest.period));
  return topicContent([
    signedBars('季度實質 GDP · 按季年率化', levels(gdpQuarter)),
    signedBars('年度實質 GDP · 按年增長', levels(gdpAnnual)),
    lineChart('年度現價 GDP', [levels(gdpNominal, '萬億美元', 1_000_000)]),
    lineChart('年度人均現價 GDP', [levels(gdpPerCapita)]),
    lineChart('GDP 組成：個人消費', [levels(gdpConsumption, '萬億美元／年', 1_000_000)]),
    lineChart('GDP 組成：私人投資及政府支出', [levels(gdpInvestment, '萬億美元／年', 1_000_000), levels(gdpGovernment, '萬億美元／年', 1_000_000)]),
    signedBars('GDP 組成：商品及服務淨出口', levels(gdpNetExports, '萬億美元／年', 1_000_000)),
    lineChart('實質 GDP 增長貢獻：消費及私人投資', [levels(contributionConsumption), levels(contributionInvestment)]),
    lineChart('實質 GDP 增長貢獻：政府及淨出口', [levels(contributionGovernment), levels(contributionNetExports)]),
  ], [gdpQuarter, gdpAnnual, gdpNominal, gdpPerCapita, gdpConsumption, gdpInvestment, gdpGovernment, gdpNetExports, contributionConsumption, contributionInvestment, contributionGovernment, contributionNetExports]);
}

function renderPrices({cpiAnnual, cpi, coreCpi, cpiFood, cpiShelter, cpiEnergy, cpiFoodHome, cpiFoodAway, cpiTransport, cpiMedical, pcePrices, corePcePrices}) {
  const cpiChange = changes(cpi, 12);
  const coreCpiChange = changes(coreCpi, 12);
  const pceChange = changes(pcePrices, 12);
  const corePceChange = changes(corePcePrices, 12);
  const foodChange = changes(cpiFood, 12);
  const shelterChange = changes(cpiShelter, 12);
  const energyChange = changes(cpiEnergy, 12);
  const latest = cpiChange.points.at(-1);
  headline('cpi', formatted(latest.value, '%', true), periodLabel(latest.period, cpi.frequency) + (latest.value === null ? ' · 按年缺少上年同月數據' : ' · 按年'));
  return topicContent([
    signedBars('全年平均 CPI-U · 按年變動', annualChanges(cpiAnnual)),
    lineChart('CPI-U · 按年變動', [cpiChange, coreCpiChange]),
    lineChart('PCE 物價 · 按年變動', [pceChange, corePceChange]),
    lineChart('食品及居住物價 · 按年變動', [foodChange, shelterChange]),
    lineChart('能源物價 · 按年變動', [energyChange]),
    lineChart('家用食品及外出用餐 · 按年變動', [changes(cpiFoodHome, 12), changes(cpiFoodAway, 12)]),
    lineChart('交通及醫療 · 按年變動', [changes(cpiTransport, 12), changes(cpiMedical, 12)]),
  ], [[cpiAnnual, annualChanges(cpiAnnual)], [cpi, cpiChange], [coreCpi, coreCpiChange], [cpiFood, foodChange], [cpiShelter, shelterChange], [cpiEnergy, energyChange], [cpiFoodHome, changes(cpiFoodHome, 12)], [cpiFoodAway, changes(cpiFoodAway, 12)], [cpiTransport, changes(cpiTransport, 12)], [cpiMedical, changes(cpiMedical, 12)], [pcePrices, pceChange], [corePcePrices, corePceChange]]);
}

function renderLabour({medianWeekly, medianWeeklyMen, medianWeeklyWomen, unemployment, participation, unemploymentMen, unemploymentWomen, unemploymentYouth, payroll, earnings, jobsManufacturing, jobsEducationHealth, jobsProfessional, jobsGovernment, jobsConstruction, jobsLeisure, wageManufacturing, wageLeisure}) {
  const payrollChange = changes(payroll, 1);
  const wageChange = changes(earnings, 12);
  const manufacturingChange = changes(jobsManufacturing, 1);
  const educationHealthChange = changes(jobsEducationHealth, 1);
  const professionalChange = changes(jobsProfessional, 1);
  const governmentChange = changes(jobsGovernment, 1);
  const latest = unemployment.observations.at(-1);
  headline('jobs', formatted(latest.value, '%'), periodLabel(latest.period, unemployment.frequency) + ' · 住戶調查', comparableChange(unemployment.observations, '%', unemployment.seasonalAdjustment, latest.period));
  return topicContent([
    lineChart('失業率 U-3', [levels(unemployment)]),
    lineChart('勞動人口參與率', [levels(participation)]),
    lineChart('按性別劃分的失業率', [levels(unemploymentMen), levels(unemploymentWomen)]),
    lineChart('16 至 19 歲失業率', [levels(unemploymentYouth)]),
    signedBars('非農就業職位 · 按月變化', payrollChange),
    lineChart('私營非農平均時薪', [levels(earnings)]),
    lineChart('全職僱員每週收入中位數', [levels(medianWeekly), levels(medianWeeklyMen), levels(medianWeeklyWomen)]),
    lineChart('平均時薪 · 按年變動', [wageChange]),
    lineChart('製造業及政府職位 · 按月變化', [manufacturingChange, governmentChange]),
    lineChart('私營教育醫療及專業服務職位 · 按月變化', [educationHealthChange, professionalChange]),
    lineChart('建造業及休閒酒店餐飲職位 · 按月變化', [changes(jobsConstruction, 1), changes(jobsLeisure, 1)]),
    lineChart('製造業及休閒酒店餐飲平均時薪', [levels(wageManufacturing), levels(wageLeisure)]),
  ], [unemployment, participation, [payroll, payrollChange], [earnings, wageChange], medianWeekly, medianWeeklyMen, medianWeeklyWomen, [jobsManufacturing, manufacturingChange], [jobsEducationHealth, educationHealthChange], [jobsProfessional, professionalChange], [jobsGovernment, governmentChange], unemploymentMen, unemploymentWomen, unemploymentYouth, [jobsConstruction, changes(jobsConstruction, 1)], [jobsLeisure, changes(jobsLeisure, 1)], [wageManufacturing, changes(wageManufacturing, 12)], [wageLeisure, changes(wageLeisure, 12)]]);
}

function renderHouseholds({consumption, disposableIncome, saving, pceDurable, pceNondurable, pceServices, incomeWages, incomeTransfers}) {
  return topicContent([
    lineChart('實質消費與可支配收入 · 季調年率', [levels(consumption, '萬億鏈式美元（2017 年）', 1_000_000), levels(disposableIncome, '萬億鏈式美元（2017 年）', 1_000_000)]),
    lineChart('個人儲蓄率', [levels(saving)]),
    lineChart('實質消費與可支配收入 · 按年變動', [changes(consumption, 12), changes(disposableIncome, 12)]),
    lineChart('耐用品及非耐用品 · 實質消費季調年率', [levels(pceDurable, '萬億鏈式美元（2017 年）', 1_000_000), levels(pceNondurable, '萬億鏈式美元（2017 年）', 1_000_000)]),
    lineChart('服務 · 實質消費季調年率', [levels(pceServices, '萬億鏈式美元（2017 年）', 1_000_000)]),
    lineChart('個人收入：工資與經常轉移收入 · 現價季調年率', [levels(incomeWages, '萬億美元／年', 1_000_000), levels(incomeTransfers, '萬億美元／年', 1_000_000)]),
  ], [[consumption, changes(consumption, 12)], [disposableIncome, changes(disposableIncome, 12)], saving, pceDurable, pceNondurable, pceServices, incomeWages, incomeTransfers]);
}

function renderRetail({retailSales, retailAuto, retailFood, retailNonstore, retailDining, retailClothing, retailHealth, retailGas}) {
  return topicContent([
    lineChart('零售及餐飲服務銷售', [levels(retailSales, '十億美元', 1_000)]),
    lineChart('名義零售及餐飲銷售 · 按年變動', [changes(retailSales, 12)]),
    lineChart('汽車零售與食品飲料商店', [levels(retailAuto, '十億美元', 1_000), levels(retailFood, '十億美元', 1_000)]),
    lineChart('非店舖零售與餐飲服務', [levels(retailNonstore, '十億美元', 1_000), levels(retailDining, '十億美元', 1_000)]),
    lineChart('服裝與健康及個人護理商店', [levels(retailClothing, '十億美元', 1_000), levels(retailHealth, '十億美元', 1_000)]),
    lineChart('加油站銷售', [levels(retailGas, '十億美元', 1_000)]),
  ], [[retailSales, changes(retailSales, 12)], retailAuto, retailFood, retailNonstore, retailDining, retailClothing, retailHealth, retailGas]);
}

function renderHousing({starts, permits, startsOne, startsFive, permitsOne, permitsFive, permitsTwoToFour}) {
  return topicContent([
    lineChart('私人住宅動工與建築許可 · 季調年率', [levels(starts), levels(permits)]),
    lineChart('住宅動工與建築許可 · 按年變動', [changes(starts, 12), changes(permits, 12)]),
    lineChart('單一住宅單位 · 動工與許可季調年率', [levels(startsOne), levels(permitsOne)]),
    lineChart('兩至四個單位住宅 · 建築許可季調年率', [levels(permitsTwoToFour)]),
    lineChart('五個或以上單位住宅 · 動工與許可季調年率', [levels(startsFive), levels(permitsFive)]),
  ], [[starts, changes(starts, 12)], [permits, changes(permits, 12)], startsOne, permitsOne, permitsTwoToFour, startsFive, permitsFive]);
}

function renderTrade({exports, imports, tradeBalance, goodsExports, goodsImports, servicesExports, servicesImports, exportCapital, exportConsumer, importCapital, importConsumer}) {
  return topicContent([
    lineChart('商品及服務進出口', [levels(exports, '十億美元', 1_000), levels(imports, '十億美元', 1_000)]),
    signedBars('官方貿易差額', levels(tradeBalance, '十億美元', 1_000)),
    lineChart('商品及服務進出口 · 按年變動', [changes(exports, 12), changes(imports, 12)]),
    lineChart('商品進出口', [levels(goodsExports, '十億美元', 1_000), levels(goodsImports, '十億美元', 1_000)]),
    lineChart('服務進出口', [levels(servicesExports, '十億美元', 1_000), levels(servicesImports, '十億美元', 1_000)]),
    lineChart('資本商品 · Census 貿易基礎', [levels(exportCapital, '十億美元', 1_000), levels(importCapital, '十億美元', 1_000)]),
    lineChart('消費商品 · Census 貿易基礎', [levels(exportConsumer, '十億美元', 1_000), levels(importConsumer, '十億美元', 1_000)]),
  ], [[exports, changes(exports, 12)], [imports, changes(imports, 12)], tradeBalance, goodsExports, goodsImports, servicesExports, servicesImports, exportCapital, exportConsumer, importCapital, importConsumer]);
}

function renderRates({targetLow, targetHigh, yieldThreeMonths, yield1, yield2, yieldFive, yield10, yield30}, cutoffAt) {
  const low = targetLow.observations.at(-1);
  const high = targetHigh.observations.at(-1);
  headline('policy', dollar.format(low.value) + '–' + dollar.format(high.value) + '%', low.period + ' 生效');
  return topicContent([
    targetSteps(targetLow, targetHigh, cutoffAt),
    lineChart('兩年期與十年期國債收益率 · 月平均', [levels(yield2), levels(yield10)]),
    signedBars('十年期減兩年期收益率 · 月平均差距', pairedDifference(yield10, yield2, '十年期減兩年期', '百分點')),
    lineChart('一年期與兩年期國債收益率 · 月平均', [levels(yield1), levels(yield2)]),
    lineChart('三個月期與五年期國債收益率 · 月平均', [levels(yieldThreeMonths), levels(yieldFive)]),
    lineChart('十年期與三十年期國債收益率 · 月平均', [levels(yield10), levels(yield30)]),
  ], [targetLow, targetHigh, yieldThreeMonths, yield1, yield2, yieldFive, yield10, yield30]);
}

function renderProduction({industry, utilization, productivity, industrialManufacturing, industrialMining, industrialUtilities}) {
  return topicContent([
    lineChart('工業生產指數', [levels(industry)]),
    lineChart('工業產能使用率', [levels(utilization)]),
    lineChart('工業生產指數 · 按年變動', [changes(industry, 12)]),
    signedBars('非農商業勞動生產力 · 按季年率化', levels(productivity)),
    lineChart('製造業與採礦業生產', [levels(industrialManufacturing), levels(industrialMining)]),
    lineChart('公用事業生產', [levels(industrialUtilities)]),
  ], [[industry, changes(industry, 12)], utilization, productivity, industrialManufacturing, industrialMining, industrialUtilities]);
}

function renderFiscal({receipts, outlays, fiscalBalance, publicDebt, totalDebt, publicDebtDaily, totalDebtDaily, receiptsIndividual, receiptsCorporate, receiptsSocial, outlayAgriculture, outlayDefense, outlayEducation, outlayHealth, outlayTransport, outlayInterest, outlayVeterans, outlaySocial}) {
  const daily = [totalDebtDaily, publicDebtDaily].map(series => {
    const plot = levels(series, '萬億美元', 1_000_000_000_000);
    return '<li><strong>' + escapeHtml(plot.label) + '</strong><span>' + lastValue(plot) + '</span></li>';
  }).join('');
  return topicContent([
    lineChart('聯邦政府財年收入與支出', [levels(receipts, '萬億美元', 1_000_000_000_000), levels(outlays, '萬億美元', 1_000_000_000_000)]),
    signedBars('財政年度盈餘或赤字', levels(fiscalBalance, '萬億美元', 1_000_000_000_000)),
    signedBars('赤字佔聯邦支出 · 按財年計算', deficitShare(fiscalBalance, outlays)),
    lineChart('財政年度末債務', [levels(totalDebt, '萬億美元', 1_000_000_000_000), levels(publicDebt, '萬億美元', 1_000_000_000_000)]),
    lineChart('個人所得稅與社會保險及退休金淨收入', [levels(receiptsIndividual, '萬億美元', 1_000_000_000_000), levels(receiptsSocial, '萬億美元', 1_000_000_000_000)]),
    lineChart('企業所得稅淨收入', [levels(receiptsCorporate, '萬億美元', 1_000_000_000_000)]),
    lineChart('衛生及公共服務部與社會保障署支出', [levels(outlayHealth, '萬億美元', 1_000_000_000_000), levels(outlaySocial, '萬億美元', 1_000_000_000_000)]),
    lineChart('國防部軍事計劃支出與國債利息總額', [levels(outlayDefense, '萬億美元', 1_000_000_000_000), levels(outlayInterest, '萬億美元', 1_000_000_000_000)]),
    lineChart('農業部與退伍軍人事務部支出', [levels(outlayAgriculture, '萬億美元', 1_000_000_000_000), levels(outlayVeterans, '萬億美元', 1_000_000_000_000)]),
    lineChart('教育部與運輸部支出', [levels(outlayEducation, '萬億美元', 1_000_000_000_000), levels(outlayTransport, '萬億美元', 1_000_000_000_000)]),
    '<div class="us-chart"><h3>最新每日債務</h3><ul class="us-legend">' + daily + '</ul></div>',
  ], [receipts, outlays, fiscalBalance, totalDebt, publicDebt, totalDebtDaily, publicDebtDaily, receiptsIndividual, receiptsCorporate, receiptsSocial, outlayAgriculture, outlayDefense, outlayEducation, outlayHealth, outlayTransport, outlayInterest, outlayVeterans, outlaySocial]);
}

const renderers = {
  output: renderOutput, prices: renderPrices, labour: renderLabour, households: renderHouseholds,
  retail: renderRetail, housing: renderHousing, trade: renderTrade, rates: renderRates,
  production: renderProduction, fiscal: renderFiscal,
};

const unavailable = '<p class="us-notice">這個主題的快照暫時無法顯示。你仍可查看下方的官方來源。</p>';

async function showDashboard() {
  const initialHash = location.hash;
  let data;
  let meta;
  try {
    data = await import('./us-economy-data.js?v=20261130-parity');
    meta = data.getSnapshotMeta();
  } catch (error) {
    console.error('Unable to load the U.S. economy snapshot', error);
  }
  if (meta) {
    document.getElementById('snapshot-version').textContent = '固定快照 · 主要資料核對於 ' + meta.checkedAt + ' · 個別系列核對日期見資料表';
  }
  for (const [id, render] of Object.entries(renderers)) {
    const target = document.querySelector('#' + id + ' [data-topic-content]');
    if (!meta) {
      target.innerHTML = unavailable;
      continue;
    }
    try {
      target.innerHTML = render(data.getTopic(id).series, meta.cutoffAt);
    } catch (error) {
      console.error('Unable to display U.S. economy topic ' + id, error);
      target.innerHTML = unavailable;
    }
  }
  if (initialHash && initialHash === location.hash && Object.hasOwn(renderers, initialHash.slice(1))) {
    document.getElementById(initialHash.slice(1)).scrollIntoView();
  }
}

showDashboard();
