const euCountryNames = {
  AT: '奧地利', BE: '比利時', BG: '保加利亞', HR: '克羅地亞', CY: '塞浦路斯', CZ: '捷克', DK: '丹麥',
  EE: '愛沙尼亞', FI: '芬蘭', FR: '法國', DE: '德國', EL: '希臘', HU: '匈牙利', IE: '愛爾蘭', IT: '意大利',
  LV: '拉脫維亞', LT: '立陶宛', LU: '盧森堡', MT: '馬耳他', NL: '荷蘭', PL: '波蘭', PT: '葡萄牙',
  RO: '羅馬尼亞', SK: '斯洛伐克', SI: '斯洛文尼亞', ES: '西班牙', SE: '瑞典'
};
const southeastAsiaCountries = {
  BN: '汶萊', KH: '柬埔寨', ID: '印尼', LA: '寮國', MY: '馬來西亞', MM: '緬甸',
  PH: '菲律賓', SG: '新加坡', TH: '泰國', TL: '東帝汶', VN: '越南'
};
const regions = [
  {
    id: 'world', label: '全球', english: 'World', summary: '世界地圖預覽、全球 217 個經濟體比較、官方匯總、貿易與產業專題', href: './index.html#world-economies',
    topics: [
      ['全球同年比較', './index.html#comparison', '國家 比較 指標 年份 排行 地圖 GDP 人口'],
      ['七大洲經濟體目錄', './index.html#countries', '全球 世界 七大洲 大洲 continents economies 目錄 國家'],
      ['各地族裔資料', './index.html#ethnicity-coverage', '族裔 種族 民族 人口普查 race ethnicity census'],
      ['世界銀行官方匯總', './index.html#aggregates', '世界 區域 收入組別 匯總 趨勢'],
      ['國際貿易與 FTA', './world-trade.html', '全球 國際貿易 出口 進口 貿易夥伴 FTA 自由貿易協定 WTO WITS'],
      ['全球產業專題', './world-industry-studies.html', '全球 產業 供應鏈 五年走勢 企業 半導體 汽車 民航 能源 生物醫藥 交易所']
    ]
  },
  {
    id: 'hk', label: '香港', english: 'Hong Kong', summary: '人口、經濟、教育、行業、科技與生活負擔', href: './hk-population.html#total',
    map: {longitude: 114.17, latitude: 22.32, labelOffset: {x: 16, y: 12}, narrowLabelOffset: {x: 8, y: 15}},
    topics: [
      ['香港人口結構', './hk-population.html#total', '人口 總人口 population'],
      ['年齡分布', './hk-population.html#age', '年齡 高齡 長者'],
      ['性別分布', './hk-population.html#sex', '性別 男女'],
      ['居民類別', './hk-population.html#residents', '常住 流動'],
      ['香港經濟', './hk-economy.html', '經濟 GDP'],
      ['本地生產總值', './hk-economy.html#economy', 'GDP 經濟產出'],
      ['通脹', './hk-economy.html#inflation', '物價 CPI'],
      ['失業率', './hk-economy.html#unemployment', '勞工 就業'],
      ['就業收入', './hk-economy.html#earnings', '工資 薪酬 入息'],
      ['商品貿易', './hk-economy.html#trade', '進口 出口'],
      ['生活負擔', './hk-living.html', '收入 住屋 居住 開支 負擔'],
      ['住戶收入', './hk-living.html#income', '收入 中位數 房屋'],
      ['收入分布', './hk-living.html#distribution', '收入分布 家庭住戶'],
      ['歷史租金與收入', './hk-living.html#rent-burden', '住房 住屋 租金 收入 比率 負擔'],
      ['資助房屋輪候', './hk-living.html#housing-access', '公屋輪候 公屋 租住 輪候 房屋'],
      ['歷史貧窮線', './hk-living.html#poverty', '貧窮 收入 歷史'],
      ['工作時數與教育', './hk-living.html#work', '工作 工時 教育 勞動'],
      ['住屋開支', './hk-living.html#housing', '住屋 居住 開支'],
      ['教育概覽', './education.html', '教育 學校 學生'],
      ['學生人數', './education.html#students', '教育 學生'],
      ['學校數目', './education.html#schools', '教育 學校'],
      ['教育程度', './education.html#attainment', '教育'],
      ['師生比例', './education.html#teacher-ratios', '教育 教師 學生'],
      ['政府教育開支', './education.html#expenditure', '教育 預算'],
      ['行業概覽', './industry.html', '行業 產業'],
      ['科技發展', './technology.html', '科技 技術'],
      ['社會與環境', './hk-society.html', '環境 氣候 能源 住戶 家庭 衛生 安全 文化'],
      ['公共衛生', './hk-society.html#health', '醫療 健康 壽命'],
      ['醫護人員與輪候', './hk-society.html#health', '醫生 護士 醫護 輪候'],
      ['交通與基建', './hk-society.html#transport', '交通 運輸 基建'],
      ['公共安全', './hk-society.html#safety', '罪案 安全'],
      ['政府與公共服務', './hk-society.html#government', '財政 公共開支'],
      ['綜援及公共福利金', './hk-society.html#government', '社會保障 綜援 福利 高齡 傷殘'],
      ['文化與休閒', './hk-society.html#culture', '圖書館 博物館 文化'],
      ['環境與氣候', './hk-society.html#environment', '污染 氣溫 排放'],
      ['能源', './hk-society.html#energy', '用電 電力'],
      ['人口與家庭', './hk-society.html#population', '住戶 家庭']
    ]
  },
  {
    id: 'cn', label: '中國內地', english: 'Mainland China', summary: '人口、經濟、行業、生活負擔及社會數據', href: './china.html',
    map: {longitude: 101, latitude: 39, shape: 'CHN', labelOffset: {x: -110, y: -43}, narrowLabelOffset: {x: -83, y: -31}},
    topics: [
      ['中國內地概覽', './china.html', '中國 內地 大陸 人口 經濟 社會'],
      ['中國行業總覽', './china-industry.html', '中國 行業 產業 製造 農業 工資 企業'],
      ['生活負擔', './china-living.html', '收入 住屋 居住 消費 負擔'],
      ['住戶收入', './china-living.html#income', '收入 五等份'],
      ['收入來源與城鄉收入', './china-living.html#income-sources', '收入 工資 經營 城鄉'],
      ['居民消費構成', './china-living.html#consumption', '消費 開支 城鄉'],
      ['居住消費', './china-living.html#housing', '居住 消費 開支'],
      ['人口', './china.html#population', '人口 總人口 年齡 population'],
      ['經濟', './china.html#economy', 'GDP 國內生產總值 經濟增長'],
      ['民生', './china.html#livelihood', '物價 收入 消費 就業'],
      ['農民工居住與低保', './china.html#livelihood', '農民工 住房 居住 社會保障 低保'],
      ['教育', './china.html#education', '教育 學生 學校'],
      ['醫療健康', './china.html#health', '醫療 健康 醫院'],
      ['醫保與醫療救助', './china.html#health', '醫保 住院 護理 醫療救助'],
      ['環境', './china.html#environment', '環境 氣候 污染 能源'],
      ['科技與研究', './china.html#technology', '研發 專利 科技'],
      ['司法與公共安全', './china.html#safety', '法院 刑事案件 結案 公共安全'],
      ['文化與出行', './china.html#culture', '文化 圖書館 旅遊 交通']
    ]
  },
  {
    id: 'us', label: '美國', english: 'United States', summary: '全國經濟、各州比較、行業、人口及生活負擔', href: './us-economy.html',
    map: {longitude: -98.58, latitude: 39.83, shape: 'USA', labelOffset: {x: -36, y: -39}, narrowLabelOffset: {x: -26, y: -31}},
    topics: [
      ['美國經濟', './us-economy.html', '經濟 GDP CPI 聯儲局'],
      ['美國各州經濟', './us-states.html', '州份 州 GDP 失業 價格 住宅 比較'],
      ['美國行業發展', './us-industry.html', '行業 產業 製造 農業 金融 企業'],
      ['人口與家庭', './us-population.html', '人口 年齡 性別 住戶 家庭'],
      ['生活負擔', './us-living.html', '收入 貧窮 住屋 租金 負擔'],
      ['住戶收入', './us-living.html#income', '收入 中位數'],
      ['收入差距', './us-living.html#inequality', '基尼 收入 不平等'],
      ['貧窮', './us-living.html#poverty', '貧窮 貧困'],
      ['社會保障與食物補助', './us-living.html#benefits', '社保 SSI SNAP 福利'],
      ['住屋負擔', './us-living.html#housing', '住屋 租金 收入 開支'],
      ['醫療保險保障', './us-living.html#health', '健康 醫療 保險'],
      ['教育與工作', './us-living.html#work', '教育 失業 全職'],
      ['網絡與通勤', './us-living.html#infrastructure', '網絡 寬頻 通勤 交通'],
      ['美國教育', './us-education-technology.html#education', '學校 學生 教師 教育程度'],
      ['美國科技', './us-education-technology.html#technology', '研發 科學 技術 AI'],
      ['環境、能源與人口家庭', './us-society.html', '環境 氣候 能源 人口 住戶 家庭'],
      ['公共衛生', './us-society.html#health', '醫療 健康 壽命'],
      ['交通與基建', './us-society.html#transport', '交通 運輸 基建'],
      ['公共安全', './us-society.html#safety', '罪案 安全'],
      ['政府與公共服務', './us-society.html#government', '財政 公共開支'],
      ['文化與休閒', './us-society.html#culture', '圖書館 博物館 文化'],
      ['環境與氣候', './us-society.html#environment', '污染 氣溫 排放'],
      ['能源', './us-society.html#energy', '發電 電力'],
      ['經濟產出', './us-economy.html#output', 'GDP 消費 投資 政府 淨出口'],
      ['物價', './us-economy.html#prices', '通脹 CPI PCE 食品 居住 住房 能源'],
      ['就業與工資', './us-economy.html#labour', '失業 就業 工資 製造業 醫療 教育 專業 商業 政府'],
      ['收入與消費', './us-economy.html#households', '收入 消費 儲蓄 耐用品 服務'],
      ['零售', './us-economy.html#retail', '銷售 汽車 餐飲 網購 食品'],
      ['住宅', './us-economy.html#housing', '房屋 建築 動工 許可'],
      ['對外貿易', './us-economy.html#trade', '進口 出口 商品 服務'],
      ['利率', './us-economy.html#rates', '聯儲局 國債 收益率'],
      ['工業與生產力', './us-economy.html#production', '工業 生產 製造 採礦 公用事業'],
      ['聯邦財政', './us-economy.html#fiscal', '債務 赤字 所得稅 收入 社會保險']
    ]
  },
  {
    id: 'jp', label: '日本', english: 'Japan', summary: '人口、經濟細分、財政利率、行業及都道府縣', href: './japan.html',
    map: {longitude: 138, latitude: 36, shape: 'JPN', labelOffset: {x: 16, y: -42}, narrowLabelOffset: {x: -45, y: -30}},
    topics: [
      ['日本概覽', './japan.html', '日本 全國 人口 經濟 社會 Japan'],
      ['日本人口及家庭', './japan-population-detail.html', '人口 家庭 出生 死亡 婚姻'],
      ['日本經濟細分', './japan-economy-detail.html', '物價 工資 零售 增長 消費'],
      ['日本財政及利率', './japan-fiscal.html', '日本銀行 政策利率 國債 財政'],
      ['日本生活負擔', './japan-living.html', '住戶 收入 消費 住屋'],
      ['日本教育與社會細分', './japan-social-detail.html', '教育 科技 健康 學校 研究 護士'],
      ['日本行業', './japan-industry.html', '產業 就業 企業'],
      ['日本都道府縣', './japan-prefectures.html', '縣 都 道 府 人口 比較'],
      ['日本人口', './japan.html#population', '人口 年齡 性別'],
      ['日本年齡結構', './japan-population-detail.html#age', '年齡 長者 兒童'],
      ['日本出生及死亡', './japan-population-detail.html#vital', '出生 死亡 自然增減'],
      ['日本婚姻', './japan-population-detail.html#family', '婚姻 離婚 初婚'],
      ['日本住戶', './japan-population-detail.html#households', '家庭 獨居 住戶'],
      ['日本經濟', './japan.html#economy', 'GDP 物價 就業 失業'],
      ['日本民生', './japan.html#living', '收入 消費 住屋'],
      ['日本住戶收入', './japan-living.html#income', '家計 可支配收入'],
      ['日本生活支出', './japan-living.html#spending', '生活 消費 住屋 支出'],
      ['日本住屋', './japan-living.html#housing', '住宅 自置 租住 面積'],
      ['日本收入分配', './japan-living.html#distribution', '堅尼 不平等'],
      ['日本利率', './japan-fiscal.html#rates', '日本銀行 政策 市場 利率'],
      ['日本政府預算', './japan-fiscal.html#budget', '收入 支出 預算 決算'],
      ['日本政府債務', './japan-fiscal.html#debt', '國債 借款 政府擔保'],
      ['日本物價分項', './japan-economy-detail.html#prices', '食品 住房 交通 通脹'],
      ['日本工資', './japan-economy-detail.html#wages', '薪酬 購買力'],
      ['日本零售', './japan-economy-detail.html#retail', '零售 銷售'],
      ['日本工業生產', './japan-economy-detail.html#production', '工業 製造 生產 指數'],
      ['日本 GDP 組成', './japan-economy-detail.html#output', '需求 淨出口 貢獻'],
      ['日本教育細分', './japan-social-detail.html#education', '學校 學生 教師'],
      ['日本研究與科技細分', './japan-social-detail.html#technology', '研發 研究 開支'],
      ['日本醫療細分', './japan-social-detail.html#health', '醫療 護士'],
      ['日本社會保障', './japan-social-detail.html#security', '生活保護 福利 保障'],
      ['日本地區比較', './japan-prefectures.html#prefecture-comparison', '縣 都 道 府 比較'],
      ['日本行業工資', './japan-industry.html#wages', '行業 工資 薪酬'],
      ['日本企業', './japan-industry.html#companies', '豐田 Sony NTT']
    ]
  },
  {
    id: 'eu', label: '歐盟', english: 'European Union', summary: '歐盟 27 國、歐元區及成員國經濟與社會數據', href: './eu.html',
    map: {longitude: 12, latitude: 52, labelOffset: {x: -25, y: -43}, narrowLabelOffset: {x: -42, y: 24}},
    topics: [
      ['歐盟概覽', './eu.html', '歐洲 聯盟 Europe EU'],
      ['歐元區概覽', './euro-area.html', '歐元 Euro area EA21 ECB'],
      ['歐盟成員國比較', './eu-members.html#member-comparison', '27國 國家 比較'],
      ['歐盟成員國走勢', './eu-members.html#member-trends', '國家 趨勢'],
      ['歐盟社會與環境', './eu-society.html', '生活負擔 教育 健康 環境 能源 科技'],
      ['歐盟行業', './eu-industry.html#industries', '增加值 就業 工資'],
      ['歐盟企業', './eu-industry.html#companies', 'ASML SAP Airbus'],
      ['歐盟人口', './eu.html#population', '人口 年齡 性別'],
      ['歐盟經濟', './eu.html#output', 'GDP 增長'],
      ['歐盟物價', './eu.html#prices', '通脹 HICP'],
      ['歐盟就業', './eu.html#labour', '就業 失業 工資'],
      ['歐盟民生', './eu.html#living', '消費 住房'],
      ['歐盟貿易', './eu.html#trade', '出口 進口'],
      ['歐盟財政', './eu.html#fiscal', '財政 政府 債務'],
      ['歐元區政策利率', './eu.html#rates', 'ECB 歐洲央行'],
      ['歐盟生活負擔', './eu-society.html#living', '收入 貧窮 住房'],
      ['歐盟教育', './eu-society.html#education', '教育 大學 學生'],
      ['歐盟健康', './eu-society.html#health', '醫療 壽命'],
      ['歐盟社會保障', './eu-society.html#security', '福利'],
      ['歐盟環境', './eu-society.html#environment', '排放 氣候'],
      ['歐盟能源', './eu-society.html#energy', '電力 再生能源'],
      ['歐盟科技', './eu-society.html#technology', '研發 數碼'],
      ...Object.entries(euCountryNames).map(([code, name]) => [`${name}（歐盟成員國專頁）`, `./eu-country-${code.toLowerCase()}.html`, `${name} 歐盟 成員國 ${code}`])
    ]
  },
  {
    id: 'sea', label: '東南亞', english: 'Southeast Asia', summary: '東南亞 11 國人口、經濟、貿易、行業及社會數據', href: './southeast-asia.html',
    map: {longitude: 105, latitude: 6, labelOffset: {x: -112, y: 17}, narrowLabelOffset: {x: -94, y: 24}},
    topics: [
      ['東南亞各國比較', './southeast-asia.html#comparison', '東盟 ASEAN Southeast Asia 11 國 比較'],
      ...Object.entries(southeastAsiaCountries).map(([code, name]) => [`${name}（東南亞專頁）`, `./southeast-asia-${code.toLowerCase()}.html`, `${name} 東南亞 ASEAN ${code} 人口 經濟 民生 教育 行業 科技 健康 環境 能源`])
    ]
  }
];

window.siteRegions = regions;
const continents = [
  ['africa', '非洲'], ['asia', '亞洲'], ['europe', '歐洲'], ['north-america', '北美洲'],
  ['south-america', '南美洲'], ['oceania', '大洋洲'], ['antarctica', '南極洲']
];
const continentLabels = {
  africa: '非洲', asia: '亞洲', europe: '歐洲', 'north-america': '北美洲',
  'south-america': '南美洲', oceania: '大洋洲', antarctica: '南極洲'
};
/* 主題導覽第三項係六大類 id（見 chapterCategories），只作分類標籤
   （data-category／title／aria-label），唔改目的地名稱：各項去嘅係
   獨立子頁，改做大類名會誤導（例如「教育」唔等於成個「人口與社會」，
   「行業」同「科技」改名後亦會撞名）。概覽／跨類比較／混合主題
   （社會與環境、教育與科技）無單一大類，唔加標籤。 */
const modules = {
  world: [
    ['指標比較', './index.html#comparison'],
    ['217 經濟體', './index.html#countries'],
    ['官方匯總', './index.html#aggregates'],
    ['國際貿易專頁', './world-trade.html', 'trade'],
    ['產業專題頁', './world-industry-studies.html', 'industry-env']
  ],
  hk: [
    ['人口結構', './hk-population.html#total', 'people'], ['經濟', './hk-economy.html', 'output'],
    ['教育', './education.html', 'people'], ['行業', './industry.html', 'industry-env'], ['科技', './technology.html', 'industry-env'],
    ['社會與環境', './hk-society.html'], ['生活負擔', './hk-living.html', 'labour-prices']
  ],
  us: [
    ['全國經濟', './us-economy.html', 'output'], ['人口與家庭', './us-population.html', 'people'], ['各州經濟', './us-states.html', 'output'],
    ['行業發展', './us-industry.html', 'industry-env'], ['教育與科技', './us-education-technology.html'],
    ['社會與環境', './us-society.html'], ['生活負擔', './us-living.html', 'labour-prices']
  ],
  cn: [['中國概覽', './china.html'], ['行業總覽', './china-industry.html', 'industry-env'], ['生活負擔', './china-living.html', 'labour-prices']],
  eu: [['歐盟概覽', './eu.html'], ['歐元區', './euro-area.html', 'fiscal-finance'], ['成員國比較', './eu-members.html'], ['社會與環境', './eu-society.html'], ['行業及企業', './eu-industry.html', 'industry-env']],
  sea: [['東南亞 11 國比較', './southeast-asia.html']],
  jp: [
    ['日本概覽', './japan.html'], ['人口與家庭', './japan-population-detail.html', 'people'], ['經濟細分', './japan-economy-detail.html', 'output'],
    ['財政與利率', './japan-fiscal.html', 'fiscal-finance'], ['生活負擔', './japan-living.html', 'labour-prices'], ['教育與社會', './japan-social-detail.html', 'people'],
    ['行業及企業', './japan-industry.html', 'industry-env'], ['都道府縣', './japan-prefectures.html', 'people']
  ]
};
const moduleCategoryLabels = {
  people: '人口與社會', output: '經濟產出', 'labour-prices': '就業、物價與生活成本',
  'fiscal-finance': '財政、貨幣與金融', trade: '貿易與對外', 'industry-env': '產業、科技與環境'
};
const pageRegion = document.body.dataset.region;
const pageModules = modules[pageRegion];
const topicPaths = {
  people: '<circle cx="8" cy="7" r="3"/><circle cx="16" cy="7" r="3"/><path d="M2 20v-2a6 6 0 0 1 12 0v2M12 20v-2a6 6 0 0 1 10 0v2"/>',
  economy: '<path d="M3 18l6-6 4 3 8-9M16 6h5v5"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
  education: '<path d="M2 9l10-5 10 5-10 5-10-5Zm4 3v5c4 3 8 3 12 0v-5M21 10v7"/>',
  industry: '<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
  technology: '<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 9h6v6H9zM9 1v4M15 1v4M9 19v4M15 19v4M1 9h4M1 15h4M19 9h4M19 15h4"/>',
  society: '<path d="M20 4c-9 0-15 3-15 11a5 5 0 0 0 5 5c8 0 11-7 10-16ZM4 22c3-7 7-11 13-14"/>',
  living: '<path d="M2 11 12 3l10 8M5 10v11h14V10M9 21v-7h6v7"/>',
};
function moduleIcon(name) {
  const kind = /217|經濟體|國家|成員國|都道府縣|各州/.test(name) ? 'globe'
    : /人口|家庭/.test(name) ? 'people'
    : /經濟|比較|匯總|財政|利率|貿易|歐元區/.test(name) ? 'economy'
    : /教育/.test(name) ? 'education'
    : /行業|產業|企業/.test(name) ? 'industry'
    : /科技/.test(name) ? 'technology'
    : /社會|環境/.test(name) ? 'society'
    : /生活|負擔/.test(name) ? 'living' : null;
  if (!kind) return null;
  const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  icon.setAttribute('viewBox', '0 0 24 24');
  icon.setAttribute('aria-hidden', 'true');
  icon.innerHTML = topicPaths[kind];
  return icon;
}

const regionBar = document.querySelector('.global-regions');
const siteHeader = document.querySelector('.global-header');
if (siteHeader) {
  const updateHeaderHeight = () => document.documentElement.style.setProperty('--site-header-height', `${Math.ceil(siteHeader.getBoundingClientRect().height)}px`);
  updateHeaderHeight();
  if ('ResizeObserver' in window) new ResizeObserver(updateHeaderHeight).observe(siteHeader);
  else window.addEventListener('resize', updateHeaderHeight);
  if (location.hash) window.addEventListener('load', () => requestAnimationFrame(() => {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }
    document.getElementById(id)?.scrollIntoView({behavior: 'instant', block: 'start'});
  }), {once: true});
}

function buildBreadcrumbList(crumbs) {
  const nav = document.createElement('nav');
  nav.className = 'level-breadcrumb';
  nav.setAttribute('aria-label', '頁面位置');
  const ol = document.createElement('ol');
  crumbs.forEach(([text, href], index) => {
    const li = document.createElement('li');
    const isLast = index === crumbs.length - 1;
    if (!isLast && href) {
      const a = document.createElement('a');
      a.href = href;
      a.textContent = text;
      li.append(a);
    } else {
      const span = document.createElement('span');
      span.textContent = text;
      if (isLast) span.setAttribute('aria-current', 'page');
      li.append(span);
    }
    ol.append(li);
  });
  nav.append(ol);
  return nav;
}
window.buildSiteBreadcrumb = buildBreadcrumbList;

if (pageModules) {
  const page = location.pathname.split('/').pop() || 'index.html';
  const countryCode = (pageRegion === 'eu' ? /^eu-country-([a-z]{2})\.html$/ : pageRegion === 'sea' ? /^southeast-asia-([a-z]{2})\.html$/ : pageRegion === 'world' ? /^world-economy-([a-z0-9]{3})\.html$/ : /$^/).exec(page)?.[1]?.toUpperCase();
  const countryName = pageRegion === 'eu' ? euCountryNames[countryCode] : pageRegion === 'sea' ? southeastAsiaCountries[countryCode] : pageRegion === 'world' ? document.body.dataset.economyName : null;
  const countryModuleHref = pageRegion === 'eu' ? './eu-members.html' : pageRegion === 'sea' ? './southeast-asia.html' : pageRegion === 'world' ? './index.html#countries' : null;
  const currentRegionObj = regions.find(region => region.id === pageRegion);

  const isMergedWorldPage = pageRegion === 'world' && (page === 'index.html' || page === '');
  function resolveActiveWorldHref() {
    if (!isMergedWorldPage) return null;
    const hash = location.hash;
    const params = new URLSearchParams(location.search);
    if (hash === '#countries' || hash === '#continents' || hash === '#ethnicity-coverage' || (!hash && params.has('continent'))) return './index.html#countries';
    if (hash === '#aggregates') return './index.html#aggregates';
    if (hash === '#comparison' || (!hash && (params.has('indicator') || params.has('category')))) return './index.html#comparison';
    return null;
  }

  const resolvedWorldHref = resolveActiveWorldHref();
  const activeModule = isMergedWorldPage
    ? (resolvedWorldHref ? pageModules.find(([, href]) => href === resolvedWorldHref) : null)
    : (pageModules.find(([, href]) => new URL(href, location.href).pathname.split('/').pop() === page) || (countryName ? pageModules.find(([, href]) => href === countryModuleHref) : null));

  const crumbs = pageRegion === 'world'
    ? [['全球', './index.html#world-economies']]
    : [['全球', './index.html#world-economies'], [currentRegionObj.label, currentRegionObj.href]];
  if (activeModule && activeModule[0] !== currentRegionObj.label) crumbs.push([activeModule[0], activeModule[1]]);
  if (countryName) crumbs.push([countryName, null]);

  const breadcrumb = buildBreadcrumbList(crumbs);
  const nav = document.createElement('nav');
  nav.className = 'hk-module-nav';
  nav.setAttribute('aria-label', `${currentRegionObj.label}主題`);
  /* 地區名已在上方麵包屑出現，導覽盒內不再重複標籤（例如「全球」）。 */
  for (const [name, href, category] of pageModules) {
    const link = document.createElement('a');
    link.href = pageRegion === 'world' && countryCode && href === './world-trade.html'
      ? `./world-trade.html?economy=${countryCode}` : href;
    link.dataset.moduleHref = href;
    if (category && moduleCategoryLabels[category]) {
      link.dataset.category = category;
      link.title = moduleCategoryLabels[category];
      link.setAttribute('aria-label', `${name}（${moduleCategoryLabels[category]}）`);
    }
    link.textContent = name;
    const icon = moduleIcon(name);
    if (icon) link.prepend(icon);
    if (activeModule && href === activeModule[1]) link.setAttribute('aria-current', 'page');
    nav.append(link);
  }
  const subnavWrap = document.createElement('div');
  subnavWrap.className = 'site-subnav-wrap';
  subnavWrap.append(breadcrumb, nav);

  const oldNav = document.querySelector('.hk-module-nav');
  if (oldNav) oldNav.replaceWith(subnavWrap);
  else document.querySelector('.global-header')?.after(subnavWrap);

  if (isMergedWorldPage) {
    const syncWorldModuleCurrent = () => {
      const targetHref = resolveActiveWorldHref();
      nav.querySelectorAll('a[data-module-href]').forEach(a => {
        if (a.dataset.moduleHref === targetHref) a.setAttribute('aria-current', 'page');
        else a.removeAttribute('aria-current');
      });
    };
    window.addEventListener('hashchange', syncWorldModuleCurrent);
    window.addEventListener('world-tab-change', syncWorldModuleCurrent);
  }
}

/* Top bar: overview, global data, and seven geographic continents */
const regionNav = document.querySelector('[data-region-links]');
const currentRegion = document.body.dataset.region;
if (regionNav) {
  const requestedContinent = new URLSearchParams(location.search).get('continent');
  const regionContinent = {hk: 'asia', cn: 'asia', jp: 'asia', sea: 'asia', us: 'north-america', eu: 'europe'}[currentRegion];
  const activeContinent = requestedContinent || regionContinent;
  const overviewLink = regionBar?.querySelector(':scope > a');
  if (overviewLink) {
    overviewLink.textContent = '全球';
    overviewLink.href = './index.html#world-economies';
    if ((currentRegion === 'world' || currentRegion === 'hub') && !activeContinent) overviewLink.setAttribute('aria-current', 'page');
    else overviewLink.removeAttribute('aria-current');
  }
  regionNav.replaceChildren();
  for (const [code, label] of continents) {
    const link = document.createElement('a');
    link.href = `./index.html?continent=${code}#countries`;
    link.textContent = label;
    link.dataset.continent = code;
    if (code === activeContinent && (currentRegion === 'world' || currentRegion === 'hub' || requestedContinent)) link.setAttribute('aria-current', 'page');
    regionNav.append(link);
  }
  if (regionBar) {
    regionBar.setAttribute('aria-label', '全球與七大洲');
    const switchLabel = document.createElement('label');
    switchLabel.className = 'region-switch';
    switchLabel.textContent = '大洲';
    const select = document.createElement('select');
    select.setAttribute('aria-label', '切換全球或大洲');

    if (currentRegion !== 'world' && currentRegion !== 'hub' && !requestedContinent) {
      const placeholder = document.createElement('option');
      placeholder.value = ''; placeholder.textContent = '揀大洲瀏覽目錄'; placeholder.selected = true;
      select.append(placeholder);
    }
    const coreGroup = document.createElement('optgroup');
    coreGroup.label = '全球';
    const coreOption = document.createElement('option');
    coreOption.value = './index.html#world-economies';
    coreOption.textContent = '全球經濟體';
    coreOption.selected = (currentRegion === 'world' || currentRegion === 'hub') && !activeContinent;
    coreGroup.append(coreOption);
    select.append(coreGroup);

    const contGroup = document.createElement('optgroup');
    contGroup.label = '按大洲瀏覽 217 經濟體';
    for (const [code, label] of continents) {
      const option = document.createElement('option');
      option.value = `./index.html?continent=${code}#countries`;
      option.textContent = `${label}經濟體`;
      if (activeContinent === code && (currentRegion === 'world' || currentRegion === 'hub' || requestedContinent)) option.selected = true;
      contGroup.append(option);
    }
    select.append(contGroup);

    select.addEventListener('change', () => { location.href = select.value; });
    window.addEventListener('economy-show-directory', () => {
      select.value = './index.html#world-economies';
      regionNav.querySelectorAll('[data-continent]').forEach(link => link.removeAttribute('aria-current'));
      overviewLink?.removeAttribute('aria-current');
    });
    switchLabel.append(select);
    regionBar.after(switchLabel);
    regionBar.classList.add('has-region-switch');
    if (currentRegion === 'world' && document.body.dataset.economyCode) {
      import('./world/catalog.js?v=20261211-phase3-format').then(({economies}) => {
        const code = document.body.dataset.economyCode;
        const continent = economies.find(item => item.code === code)?.continent;
        if (!continent) return;
        overviewLink?.removeAttribute('aria-current');
        regionNav.querySelector(`[data-continent="${continent}"]`)?.setAttribute('aria-current', 'page');
        select.value = `./index.html?continent=${continent}#countries`;
      }).catch(() => {});
    }
  }
}

/* Chapter directories & Sticky Left Sidebar TOC with ScrollSpy + instant filter */
/* 深頁章節分類與全球頁六大類用同一套名，讀者學一次就通用：
   人口與社會／經濟產出／就業、物價與生活成本／財政、貨幣與金融／
   貿易與對外／產業、科技與環境。
   利率章節入財政、貨幣與金融；科技章節入產業、科技與環境。
   概覽性章節（highlights、major-events、growth-living、opportunity
   同認唔到嘅 id）暫歸經濟產出，屬最接近嘅一類，唔係完全貼合。 */
const chapterCategories = [
  ['people', '人口與社會'],
  ['output', '經濟產出'],
  ['labour-prices', '就業、物價與生活成本'],
  ['fiscal-finance', '財政、貨幣與金融'],
  ['trade', '貿易與對外'],
  ['industry-env', '產業、科技與環境']
];
const worldChapterCategories = {
  highlights: 'output', 'geography-development': 'industry-env', 'major-events': 'output',
  'growth-living': 'output', opportunity: 'output', 'long-term-wealth': 'fiscal-finance',
  population: 'people', ethnicity: 'people', 'migration-partners': 'people', living: 'labour-prices',
  education: 'people', health: 'people', 'culture-development': 'people',
  economy: 'output', prices: 'labour-prices', labour: 'labour-prices',
  fiscal: 'fiscal-finance', 'financial-access': 'fiscal-finance', 'sector-debt': 'fiscal-finance',
  'fast-payments': 'fiscal-finance',
  'industry-profile': 'industry-env', industry: 'industry-env', technology: 'industry-env',
  logistics: 'industry-env', 'trade-value-chain': 'trade', 'enterprise-dynamics': 'industry-env',
  environment: 'industry-env', energy: 'industry-env', resources: 'industry-env', governance: 'people'
};
function categoryForChapter(link) {
  const id = link.hash.slice(1).toLowerCase();
  if (pageRegion === 'world' && document.body.dataset.economyCode && worldChapterCategories[id]) return worldChapterCategories[id];
  if (/trade|export|import/.test(id)) return 'trade';
  if (/rate|fiscal|finance|financial|debt|budget|government|expenditure|wealth|payment/.test(id)) return 'fiscal-finance';
  if (/industry|industries|technology|research|production|business|compan|enterprise|transport|environment|energy|resource|climate|logistics|retail/.test(id)) return 'industry-env';
  if (/price|inflation|labour|unemployment|earnings|wage|income|poverty|housing|rent|consumption|spending|living|livelihood|distribution|benefit|security|welfare|work/.test(id)) return 'labour-prices';
  if (/population|total|age|sex|resident|household|family|vital|health|education|student|school|attainment|teacher|culture|safety|ethnicity|migration/.test(id)) return 'people';
  return 'output';
}

function attachScrollSpy(chapterNav, onCurrentChange) {
  let spyObserver = null;
  let observedIds = new Set();
  const refreshSpy = () => {
    const links = [...chapterNav.querySelectorAll('a[href^="#"]')];
    const targetMap = new Map();
    for (const link of links) {
      const id = link.getAttribute('href').slice(1);
      const target = id ? document.getElementById(id) : null;
      if (target) targetMap.set(target, link);
    }
    const nextIds = new Set([...targetMap.keys()].map(el => el.id));
    if (spyObserver && nextIds.size === observedIds.size && [...nextIds].every(id => observedIds.has(id))) return;
    spyObserver?.disconnect();
    observedIds = nextIds;
    if (!targetMap.size || !('IntersectionObserver' in window)) return;
    spyObserver = new IntersectionObserver(entries => {
      const visible = entries.filter(e => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      if (!visible.length) return;
      const activeLink = targetMap.get(visible[0].target);
      if (!activeLink) return;
      if (activeLink.getAttribute('aria-current') === 'location') return;
      links.forEach(l => l.removeAttribute('aria-current'));
      activeLink.setAttribute('aria-current', 'location');
      onCurrentChange();
    }, {rootMargin: '-18% 0px -68% 0px', threshold: 0});
    for (const target of targetMap.keys()) spyObserver.observe(target);
  };
  return refreshSpy;
}

function mountSideTocLayout(nav) {
  const main = nav.closest('main');
  if (!main || main.querySelector(':scope > .toc-layout')) return;
  const layout = document.createElement('div');
  layout.className = 'toc-layout';
  const rail = document.createElement('aside');
  rail.className = 'toc-rail';
  rail.setAttribute('aria-label', '本頁目錄側欄');
  const content = document.createElement('div');
  content.className = 'toc-content';

  const siblingsAfter = [];
  let node = nav.nextSibling;
  while (node) {
    const next = node.nextSibling;
    siblingsAfter.push(node);
    node = next;
  }
  nav.before(layout);
  rail.append(nav);
  content.append(...siblingsAfter);
  layout.append(rail, content);
  main.classList.add('has-side-toc');
}

for (const chapterNav of document.querySelectorAll('.page-chapters, .us-topics')) {
  if (chapterNav.classList.contains('page-chapters')) {
    const label = chapterNav.querySelector(':scope > span');
    if (label) label.textContent = '本頁章節';
  } else {
    const label = document.createElement('span');
    label.className = 'level-chapter-label';
    label.textContent = '本頁章節';
    chapterNav.prepend(label);
  }
  let directory, summary, summaryTitle, summaryCurrent, tocBody, groups, filterInput, emptyState, flatList;
  const observer = new MutationObserver(adoptLinks);
  const desktopQuery = matchMedia('(min-width: 1080px)');

  function updateSummary() {
    if (!directory) return;
    summaryTitle.textContent = `本頁目錄（${directory.querySelectorAll('a').length} 項）`;
    const current = chapterNav.querySelector('a[aria-current="location"]');
    summaryCurrent.textContent = current ? `目前：${current.textContent.trim()}` : '';
    summaryCurrent.hidden = !current;
  }

  function syncGroups() {
    if (!groups || filterInput.value.trim()) return;
    const currentGroup = chapterNav.querySelector('a[aria-current="location"]')?.closest('.category-grid > details');
    const firstGroup = [...groups.values()].find(({section}) => !section.hidden)?.section;
    for (const {section} of groups.values()) section.open = desktopQuery.matches || section === (currentGroup || firstGroup);
  }

  const updateCurrent = () => {
    chapterNav.querySelectorAll('a[href^="#"]').forEach(link => {
      if (location.hash && link.getAttribute('href') === location.hash) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
    updateSummary();
  };
  updateCurrent();
  window.addEventListener('hashchange', updateCurrent);

  const refreshSpy = attachScrollSpy(chapterNav, updateSummary);
  chapterNav.addEventListener('click', event => {
    if (!desktopQuery.matches && directory && event.target.closest('a[href^="#"]')) directory.open = false;
  });

  function applyTocFilter() {
    if (!filterInput || !groups) return;
    const q = filterInput.value.trim().toLocaleLowerCase();
    let matches = 0;
    for (const {section, list} of groups.values()) {
      let visibleCount = 0;
      for (const li of list.children) {
        const match = !q || li.textContent.toLocaleLowerCase().includes(q);
        li.hidden = !match;
        if (match) visibleCount++;
      }
      section.hidden = visibleCount === 0;
      matches += visibleCount;
      if (q && visibleCount > 0) section.open = true;
    }
    emptyState.hidden = !q || matches > 0;
    if (!q) syncGroups();
  }

  function adoptLinks() {
    const links = [...chapterNav.children].filter(child => child.tagName === 'A');
    if (!directory && !links.length) { refreshSpy(); return; }
    if (!links.length && directory) return;
    observer.disconnect();
    if (!directory) {
      chapterNav.classList.add('category-directory');
      directory = document.createElement('details');
      directory.open = desktopQuery.matches;
      summary = document.createElement('summary');
      const summaryText = document.createElement('span');
      summaryText.className = 'toc-summary-text';
      summaryTitle = document.createElement('span');
      summaryCurrent = document.createElement('span');
      summaryCurrent.className = 'toc-current';
      summaryCurrent.hidden = true;
      summaryText.append(summaryTitle, summaryCurrent);
      summary.append(summaryText);
      tocBody = document.createElement('div');
      tocBody.className = 'toc-body';
      directory.append(summary, tocBody);
      chapterNav.append(directory);
      directory.addEventListener('toggle', () => { if (directory.open) syncGroups(); });
      desktopQuery.addEventListener?.('change', e => { directory.open = e.matches; syncGroups(); });
    }
    const allLinks = [...(flatList?.querySelectorAll('a[href^="#"]') || []), ...links];
    const needsGroups = allLinks.length >= 6 && new Set(allLinks.map(categoryForChapter)).size >= 2;
    if (needsGroups && !groups) {
      filterInput = document.createElement('input');
      filterInput.type = 'search';
      filterInput.className = 'toc-filter-input';
      filterInput.placeholder = '篩選本頁章節…';
      filterInput.setAttribute('aria-label', '篩選本頁章節');
      filterInput.addEventListener('input', applyTocFilter);

      const grid = document.createElement('div');
      grid.className = 'category-grid';
      emptyState = document.createElement('div');
      emptyState.className = 'toc-empty';
      emptyState.hidden = true;
      const emptyMessage = document.createElement('p');
      emptyMessage.setAttribute('role', 'status');
      emptyMessage.textContent = '找不到章節。';
      const clearFilter = document.createElement('button');
      clearFilter.type = 'button';
      clearFilter.textContent = '清除篩選';
      clearFilter.addEventListener('click', () => {
        filterInput.value = '';
        applyTocFilter();
        filterInput.focus();
      });
      emptyState.append(emptyMessage, clearFilter);
      groups = new Map();
      for (const [id, label] of chapterCategories) {
        const section = document.createElement('details');
        section.open = desktopQuery.matches;
        section.hidden = true;
        const heading = document.createElement('summary');
        heading.textContent = label;
        const list = document.createElement('ul');
        section.append(heading, list);
        grid.append(section);
        groups.set(id, {section, list});
      }
      tocBody.append(filterInput, grid, emptyState);
      mountSideTocLayout(chapterNav);
    } else if (!groups && !flatList) {
      flatList = document.createElement('ul');
      flatList.className = 'toc-short-list';
      tocBody.append(flatList);
    }
    if (groups) {
      for (const link of needsGroups && flatList ? allLinks : links) {
        const list = groups.get(categoryForChapter(link)).list;
        const item = document.createElement('li');
        item.append(link);
        list.append(item);
        groups.get(categoryForChapter(link)).section.hidden = false;
        if (link.getAttribute('href') === location.hash) link.setAttribute('aria-current', 'location');
      }
    } else {
      /* 短章節清單（少於 6 項或只有一大類，例如香港人口頁 4 項全屬
         人口與社會）唔開分組摺疊同側欄，但仍按六大類加標題分段，
         讀者喺每頁都見到同一套分類名。目錄內按大類次序排，
         同類保持原有次序；連結同目的地不變。 */
      flatList.replaceChildren();
      const categoryOrder = new Map(chapterCategories.map(([id], index) => [id, index]));
      const ordered = [...allLinks].sort((a, b) =>
        categoryOrder.get(categoryForChapter(a)) - categoryOrder.get(categoryForChapter(b)));
      let currentCategory = null;
      for (const link of ordered) {
        const category = categoryForChapter(link);
        if (category !== currentCategory) {
          currentCategory = category;
          const heading = document.createElement('li');
          heading.className = 'toc-category-heading';
          heading.textContent = chapterCategories.find(([id]) => id === category)[1];
          flatList.append(heading);
        }
        const item = document.createElement('li');
        item.append(link);
        flatList.append(item);
        if (link.getAttribute('href') === location.hash) link.setAttribute('aria-current', 'location');
      }
    }
    if (groups && flatList) { flatList.remove(); flatList = null; }
    applyTocFilter();
    updateSummary();
    syncGroups();
    refreshSpy();
    observer.observe(chapterNav, {childList: true});
  }
  observer.observe(chapterNav, {childList: true});
  adoptLinks();
}

/* Homepage World Map SVG loader */
const worldMap = document.querySelector('.landing-page [data-world-map]');
if (worldMap) {
  Promise.all([
    fetch('./world-map.svg?v=20261127').then(response => {
      if (!response.ok) throw new Error('Map unavailable');
      return response.text();
    }),
    import('./world/catalog.js?v=20261211-phase3-format')
  ])
    .then(([text, {economies, economyName}]) => {
      const svg = new DOMParser().parseFromString(text, 'image/svg+xml').documentElement;
      if (svg.localName !== 'svg') throw new Error('Invalid map');
      const svgNs = 'http://www.w3.org/2000/svg';
      const mapContent = document.createElement('div');
      mapContent.className = 'world-map-content';
      const byCode = new Map(economies.map(item => [item.code, item]));
      const mapCodeAliases = {PSE: 'PSX', SSD: 'SDS'};
      for (const shape of svg.querySelectorAll('[data-map-code]')) {
        const code = mapCodeAliases[shape.dataset.mapCode] || shape.dataset.mapCode;
        if (!byCode.has(code)) continue;
        const button = document.createElementNS(svgNs, 'g');
        button.setAttribute('role', 'button');
        button.setAttribute('aria-label', `選取${economyName(code)}，查看世界銀行數據摘要`);
        button.setAttribute('tabindex', '-1');
        button.dataset.mapEconomy = code;
        button.classList.add('world-economy-region');
        const title = document.createElementNS(svgNs, 'title');
        title.textContent = economyName(code);
        shape.removeAttribute('aria-hidden');
        shape.before(button);
        button.append(title, shape);
      }
      const setCallout = (marker, name, offset) => {
        marker.style.setProperty(`--${name}-callout-x`, `${offset.x}px`);
        marker.style.setProperty(`--${name}-callout-y`, `${offset.y}px`);
        marker.style.setProperty(`--${name}-leader-length`, `${Math.hypot(offset.x, offset.y)}px`);
        marker.style.setProperty(`--${name}-leader-angle`, `${Math.atan2(offset.y, offset.x)}rad`);
      };
      for (const region of regions) {
        if (!region.map) continue;
        let hasShape = false;
        if (region.map.shape) {
          const shape = [...svg.querySelectorAll('[data-map-code]')].find(path => path.dataset.mapCode === region.map.shape);
          if (shape) {
            hasShape = true;
            const button = shape.closest('[data-map-economy]') || document.createElementNS(svgNs, 'g');
            button.setAttribute('role', 'button');
            button.setAttribute('aria-label', `選取${region.label}，查看摘要`);
            button.setAttribute('tabindex', '-1');
            button.dataset.mapRegion = region.id;
            button.classList.add('world-region');
            shape.removeAttribute('aria-hidden');
            if (!shape.closest('[data-map-economy]')) {
              shape.before(button);
              button.append(shape);
            }
          }
        }
        if (hasShape) continue;
        const marker = document.createElement('button');
        marker.type = 'button';
        marker.className = 'world-marker';
        marker.style.left = `${(region.map.longitude + 180) / 360 * 100}%`;
        marker.style.top = `${(90 - region.map.latitude) / 180 * 100}%`;
        setCallout(marker, 'desktop', region.map.labelOffset || {x: 14, y: -38});
        setCallout(marker, 'narrow', region.map.narrowLabelOffset || region.map.labelOffset || {x: 10, y: -30});
        const dot = document.createElement('span');
        dot.className = 'world-marker-dot';
        dot.setAttribute('aria-hidden', 'true');
        const label = document.createElement('span');
        label.className = 'world-marker-label';
        label.textContent = region.label;
        label.setAttribute('aria-hidden', 'true');
        marker.append(dot, label);
        marker.setAttribute('aria-label', `選取${region.label}，查看摘要`);
        marker.dataset.mapRegion = region.id;
        mapContent.append(marker);
      }
      mapContent.prepend(document.importNode(svg, true));
      const highlights = document.querySelector('[data-map-highlights]');
      if (highlights) {
        highlights.replaceChildren();
        for (const region of regions) {
          if (!region.map) continue;
          const item = document.createElement('button');
          item.type = 'button';
          item.className = 'map-highlight';
          item.dataset.mapRegion = region.id;
          item.setAttribute('aria-label', `選取${region.label}，查看摘要`);
          const name = document.createElement('span');
          name.className = 'map-highlight-name';
          name.textContent = region.label;
          const value = document.createElement('span');
          value.className = 'map-highlight-value';
          value.dataset.mapHighlightValue = '';
          value.textContent = '載入中…';
          item.append(name, value);
          /* 點擊由 landing.js 喺 [data-map-highlights] 容器委派處理，
             直接 selectRegion；唔好代理 click 地圖 SVG <g>（無 click()）。 */
          highlights.append(item);
        }
      }
      worldMap.append(mapContent);
      worldMap.hidden = false;
      const mapStatus = document.querySelector('[data-map-status]');
      if (mapStatus) mapStatus.hidden = true;
      worldMap.dispatchEvent(new Event('map-ready'));
    })
    .catch(() => {
      const mapStatus = document.querySelector('[data-map-status]');
      if (mapStatus) mapStatus.textContent = '地圖暫時未能載入，仍可搜尋經濟體查看摘要。';
    });
}

/* Global Command-Palette Search (217 Economies + 162 Indicators + 200+ Regional Topics) */
const dialog = document.querySelector('#site-search');
const openButton = document.querySelector('[data-open-search]');
if (dialog && openButton && typeof dialog.showModal === 'function') {
  const input = dialog.querySelector('input');
  const results = dialog.querySelector('[data-search-results]');
  const status = dialog.querySelector('[data-search-status]');
  input.placeholder = '輸入國家、地區或指標，如：印度、香港通脹、人均 GDP、日本工資…';

  const scopes = [
    ['all', '全部'],
    ['economy', '經濟體 (217)'],
    ['topic', '專區與主題'],
    ['indicator', '全球指標']
  ];
  let activeScope = 'all';
  let catalogLoaded = false;
  let catalogLoading = false;
  let highlightedIndex = -1;

  const scopeBar = document.createElement('div');
  scopeBar.className = 'search-scopes';
  scopeBar.setAttribute('role', 'tablist');
  scopeBar.setAttribute('aria-label', '搜尋範圍');
  for (const [id, label] of scopes) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'search-scope-btn';
    btn.dataset.searchScope = id;
    btn.setAttribute('role', 'tab');
    btn.setAttribute('aria-selected', String(id === activeScope));
    btn.textContent = label;
    btn.addEventListener('click', () => {
      activeScope = id;
      scopeBar.querySelectorAll('button').forEach(b => b.setAttribute('aria-selected', String(b.dataset.searchScope === id)));
      renderResults();
      input.focus();
    });
    scopeBar.append(btn);
  }
  input.after(scopeBar);

  const topicEntries = regions.flatMap(region => [
    {label: region.label, href: region.href, terms: `${region.english} ${region.summary}`, context: '深度專區', badge: '專區', kind: 'topic', priority: 2},
    ...region.topics.map(([label, href, terms]) => ({label, href, terms: `${region.english} ${terms}`, context: region.label, badge: '', kind: 'topic', priority: 1}))
  ]);
  let economyEntries = [];
  let indicatorEntries = [];

  const localDetailCodes = new Set([
    'HKG', 'CHN', 'USA', 'JPN', 'BRN', 'KHM', 'IDN', 'LAO', 'MYS', 'MMR', 'PHL', 'SGP', 'THA', 'TLS', 'VNM',
    'AUT', 'BEL', 'BGR', 'HRV', 'CYP', 'CZE', 'DNK', 'EST', 'FIN', 'FRA', 'DEU', 'GRC', 'HUN', 'IRL', 'ITA',
    'LVA', 'LTU', 'LUX', 'MLT', 'NLD', 'POL', 'PRT', 'ROU', 'SVK', 'SVN', 'ESP', 'SWE'
  ]);

  async function ensureCatalogLoaded() {
    if (catalogLoaded || catalogLoading) return;
    catalogLoading = true;
    try {
      const {worldEconomyCatalog} = await import('./world-economies-catalog.js?v=20261211-phase3-format');
      const displayNames = typeof Intl.DisplayNames === 'function' ? new Intl.DisplayNames(['zh-Hant'], {type: 'region'}) : null;
      economyEntries = worldEconomyCatalog.economies.map(country => {
        let zhName = country.name;
        if (country.code === 'HKG') zhName = '香港';
        else if (country.code === 'CHI') zhName = '海峽群島';
        else if (displayNames) {
          try {
            const localized = displayNames.of(country.iso2);
            if (localized && localized.toUpperCase() !== country.iso2) zhName = localized;
          } catch {}
        }
        const cont = continentLabels[country.continent] || '';
        return {
          label: zhName,
          href: `./world-economy-${country.code.toLowerCase()}.html`,
          terms: `${country.name} ${country.code} ${country.iso2} ${cont} ${country.incomeName || ''}`,
          context: `${cont} · 全球可比頁`,
          badge: localDetailCodes.has(country.code) ? '含深度專頁' : '',
          kind: 'economy',
          priority: 3
        };
      });
      indicatorEntries = worldEconomyCatalog.indicators
        .filter(item => item.comparable !== false)
        .map(item => ({
          label: item.label,
          href: `./index.html?indicator=${encodeURIComponent(item.id)}#comparison`,
          terms: `${item.id} ${item.unit || ''} ${item.topic || ''} 全球 指標 比較 排行`,
          context: `全球指標 · ${item.unit || ''}`,
          badge: '排行地圖',
          kind: 'indicator',
          priority: 2
        }));
      catalogLoaded = true;
      const ecoTab = scopeBar.querySelector('[data-search-scope="economy"]');
      const indTab = scopeBar.querySelector('[data-search-scope="indicator"]');
      if (ecoTab) ecoTab.textContent = `經濟體 (${economyEntries.length})`;
      if (indTab) indTab.textContent = `全球指標 (${indicatorEntries.length})`;
      if (dialog.open) renderResults();
    } catch (error) {
      console.error('Search catalog load failed:', error);
    } finally {
      catalogLoading = false;
    }
  }

  function renderResults() {
    const raw = input.value.trim();
    const words = raw.toLocaleLowerCase().split(/\s+/).filter(Boolean);
    highlightedIndex = -1;
    results.replaceChildren();

    if (!words.length) {
      status.textContent = catalogLoaded
        ? `輸入關鍵字搜尋 ${economyEntries.length} 個經濟體、${indicatorEntries.length} 項全球指標及專區主題`
        : '輸入關鍵字搜尋國家、地區或統計指標';
      return;
    }

    const pool = activeScope === 'economy' ? economyEntries
      : activeScope === 'topic' ? topicEntries
      : activeScope === 'indicator' ? indicatorEntries
      : [...economyEntries, ...indicatorEntries, ...topicEntries];

    const seenDestinations = new Set();
    const matches = pool
      .map(entry => {
        const title = entry.label.toLocaleLowerCase();
        const hay = `${entry.context}${entry.label} ${entry.label} ${entry.terms}`.toLocaleLowerCase();
        if (!words.every(w => hay.includes(w))) return null;
        let score = entry.priority || 1;
        if (words.length && title === words.join(' ')) score += 20;
        else if (words.length && title.startsWith(words[0])) score += 10;
        else if (words.length && words.every(w => title.includes(w))) score += 5;
        return {entry, score};
      })
      .filter(Boolean)
      .sort((a, b) => b.score - a.score)
      .map(x => x.entry)
      .filter(entry => {
        const destination = new URL(entry.href, location.href).href;
        if (seenDestinations.has(destination)) return false;
        seenDestinations.add(destination);
        return true;
      });

    const shown = matches.slice(0, 48);
    for (const entry of shown) appendResultItem(entry);
    if (!matches.length) {
      status.textContent = catalogLoading ? '正在載入 217 個經濟體與全球指標索引…' : '找不到符合的國家、地區或指標，可嘗試縮短關鍵字或切換上方分類。';
    } else {
      status.textContent = matches.length > shown.length
        ? `找到 ${matches.length} 個結果（顯示最相關前 ${shown.length} 項）`
        : `${matches.length} 個結果`;
    }
  }

  function appendResultItem(entry) {
    const item = document.createElement('li');
    const link = document.createElement('a');
    link.href = entry.href;
    const left = document.createElement('span');
    left.className = 'search-item-main';
    const name = document.createElement('strong');
    name.textContent = entry.label;
    left.append(name);
    if (entry.badge) {
      const badge = document.createElement('em');
      badge.className = 'search-badge';
      badge.textContent = entry.badge;
      left.append(badge);
    }
    const context = document.createElement('span');
    context.className = 'search-item-context';
    context.textContent = entry.context;
    link.append(left, context);
    item.append(link);
    results.append(item);
  }

  function moveHighlight(delta) {
    const links = [...results.querySelectorAll('a')];
    if (!links.length) return;
    highlightedIndex = (highlightedIndex + delta + links.length) % links.length;
    links.forEach((a, idx) => a.classList.toggle('is-active', idx === highlightedIndex));
    links[highlightedIndex].scrollIntoView({block: 'nearest'});
  }

  input.addEventListener('input', renderResults);
  input.addEventListener('keydown', event => {
    if (event.key === 'ArrowDown') { event.preventDefault(); moveHighlight(1); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); moveHighlight(-1); }
    else if (event.key === 'Escape') { event.preventDefault(); dialog.close(); }
    else if (event.key === 'Enter') {
      const active = results.querySelector('a.is-active') || results.querySelector('a');
      if (active) {
        event.preventDefault();
        dialog.close();
        location.href = active.href;
      }
    }
  });
  results.addEventListener('click', event => {
    if (event.target.closest('a')) dialog.close();
  });
  dialog.addEventListener('click', event => {
    if (event.target === dialog) dialog.close();
  });

  const openSearch = (presetQuery = '', scope = 'all') => {
    activeScope = scopes.some(([id]) => id === scope) ? scope : 'all';
    scopeBar.querySelectorAll('button').forEach(b => b.setAttribute('aria-selected', String(b.dataset.searchScope === activeScope)));
    input.value = typeof presetQuery === 'string' ? presetQuery : '';
    ensureCatalogLoaded();
    renderResults();
    if (!dialog.open) dialog.showModal();
    input.focus();
  };
  window.openSiteSearch = openSearch;

  openButton.addEventListener('click', () => openSearch('', 'all'));
  openButton.setAttribute('aria-keyshortcuts', 'Control+K Meta+K');
  const labelSpan = openButton.querySelector('.search-label');
  if (labelSpan) labelSpan.textContent = '國家、指標或主題';
  const shortcut = document.createElement('kbd');
  shortcut.className = 'search-shortcut';
  shortcut.setAttribute('aria-hidden', 'true');
  shortcut.textContent = 'Ctrl K';
  openButton.append(shortcut);

  document.addEventListener('keydown', event => {
    if (!(event.ctrlKey || event.metaKey) || event.altKey || event.key.toLowerCase() !== 'k') return;
    event.preventDefault();
    if (dialog.open) input.focus();
    else openSearch('', 'all');
  });
  openButton.hidden = false;
}

if (openButton && !dialog) {
  const focusPageSearch = () => {
    const pageSearch = document.querySelector('#economy-preview-search');
    if (!pageSearch) return;
    const panel = pageSearch.closest('section[hidden]');
    if (panel) {
      const tab = document.querySelector(`a[data-module-href="./index.html#${panel.id}"]`);
      if (tab) tab.click();
      setTimeout(() => {
        panel.hidden = false;
        pageSearch.focus();
        pageSearch.scrollIntoView({block: 'nearest'});
      }, 50);
      return;
    }
    pageSearch.focus();
    pageSearch.scrollIntoView({block: 'nearest'});
  };
  openButton.addEventListener('click', focusPageSearch);
  openButton.setAttribute('aria-keyshortcuts', 'Control+K Meta+K');
  const shortcut = document.createElement('kbd');
  shortcut.className = 'search-shortcut';
  shortcut.setAttribute('aria-hidden', 'true');
  shortcut.textContent = 'Ctrl K';
  openButton.append(shortcut);
  document.addEventListener('keydown', event => {
    if (!(event.ctrlKey || event.metaKey) || event.altKey || event.key.toLowerCase() !== 'k') return;
    event.preventDefault();
    focusPageSearch();
  });
  openButton.hidden = false;
}

const scrollHintSelector = '.hk-module-nav, .page-chapters:not(.category-directory), .chart-scroll, .table-scroll, .society-table-wrap';
const hinted = new WeakSet();
const scrollResizeObserver = 'ResizeObserver' in window ? new ResizeObserver(entries => entries.forEach(({target}) => updateScrollHint(target))) : null;
function updateScrollHint(element) {
  element.classList.toggle('has-scroll-right', element.scrollWidth - element.clientWidth - element.scrollLeft > 4);
}
function registerScrollHints() {
  document.querySelectorAll(scrollHintSelector).forEach(element => {
    if (hinted.has(element)) return;
    hinted.add(element);
    element.addEventListener('scroll', () => updateScrollHint(element), {passive: true});
    scrollResizeObserver?.observe(element);
    updateScrollHint(element);
  });
}
registerScrollHints();
let scrollHintFrame = 0;
new MutationObserver(() => {
  if (scrollHintFrame) return;
  scrollHintFrame = requestAnimationFrame(() => { scrollHintFrame = 0; registerScrollHints(); });
}).observe(document.body, {childList: true, subtree: true});

if (['hk', 'us', 'cn', 'jp', 'eu', 'sea'].includes(document.body.dataset.region)) import('./metric-overview.js?v=20261211-phase3-format');
