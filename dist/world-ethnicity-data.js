// Census categories are local to each economy. Counts are not a shared global taxonomy.
export const worldEthnicity = {
  HKG: {
    year: '2021', total: 7413070, scope: '全港居港人口',
    classification: '香港政府統計處「種族」；其他包括報稱多於一個種族的人士。',
    source: 'https://www.censtatd.gov.hk/en/data/stat_report/product/B1120109/att/B11201092021XXXXB0100.pdf#page=55',
    sourceLabel: '2021 年人口普查主要結果 · 表 3.9',
    groups: [['華人', 6793502], ['菲律賓人', 201291], ['印尼人', 142065], ['南亞裔人士', 101969],
      ['泰國人', 12972], ['日本人', 10291], ['韓國人', 8700], ['其他亞洲人', 10574], ['白人', 61582], ['其他', 70124]]
  },
  CHN: {
    year: '2020', total: 1411778724, scope: '中國內地人口',
    classification: '第七次全國人口普查「民族」；不包括香港、澳門及台灣人口。',
    source: 'https://www.stats.gov.cn/sj/zxfb/202302/t20230203_1901082.html',
    sourceLabel: '國家統計局 · 第七次全國人口普查公報（第二號）',
    groups: [['漢族', 1286311334], ['各少數民族合計', 125467390]]
  },
  USA: {
    year: '2020', total: 331449281, scope: '美國全國人口',
    classification: '美國人口普查「拉丁裔身分 × 種族」互斥分類；拉丁裔可屬任何種族。2020 年問卷設計有變，不宜直接與 2010 年比較。',
    source: 'https://www2.census.gov/programs-surveys/decennial/2020/data/redistricting-supplementary-tables/redistricting-supplementary-table-04.pdf',
    sourceLabel: 'U.S. Census Bureau · Table 4, 2020 Census',
    groups: [['拉丁裔（任何種族）', 62080044], ['非拉丁裔白人', 191697647], ['非拉丁裔黑人', 39940338],
      ['非拉丁裔美洲印第安／阿拉斯加原住民', 2251699], ['非拉丁裔亞洲人', 19618719],
      ['非拉丁裔夏威夷／太平洋島民', 622018], ['非拉丁裔其他種族', 1689833], ['非拉丁裔多種族', 13548983]]
  },
  BRA: {
    year: '2022', total: 203080756, scope: '巴西全國常住人口',
    classification: '巴西地理統計局（IBGE）按自我申報的膚色或種族分類；原表另列未申報。',
    source: 'https://anuario.ibge.gov.br/images/aeb/2024/s2/2_pdf/s2t1401.pdf',
    sourceLabel: 'IBGE · 2022 年人口普查，表 2.1.4.1',
    groups: [['白人', 88252121], ['黑人', 20656458], ['棕色人種（Parda）', 92083286],
      ['東亞裔（Amarela）', 850130], ['原住民', 1227642], ['未申報', 11119]]
  },
  ZAF: {
    year: '2022', total: 62027503, scope: '南非全國人口',
    classification: '南非統計局「人口組別」；原表五組合計不包括 39,188 名未指明組別人士，與公布總數相差 1 人。',
    source: 'https://www.statssa.gov.za/publications/Census2022inBrief/Census2022inBriefJune2024.pdf#page=22',
    sourceLabel: 'Statistics South Africa · Census 2022 in Brief，表 3.3',
    groups: [['黑人／非洲裔', 50486856], ['有色人種（Coloured）', 5052349], ['印度裔／亞洲裔', 1697506],
      ['白人', 4504252], ['其他', 247353], ['未指明', 39188]]
  },
  SGP: {
    year: '2026', total: null, scope: '新加坡居民（公民及永久居民）；不包括非居民',
    classification: '新加坡統計局 CMIO 居民族群分類，按 2026 年 6 月居民人口；四項公布比例已合計為 100%。',
    source: 'https://www.singstat.gov.sg/publication-resources/population-trends-2026',
    sourceLabel: 'Singapore Department of Statistics · Population Trends 2026',
    shares: [['華人', 73.9], ['馬來人', 13.5], ['印度人', 9.0], ['其他', 3.6]]
  }
};
