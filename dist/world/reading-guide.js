import {formatNumber, safeSourceUrl} from '../world-economy-ui.js?v=20261212-primary-source';

const guides = {
  population: {
    ids: ['population', 'age-older'],
    lead: '人口總量與長者比例要一同看，兩者回答不同問題。',
    interpretation: '人口總數反映規模；65 歲或以上比例反映年齡結構。只看其中一項，不能判斷安老服務需求如何變化。',
    next: '要規劃學額或安老服務，還要看各年齡組人數及當地服務供應。',
    limitation: '比例並非長者人數；也不能由這兩項數值拆解出生、死亡與遷移。'
  },
  economy: {
    ids: ['gdp-growth', 'gdp-per-capita-growth'],
    lead: '實質 GDP 與人均實質 GDP 增長要分開閱讀。',
    interpretation: '前者描述整體產出增長，後者還涉及人口分母。兩項同向或不同向，都不能直接代表典型住戶收入。',
    next: '要了解居民購買力，還要連同收入、物價及收入分布資料閱讀。',
    limitation: '兩項增長率不能相加或相減成為人口增長率；要理解居民處境仍需收入及物價資料。'
  },
  labour: {
    ids: ['unemployment', 'participation'],
    lead: '失業率與勞動參與率使用不同分母。',
    interpretation: '失業率以勞動人口為分母；參與率以指定年齡人口為分母。失業率下降不一定表示更多人正在工作。',
    next: '要了解工作機會和生活收入，還要看就業人數、工時與工資。',
    limitation: '兩項是國際勞工組織模型估計，與當地發布值可能不同；兩個百分比不可直接相減。要看就業變化，還須核對就業人數。'
  },
  living: {
    ids: ['gini', 'poverty-international'],
    lead: '堅尼指數與貧窮比例衡量不同事情，調查口徑和門檻也要核對。',
    interpretation: '堅尼指數概括分布差異；貧窮比例使用指定國際門檻。兩項數值不能互相換算。',
    next: '要了解本地家庭壓力，還要看當地貧窮線、收入、物價與住屋開支。',
    limitation: '國際貧窮線採 2021 年購買力平價每日 3 美元，並非當地官方貧窮線；堅尼指數可按收入或消費調查計算。本站不由兩項總覽值推斷個別家庭處境。'
  },
  industry: {
    ids: ['manufacturing', 'services'],
    lead: '製造業與服務業佔 GDP 比例顯示不同產業的相對規模。',
    interpretation: '兩項比例的分母都是 GDP，但產業覆蓋不同。比例變化也可能受到 GDP 分母及其他產業變動影響。',
    next: '要知道哪些行業創造職位和收入，還要看行業就業、工資及貿易資料。',
    limitation: '兩項並非全部產業，不能相加當作完整經濟結構；比例亦不等於就業或工資份額。'
  },
  environment: {
    ids: ['emissions', 'emissions-per-capita'],
    lead: '排放總量與人均排放要連同人口分母閱讀。',
    interpretation: '總量反映整個經濟體的排放；人均值把排放按人口分攤。兩項數字都不量度個人實際污染暴露。',
    next: '要評估環境措施與健康風險，還要看部門排放、空氣污染和實際暴露。',
    limitation: '這兩項均不計土地利用、土地利用改變及林業。人均排放不是每名居民真正排放的數量，亦不能單獨證明政策成效或健康影響。'
  },
  health: {
    ids: ['life-expectancy', 'infant-mortality'],
    lead: '預期壽命與嬰兒死亡率反映不同健康結果。',
    interpretation: '出生時預期壽命按當期死亡率推算；嬰兒死亡率以活產數為分母。並列只供分別了解兩項結果。',
    next: '要規劃醫療服務，還要看年齡結構、地區醫療資源及其他死因。',
    limitation: '預期壽命不是個人的壽命預測；兩項數值同時變化不能證明因果，仍需醫療和人口分項。'
  }
};

const shortNumber = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 2});
const populationNumber = new Intl.NumberFormat('zh-Hant-HK', {maximumFractionDigits: 1});

function summaryValue(item, value) {
  if (item.id === 'population' && Math.abs(value) >= 1e8) return populationNumber.format(value / 1e8) + '億人';
  if (item.id === 'population' && Math.abs(value) >= 1e4) return populationNumber.format(value / 1e4) + '萬人';
  const amount = value !== 0 && Math.abs(value) < 0.005 ? formatNumber(value) : shortNumber.format(value);
  if (item.unit === '%') return amount + '%';
  if (item.unit === '佔 GDP %') return amount + '%（佔 GDP）';
  if (item.unit === '0–100') return amount + '（0–100）';
  if (item.unit === '百萬噸二氧化碳當量') return amount + '\u00a0百萬噸\u00a0CO₂e';
  if (item.unit === '每人噸二氧化碳當量') return amount + '\u00a0噸\u00a0CO₂e／人';
  if (item.unit === '每千名活產嬰兒') return amount + '／千名活產嬰兒';
  return amount + '\u00a0' + item.unit;
}

function validRows(item, code) {
  const rows = item?.data?.[code];
  return (Array.isArray(rows) ? rows : [])
    .filter(row => Array.isArray(row) && /^\d{4}$/.test(row[0]) && Number.isFinite(row[1]))
    .sort((a, b) => b[0].localeCompare(a[0]));
}

function appendValue(list, item, row) {
  const card = document.createElement('div');
  const term = document.createElement('dt');
  term.textContent = item.label;
  const detail = document.createElement('dd');
  detail.textContent = row
    ? `${row[0]} 年 · ${formatNumber(row[1])} ${item.unit}`
    : '所列期間缺數';
  const status = document.createElement('small');
  status.textContent = `狀態：${row?.[2]?.trim() || (row ? '未標示' : '缺數')}`;
  detail.append(status);
  if (row?.[3]) {
    const note = document.createElement('small');
    note.textContent = `來源註記：${row[3]}`;
    detail.append(note);
  }
  card.append(term, detail);
  list.append(card);
}

function appendSource(container, item) {
  const row = document.createElement('p');
  const url = safeSourceUrl(item.source, 'WDI');
  if (url) {
    const link = document.createElement('a');
    link.href = url;
    link.textContent = `${item.label} · 世界銀行 WDI 指標 ↗`;
    row.append(link);
  } else {
    row.textContent = `${item.label}：WDI 來源連結未能驗證`;
  }
  row.append(` · 資料庫更新：${item.databaseUpdatedAt || '未提供'}`);
  container.append(row);
}

export function createWorldReadingGuide(topic, entries, economyCode) {
  const guide = guides[topic];
  if (!guide) return null;
  const series = guide.ids.map(id => entries.find(entry => entry.provider === 'WDI' && entry.item.id === id)?.item);
  if (!series.some(Boolean)) return null;
  const observations = series.map(item => validRows(item, economyCode));
  if (!observations.some(rows => rows.length)) return null;

  const [first, second] = observations;
  const versionsKnown = series.every(item => item?.databaseUpdatedAt);
  const sameVersion = versionsKnown &&
    series[0].databaseUpdatedAt === series[1].databaseUpdatedAt;
  const secondYears = new Map(second.map(row => [row[0], row]));
  const common = sameVersion ? first.find(row => secondYears.has(row[0])) : null;
  const selected = common ? [common, secondYears.get(common[0])] : [first[0], second[0]];
  const stale = common && (first[0][0] !== common[0] || second[0][0] !== common[0]);

  const section = document.createElement('section');
  section.className = 'world-reading-guide';
  section.dataset.guideTopic = topic;
  section.dataset.guideMode = common ? 'same-year' : 'separate-years';
  const lead = document.createElement('p');
  lead.className = 'world-reading-lead';
  lead.textContent = 'WDI 跨國彙編 · ' + (common ? guide.lead : `${guide.lead} 未有同一年、同一資料版本的兩項數值。`);
  if (stale) lead.append(' 這是較早的同年數值；較新的單項數值仍見各指標卡。');
  section.append(lead);
  const current = document.createElement('p');
  current.className = 'world-reading-current';
  current.textContent = selected.map((row, index) => row && series[index]
    ? `${series[index].label}（${row[0]} 年）：${summaryValue(series[index], row[1])}` : null)
    .filter(Boolean).join('；') + '。';
  section.append(current);

  const details = document.createElement('details');
  details.className = 'world-reading-details';
  const summary = document.createElement('summary');
  summary.textContent = '深入理解、限制與來源';
  const explanation = document.createElement('p');
  explanation.textContent = guide.interpretation;
  const next = document.createElement('p');
  next.textContent = '對生活／決策：' + guide.next;
  const values = document.createElement('dl');
  values.className = 'world-reading-values';
  series.forEach((item, index) => {
    if (item) appendValue(values, item, selected[index]);
  });
  const limitation = document.createElement('p');
  limitation.className = 'world-reading-limit';
  const comparisonLimit = common
    ? (stale ? `同年配對採 ${common[0]} 年，較新但未同年的數值沒有混用。` : '兩項數值屬同年，但指標定義不同。')
    : (series.every(Boolean) && !versionsKnown
      ? '至少一項未列出資料庫更新日期，本站不把它們當作同一版本比較。'
      : series.every(Boolean) && !sameVersion
      ? '兩項資料庫更新日期不同，本站不把它們當作同一版本比較。'
      : '至少一項缺少同年數值；上方只列各自最新有值年份，不作同年比較。');
  limitation.textContent = `${comparisonLimit} ${guide.limitation}`;
  const sources = document.createElement('div');
  sources.className = 'world-reading-sources';
  series.filter(Boolean).forEach(item => appendSource(sources, item));
  details.append(summary, explanation, values, next, limitation, sources);
  section.append(details);
  return section;
}
