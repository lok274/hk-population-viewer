// 固定快照；來源與期間按每個指標分別保存。
const annual = 'https://www.stats.gov.cn/sj/zxfb/202602/t20260228_1962662.html';
const quarter = 'https://www.stats.gov.cn/sj/zxfbhjd/202610/t20261020_1965658.html';
const month = 'https://www.stats.gov.cn/sj/zxfb/202611/t20261116_1965844.html';
const income = 'https://www.stats.gov.cn/zwfwck/sjfb/202610/t20261019_1965612.html';
const rd = 'https://www.stats.gov.cn/sj/zxfb/202610/t20261016_1965512.html';
const insurance = 'https://www.nhsa.gov.cn/art/2026/7/16/art_7_21451.html';
const health = 'https://www.nhc.gov.cn/guihuaxxs/c100133/202608/1b45959033524f48867d90e822be5394/files/2025%E5%B9%B4%E6%88%91%E5%9B%BD%E5%8D%AB%E7%94%9F%E5%81%A5%E5%BA%B7%E4%BA%8B%E4%B8%9A%E5%8F%91%E5%B1%95%E7%BB%9F%E8%AE%A1%E5%85%AC%E6%8A%A5-20260828105402342.pdf';
const education = 'https://www.moe.gov.cn/jyb_sjzl/sjzl_fztjgb/202607/t20260706_1442870.html';
const educationFinance = 'https://hudong.moe.gov.cn/srcsite/A05/s3040/202512/t20251231_1426092.html';
const populationSample = 'https://www.stats.gov.cn/sj/zxfb/202605/t20260522_1963788.html';

export const chinaSnapshot = {
  checkedAt: '2026-11-30',
  geographyNote: '此頁統計涵蓋中國大陸31個省、自治區、直轄市；不包括香港、澳門及台灣。人口另包括現役軍人，並不包括居住在大陸的港澳台居民及外籍人員。',
  populationNote: '人口為各年年末數，以萬人為單位。2011–2019年已按第七次人口普查結果修訂；2020年年末數與2020年11月1日普查時點數不同。',
  history: {
    "rail-passengers": [{"period":"2023","value":38.5,"status":"初步數字","sourceUrl":"https://www.stats.gov.cn/sj/zxfb/202402/t20240228_1947915.html"},{"period":"2024","value":43.1,"status":"初步數字","sourceUrl":"https://www.stats.gov.cn/sj/zxfb/202502/t20250228_1958817.html"}],
    "library-loans": [{"period":"2023","value":7.8299,"status":"已公布","sourceUrl":"https://zwgk.mct.gov.cn/zfxxgkml/tjxx/202408/t20240830_954981.html"},{"period":"2024","value":8.4,"status":"已公布","sourceUrl":"https://zwgk.mct.gov.cn/zfxxgkml/tjxx/202505/t20250530_960335.html"}]
  },
  highlights: {
    gdpGrowth: { value: 4.5, unit: '%', period: '2026-Q3', status: '初步核算', sourceUrl: quarter, description: '當季按年實質增長，不是累計增長。' },
    cpi: { value: 0.6, unit: '%', period: "2026-11", status: "已公布", sourceUrl: "https://www.stats.gov.cn/sj/zxfb/202612/t20261209_1966050.html", description: '居民消費價格按年變動。' }
  },
  topics: [
    {
      id: 'population', title: '人口結構',
      description: '年齡、性別及城鄉分項按年末人口統計；不同分類不可互相加總。',
      series: [
        { id: 'age-0-15', label: '0–15歲', value: 23015, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'age', description: '年末人口，含不滿16周歲。' },
        { id: 'age-16-59', label: '16–59歲', value: 85136, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'age', description: '年末人口，含不滿60周歲。' },
        { id: 'age-60-plus', label: '60歲及以上', value: 32338, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'age', description: '年末人口；其中65歲及以上為22365萬人，不能與60歲以上再相加。' },
        { id: 'male', label: '男性', value: 71685, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'sex', description: '年末人口。' },
        { id: 'female', label: '女性', value: 68804, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'sex', description: '年末人口。' },
        { id: 'urban-population', label: '城鎮常住人口', value: 95380, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'residence', description: '按常住地分組，年末數。' },
        { id: 'rural-population', label: '鄉村常住人口', value: 45109, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'residence', description: '按常住地分組，年末數。' },
        { id: 'births', label: '全年出生人口', value: 792, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'birth-death', description: '自然年出生人數。' },
        { id: 'deaths', label: '全年死亡人口', value: 1131, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'birth-death', description: '自然年死亡人數。' },
        { id: 'sample-households', label: '家庭戶數', value: 51465, unit: '萬戶', period: '2025', status: '抽樣推算', sourceUrl: populationSample, description: '2025年11月1日零時的1%人口抽樣調查推算，家庭戶以家庭成員關係為主，並非年末數。' },
        { id: 'sample-household-size', label: '家庭戶平均人數', value: 2.52, unit: '人／戶', period: '2025', status: '抽樣推算', sourceUrl: populationSample, description: '2025年11月1日零時的1%人口抽樣調查推算，並非年末數。' }
      ]
    },
    {
      id: 'economy', title: '經濟與就業',
      description: '季度國內生產總值（GDP）金額按現價；增長按不變價與上年同期比較。',
      series: [
        { id: 'gdp-annual', label: '全年現價GDP', value: 1401879, unit: '億元人民幣', period: '2025', status: '初步核算', sourceUrl: annual, description: '全年的現價總量，不是季度數字。' },
        { id: 'gdp-annual-growth', label: '全年實質GDP增長', value: 5.0, unit: '%', period: '2025', status: '初步核算', sourceUrl: annual, description: '與上年比較，按不變價格計算，不是季度增長。' },
        { id: 'gdp-quarter-growth', label: '第三季實質GDP按年增長', value: 4.5, unit: '%', period: '2026-Q3', status: '初步核算', sourceUrl: quarter, description: '與上年同一季度比較，不是季度累計或年率化。' },
        { id: 'gdp-quarter', label: '第三季現價GDP', value: 375367, unit: '億元人民幣', period: '2026-Q3', status: '初步核算', sourceUrl: quarter, description: '當季現價，並非全年總量。' },
        { id: 'primary-gdp', label: '第一產業增加值', value: 27472, unit: '億元人民幣', period: '2026-Q3', status: '初步核算', sourceUrl: quarter, group: 'gdp-industries', description: '當季現價，三次產業可能因四捨五入而與總額略有差異。' },
        { id: 'secondary-gdp', label: '第二產業增加值', value: 133349, unit: '億元人民幣', period: '2026-Q3', status: '初步核算', sourceUrl: quarter, group: 'gdp-industries', description: '當季現價。' },
        { id: 'tertiary-gdp', label: '第三產業增加值', value: 214546, unit: '億元人民幣', period: '2026-Q3', status: '初步核算', sourceUrl: quarter, group: 'gdp-industries', description: '當季現價。' },
        { id: 'gdp-per-capita', label: '人均國內生產總值', value: 99665, unit: '元人民幣', period: '2025', status: '初步數字', sourceUrl: annual, description: '全年現價經濟產出按人口平均，不等於個人收入。' },
        { id: 'fiscal-revenue', label: '一般公共預算收入', value: 216045, unit: '億元人民幣', period: '2025', status: '初步數字', sourceUrl: annual, group: 'fiscal', description: '中央及地方一般公共預算，不涵蓋其他預算；全年執行數，非全部政府收入。' },
        { id: 'fiscal-final-education', label: '教育支出', value: 43384.92, unit: '億元人民幣', period: '2025', status: '決算數', sourceUrl: 'https://yss.mof.gov.cn/2025zyjs/202609/t20260916_3997526.htm', group: 'fiscal-final', checkedAt: '2026-12-01', description: '全國一般公共預算功能分類的決算數；只列部分項目，與一般公共預算執行數及其他預算分開，需人工核對更新。' },
        { id: 'fiscal-final-science', label: '科學技術支出', value: 12079.23, unit: '億元人民幣', period: '2025', status: '決算數', sourceUrl: 'https://yss.mof.gov.cn/2025zyjs/202609/t20260916_3997526.htm', group: 'fiscal-final', checkedAt: '2026-12-01', description: '全國一般公共預算功能分類的決算數；只列部分項目，與一般公共預算執行數及其他預算分開，需人工核對更新。' },
        { id: 'fiscal-final-social', label: '社會保障和就業支出', value: 44416.91, unit: '億元人民幣', period: '2025', status: '決算數', sourceUrl: 'https://yss.mof.gov.cn/2025zyjs/202609/t20260916_3997526.htm', group: 'fiscal-final', checkedAt: '2026-12-01', description: '全國一般公共預算功能分類的決算數；只列部分項目，與一般公共預算執行數及其他預算分開，需人工核對更新。' },
        { id: 'fiscal-final-health', label: '衛生健康支出', value: 21438.33, unit: '億元人民幣', period: '2025', status: '決算數', sourceUrl: 'https://yss.mof.gov.cn/2025zyjs/202609/t20260916_3997526.htm', group: 'fiscal-final', checkedAt: '2026-12-01', description: '全國一般公共預算功能分類的決算數；只列部分項目，與一般公共預算執行數及其他預算分開，需人工核對更新。' },
        { id: 'fiscal-final-transport', label: '交通運輸支出', value: 11965.16, unit: '億元人民幣', period: '2025', status: '決算數', sourceUrl: 'https://yss.mof.gov.cn/2025zyjs/202609/t20260916_3997526.htm', group: 'fiscal-final', checkedAt: '2026-12-01', description: '全國一般公共預算功能分類的決算數；只列部分項目，與一般公共預算執行數及其他預算分開，需人工核對更新。' },
        { id: 'fiscal-tax-revenue', label: '一般公共預算稅收收入', value: 176363, unit: '億元人民幣', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全年一般公共預算的稅收收入，屬一般公共預算收入的一部分，不能與其總額相加。' },
        { id: 'fiscal-expenditure', label: '一般公共預算支出', value: 287395, unit: '億元人民幣', period: '2025', status: '初步數字', sourceUrl: annual, group: 'fiscal', description: '中央及地方一般公共預算，不涵蓋其他預算；全年執行數，非全部政府開支。' },
        { id: 'urban-unemployment', label: '城鎮調查失業率', value: 5.1, unit: '%', period: '2026-10', status: '已公布', sourceUrl: month, description: '只涵蓋城鎮調查範圍，不能視為包括全部農村人口的失業率。' },
        { id: 'employment', label: '年末全國就業人員', value: 72504, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, description: '年末就業人員數，與月度城鎮失業率不是同一口徑。' },
        { id: 'exports', label: '貨物出口', value: 27905, unit: '億元人民幣', period: '2026-10', status: '已公布', sourceUrl: month, group: 'trade', description: '當月貨物出口，原始來源為海關總署。' },
        { id: 'imports', label: '貨物進口', value: 20778, unit: '億元人民幣', period: '2026-10', status: '已公布', sourceUrl: month, group: 'trade', description: '當月貨物進口，原始來源為海關總署。' }
      ]
    },
    {
      id: 'living', title: '物價與居民收入',
      description: '月度物價與上年同月比較；年度物價以全年平均與上年全年平均比較。居民收入按標示期間及統計對象列示，並非一律為每月薪金。',
      series: [
        { id: 'migrant-housing-area', label: '進城農民工人均居住面積', value: 24.9, unit: '平方米／人', period: '2025', status: '已公布', sourceUrl: 'https://www.stats.gov.cn/sj/zxfb/202604/t20260430_1963472.html', checkedAt: '2026-12-01', description: '農民工市民化調查的進城農民工平均居住面積，並非全國居民住屋面積或住房負擔比率；個別家庭情況可有差異。' },
        { id: 'migrant-bathing', label: '有洗澡設施', value: 96.6, unit: '%', period: '2025', status: '已公布', sourceUrl: 'https://www.stats.gov.cn/sj/zxfb/202604/t20260430_1963472.html', group: 'migrant-facilities', checkedAt: '2026-12-01', description: '進城農民工戶有洗澡設施的住戶比例；不是全體居民住戶比例。' },
        { id: 'migrant-internet', label: '能上網', value: 98.2, unit: '%', period: '2025', status: '已公布', sourceUrl: 'https://www.stats.gov.cn/sj/zxfb/202604/t20260430_1963472.html', group: 'migrant-facilities', checkedAt: '2026-12-01', description: '進城農民工戶能上網的住戶比例；不代表連線速度或負擔能力。' },
        { id: 'dibao-standard-urban', label: '城市低保平均標準', value: 832, unit: '人民幣元／人／月', period: '2025', status: '已公布', sourceUrl: 'https://www.stats.gov.cn/sj/zxfb/202610/t20261030_1965711.html', group: 'dibao-standard', checkedAt: '2026-12-01', description: '全國各地城市最低生活保障標準的平均數；標準因地區而異，並非每名受助人實際領取金額。此項人手更新。' },
        { id: 'dibao-standard-rural', label: '農村低保平均標準', value: 621.2, unit: '人民幣元／人／月', period: '2025', status: '已公布', sourceUrl: 'https://www.stats.gov.cn/sj/zxfb/202610/t20261030_1965711.html', group: 'dibao-standard', checkedAt: '2026-12-01', description: '全國各地農村最低生活保障標準的平均數；標準因地區而異，不是貧窮線或實際領取金額。此項人手更新。' },
        { id: 'cpi-food-annual', label: '食品煙酒價格全年變動', value: -0.7, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國全年平均消費價格與上年平均比較；不是支出金額或個別住戶的實際價格。' },
        { id: 'cpi-clothing-annual', label: '衣着價格全年變動', value: 1.5, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國全年平均消費價格與上年平均比較；不是支出金額或個別住戶的實際價格。' },
        { id: 'cpi-housing-annual', label: '居住價格全年變動', value: 0.1, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國全年平均消費價格與上年平均比較；不是支出金額或個別住戶的實際價格。' },
        { id: 'cpi-household-annual', label: '生活用品及服務價格全年變動', value: 0.9, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國全年平均消費價格與上年平均比較；不是支出金額或個別住戶的實際價格。' },
        { id: 'cpi-transport-annual', label: '交通通信價格全年變動', value: -2.6, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國全年平均消費價格與上年平均比較；不是支出金額或個別住戶的實際價格。' },
        { id: 'cpi-education-annual', label: '教育文化娛樂價格全年變動', value: 0.8, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國全年平均消費價格與上年平均比較；不是支出金額或個別住戶的實際價格。' },
        { id: 'cpi-health-annual', label: '醫療保健價格全年變動', value: 0.8, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國全年平均消費價格與上年平均比較；不是支出金額或個別住戶的實際價格。' },
        { id: 'cpi-other-annual', label: '其他用品及服務價格全年變動', value: 9.3, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國全年平均消費價格與上年平均比較；不是支出金額或個別住戶的實際價格。' },
        { id: 'cpi-annual', label: '全年居民消費價格變動', value: 0, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, description: '全年平均價格與上年平均相比；與單月按年變動不同。' },
        { id: 'cpi', label: '居民消費價格按年變動', value: 0.6, unit: '%', period: "2026-11", status: "已公布", sourceUrl: "https://www.stats.gov.cn/sj/zxfb/202612/t20261209_1966050.html", description: '全國居民消費價格同比增幅。', checkedAt: "2026-12-09" },
        { id: 'cpi-core', label: '核心消費價格按年變動', value: 0.8, unit: '%', period: "2026-11", status: "已公布", sourceUrl: "https://www.stats.gov.cn/sj/zxfb/202612/t20261209_1966050.html", description: '扣除食品和能源後的同比變動。', checkedAt: "2026-12-09" },
        { id: 'income-national', label: '全國居民人均可支配收入', value: 34230, unit: '元人民幣', period: '2026-Q1–Q3', status: '已公布', sourceUrl: income, description: '前三季累計平均數，並非全年或月薪；不等於中位數。' },
        { id: 'income-urban', label: '城鎮居民人均可支配收入', value: 44945, unit: '元人民幣', period: '2026-Q1–Q3', status: '已公布', sourceUrl: income, group: 'income-region', description: '前三季累計，按常住地劃分。' },
        { id: 'income-rural', label: '農村居民人均可支配收入', value: 18809, unit: '元人民幣', period: '2026-Q1–Q3', status: '已公布', sourceUrl: income, group: 'income-region', description: '前三季累計，按常住地劃分。' },
        { id: 'pension-workers', label: '城鎮職工基本養老保險參保', value: 54680, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'pension-coverage', checkedAt: '2026-12-01', description: '年末參保人數，並非當年領取養老金人數；屬基本養老保險的其中一類。' },
        { id: 'pension-residents', label: '城鄉居民基本養老保險參保', value: 52919, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'pension-coverage', checkedAt: '2026-12-01', description: '年末參保人數，屬另一類基本養老保險；不能視作已領退休金的人數。' },
        { id: 'migrant-income', label: '農民工人均月收入', value: 5075, unit: '元人民幣／月', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '全國農民工平均月收入，不代表所有僱員或收入中位數。' },
        { id: 'unemployment-insurance', label: '失業保險參保', value: 24918, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '年末參保人數，不等於失業人數或領取失業金的人數。' },
        { id: 'dibao-urban', label: '城市最低生活保障人數', value: 595, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'dibao', checkedAt: '2026-12-01', description: '年末享受城市最低生活保障的人數，不是全國或城市貧窮人口的完整計量。' },
        { id: 'dibao-rural', label: '農村最低生活保障人數', value: 3340, unit: '萬人', period: '2025', status: '初步數字', sourceUrl: annual, group: 'dibao', checkedAt: '2026-12-01', description: '年末享受農村最低生活保障的人數，不是農村貧窮人口的完整計量。' },
        { id: 'income-median', label: '全國居民人均可支配收入中位數', value: 28388, unit: '元人民幣', period: '2026-Q1–Q3', status: '已公布', sourceUrl: income, description: '前三季累計中位數；不是平均數，也不是個人月薪。' }
      ]
    },
    {
      id: 'education', title: '教育',
      description: '教育人數與不同比率的定義不同；義務教育鞏固率不等同高中毛入學率。',
      series: [
        { id: 'compulsory-retention', label: '九年義務教育鞏固率', value: 96.1, unit: '%', period: '2025', status: '已公布', sourceUrl: education, description: '當屆初中畢業班學生數與其入讀小一時人數之比，不等於升學率。' },
        { id: 'high-school-enrollment', label: '高中階段毛入學率', value: 92.0, unit: '%', period: '2025', status: '已公布', sourceUrl: education, description: '不限年齡的高中階段在校生數與15–17歲人口之比，並非同齡人實際就讀比例。' },
        { id: 'primary-students', label: '小學在校生', value: 10178.29, unit: '萬人', period: '2025', status: '已公布', sourceUrl: education, group: 'students', description: '年內在校生；不同教育階段分別統計。' },
        { id: 'junior-students', label: '初中在校生', value: 5509.34, unit: '萬人', period: '2025', status: '已公布', sourceUrl: education, group: 'students', description: '年內在校生。' },
        { id: 'senior-students', label: '普通高中在校生', value: 3039.50, unit: '萬人', period: '2025', status: '已公布', sourceUrl: education, group: 'students', description: '普通高中，不包括所有中等職業教育。' },
        { id: 'tertiary-students', label: '普通及職業本專科在校生', value: 3953.96, unit: '萬人', period: '2025', status: '已公布', sourceUrl: education, group: 'students', description: '普通及職業本科、專科在校生，不包括研究生。' },
        { id: 'education-schools', label: '各級各類學校', value: 44.07, unit: '萬所', period: '2025', status: '已公布', sourceUrl: education, description: '包括各級各類學校，範圍按教育部公報。' },
        { id: 'education-teachers', label: '各級各類專任教師', value: 1870.10, unit: '萬人', period: '2025', status: '已公布', sourceUrl: education, description: '各級各類學校專任教師，與個別學段不能相加。' },
        { id: 'primary-schools', label: '普通小學', value: 12.83, unit: '萬所', period: '2025', status: '已公布', sourceUrl: education, group: 'schools', description: '不包括不計校數的小學教學點。' },
        { id: 'junior-schools', label: '初中', value: 5.16, unit: '萬所', period: '2025', status: '已公布', sourceUrl: education, group: 'schools', description: '包括職業初中。' },
        { id: 'primary-teachers', label: '小學階段專任教師', value: 645.82, unit: '萬人', period: '2025', status: '已公布', sourceUrl: education, group: 'teachers', description: '小學階段。' },
        { id: 'junior-teachers', label: '初中階段專任教師', value: 423.95, unit: '萬人', period: '2025', status: '已公布', sourceUrl: education, group: 'teachers', description: '初中階段。' },
        { id: 'primary-pupil-teacher', label: '小學階段生師比', value: 15.76, unit: '學生／教師', period: '2025', status: '已公布', sourceUrl: education, group: 'pupil-teacher', description: '每名專任教師對應學生數，按教育部公布的生師比。' },
        { id: 'junior-pupil-teacher', label: '初中階段生師比', value: 13.00, unit: '學生／教師', period: '2025', status: '已公布', sourceUrl: education, group: 'pupil-teacher', description: '每名專任教師對應學生數，按教育部公布的生師比。' },
        { id: 'education-expenditure', label: '一般公共預算教育經費', value: 41495.09, unit: '億元人民幣', period: '2024', status: '已公布', sourceUrl: educationFinance, description: '包括教育事業費、基建經費及教育費附加；與國家財政性教育經費定義不同。' },
        { id: 'education-finance-total', label: '國家財政性教育經費', value: 54161.05, unit: '億元人民幣', period: '2024', status: '已公布', sourceUrl: educationFinance, description: '包括一般公共預算及政府性基金，亦包括部分其他辦學經費；不可與一般公共預算經費相加。' },
        { id: 'sample-university', label: '具大專及以上文化程度人口', value: 27233, unit: '萬人', period: '2025', status: '抽樣推算', sourceUrl: populationSample, group: 'sample-education', description: '2025年11月1日零時的1%人口抽樣調查推算，按人口文化程度分類。' },
        { id: 'sample-high-school', label: '具高中（含中專）文化程度人口', value: 24272, unit: '萬人', period: '2025', status: '抽樣推算', sourceUrl: populationSample, group: 'sample-education', description: '2025年11月1日零時的1%人口抽樣調查推算，按人口文化程度分類。' },
        { id: 'sample-junior-school', label: '具初中文化程度人口', value: 45283, unit: '萬人', period: '2025', status: '抽樣推算', sourceUrl: populationSample, group: 'sample-education', description: '2025年11月1日零時的1%人口抽樣調查推算，按人口文化程度分類。' },
        { id: 'sample-primary-school', label: '具小學文化程度人口', value: 33122, unit: '萬人', period: '2025', status: '抽樣推算', sourceUrl: populationSample, group: 'sample-education', description: '2025年11月1日零時的1%人口抽樣調查推算，按人口文化程度分類。' },
        { id: 'years-schooling', label: '16–59歲人口平均受教育年限', value: 11.3, unit: '年', period: '2025', status: '初步數字', sourceUrl: annual, description: '指定年齡組的平均值。' }
      ]
    },
    {
      id: 'health', title: '健康與醫療',
      description: '醫療人員和床位為年末存量；診療是全年人次，不是獨立病人數。',
      series: [
        { id: 'insurance-workers', label: '職工基本醫保參保', value: 38856.12, unit: '萬人', period: '2025', status: '已公布', sourceUrl: insurance, group: 'insurance-coverage', checkedAt: '2026-12-01', description: '年末參保人數，包含在職及退休人士；參保並不保證所有費用均可報銷。' },
        { id: 'insurance-residents', label: '城鄉居民基本醫保參保', value: 94213.27, unit: '萬人', period: '2025', status: '已公布', sourceUrl: insurance, group: 'insurance-coverage', checkedAt: '2026-12-01', description: '年末參保人數；職工與居民基本醫保是不同制度，待遇及繳費規定不同。' },
        { id: 'insurance-workers-hospital-pay', label: '職工醫保住院目錄內支付比例', value: 84.1, unit: '%', period: '2025', status: '已公布', sourceUrl: insurance, group: 'insurance-hospital-pay', checkedAt: '2026-12-01', description: '基金支付佔住院費用中醫保目錄內費用的比例；不包括目錄外費用，並非個人總費用的報銷比例。' },
        { id: 'insurance-residents-hospital-pay', label: '居民醫保住院目錄內支付比例', value: 66.0, unit: '%', period: '2025', status: '已公布', sourceUrl: insurance, group: 'insurance-hospital-pay', checkedAt: '2026-12-01', description: '基金支付佔住院費用中醫保目錄內費用的比例；不包括目錄外費用，並非個人總費用的報銷比例。' },
        { id: 'insurance-workers-hospital-cost', label: '職工醫保平均每次住院費用', value: 11522, unit: '人民幣元／次', period: '2025', status: '已公布', sourceUrl: insurance, group: 'insurance-hospital-cost', checkedAt: '2026-12-01', description: '住院總費用平均數，不是個人自付金額；不同醫療機構層級和病情會影響費用。' },
        { id: 'insurance-residents-hospital-cost', label: '居民醫保平均每次住院費用', value: 7339, unit: '人民幣元／次', period: '2025', status: '已公布', sourceUrl: insurance, group: 'insurance-hospital-cost', checkedAt: '2026-12-01', description: '住院總費用平均數，不是個人自付金額；人群年齡、病情和醫療機構層級可能不同，不可當作同等病情成本比較。' },
        { id: 'longterm-care-insured', label: '長期護理保險參保', value: 30854.76, unit: '萬人', period: '2025', status: '已公布', sourceUrl: insurance, group: 'longterm-care', checkedAt: '2026-12-01', description: '2025 年起包括所有實施長期護理保險地區；參保人數不等於實際享受待遇人數。' },
        { id: 'longterm-care-beneficiaries', label: '長期護理保險享受待遇', value: 192.91, unit: '萬人', period: '2025', status: '已公布', sourceUrl: insurance, group: 'longterm-care', checkedAt: '2026-12-01', description: '官方公布的享受待遇人數，不等同所有需要護理的人數；2025 年統計範圍擴至所有實施地區。' },
        { id: 'medical-assistance-fund', label: '醫療救助總金額', value: 794.24, unit: '億元人民幣', period: '2025', status: '已公布', sourceUrl: insurance, checkedAt: '2026-12-01', description: '全年醫療救助總金額，不代表每名受助者所得金額。' },
        { id: 'medical-assistance-insured', label: '醫療救助基金資助參保', value: 7666.47, unit: '萬人', period: '2025', status: '已公布', sourceUrl: insurance, checkedAt: '2026-12-01', description: '全年由醫療救助基金資助參加基本醫保的人數；不含其他部門資助參保人數。' },
        { id: 'hospital-public', label: '公立醫院', value: 1.2, unit: '萬間', period: '2025', status: '初步數字', sourceUrl: annual, group: 'hospital-ownership', checkedAt: '2026-12-01', description: '年末機構數，國家統計局年度公報初步數字；醫院是醫療衛生機構的一部分。' },
        { id: 'hospital-private', label: '民營醫院', value: 2.6, unit: '萬間', period: '2025', status: '初步數字', sourceUrl: annual, group: 'hospital-ownership', checkedAt: '2026-12-01', description: '年末機構數；這是設施數而非病床數或醫療質量。' },
        { id: 'village-health-stations', label: '村衛生室', value: 56.0, unit: '萬間', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '年末基層醫療衛生機構中的村衛生室數；不等於每村均有一間。' },
        { id: 'life-expectancy', label: '居民人均預期壽命', value: 79.25, unit: '歲', period: '2025', status: '已公布', sourceUrl: health, description: '國家衛生健康委員會公報所列，反映當年死亡率，不是每個人的實際壽命。' },
        { id: 'infant-mortality', label: '嬰兒死亡率', value: 3.8, unit: '‰', period: '2025', status: '已公布', sourceUrl: 'https://www.stats.gov.cn/sj/zxfbhjd/202610/t20261030_1965711.html', description: '官方社會民生報告所列；按婦幼健康監測資料。與其他地區的登記資料可能有方法差異，不宜直接比較。此項目前人工核對。' },
        { id: 'doctors', label: '執業醫師及執業助理醫師', value: 530.6, unit: '萬人', period: '2025', status: '已公布', sourceUrl: health, group: 'health-workers', description: '年末醫療衛生技術人員的部分類別。' },
        { id: 'nurses', label: '註冊護士', value: 606.2, unit: '萬人', period: '2025', status: '已公布', sourceUrl: health, group: 'health-workers', description: '年末醫療衛生技術人員的部分類別。' },
        { id: 'beds', label: '醫療衛生機構床位', value: 1004.0, unit: '萬張', period: '2025', status: '已公布', sourceUrl: health, description: '年末全部醫療衛生機構床位；不等於醫院床位。' },
        { id: 'health-visits', label: '全年總診療', value: 106.5, unit: '億人次', period: '2025', status: '已公布', sourceUrl: health, description: '一年內診療人次，同一人可多次就診。' },
        { id: 'medical-insurance', label: '參加基本醫療保險', value: 133069.39, unit: '萬人', period: '2025', status: '已公布', sourceUrl: insurance, description: '年末參保人數，採國家醫療保障局後來發布的公報。' }
      ]
    },
    {
      id: 'environment', title: '環境與能源',
      description: '空氣質素依監測城市統計；清潔能源的官方定義包括天然氣，不等同可再生能源。',
      series: [
        { id: 'pm25', label: '監測城市PM2.5年均濃度', value: 28.0, unit: '微克／立方米', period: '2025', status: '初步數字', sourceUrl: annual, description: '339個地級及以上監測城市的年平均濃度，不是每個城市皆相同。' },
        { id: 'air-quality', label: '空氣質量達標城市比例', value: 72.6, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, description: '339個受監測地級及以上城市，不是土地面積比例。' },
        { id: 'water-quality', label: '地表水優良斷面比例', value: 91.4, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, description: '3641個國家考核斷面中，水質達I–III類的比例。' },
        { id: 'coal-share', label: '煤炭佔能源消費比例', value: 51.4, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, group: 'energy-share', description: '按能源消費總量計算。' },
        { id: 'clean-energy-share', label: '清潔能源佔能源消費比例', value: 30.4, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, group: 'energy-share', description: '官方分類包括天然氣、水電、核電、風電及太陽能；天然氣是化石能源。兩個顯示項目不是完整能源組合。' },
        { id: 'capacity-thermal', label: '火電裝機容量', value: 153904, unit: '萬千瓦', period: '2025', status: '初步數字', sourceUrl: annual, group: 'power-capacity', checkedAt: '2026-12-01', description: '年末火電發電裝機容量；裝機容量是最大發電能力，不是全年發電量或實際發電。' },
        { id: 'capacity-hydro', label: '水電裝機容量', value: 44802, unit: '萬千瓦', period: '2025', status: '初步數字', sourceUrl: annual, group: 'power-capacity', checkedAt: '2026-12-01', description: '年末水電發電裝機容量；裝機容量是最大發電能力，不是全年發電量或實際發電。' },
        { id: 'capacity-nuclear', label: '核電裝機容量', value: 6248, unit: '萬千瓦', period: '2025', status: '初步數字', sourceUrl: annual, group: 'power-capacity', checkedAt: '2026-12-01', description: '年末核電發電裝機容量；裝機容量是最大發電能力，不是全年發電量或實際發電。' },
        { id: 'capacity-wind', label: '風電裝機容量', value: 64001, unit: '萬千瓦', period: '2025', status: '初步數字', sourceUrl: annual, group: 'power-capacity', checkedAt: '2026-12-01', description: '年末風電發電裝機容量；裝機容量是最大發電能力，不是全年發電量或實際發電。' },
        { id: 'capacity-solar', label: '太陽能裝機容量', value: 120173, unit: '萬千瓦', period: '2025', status: '初步數字', sourceUrl: annual, group: 'power-capacity', checkedAt: '2026-12-01', description: '年末太陽能發電裝機容量；裝機容量是最大發電能力，不是全年發電量或實際發電。' },
        { id: 'energy-total', label: '全年能源消費總量', value: 61.7, unit: '億噸標準煤', period: '2025', status: '初步核算', sourceUrl: annual, description: '不同能源按標準煤折算的總量，不是實際燃燒煤炭的重量。' }
      ]
    },
    {
      id: 'technology', title: '科技與研究',
      description: '研發支出為當年金額；有效專利是年末存量。',
      series: [
        { id: 'internet-national', label: '全國互聯網普及率', value: 80.1, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, group: 'internet-access', checkedAt: '2026-12-01', description: '年末網民佔人口比例；原始數據來自中國互聯網絡信息中心。' },
        { id: 'internet-rural', label: '農村互聯網普及率', value: 69.5, unit: '%', period: '2025', status: '初步數字', sourceUrl: annual, group: 'internet-access', checkedAt: '2026-12-01', description: '農村網民佔農村人口比例；農村屬全國的一部分，兩個比例不應相加。' },
        { id: 'fixed-broadband', label: '固定互聯網寬帶接入用戶', value: 69082, unit: '萬戶', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '年末接入用戶數，並非獨立使用人數，也不等於家庭寬帶普及率。' },
        { id: 'base-stations-5g', label: '5G 移動電話基站', value: 484, unit: '萬個', period: '2025', status: '初步數字', sourceUrl: annual, checkedAt: '2026-12-01', description: '年末 5G 基站數，屬移動電話基站的一部分，不等於覆蓋人口。' },
        { id: 'rd-spending', label: '研究與試驗發展經費', value: 39288.2, unit: '億元人民幣', period: '2025', status: '已公布', sourceUrl: rd, description: '全年研發支出，採較後發布的科技經費統計公報。' },
        { id: 'rd-gdp-share', label: '研發經費佔GDP比例', value: 2.8, unit: '%', period: '2025', status: '已公布', sourceUrl: rd, description: '研發支出與當年現價GDP的比例。' },
        { id: 'rd-basic', label: '基礎研究經費', value: 2834.6, unit: '億元人民幣', period: '2025', status: '已公布', sourceUrl: rd, group: 'rd-activity', description: '按研發活動類型分類。' },
        { id: 'rd-applied', label: '應用研究經費', value: 4441.6, unit: '億元人民幣', period: '2025', status: '已公布', sourceUrl: rd, group: 'rd-activity', description: '按研發活動類型分類。' },
        { id: 'rd-experimental', label: '試驗發展經費', value: 32012.0, unit: '億元人民幣', period: '2025', status: '已公布', sourceUrl: rd, group: 'rd-activity', description: '按研發活動類型分類。' },
        { id: 'rd-business', label: '企業研發經費', value: 30394.4, unit: '億元人民幣', period: '2025', status: '已公布', sourceUrl: rd, group: 'rd-sector', description: '按研發執行主體分類；不與活動類型合計。' },
        { id: 'rd-government', label: '政府屬研究機構研發經費', value: 4572.3, unit: '億元人民幣', period: '2025', status: '已公布', sourceUrl: rd, group: 'rd-sector', description: '按研發執行主體分類。' },
        { id: 'rd-universities', label: '高等學校研發經費', value: 3407.3, unit: '億元人民幣', period: '2025', status: '已公布', sourceUrl: rd, group: 'rd-sector', description: '按研發執行主體分類；另有其他主體。' },
        { id: 'valid-patents', label: '年末有效發明專利', value: 631.8, unit: '萬件', period: '2025', status: '初步數字', sourceUrl: annual, description: '年末在中國有效的存量，包括境內及境外權利人，不是當年新增授權量；原始資料來自國家知識產權局。' }
      ]
    },
    {
      id: 'culture', title: '文化與出行',
      description: '圖書館為年末機構數，旅遊數據是全年出遊人次。',
      series: [
        { id: 'library-loans', label: '公共圖書館書刊文獻外借', value: 8.3, unit: '億冊次', period: '2025', status: '已公布', sourceUrl: 'https://zwgk.mct.gov.cn/zfxxgkml/tjxx/202606/t20260602_966073.html', description: '全年外借冊次，不是借閱人數；範圍按文化和旅遊部公報，與香港統計定義可能不同。' },
        { id: 'public-libraries', label: '公共圖書館', value: 3253, unit: '間', period: '2025', status: '初步數字', sourceUrl: annual, description: '全國公共圖書館數；來源文化和旅遊部。' },
        { id: 'domestic-trips', label: '國內出遊', value: 65.2, unit: '億人次', period: '2025', status: '初步數字', sourceUrl: annual, description: '全年出遊人次，同一人可計多次；來源文化和旅遊部。' },
        { id: 'rail-passengers', label: '鐵路客運量', value: 46.0, unit: '億人次', period: '2025', status: '初步數字', sourceUrl: annual, group: 'passengers', description: '全年旅客運輸量，不是本地公共交通每日乘客量。' },
        { id: 'road-passengers', label: '公路客運量', value: 114.9, unit: '億人次', period: '2025', status: '初步數字', sourceUrl: annual, group: 'passengers', description: '全年運輸人次。2024年起統計範圍擴大，與2023年原數字不能直接比較。' },
        { id: 'water-passengers', label: '水路客運量', value: 2.6, unit: '億人次', period: '2025', status: '初步數字', sourceUrl: annual, group: 'passengers', description: '全年運輸人次，乘搭多次分別計算。' },
        { id: 'air-passengers', label: '民航客運量', value: 7.7, unit: '億人次', period: '2025', status: '初步數字', sourceUrl: annual, group: 'passengers', description: '全年運輸人次，並非獨立旅客人數。' }
      ]
    },
    {
      id: 'safety', title: '司法與公共安全',
      description: '法院審結案件和警方記錄罪案的範圍、程序和時間不同，不能直接比較。',
      series: [
        { id: 'criminal-first-instance', label: '法院審結一審刑事案件', value: 105.6, unit: '萬件', period: '2025', status: '已公布', sourceUrl: 'https://www.court.gov.cn/zixun/xiangqing/517401.html', description: '全國法院當年審結的一審刑事案件；不是當年警方記錄的罪案，也不是犯罪人數。此項由人工核對更新。' }
      ]
    }
  ]
};
