window.HK_DEVELOPMENT = window.HK_DEVELOPMENT || {};
window.HK_DEVELOPMENT.mortgage = {
  title: '2021 年按揭供款及借貸還款與收入比率中位數',
  unit: '%', period: '2021', fiscal: false, checkedAt: '2026-12-01', manual: true,
  note: '2021 年人口普查歷史數據，並非現時負擔。只包括居於自置單位、由住戶成員支付按揭或借貸且收入非零的家庭住戶；不包括供款僅由非住戶成員支付的住戶。不同組別的中位數不能相加，也不是按揭佔收入超過指定門檻的比例。',
  source: 'https://www.censtatd.gov.hk/en/data/stat_report/product/B1120109/att/B11201092021XXXXB0100.pdf#page=233',
  series: [['全部合資格住戶', 20.8], ['資助自置居所房屋', 18.3], ['私人永久性房屋', 21.2]].map(([label, value]) => ({label, observations: [{year: '2021', value, status: '表列數字'}]}))
};
window.HK_DEVELOPMENT.housingwait = {
  title: '資助租住房屋綜合輪候時間',
  unit: '年', period: '2026-09-30', fiscal: false, checkedAt: '2026-12-01', manual: true,
  note: '截至 2026 年 9 月底的歷史資料，指過去 12 個月獲安排入住傳統公屋或簡約公屋的一般申請者平均輪候時間；一般申請者包括家庭及長者一人申請者，不包括非長者一人申請。並非現有輪候者未來等候時間的預測；時間不包括凍結申請等期間。',
  source: 'https://www.info.gov.hk/gia/general/202611/20/P2026112000296.htm',
  series: [{label: '一般申請者平均輪候時間', observations: [{year: '2026-09-30', value: 4.4, status: '表列數字'}]}]
};
