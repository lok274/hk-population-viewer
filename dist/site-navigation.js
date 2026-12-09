const euCountryNames = {
  AT: '奧地利', BE: '比利時', BG: '保加利亞', HR: '克羅地亞', CY: '塞浦路斯', CZ: '捷克', DK: '丹麥',
  EE: '愛沙尼亞', FI: '芬蘭', FR: '法國', DE: '德國', EL: '希臘', HU: '匈牙利', IE: '愛爾蘭', IT: '意大利',
  LV: '拉脫維亞', LT: '立陶宛', LU: '盧森堡', MT: '馬耳他', NL: '荷蘭', PL: '波蘭', PT: '葡萄牙',
  RO: '羅馬尼亞', SK: '斯洛伐克', SI: '斯洛文尼亞', ES: '西班牙', SE: '瑞典'
};
const southeastAsiaCountries = {
  BN: '汶萊', KH: '柬埔寨', ID: '印尼', LA: '老撾', MY: '馬來西亞', MM: '緬甸',
  PH: '菲律賓', SG: '新加坡', TH: '泰國', TL: '東帝汶', VN: '越南'
};
const regions = [
  {
    id: 'world', label: '全球', english: 'World', summary: '世界與七大洲經濟體人口、經濟及社會指標', href: './world-economies.html',
    topics: [
      ['七大洲經濟體目錄', './world-economies.html#countries', '全球 世界 七大洲 大洲 continents economies'],
      ['全球同年比較', './world-economies.html#comparison', '國家 比較 指標 年份'],
      ['國際貿易與 FTA', './world-trade.html', '全球 國際貿易 出口 進口 貿易夥伴 FTA 自由貿易協定 WTO WITS'],
      ['產業專題', './world-industry-studies.html', '全球 產業 供應鏈 五年走勢 企業 半導體 汽車 民航 能源 生物醫藥 交易所'],
      ['世界銀行官方匯總', './world-economies.html#aggregates', '世界 區域 收入組別 匯總']
    ]
  },
  {
    id: 'hk', label: '香港', english: 'Hong Kong', summary: '人口、經濟、教育、行業及科技', href: './hk-population.html#total',
    map: {longitude: 114.17, latitude: 22.32, labelOffset: {x: 16, y: 12}, narrowLabelOffset: {x: 8, y: 15}},
    topics: [
      ['生活負擔', './hk-living.html', '收入 住屋 居住 開支 負擔'],
      ['住戶收入', './hk-living.html#income', '收入 中位數 房屋'],
      ['收入分布', './hk-living.html#distribution', '收入分布 家庭住戶'],
      ['歷史租金與收入', './hk-living.html#rent-burden', '住房 住屋 租金 收入 比率 負擔'],
      ['資助房屋輪候', './hk-living.html#housing-access', '公屋輪候 公屋 租住 輪候 房屋'],
      ['歷史貧窮線', './hk-living.html#poverty', '貧窮 收入 歷史'],
      ['工作時數與教育', './hk-living.html#work', '工作 工時 教育 勞動'],
      ['住屋開支', './hk-living.html#housing', '住屋 居住 開支'],
      ['公共衛生', './hk-society.html#health', '醫療 健康 壽命'],
      ['醫護人員與輪候', './hk-society.html#health', '醫生 護士 醫護 輪候'],
      ['交通與基建', './hk-society.html#transport', '交通 運輸 基建'],
      ['公共安全', './hk-society.html#safety', '罪案 安全'],
      ['政府與公共服務', './hk-society.html#government', '財政 公共開支'],
      ['綜援及公共福利金', './hk-society.html#government', '社會保障 綜援 福利 高齡 傷殘'],
      ['文化與休閒', './hk-society.html#culture', '圖書館 博物館 文化'],
      ['環境、能源與人口家庭', './hk-society.html', '環境 氣候 能源 住戶 家庭'],
      ['環境與氣候', './hk-society.html#environment', '污染 氣溫 排放'],
      ['能源', './hk-society.html#energy', '用電 電力'],
      ['人口與家庭', './hk-society.html#population', '住戶 家庭'],
      ['人口結構', './hk-population.html#total', '人口 總人口 population'],
      ['年齡分布', './hk-population.html#age', '年齡'],
      ['性別分布', './hk-population.html#sex', '性別'],
      ['居民類別', './hk-population.html#residents', '常住 流動'],
      ['香港經濟', './hk-economy.html', '經濟'],
      ['本地生產總值', './hk-economy.html#economy', 'GDP 經濟產出'],
      ['通脹', './hk-economy.html#inflation', '物價 CPI'],
      ['失業率', './hk-economy.html#unemployment', '勞工 就業'],
      ['就業收入', './hk-economy.html#earnings', '工資 薪酬'],
      ['商品貿易', './hk-economy.html#trade', '進口 出口'],
      ['教育概覽', './education.html', '教育 學校 學生'],
      ['學生人數', './education.html#students', '教育 學生'],
      ['學校數目', './education.html#schools', '教育 學校'],
      ['教育程度', './education.html#attainment', '教育'],
      ['師生比例', './education.html#teacher-ratios', '教育 教師 學生'],
      ['政府教育開支', './education.html#expenditure', '教育 預算'],
      ['行業概覽', './industry.html', '行業 產業'],
      ['科技發展', './technology.html', '科技 技術']
    ]
  },
  {
    id: 'cn', label: '中國內地', english: 'Mainland China', summary: '人口、經濟、行業及社會數據', href: './china.html',
    map: {longitude: 101, latitude: 39, shape: 'CHN', labelOffset: {x: -110, y: -43}, narrowLabelOffset: {x: -83, y: -31}},
    topics: [
      ['生活負擔', './china-living.html', '收入 住屋 居住 消費 負擔'],
      ['住戶收入', './china-living.html#income', '收入 五等份'],
      ['收入來源與城鄉收入', './china-living.html#income-sources', '收入 工資 經營 城鄉'],
      ['居民消費構成', './china-living.html#consumption', '消費 開支 城鄉'],
      ['居住消費', './china-living.html#housing', '居住 消費 開支'],
      ['中國內地概覽', './china.html', '中國 內地 大陸 人口 經濟 社會'],
      ['中國行業總覽', './china-industry.html', '中國 行業 產業 製造 農業 工資 企業'],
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
    id: 'us', label: '美國', english: 'United States', summary: '全國經濟、行業、各州及社會數據', href: './us-economy.html',
    map: {longitude: -98.58, latitude: 39.83, shape: 'USA', labelOffset: {x: -36, y: -39}, narrowLabelOffset: {x: -26, y: -31}},
    topics: [
      ['生活負擔', './us-living.html', '收入 貧窮 住屋 租金 負擔'],
      ['住戶收入', './us-living.html#income', '收入 中位數'],
      ['收入差距', './us-living.html#inequality', '基尼 收入 不平等'],
      ['貧窮', './us-living.html#poverty', '貧窮 貧困'],
      ['社會保障與食物補助', './us-living.html#benefits', '社保 SSI SNAP 福利'],
      ['住屋負擔', './us-living.html#housing', '住屋 租金 收入 開支'],
      ['醫療保險保障', './us-living.html#health', '健康 醫療 保險'],
      ['教育與工作', './us-living.html#work', '教育 失業 全職'],
      ['網絡與通勤', './us-living.html#infrastructure', '網絡 寬頻 通勤 交通'],
      ['公共衛生', './us-society.html#health', '醫療 健康 壽命'],
      ['交通與基建', './us-society.html#transport', '交通 運輸 基建'],
      ['公共安全', './us-society.html#safety', '罪案 安全'],
      ['政府與公共服務', './us-society.html#government', '財政 公共開支'],
      ['文化與休閒', './us-society.html#culture', '圖書館 博物館 文化'],
      ['環境、能源與人口家庭', './us-society.html', '環境 氣候 能源 人口 住戶 家庭'],
      ['環境與氣候', './us-society.html#environment', '污染 氣溫 排放'],
      ['能源', './us-society.html#energy', '發電 電力'],
      ['人口與家庭', './us-population.html', '人口 年齡 性別 住戶 家庭'],
      ['美國教育', './us-education-technology.html#education', '學校 學生 教師 教育程度'],
      ['美國科技', './us-education-technology.html#technology', '研發 科學 技術 AI'],
      ['美國經濟', './us-economy.html', '經濟'],
      ['美國各州經濟', './us-states.html', '州份 州 GDP 失業 價格 住宅 比較'],
      ['美國行業發展', './us-industry.html', '行業 產業 製造 農業 金融 企業'],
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
    id: 'jp', label: '日本', english: 'Japan', summary: '人口、經濟、行業及都道府縣資料', href: './japan.html',
    map: {longitude: 138, latitude: 36, shape: 'JPN', labelOffset: {x: 16, y: -42}, narrowLabelOffset: {x: -45, y: -30}},
    topics: [
      ['日本概覽', './japan.html', '日本 全國 人口 經濟 社會 Japan'],
      ['日本人口', './japan.html#population', '人口 年齡 性別'],
      ['日本人口及家庭', './japan-population-detail.html', '人口 家庭 出生 死亡 婚姻'],
      ['日本年齡結構', './japan-population-detail.html#age', '年齡 長者 兒童'],
      ['日本出生及死亡', './japan-population-detail.html#vital', '出生 死亡 自然增減'],
      ['日本婚姻', './japan-population-detail.html#family', '婚姻 離婚 初婚'],
      ['日本住戶', './japan-population-detail.html#households', '家庭 獨居 住戶'],
      ['日本經濟', './japan.html#economy', 'GDP 物價 就業 失業'],
      ['日本民生', './japan.html#living', '收入 消費 住屋'],
      ['日本生活負擔', './japan-living.html', '住戶 收入 消費 住屋'],
      ['日本住戶收入', './japan-living.html#income', '家計 可支配收入'],
      ['日本生活支出', './japan-living.html#spending', '生活 消費 住屋 支出'],
      ['日本住屋', './japan-living.html#housing', '住宅 自置 租住 面積'],
      ['日本收入分配', './japan-living.html#distribution', '堅尼 不平等'],
      ['日本財政及利率', './japan-fiscal.html', '日本銀行 政策利率 國債 財政'],
      ['日本利率', './japan-fiscal.html#rates', '日本銀行 政策 市場 利率'],
      ['日本政府預算', './japan-fiscal.html#budget', '收入 支出 預算 決算'],
      ['日本政府債務', './japan-fiscal.html#debt', '國債 借款 政府擔保'],
      ['日本經濟細分', './japan-economy-detail.html', '物價 工資 零售 增長 消費'],
      ['日本物價分項', './japan-economy-detail.html#prices', '食品 住房 交通 通脹'],
      ['日本工資', './japan-economy-detail.html#wages', '薪酬 購買力'],
      ['日本零售', './japan-economy-detail.html#retail', '零售 銷售'],
      ['日本工業生產', './japan-economy-detail.html#production', '工業 製造 生產 指數'],
      ['日本 GDP 組成', './japan-economy-detail.html#output', '需求 淨出口 貢獻'],
      ['日本教育與社會細分', './japan-social-detail.html', '教育 科技 健康 學校 研究 護士'],
      ['日本教育細分', './japan-social-detail.html#education', '學校 學生 教師'],
      ['日本研究與科技細分', './japan-social-detail.html#technology', '研發 研究 開支'],
      ['日本醫療細分', './japan-social-detail.html#health', '醫療 護士'],
      ['日本社會保障', './japan-social-detail.html#security', '生活保護 福利 保障'],
      ['日本教育', './japan.html#education', '學校 學生'],
      ['日本健康', './japan.html#health', '醫療 衛生'],
      ['日本環境', './japan.html#environment', '氣候 能源'],
      ['日本科技', './japan.html#technology', '研發 技術'],
      ['日本文化', './japan.html#culture', '文化 出行'],
      ['日本安全', './japan.html#safety', '公共安全'],
      ['日本都道府縣', './japan-prefectures.html', '縣 都 道 府 人口 比較'],
      ['日本地區比較', './japan-prefectures.html#prefecture-comparison', '縣 都 道 府 比較'],
      ['日本行業', './japan-industry.html', '產業 就業 企業'],
      ['日本行業工資', './japan-industry.html#wages', '行業 工資 薪酬'],
      ['日本企業', './japan-industry.html#companies', '豐田 Sony NTT']
    ]
  },
  {
    id: 'sea', label: '東南亞', english: 'Southeast Asia', summary: '11 國人口、經濟、行業及社會數據', href: './southeast-asia.html',
    map: {longitude: 105, latitude: 6, labelOffset: {x: -112, y: 17}, narrowLabelOffset: {x: -94, y: 24}},
    topics: [
      ['東南亞各國比較', './southeast-asia.html#comparison', '東盟 ASEAN Southeast Asia 11 國 比較'],
      ...Object.entries(southeastAsiaCountries).map(([code, name]) => [`${name}數據`, `./southeast-asia-${code.toLowerCase()}.html`, `${name} 東南亞 ASEAN ${code} 人口 經濟 民生 教育 行業 科技 健康 環境 能源`])
    ]
  },
  {
    id: 'eu', label: '歐盟', english: 'European Union', summary: '歐盟 27 國人口及經濟數據', href: './eu.html',
    map: {longitude: 12, latitude: 52, labelOffset: {x: -25, y: -43}, narrowLabelOffset: {x: -42, y: 24}},
    topics: [['歐盟概覽', './eu.html', '歐洲 聯盟 Europe EU'], ['歐盟人口', './eu.html#population', '人口 年齡 性別'], ['歐盟經濟', './eu.html#output', 'GDP 增長'], ['歐盟物價', './eu.html#prices', '通脹 HICP'], ['歐盟就業', './eu.html#labour', '就業 失業 工資'], ['歐盟民生', './eu.html#living', '消費 住房'], ['歐盟貿易', './eu.html#trade', '出口 進口'], ['歐盟財政', './eu.html#fiscal', '財政 政府 債務'], ['歐元區政策利率', './eu.html#rates', 'ECB 歐洲央行'],
      ['歐盟生活負擔', './eu-society.html#living', '收入 貧窮 住房'], ['歐盟教育', './eu-society.html#education', '教育 大學 學生'], ['歐盟健康', './eu-society.html#health', '醫療 壽命'], ['歐盟社會保障', './eu-society.html#security', '福利'], ['歐盟環境', './eu-society.html#environment', '排放 氣候'], ['歐盟能源', './eu-society.html#energy', '電力 再生能源'], ['歐盟科技', './eu-society.html#technology', '研發 數碼'], ['歐盟交通', './eu-society.html#transport', '航空'], ['歐盟安全', './eu-society.html#safety', '道路'], ['歐盟文化', './eu-society.html#culture', '文化就業'], ['歐盟行業', './eu-industry.html#industries', '增加值 就業 工資'], ['歐盟企業', './eu-industry.html#companies', 'ASML SAP Airbus'], ['歐盟成員國走勢', './eu-members.html#member-trends', '國家 趨勢'], ['歐盟成員國比較', './eu-members.html#member-comparison', '27國 國家 比較'], ['歐元區概覽', './euro-area.html', '歐元 Euro area EA21'],
      ...Object.entries(euCountryNames).map(([code, name]) => [`${name}數據`, `./eu-country-${code.toLowerCase()}.html`, `${name} 歐盟 成員國 ${code}`])]
  }
];

window.siteRegions = regions;
const continents = [
  ['africa', '非洲'], ['asia', '亞洲'], ['europe', '歐洲'],
  ['north-america', '北美洲'], ['south-america', '南美洲'],
  ['oceania', '大洋洲'], ['antarctica', '南極洲']
];
const continentByRegion = {hk: 'asia', cn: 'asia', us: 'north-america', jp: 'asia', sea: 'asia', eu: 'europe'};
const modules = {
  world: [['經濟體目錄', './world-economies.html#countries'], ['同年比較', './world-economies.html#comparison'], ['國際貿易', './world-trade.html'], ['官方匯總', './world-economies.html#aggregates'], ['產業專題', './world-industry-studies.html']],
  hk: [
    ['人口結構', './hk-population.html#total'], ['經濟', './hk-economy.html'],
    ['教育', './education.html'], ['行業', './industry.html'], ['科技', './technology.html'],
    ['社會與環境', './hk-society.html'], ['生活負擔', './hk-living.html']
  ],
  us: [
    ['人口與家庭', './us-population.html'], ['全國經濟', './us-economy.html'], ['各州經濟', './us-states.html'], ['行業發展', './us-industry.html'],
    ['教育與科技', './us-education-technology.html'],
    ['社會與環境', './us-society.html'], ['生活負擔', './us-living.html']
  ],
  cn: [['中國概覽', './china.html'], ['行業總覽', './china-industry.html'], ['生活負擔', './china-living.html']],
  eu: [['歐盟概覽', './eu.html'], ['歐元區', './euro-area.html'], ['社會與環境', './eu-society.html'], ['行業及企業', './eu-industry.html'], ['成員國比較', './eu-members.html']],
  sea: [['東南亞各國比較', './southeast-asia.html']],
  jp: [['日本概覽', './japan.html'], ['人口與家庭', './japan-population-detail.html'], ['經濟細分', './japan-economy-detail.html'], ['財政與利率', './japan-fiscal.html'], ['生活負擔', './japan-living.html'], ['教育與社會', './japan-social-detail.html'], ['行業及企業', './japan-industry.html'], ['都道府縣', './japan-prefectures.html']]
};
const pageRegion = document.body.dataset.region;
const pageModules = modules[pageRegion];
const topicPaths = {
  people: '<circle cx="8" cy="7" r="3"/><circle cx="16" cy="7" r="3"/><path d="M2 20v-2a6 6 0 0 1 12 0v2M12 20v-2a6 6 0 0 1 10 0v2"/>',
  economy: '<path d="M3 18l6-6 4 3 8-9M16 6h5v5"/>',
  education: '<path d="M2 9l10-5 10 5-10 5-10-5Zm4 3v5c4 3 8 3 12 0v-5M21 10v7"/>',
  industry: '<rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 13h18"/>',
  technology: '<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 9h6v6H9zM9 1v4M15 1v4M9 19v4M15 19v4M1 9h4M1 15h4M19 9h4M19 15h4"/>',
  society: '<path d="M20 4c-9 0-15 3-15 11a5 5 0 0 0 5 5c8 0 11-7 10-16ZM4 22c3-7 7-11 13-14"/>',
  living: '<path d="M2 11 12 3l10 8M5 10v11h14V10M9 21v-7h6v7"/>',
};
function moduleIcon(name) {
  const kind = /人口|家庭/.test(name) ? 'people' : /經濟|比較|匯總|財政|利率|貿易/.test(name) ? 'economy' : /教育/.test(name) ? 'education' : /行業|產業|企業/.test(name) ? 'industry' : /科技/.test(name) ? 'technology' : /社會|環境/.test(name) ? 'society' : /生活|負擔/.test(name) ? 'living' : null;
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
if (pageModules) {
  const page = location.pathname.split('/').pop();
  const countryCode = (pageRegion === 'eu' ? /^eu-country-([a-z]{2})\.html$/ : pageRegion === 'sea' ? /^southeast-asia-([a-z]{2})\.html$/ : pageRegion === 'world' ? /^world-economy-([a-z0-9]{3})\.html$/ : /$^/).exec(page)?.[1]?.toUpperCase();
  const countryName = pageRegion === 'eu' ? euCountryNames[countryCode] : pageRegion === 'sea' ? southeastAsiaCountries[countryCode] : pageRegion === 'world' ? document.body.dataset.economyName : null;
  const countryModuleHref = pageRegion === 'eu' ? './eu-members.html' : pageRegion === 'sea' ? './southeast-asia.html' : pageRegion === 'world' ? pageModules[0][1] : null;
  const activeModule = pageModules.find(([, href]) => new URL(href, location.href).pathname.split('/').pop() === page) || (countryName ? pageModules.find(([, href]) => href === countryModuleHref) : null);
  const currentRegion = regions.find(region => region.id === pageRegion);
  const breadcrumb = document.createElement('p');
  breadcrumb.className = 'level-breadcrumb';
  const crumbs = ['各地總覽', currentRegion.label];
  if (activeModule) crumbs.push(activeModule[0]);
  if (countryName) crumbs.push(countryName);
  breadcrumb.textContent = crumbs.join(' / ');
  const nav = document.createElement('nav');
  nav.className = 'hk-module-nav';
  nav.setAttribute('aria-label', `${currentRegion.label}主題`);
  const label = document.createElement('span');
  label.textContent = '主題';
  nav.append(label);
  for (const [name, href] of pageModules) {
    const link = document.createElement('a');
    link.href = pageRegion === 'world' && countryCode && href === './world-trade.html'
      ? `./world-trade.html?economy=${countryCode}` : href;
    link.textContent = name;
    const icon = moduleIcon(name);
    if (icon) link.prepend(icon);
    if (activeModule && href === activeModule[1]) link.setAttribute('aria-current', 'page');
    nav.append(link);
  }
  const oldNav = document.querySelector('.hk-module-nav');
  if (oldNav) oldNav.replaceWith(nav);
  else document.querySelector('.global-header').after(nav);
  nav.before(breadcrumb);
}
for (const chapterNav of document.querySelectorAll('.page-chapters, .us-topics')) {
  if (chapterNav.classList.contains('page-chapters')) {
    const label = chapterNav.querySelector(':scope > span');
    if (label) label.textContent = '頁內章節';
  } else {
    const label = document.createElement('span');
    label.className = 'level-chapter-label';
    label.textContent = '頁內章節';
    chapterNav.prepend(label);
  }
  const updateCurrent = () => chapterNav.querySelectorAll('a[href^="#"]').forEach(link => {
    if (location.hash && link.getAttribute('href') === location.hash) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  });
  updateCurrent();
  window.addEventListener('hashchange', updateCurrent);
}
const chapterCategories = [
  ['context', '地區與發展'],
  ['people', '人口與社會'],
  ['economy', '經濟與金融'],
  ['industry', '產業與貿易'],
  ['resources', '環境與治理']
];
const worldChapterCategories = {
  highlights: 'context', 'geography-development': 'context', 'major-events': 'context',
  'growth-living': 'context', opportunity: 'context', 'long-term-wealth': 'context',
  population: 'people', living: 'people', education: 'people', health: 'people',
  'culture-development': 'people', economy: 'economy', prices: 'economy', labour: 'economy',
  fiscal: 'economy', 'sector-debt': 'economy', 'fast-payments': 'economy',
  'industry-profile': 'industry', industry: 'industry', technology: 'industry',
  'trade-value-chain': 'industry', 'enterprise-dynamics': 'industry',
  environment: 'resources', energy: 'resources', resources: 'resources', governance: 'resources'
};
function categoryForChapter(link) {
  const id = link.hash.slice(1).toLowerCase();
  if (pageRegion === 'world' && document.body.dataset.economyCode && worldChapterCategories[id]) return worldChapterCategories[id];
  if (/population|age|sex|resident|household|living|livelihood|income|health|education|culture|safety|poverty|welfare|family|work/.test(id)) return 'people';
  if (/environment|energy|resource|governance|climate/.test(id)) return 'resources';
  if (/industry|technology|trade|production|business|compan|enterprise|research|transport/.test(id)) return 'industry';
  if (/economy|output|price|inflation|labour|unemployment|earnings|retail|rate|fiscal|finance|debt|housing|consumption/.test(id)) return 'economy';
  return 'context';
}
for (const nav of document.querySelectorAll('.page-chapters, .us-topics')) {
  let directory, summary, groups;
  const observer = new MutationObserver(adoptLinks);
  function adoptLinks() {
    const links = [...nav.children].filter(child => child.tagName === 'A');
    if (!directory && (links.length < 6 || new Set(links.map(categoryForChapter)).size < 2)) return;
    if (!links.length && directory) return;
    observer.disconnect();
    if (!directory) {
      nav.classList.add('category-directory');
      directory = document.createElement('details');
      directory.open = matchMedia('(min-width: 901px)').matches;
      summary = document.createElement('summary');
      const grid = document.createElement('div');
      grid.className = 'category-grid';
      groups = new Map();
      for (const [id, label] of chapterCategories) {
        const section = document.createElement('details');
        section.open = directory.open;
        section.hidden = true;
        const heading = document.createElement('summary');
        heading.textContent = label;
        const list = document.createElement('ul');
        section.append(heading, list);
        grid.append(section);
        groups.set(id, {section, list});
      }
      directory.append(summary, grid);
      nav.append(directory);
    }
    for (const link of links) {
      const group = groups.get(categoryForChapter(link));
      const item = document.createElement('li');
      item.append(link);
      group.list.append(item);
      group.section.hidden = false;
      if (link.getAttribute('href') === location.hash) link.setAttribute('aria-current', 'location');
    }
    summary.textContent = `按類別瀏覽 ${directory.querySelectorAll('a').length} 項資料`;
    observer.observe(nav, {childList: true});
  }
  observer.observe(nav, {childList: true});
  adoptLinks();
}
const regionNav = document.querySelector('[data-region-links]');
const currentRegion = document.body.dataset.region;
if (regionNav) {
  const requestedContinent = new URLSearchParams(location.search).get('continent');
  const currentContinent = currentRegion === 'world' && continents.some(([code]) => code === requestedContinent)
    ? requestedContinent : continentByRegion[currentRegion];
  const navigation = [
    ['world', '全球', './world-economies.html'],
    ...continents.map(([code, label]) => [code, label, `./world-economies.html?continent=${code}#countries`])
  ];
  regionNav.replaceChildren();
  for (const [id, label, href] of navigation) {
    const link = document.createElement('a');
    link.href = href;
    link.textContent = label;
    if (id !== 'world') link.dataset.continent = id;
    if (id === currentContinent || (id === 'world' && currentRegion === 'world' && !currentContinent)) link.setAttribute('aria-current', 'location');
    regionNav.append(link);
  }
  if (regionBar) {
    regionBar.setAttribute('aria-label', '按大洲瀏覽');
    const switchLabel = document.createElement('label');
    switchLabel.className = 'region-switch';
    switchLabel.textContent = '大洲';
    const select = document.createElement('select');
    select.setAttribute('aria-label', '切換大洲或全球資料');
    for (const [id, label, href] of [['hub', '各地總覽', './index.html#world-economies'], ...navigation]) {
      const option = document.createElement('option');
      option.value = href;
      option.textContent = label;
      option.selected = id === (currentContinent || currentRegion);
      select.append(option);
    }
    select.addEventListener('change', () => { location.href = select.value; });
    switchLabel.append(select);
    regionBar.after(switchLabel);
    regionBar.classList.add('has-region-switch');
  }
}

const worldMap = document.querySelector('.landing-page [data-world-map]');
if (worldMap) {
  fetch('./world-map.svg?v=20261127')
    .then(response => {
      if (!response.ok) throw new Error('Map unavailable');
      return response.text();
    })
    .then(text => {
      const svg = new DOMParser().parseFromString(text, 'image/svg+xml').documentElement;
      if (svg.localName !== 'svg') throw new Error('Invalid map');
      const svgNs = 'http://www.w3.org/2000/svg';
      const mapContent = document.createElement('div');
      mapContent.className = 'world-map-content';
      const setCallout = (marker, name, offset) => {
        marker.style.setProperty(`--${name}-callout-x`, `${offset.x}px`);
        marker.style.setProperty(`--${name}-callout-y`, `${offset.y}px`);
        marker.style.setProperty(`--${name}-leader-length`, `${Math.hypot(offset.x, offset.y)}px`);
        marker.style.setProperty(`--${name}-leader-angle`, `${Math.atan2(offset.y, offset.x)}rad`);
      };
      for (const region of regions) {
        if (!region.map) continue;
        if (region.map.shape) {
          const shape = [...svg.querySelectorAll('[data-map-code]')].find(path => path.dataset.mapCode === region.map.shape);
          if (shape) {
            const link = document.createElementNS(svgNs, 'a');
            link.setAttribute('href', region.href);
            link.setAttribute('aria-label', `選取${region.label}，查看摘要；雙擊進入資料頁`);
            link.dataset.mapRegion = region.id;
            link.classList.add('world-region');
            shape.removeAttribute('aria-hidden');
            shape.before(link);
            link.append(shape);
          }
        }
        const marker = document.createElement('a');
        marker.href = region.href;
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
        marker.setAttribute('aria-label', `選取${region.label}，查看摘要；雙擊進入資料頁`);
        marker.dataset.mapRegion = region.id;
        mapContent.append(marker);
      }
      mapContent.prepend(document.importNode(svg, true));
      worldMap.append(mapContent);
      worldMap.hidden = false;
      const mapStatus = document.querySelector('[data-map-status]');
      if (mapStatus) mapStatus.hidden = true;
      worldMap.dispatchEvent(new Event('map-ready'));
    })
    .catch(() => {
      const mapStatus = document.querySelector('[data-map-status]');
      if (mapStatus) mapStatus.textContent = '地圖暫時未能載入，請使用頂部地區導覽。';
    });
}

const dialog = document.querySelector('#site-search');
const openButton = document.querySelector('[data-open-search]');
if (dialog && openButton && typeof dialog.showModal === 'function') {
  const input = dialog.querySelector('input');
  const results = dialog.querySelector('[data-search-results]');
  const status = dialog.querySelector('[data-search-status]');
  const entries = regions.flatMap(region => [
    { label: region.label, href: region.href, terms: region.english, region: region.label },
    ...region.topics.map(([label, href, terms]) => ({ label, href, terms: `${region.english} ${terms}`, region: region.label }))
  ]);
  function renderResults() {
    const words = input.value.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    const matches = entries.filter(entry => {
      const text = `${entry.region}${entry.label} ${entry.region} ${entry.label} ${entry.terms}`.toLocaleLowerCase();
      return words.every(word => text.includes(word));
    });
    results.replaceChildren();
    for (const entry of matches) {
      const item = document.createElement('li');
      const link = document.createElement('a');
      const name = document.createElement('strong');
      const context = document.createElement('span');
      link.href = entry.href;
      name.textContent = entry.label;
      context.textContent = entry.region;
      link.append(name, context);
      item.append(link);
      results.append(item);
    }
    status.textContent = matches.length ? `${matches.length} 個結果` : '找不到符合的地區或主題。';
  }
  input.addEventListener('input', renderResults);
  results.addEventListener('click', event => {
    if (event.target.closest('a')) dialog.close();
  });
  const openSearch = () => {
    input.value = '';
    renderResults();
    dialog.showModal();
    input.focus();
  };
  openButton.addEventListener('click', openSearch);
  openButton.setAttribute('aria-keyshortcuts', 'Control+K Meta+K');
  const shortcut = document.createElement('kbd');
  shortcut.className = 'search-shortcut';
  shortcut.setAttribute('aria-hidden', 'true');
  shortcut.textContent = 'Ctrl K';
  openButton.append(shortcut);
  document.addEventListener('keydown', event => {
    if (!(event.ctrlKey || event.metaKey) || event.altKey || event.key.toLowerCase() !== 'k') return;
    event.preventDefault();
    if (dialog.open) input.focus();
    else openSearch();
  });
  openButton.hidden = false;
}

const scrollHintSelector = '.hk-module-nav, .page-chapters, .chart-scroll, .table-scroll, .society-table-wrap';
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
