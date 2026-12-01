// 手工核對的公司年報快照；不可與各國經濟統計混同。
const series = (label, unit, source, note, years, values, observationSources = []) => ({
  label, unit, source, note,
  observations: years.map((period, i) => {
    const observation = { period: String(period), value: values[i] };
    if (observationSources[i]) observation.source = observationSources[i];
    return observation;
  }),
});
const years = [2021, 2022, 2023, 2024, 2025];
const bibd = 'https://www.bibd.com.bn/support/resource-center/financial-statements';
const acleda = 'https://www.acledabank.com.kh/kh/eng/bp_performance';
const bcel = 'https://www.bcel.com.la/bcel/bcelweb-datas/financial-info/annual-rpt/en/bcel_web_file_41_c6bc8ffc9660865511b263b8fa4f3acd.pdf';
const bca = 'https://www.bca.co.id/-/media/Feature/Report/File/S8/Laporan-Tahunan/2026/20260212-BCA-AR-2025-EN.pdf#page=15';
const maybank = 'https://www.jpx.co.jp/equities/products/tpbm/announcement/detail/nlsgeu000002bk1b-att/t13vrt0000016tkj.pdf#page=5';
const sm = 'https://www.smprime.com/wp-content/uploads/2026/04/SM-PRIME-Integrated-Report-2025-compressed.pdf#page=23';
const dbs = 'https://www.dbs.com/annualreports/2025/i/pdf/dbs-ar-2025.pdf#page=89';
const ptt = 'https://investor.pttplc.com/en/performance-results/financial-highlights/financial-highlights';
const vin = 'https://ircdn.vingroup.net/storage/Uploads/0_Bao%20cao%20thuong%20nien/2025/ENG%20Vingroup%20AR25_Chap%201-6_260507.pdf#page=16';
const maybankSeries = (...args) => ({ ...series(...args), breakYears: ['2022'] });

const timorGapReports = {
  2021: 'https://www.timorgap.com/wp-content/uploads/2022/10/AR21_English_Final..pdf',
  2023: 'https://www.timorgap.com/wp-content/uploads/2024/11/AR23_English_Final_Webpost.pdf',
  2025: 'https://www.timorgap.com/wp-content/uploads/2026/07/FINAL_ENG_ANNUAL-REPORT-ACCOUNTS_2025_U.pdf',
};
const timorGapSeries = (label, note, reportPages, values) => {
  const sources = [2021, 2023, 2023, 2025, 2025].map(reportYear =>
    `${timorGapReports[reportYear]}#page=${reportPages[reportYear]}`);
  return series(label, '美元', sources.at(-1), note, years, values, sources);
};

export const southeastAsiaCompanyHistory = {
  BRN: {
    name: 'Bank Islam Brunei Darussalam', scope: '集團合併', fiscalEnd: '每年 12 月 31 日',
    series: [
      series('總收入', '千汶萊元', bibd, '採用 2022、2023、2025 年財務報表所列集團收入及比較數。', years, [316956,339113,376478,343211,335382]),
      series('營業利潤（扣除減值）', '千汶萊元', bibd, '採用集團報表所列營業利潤，包含減值影響。', years, [166505,188619,208765,184542,152351]),
      series('年末總資產', '千汶萊元', bibd, '集團財務狀況表的年末數。', years, [10570893,11560091,10413547,11249925,11394278]),
    ],
  },
  KHM: {
    name: 'ACLEDA Bank', scope: '官方業績頁列示數據；該頁未註明合併範圍', fiscalEnd: '每年 12 月 31 日',
    series: [
      series('年末總資產', '百萬美元', acleda, '公司業績頁公布美元數字並取整；非本站匯率換算。', years, [7855,9031,9744,10834,12017]),
      series('年末未償還貸款', '百萬美元', acleda, '公司業績頁所列貸款餘額，按百萬美元取整。', years, [5394,6379,6602,7023,7526]),
      series('年末存款', '百萬美元', acleda, '公司業績頁所列存款餘額，按百萬美元取整。', years, [5716,6389,7228,8359,9369]),
      series('數碼交易宗數', '百萬宗', acleda, '公司業績頁的數碼渠道全年交易次數，按百萬宗取整。每名客戶可進行多筆交易。', years, [102,156,300,554,973]),
    ],
  },
  IDN: {
    name: 'Bank Central Asia', scope: '集團合併', fiscalEnd: '每年 12 月 31 日',
    series: [
      series('營業收入', '十億印尼盾', bca, '五年財務摘要；數字以十億印尼盾表示。', years, [75430,83981,96728,106552,112006]),
      series('除稅前利潤', '十億印尼盾', bca, '五年財務摘要所列除稅前利潤。', years, [38841,50467,60180,68218,71261]),
      series('母公司股東應佔利潤', '十億印尼盾', bca, '僅計歸屬母公司股東的利潤。', years, [31423,40736,48639,54836,57537]),
      series('年末總資產', '十億印尼盾', bca, '集團年末總資產。', years, [1228345,1314732,1408107,1449301,1586829]),
    ],
  },
  LAO: {
    name: 'Banque pour le Commerce Extérieur Lao', scope: 'BCEL 年報列示範圍', fiscalEnd: '每年 12 月 31 日',
    series: [
      series('年末總資產', '百萬老撾基普', bcel + '#page=25', '採用 2025 年報五年財務摘要；資產按當地貨幣列示，匯率變動可影響其比較。', years, [68236991,94493015,126433759,142191250,160756835]),
      series('全年淨利潤', '百萬老撾基普', bcel + '#page=3', '採用 2025 年報五年損益摘要的稅後淨利潤。', years, [11410,228190,231408,449563,932544]),
      series('年末客戶貸款賬面值', '百萬老撾基普', bcel + '#page=4', '採用 2025 年報五年財務狀況摘要的客戶貸款賬面值。', years, [32372070,47235372,53892356,59941800,64938608]),
      series('年末總存款', '百萬老撾基普', bcel + '#page=26', '採用 2025 年報表 5 的存款總額，包括客戶存款、銀行及其他機構存款和保證金存款。', years, [61802739,86782335,117626838,133135787,150847574]),
    ],
  },
  MYS: {
    name: 'Maybank', scope: '集團合併', fiscalEnd: '每年 12 月 31 日',
    series: [
      maybankSeries('營業收入', '百萬馬來西亞令吉', maybank, '財務摘要以百萬令吉取整；2022 年按 MFRS 17 重列，2021 年未重列。', years, [45959,49416,63515,68943,66369]),
      maybankSeries('營業利潤', '百萬馬來西亞令吉', maybank, '財務摘要以百萬令吉取整；2022 年按 MFRS 17 重列，2021 年未重列。', years, [10700,11741,12291,13465,14060]),
      maybankSeries('母公司股東應佔利潤', '百萬馬來西亞令吉', maybank, '財務摘要以百萬令吉取整；2022 年按 MFRS 17 重列，2021 年未重列。', years, [8096,7961,9350,10089,10514]),
      maybankSeries('年末總資產', '百萬馬來西亞令吉', maybank, '財務摘要以百萬令吉取整；2022 年按 MFRS 17 重列，2021 年未重列。', years, [888172,948130,1027675,1075322,1053584]),
    ],
  },
  MMR: {
    name: 'First Myanmar Investment', scope: '集團合併', fiscalEnd: '2021 財年於 9 月 30 日結束；2023 年起於 3 月 31 日結束',
    series: [
      series('收入', '十億緬元', 'https://fmi.com.mm/investors/annual-reports/', '2021 財年截至 9 月 30 日，年報圖表取整；2023–2026 年為截至 3 月 31 日止全年。2022 年僅六個月，為免與全年混淆而留空；2023–2024 年參照 2024 年報。', [2021,2022,2023,2024,2025,2026], [308,null,339.593407,499.115107,554.715695,705.406617]),
      series('全年淨利潤', '十億緬元', 'https://fmi.com.mm/investors/annual-reports/', '2023–2026 財年均截至 3 月 31 日；2023–2024 年取自公司 2024 年報。淨利潤包含非控股權益，並非母公司股東應佔利潤。', [2023,2024,2025,2026], [4.133004,58.071099,10.930965,56.697691]),
      series('年末總資產', '十億緬元', 'https://fmi.com.mm/investors/annual-reports/', '每個財年年末為 3 月 31 日。2023–2024 年取自公司 2024 年報。', [2023,2024,2025,2026], [4186.260866,5474.162709,5020.897544,6192.372953]),
    ],
  },
  PHL: {
    name: 'SM Prime Holdings', scope: '集團合併', fiscalEnd: '每年 12 月 31 日',
    series: [
      series('收入', '十億菲律賓披索', sm, '年報五年摘要四捨五入至十億披索的小數點後兩位。', years, [82.32,105.79,128.10,140.39,141.11]),
      series('EBITDA', '十億菲律賓披索', sm, '息稅折舊及攤銷前利潤，並非營業利潤；年報摘要已取整。', years, [43.11,61.09,74.08,82.17,86.39]),
      series('母公司股東應佔淨利潤', '十億菲律賓披索', sm, '只計母公司股東應佔部分；年報摘要已取整。', years, [21.79,30.10,40.01,45.63,48.85]),
      series('年末總資產', '十億菲律賓披索', sm, '年報五年摘要已取整。', years, [804.40,874.21,943.33,1019.43,1093.88]),
    ],
  },
  SGP: {
    name: 'DBS Group', scope: '集團合併', fiscalEnd: '每年 12 月 31 日',
    series: [
      series('總收入', '百萬新加坡元', dbs, '年報五年摘要，以百萬新加坡元列示。', years, [14188,16502,20180,22297,22900]),
      series('撥備及攤銷前利潤', '百萬新加坡元', dbs, '年報所列 profit before allowances and amortisation，並非一般營業利潤。', years, [7719,9412,12124,13402,13651]),
      series('除稅前利潤', '百萬新加坡元', dbs, '年報五年摘要。', years, [7776,9382,11739,13007,13099]),
      series('已呈報淨利潤', '百萬新加坡元', dbs, '採用 reported net profit，而非經調整數字；一次性項目可能影響比較。', years, [6805,8193,10062,11289,10933]),
      series('年末總資產', '百萬新加坡元', dbs, '集團年末總資產。', years, [686073,743368,739301,827219,897488]),
    ],
  },
  THA: {
    name: 'PTT', scope: '集團合併', fiscalEnd: '每年 12 月 31 日',
    series: [
      series('收入', '百萬泰銖', ptt, '官方財務摘要以百萬泰銖取整。', years, [2258818,3367203,3144551,3090453,2662145]),
      series('EBITDA', '百萬泰銖', ptt, '息稅折舊及攤銷前利潤，並非營業利潤。', years, [427956,491288,426895,396234,332849]),
      series('母公司股東應佔利潤', '百萬泰銖', ptt, '官方財務摘要所列母公司股東應佔利潤。', years, [108363,91175,112024,90072,90166]),
      series('年末總資產', '百萬泰銖', ptt, '官方財務摘要以百萬泰銖取整。', years, [3078019,3415632,3460462,3438784,3269660]),
    ],
  },
  TLS: {
    name: 'TIMOR GAP', scope: '集團合併', fiscalEnd: '每年 12 月 31 日',
    series: [
      timorGapSeries('年末總資產', '採用集團財務狀況表。2023 年報分部附註的 2022 年資產總額與財務狀況表不同，使用後者的數字。', { 2021: 124, 2023: 109, 2025: 69 }, [58097254,102726100,132561914,123423559,112201227]),
      timorGapSeries('總收入（含其他收入）', '採用集團損益表的 Revenue 合計，包含客戶合約收入及其他收入，例如政府補助。', { 2021: 123, 2023: 108, 2025: 68 }, [38076367,45977459,48024576,28165281,36934309]),
      timorGapSeries('客戶合約收入', '只計集團損益表所列與客戶訂立合約的收入，屬總收入的一部分。', { 2021: 123, 2023: 108, 2025: 68 }, [20665059,29055843,21565926,1075428,6358109]),
      timorGapSeries('全年淨利潤／虧損', '採用集團稅後全年損益，包含財務成本，以及歸屬非控股股東的損益。2025 年核數師指出持續經營存在重大不明朗因素，並維持其無保留意見。', { 2021: 123, 2023: 108, 2025: 68 }, [-26409963,-34427127,-37313975,-33476944,-36705881]),
    ],
  },
  VNM: {
    name: 'Vingroup', scope: '集團合併；業務組合隨年度改變', fiscalEnd: '每年 12 月 31 日',
    series: [
      series('淨收入（年報可比口徑）', '萬億越南盾', vin, '2025 年報圖表各年均排除投資物業租賃及相關服務；Vincom Retail 自 2024 年起不再是附屬公司。不能與原先發布的總收入直接混用。數字經取整。', years, [125.7,101.8,161.4,189.1,331.8]),
      { ...series('年末總資產', '萬億越南盾', vin, '2025 年報圖表數字經取整；Vincom Retail 於 2024 年不再為附屬公司，集團合併範圍變動影響跨年比較。', years, [428.4,577.4,667.7,836.6,1118.6]), breakYears: ['2024'] },
    ],
  },
};
