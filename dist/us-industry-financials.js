// 財務資料為企業合併報表，並非美國行業統計。每筆均保留財政期及來源。
(() => {
  const data = {
    agriculture: {
      years: ['2026-05-30', '2025-05-31', '2024-06-01'],
      revenue: [2911632, 4261885, 2326443], income: [318112, 1218232, 276282], unit: '千美元',
      url: 'https://www.sec.gov/Archives/edgar/data/16160/000156276226000080/R4.htm'
    },
    mining: {
      years: ['2025-12-31', '2024-12-31', '2023-12-31'],
      revenue: [25915, 25455, 22855], income: [4152, 4399, 3751], unit: '百萬美元',
      url: 'https://s22.q4cdn.com/529358580/files/doc_financials/10-K/10_k2025.pdf'
    },
    utilities: {
      years: ['2025-12-31', '2024-12-31', '2023-12-31'],
      revenue: [27412, 24753, 28114], income: [5332, 5698, 6282], unit: '百萬美元',
      url: 'https://www.investor.nexteraenergy.com/~/media/Files/N/NEE-IR/2025%20Annual%20Report.pdf'
    },
    construction: {
      years: ['2026-09-30', '2025-09-30', '2024-09-30'],
      revenue: [33043.4, 34250.4, 36801.4], income: [2937.4, 3620.9, 4806.0], unit: '百萬美元',
      url: 'https://www.sec.gov/Archives/edgar/data/882184/000088218426000157/dhi-20260930.htm'
    },
    manufacturing: {
      years: ['2025-12-31', '2024-12-31', '2023-12-31'],
      revenue: [185019, 187442, 171842], income: [2780, 5963, 9840], unit: '百萬美元',
      url: 'https://www.sec.gov/Archives/edgar/data/1467858/000146785826000013/gm-20251231.htm'
    },
    wholesale: {
      years: ['2026-06-27', '2025-06-28', '2024-06-29'],
      revenue: [84553, 81370, 78844], income: [1757, 1828, 1955], unit: '百萬美元',
      url: 'https://www.sec.gov/Archives/edgar/data/96021/000009602126000039/a2026syyars.pdf'
    },
    retail: {
      years: ['2026-01-31', '2025-01-31', '2024-01-31'],
      revenue: [713163, 680985, 648125], income: [22270, 20157, 16270], unit: '百萬美元',
      url: 'https://www.sec.gov/Archives/edgar/data/104169/000010416926000091/wmtfy26annualreport-final.pdf'
    },
    transport: {
      years: ['2025-12-31', '2024-12-31', '2023-12-31'],
      revenue: [88661, 91070, 90958], income: [5572, 5782, 6708], unit: '百萬美元',
      url: 'https://investors.ups.com/sec-filings/all-sec-filings/content/0001628280-26-008432/ups-20251231.htm'
    },
    information: {
      years: ['2026-06-30', '2025-06-30', '2024-06-30'],
      revenue: [331839, 281724, 245122], income: [133749, 101832, 88136], unit: '百萬美元',
      url: 'https://www.microsoft.com/investor/reports/ar26/'
    }
  };
  for (const [id, item] of Object.entries(data)) {
    if (!window.usIndustryCases?.[id]) continue;
    window.usIndustryCases[id].financials = item.years.flatMap((year, i) => [
      { label: '收入', period: `截至 ${year} 的財政年度`, value: item.revenue[i].toLocaleString('en-US'), unit: item.unit, sourceUrl: item.url, sourceLabel: '官方合併年報', note: '集團合併收入；可能包括海外業務' },
      { label: '合併淨利潤', period: `截至 ${year} 的財政年度`, value: item.income[i].toLocaleString('en-US'), unit: item.unit, sourceUrl: item.url, sourceLabel: '官方合併年報', note: '包括非控股權益；與歸屬股東淨利潤不同' }
    ]);
  }
})();

// 經官方年報核對的企業現金流、資產及研發資料。新年報仍須人工審核。
(() => {
  const data = {
    information: {
      url: 'https://www.microsoft.com/investor/reports/ar26/', years: ['2026-06-30', '2025-06-30', '2024-06-30'],
      metrics: [
        ['經營活動現金淨額', [182935, 136162, 118548]],
        ['購置物業及設備現金流出', [-115948, -64551, -44477]],
        ['研發費用', [35562, 32488, 29510]],
        ['生產力與商務流程分部收入', [139996, 120810, 106820]],
        ['智能雲端分部收入', [137791, 106265, 87464]],
        ['個人電腦分部收入', [54052, 54649, 50838]],
        ['美國客戶地區收入', [170794, 144546, 124704]],
        ['其他國家客戶地區收入', [161045, 137178, 120418]],
        ['一年內到期長期債務', [9227, 2999], true],
        ['長期債務', [31067, 40152], true],
        ['總資產', [758376, 619003], true],
        ['總負債', [315989, 275524], true],
        ['現金及現金等價物', [20935, 30242], true],
        ['全球全職員工人數（約）', [223000], true, '人']
      ]
    },
    transport: {
      url: 'https://investors.ups.com/sec-filings/all-sec-filings/content/0001628280-26-008432/ups-20251231.htm', years: ['2025-12-31', '2024-12-31', '2023-12-31'],
      metrics: [
        ['經營活動現金淨額', [8450, 10122, 10238]],
        ['資本支出現金流出', [-3685, -3909, -5158]],
        ['美國國內包裹分部收入', [59519, 60376, 60205]],
        ['國際包裹分部收入', [18576, 17960, 17831]],
        ['其他業務收入', [10566, 12734, 12922]],
        ['美國國內包裹分部營業利潤', [3926, 4345, 5156]],
        ['國際包裹分部營業利潤', [2873, 3191, 3231]],
        ['總資產', [73090, 70070], true]
      ]
    },
    retail: {
      url: 'https://stock.walmart.com/sec-filings/all-sec-filings/content/0000104169-26-000055/wmt-20260131.htm', years: ['2026-01-31', '2025-01-31', '2024-01-31'],
      metrics: [
        ['股東應佔淨利潤', [21893, 19436, 15511]],
        ['經營活動現金淨額', [41565, 36443, 35726]],
        ['購置物業及設備現金流出', [-26642, -23783, -20606]],
        ['美國沃爾瑪分部收入', [485599, 465009, 443802]],
        ['國際業務分部收入', [131988, 123363, 116049]],
        ['美國山姆會員店分部收入', [95540, 92561, 88230]],
        ['總資產', [284668, 260823], true],
        ['現金及現金等價物', [10727, 9037], true],
        ['一年內到期長期債務', [3542, 2598], true],
        ['長期債務', [34624, 33401], true],
        ['全球員工人數（約）', [2100000], true, '人']
      ]
    }
  };
  for (const [id, item] of Object.entries(data)) {
    const company = window.usIndustryCases[id];
    if (!company || !Array.isArray(company.financials)) continue;
    for (const [label, values, pointInTime, unit] of item.metrics) {
      values.forEach((value, index) => company.financials.push({
        label, period: pointInTime ? `${item.years[index]} 財政期末` : `截至 ${item.years[index]} 的財政年度`,
        value: value.toLocaleString('en-US'), unit: unit || '百萬美元', sourceUrl: item.url, sourceLabel: '官方合併年報',
        note: label.includes('流出') ? '負數表示現金流出；集團合併，可能包含海外業務。' : label.includes('客戶地區') ? '按客戶地區分類；美國包括部分無法判定地區的設備製造商及跨國客戶，不等於美國境內全部實際銷售。' : label.includes('分部') ? `${item.years[0].slice(0, 4)} 年報採用的業務分部；之後公司可能調整分類，分部不等於整個行業。` : label.includes('其他業務收入') ? '未達獨立申報門檻的供應鏈業務；2024 年出售 Coyote、2025 年收購 Frigo-Trans 及 AHG，業務範圍改變，年度差異不等於自然增長。' : label.includes('股東應佔') ? '不包括非控股權益，與合併淨利潤不同。' : '集團合併，可能包含海外業務。'
      }));
    }
  }
})();

// 環境數據取自公司永續報告，並非財務報表數字。
window.usIndustryCases?.information?.financials?.push({
  label: '集團溫室氣體排放按年變動（非財務）', period: '截至 2025-06-30 的財政年度',
  value: '+25', unit: '%', sourceUrl: 'https://blogs.microsoft.com/on-the-issues/2026/07/09/responsibly-building-the-ai-future/',
  sourceLabel: '微軟 2026 年環境可持續發展報告說明',
  note: '涵蓋範圍一、二及三，範圍二及三採市場基礎；與上一財年比較，並非排放總量。公司指出部分上升與數據中心擴張及停用部分可再生能源證書有關。'
});

;(() => {
  const data = {
  "finance": [
    {
      "label": "總淨收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "182,447",
      "unit": "百萬美元",
      "sourceUrl": "https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf",
      "sourceLabel": "JPMorganChase 2025 年報第 2 頁",
      "note": "集團合併；銀行收入扣除利息開支，2024 年包括 Visa 股份收益。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "57,048",
      "unit": "百萬美元",
      "sourceUrl": "https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf",
      "sourceLabel": "JPMorganChase 2025 年報第 2 頁",
      "note": "集團合併；銀行收入扣除利息開支，2024 年包括 Visa 股份收益。"
    },
    {
      "label": "總淨收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "177,556",
      "unit": "百萬美元",
      "sourceUrl": "https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf",
      "sourceLabel": "JPMorganChase 2025 年報第 2 頁",
      "note": "集團合併；銀行收入扣除利息開支，2024 年包括 Visa 股份收益。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "58,471",
      "unit": "百萬美元",
      "sourceUrl": "https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf",
      "sourceLabel": "JPMorganChase 2025 年報第 2 頁",
      "note": "集團合併；銀行收入扣除利息開支，2024 年包括 Visa 股份收益。"
    },
    {
      "label": "總淨收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "158,104",
      "unit": "百萬美元",
      "sourceUrl": "https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf",
      "sourceLabel": "JPMorganChase 2025 年報第 2 頁",
      "note": "集團合併；銀行收入扣除利息開支，2024 年包括 Visa 股份收益。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "49,552",
      "unit": "百萬美元",
      "sourceUrl": "https://www.jpmorganchase.com/content/dam/jpmc/jpmorgan-chase-and-co/investor-relations/documents/annualreport-2025.pdf",
      "sourceLabel": "JPMorganChase 2025 年報第 2 頁",
      "note": "集團合併；銀行收入扣除利息開支，2024 年包括 Visa 股份收益。"
    }
  ],
  "realestate": [
    {
      "label": "總收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "8,790,127",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/1045609/000119312526051453/pld-20251231.htm",
      "sourceLabel": "Prologis 2025 年報合併損益表",
      "note": "集團合併，包含非美國業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "3,565,299",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/1045609/000119312526051453/pld-20251231.htm",
      "sourceLabel": "Prologis 2025 年報合併損益表",
      "note": "集團合併，包含非美國業務。"
    },
    {
      "label": "總收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "8,201,610",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/1045609/000119312526051453/pld-20251231.htm",
      "sourceLabel": "Prologis 2025 年報合併損益表",
      "note": "集團合併，包含非美國業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "3,947,935",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/1045609/000119312526051453/pld-20251231.htm",
      "sourceLabel": "Prologis 2025 年報合併損益表",
      "note": "集團合併，包含非美國業務。"
    },
    {
      "label": "總收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "8,023,469",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/1045609/000119312526051453/pld-20251231.htm",
      "sourceLabel": "Prologis 2025 年報合併損益表",
      "note": "集團合併，包含非美國業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "3,253,145",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/1045609/000119312526051453/pld-20251231.htm",
      "sourceLabel": "Prologis 2025 年報合併損益表",
      "note": "集團合併，包含非美國業務。"
    }
  ],
  "professional": [
    {
      "label": "收入",
      "period": "2026 財政年度（截至 2026-08-31）",
      "value": "74,183,445",
      "unit": "千美元",
      "sourceUrl": "https://investor.accenture.com/~/media/Files/A/accenture-v4/investors/home/accenture-annual-report-2026.pdf",
      "sourceLabel": "Accenture 2026 年報合併收益表",
      "note": "集團合併；註冊地不在美國，包含全球業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2026 財政年度（截至 2026-08-31）",
      "value": "8,522,882",
      "unit": "千美元",
      "sourceUrl": "https://investor.accenture.com/~/media/Files/A/accenture-v4/investors/home/accenture-annual-report-2026.pdf",
      "sourceLabel": "Accenture 2026 年報合併收益表",
      "note": "集團合併；註冊地不在美國，包含全球業務。"
    },
    {
      "label": "收入",
      "period": "2025 財政年度（截至 2025-08-31）",
      "value": "69,672,977",
      "unit": "千美元",
      "sourceUrl": "https://investor.accenture.com/~/media/Files/A/accenture-v4/investors/home/accenture-annual-report-2026.pdf",
      "sourceLabel": "Accenture 2026 年報合併收益表",
      "note": "集團合併；註冊地不在美國，包含全球業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-08-31）",
      "value": "7,832,400",
      "unit": "千美元",
      "sourceUrl": "https://investor.accenture.com/~/media/Files/A/accenture-v4/investors/home/accenture-annual-report-2026.pdf",
      "sourceLabel": "Accenture 2026 年報合併收益表",
      "note": "集團合併；註冊地不在美國，包含全球業務。"
    },
    {
      "label": "收入",
      "period": "2024 財政年度（截至 2024-08-31）",
      "value": "64,896,464",
      "unit": "千美元",
      "sourceUrl": "https://investor.accenture.com/~/media/Files/A/accenture-v4/investors/home/accenture-annual-report-2026.pdf",
      "sourceLabel": "Accenture 2026 年報合併收益表",
      "note": "集團合併；註冊地不在美國，包含全球業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-08-31）",
      "value": "7,419,197",
      "unit": "千美元",
      "sourceUrl": "https://investor.accenture.com/~/media/Files/A/accenture-v4/investors/home/accenture-annual-report-2026.pdf",
      "sourceLabel": "Accenture 2026 年報合併收益表",
      "note": "集團合併；註冊地不在美國，包含全球業務。"
    }
  ],
  "management": [
    {
      "label": "扣除利息開支後總收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "85,225",
      "unit": "百萬美元",
      "sourceUrl": "https://www.citigroup.com/rcs/citigpa/storage/public/Annual_Report/2025/citi-2025-annual-report.pdf",
      "sourceLabel": "Citigroup 2025 年報第 134 頁合併收益表",
      "note": "全球金融集團合併；按 2025 年報列報，過往收入分類已重列。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "14,452",
      "unit": "百萬美元",
      "sourceUrl": "https://www.citigroup.com/rcs/citigpa/storage/public/Annual_Report/2025/citi-2025-annual-report.pdf",
      "sourceLabel": "Citigroup 2025 年報第 134 頁合併收益表",
      "note": "全球金融集團合併；按 2025 年報列報，過往收入分類已重列。"
    },
    {
      "label": "扣除利息開支後總收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "80,722",
      "unit": "百萬美元",
      "sourceUrl": "https://www.citigroup.com/rcs/citigpa/storage/public/Annual_Report/2025/citi-2025-annual-report.pdf",
      "sourceLabel": "Citigroup 2025 年報第 134 頁合併收益表",
      "note": "全球金融集團合併；按 2025 年報列報，過往收入分類已重列。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "12,833",
      "unit": "百萬美元",
      "sourceUrl": "https://www.citigroup.com/rcs/citigpa/storage/public/Annual_Report/2025/citi-2025-annual-report.pdf",
      "sourceLabel": "Citigroup 2025 年報第 134 頁合併收益表",
      "note": "全球金融集團合併；按 2025 年報列報，過往收入分類已重列。"
    },
    {
      "label": "扣除利息開支後總收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "78,066",
      "unit": "百萬美元",
      "sourceUrl": "https://www.citigroup.com/rcs/citigpa/storage/public/Annual_Report/2025/citi-2025-annual-report.pdf",
      "sourceLabel": "Citigroup 2025 年報第 134 頁合併收益表",
      "note": "全球金融集團合併；按 2025 年報列報，過往收入分類已重列。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "9,381",
      "unit": "百萬美元",
      "sourceUrl": "https://www.citigroup.com/rcs/citigpa/storage/public/Annual_Report/2025/citi-2025-annual-report.pdf",
      "sourceLabel": "Citigroup 2025 年報第 134 頁合併收益表",
      "note": "全球金融集團合併；按 2025 年報列報，過往收入分類已重列。"
    }
  ],
  "administration": [
    {
      "label": "營運收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "25,204",
      "unit": "百萬美元",
      "sourceUrl": "https://investors.wm.com/static-files/90173ebc-568b-44a8-920e-1360a0c33a1b",
      "sourceLabel": "WM 2025 年報合併損益表",
      "note": "集團合併，包含美國以外業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "2,709",
      "unit": "百萬美元",
      "sourceUrl": "https://investors.wm.com/static-files/90173ebc-568b-44a8-920e-1360a0c33a1b",
      "sourceLabel": "WM 2025 年報合併損益表",
      "note": "集團合併，包含美國以外業務。"
    },
    {
      "label": "營運收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "22,063",
      "unit": "百萬美元",
      "sourceUrl": "https://investors.wm.com/static-files/90173ebc-568b-44a8-920e-1360a0c33a1b",
      "sourceLabel": "WM 2025 年報合併損益表",
      "note": "集團合併，包含美國以外業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "2,745",
      "unit": "百萬美元",
      "sourceUrl": "https://investors.wm.com/static-files/90173ebc-568b-44a8-920e-1360a0c33a1b",
      "sourceLabel": "WM 2025 年報合併損益表",
      "note": "集團合併，包含美國以外業務。"
    },
    {
      "label": "營運收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "20,426",
      "unit": "百萬美元",
      "sourceUrl": "https://investors.wm.com/static-files/90173ebc-568b-44a8-920e-1360a0c33a1b",
      "sourceLabel": "WM 2025 年報合併損益表",
      "note": "集團合併，包含美國以外業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "2,276",
      "unit": "百萬美元",
      "sourceUrl": "https://investors.wm.com/static-files/90173ebc-568b-44a8-920e-1360a0c33a1b",
      "sourceLabel": "WM 2025 年報合併損益表",
      "note": "集團合併，包含美國以外業務。"
    }
  ],
  "education": [
    {
      "label": "收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "1,268,220",
      "unit": "千美元",
      "sourceUrl": "https://s203.q4cdn.com/245423802/files/doc_financials/2025/ar/Strategic-Education-Inc-2025-Annual-Report.pdf",
      "sourceLabel": "Strategic Education 2025 年報合併收益表",
      "note": "集團合併，包含澳洲及紐西蘭業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "126,614",
      "unit": "千美元",
      "sourceUrl": "https://s203.q4cdn.com/245423802/files/doc_financials/2025/ar/Strategic-Education-Inc-2025-Annual-Report.pdf",
      "sourceLabel": "Strategic Education 2025 年報合併收益表",
      "note": "集團合併，包含澳洲及紐西蘭業務。"
    },
    {
      "label": "收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "1,219,930",
      "unit": "千美元",
      "sourceUrl": "https://s203.q4cdn.com/245423802/files/doc_financials/2025/ar/Strategic-Education-Inc-2025-Annual-Report.pdf",
      "sourceLabel": "Strategic Education 2025 年報合併收益表",
      "note": "集團合併，包含澳洲及紐西蘭業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "112,684",
      "unit": "千美元",
      "sourceUrl": "https://s203.q4cdn.com/245423802/files/doc_financials/2025/ar/Strategic-Education-Inc-2025-Annual-Report.pdf",
      "sourceLabel": "Strategic Education 2025 年報合併收益表",
      "note": "集團合併，包含澳洲及紐西蘭業務。"
    },
    {
      "label": "收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "1,132,924",
      "unit": "千美元",
      "sourceUrl": "https://s203.q4cdn.com/245423802/files/doc_financials/2025/ar/Strategic-Education-Inc-2025-Annual-Report.pdf",
      "sourceLabel": "Strategic Education 2025 年報合併收益表",
      "note": "集團合併，包含澳洲及紐西蘭業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "69,791",
      "unit": "千美元",
      "sourceUrl": "https://s203.q4cdn.com/245423802/files/doc_financials/2025/ar/Strategic-Education-Inc-2025-Annual-Report.pdf",
      "sourceLabel": "Strategic Education 2025 年報合併收益表",
      "note": "集團合併，包含澳洲及紐西蘭業務。"
    }
  ],
  "health": [
    {
      "label": "收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "75,600",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/860730/000119312526044769/hca-20251231.htm",
      "sourceLabel": "HCA Healthcare 2025 年報合併收益表",
      "note": "集團合併；淨利包括非控股權益。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "7,782",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/860730/000119312526044769/hca-20251231.htm",
      "sourceLabel": "HCA Healthcare 2025 年報合併收益表",
      "note": "集團合併；淨利包括非控股權益。"
    },
    {
      "label": "收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "70,603",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/860730/000119312526044769/hca-20251231.htm",
      "sourceLabel": "HCA Healthcare 2025 年報合併收益表",
      "note": "集團合併；淨利包括非控股權益。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "6,657",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/860730/000119312526044769/hca-20251231.htm",
      "sourceLabel": "HCA Healthcare 2025 年報合併收益表",
      "note": "集團合併；淨利包括非控股權益。"
    },
    {
      "label": "收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "64,968",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/860730/000119312526044769/hca-20251231.htm",
      "sourceLabel": "HCA Healthcare 2025 年報合併收益表",
      "note": "集團合併；淨利包括非控股權益。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "6,091",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/860730/000119312526044769/hca-20251231.htm",
      "sourceLabel": "HCA Healthcare 2025 年報合併收益表",
      "note": "集團合併；淨利包括非控股權益。"
    }
  ],
  "arts": [
    {
      "label": "收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "25,201,406",
      "unit": "千美元",
      "sourceUrl": "https://investors.livenationentertainment.com/sec-filings/annual-reports/content/0001335258-26-000009/lyv-20251231.htm",
      "sourceLabel": "Live Nation 2025 年報合併損益表",
      "note": "集團合併，包含全球業務；淨利包括非控股權益。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "690,740",
      "unit": "千美元",
      "sourceUrl": "https://investors.livenationentertainment.com/sec-filings/annual-reports/content/0001335258-26-000009/lyv-20251231.htm",
      "sourceLabel": "Live Nation 2025 年報合併損益表",
      "note": "集團合併，包含全球業務；淨利包括非控股權益。"
    },
    {
      "label": "收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "23,155,625",
      "unit": "千美元",
      "sourceUrl": "https://investors.livenationentertainment.com/sec-filings/annual-reports/content/0001335258-26-000009/lyv-20251231.htm",
      "sourceLabel": "Live Nation 2025 年報合併損益表",
      "note": "集團合併，包含全球業務；淨利包括非控股權益。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "1,131,124",
      "unit": "千美元",
      "sourceUrl": "https://investors.livenationentertainment.com/sec-filings/annual-reports/content/0001335258-26-000009/lyv-20251231.htm",
      "sourceLabel": "Live Nation 2025 年報合併損益表",
      "note": "集團合併，包含全球業務；淨利包括非控股權益。"
    },
    {
      "label": "收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "22,726,317",
      "unit": "千美元",
      "sourceUrl": "https://investors.livenationentertainment.com/sec-filings/annual-reports/content/0001335258-26-000009/lyv-20251231.htm",
      "sourceLabel": "Live Nation 2025 年報合併損益表",
      "note": "集團合併，包含全球業務；2023 年收入按 2024 年報更正後數字列示。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "703,798",
      "unit": "千美元",
      "sourceUrl": "https://investors.livenationentertainment.com/sec-filings/annual-reports/content/0001335258-26-000009/lyv-20251231.htm",
      "sourceLabel": "Live Nation 2025 年報合併損益表",
      "note": "集團合併，包含全球業務；淨利包括非控股權益。"
    }
  ],
  "hospitality": [
    {
      "label": "總收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "26,885",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/63908/000006390826000035/mcd-20251231.htm",
      "sourceLabel": "McDonald’s 2025 年報合併收益表",
      "note": "全球集團合併；公司收入不等於加盟餐廳的銷售額。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "8,563",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/63908/000006390826000035/mcd-20251231.htm",
      "sourceLabel": "McDonald’s 2025 年報合併收益表",
      "note": "全球集團合併；公司收入不等於加盟餐廳的銷售額。"
    },
    {
      "label": "總收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "25,920",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/63908/000006390826000035/mcd-20251231.htm",
      "sourceLabel": "McDonald’s 2025 年報合併收益表",
      "note": "全球集團合併；公司收入不等於加盟餐廳的銷售額。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "8,223",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/63908/000006390826000035/mcd-20251231.htm",
      "sourceLabel": "McDonald’s 2025 年報合併收益表",
      "note": "全球集團合併；公司收入不等於加盟餐廳的銷售額。"
    },
    {
      "label": "總收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "25,494",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/63908/000006390826000035/mcd-20251231.htm",
      "sourceLabel": "McDonald’s 2025 年報合併收益表",
      "note": "全球集團合併；公司收入不等於加盟餐廳的銷售額。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "8,469",
      "unit": "百萬美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/63908/000006390826000035/mcd-20251231.htm",
      "sourceLabel": "McDonald’s 2025 年報合併收益表",
      "note": "全球集團合併；公司收入不等於加盟餐廳的銷售額。"
    }
  ],
  "other": [
    {
      "label": "總收入",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "4,309,234",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/89089/000162828026007695/sci-20251231.htm",
      "sourceLabel": "Service Corporation International 2025 年報合併損益表",
      "note": "集團合併，包含美國及加拿大業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2025 財政年度（截至 2025-12-31）",
      "value": "542,845",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/89089/000162828026007695/sci-20251231.htm",
      "sourceLabel": "Service Corporation International 2025 年報合併損益表",
      "note": "集團合併，包含美國及加拿大業務。"
    },
    {
      "label": "總收入",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "4,186,379",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/89089/000162828026007695/sci-20251231.htm",
      "sourceLabel": "Service Corporation International 2025 年報合併損益表",
      "note": "集團合併，包含美國及加拿大業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2024 財政年度（截至 2024-12-31）",
      "value": "518,753",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/89089/000162828026007695/sci-20251231.htm",
      "sourceLabel": "Service Corporation International 2025 年報合併損益表",
      "note": "集團合併，包含美國及加拿大業務。"
    },
    {
      "label": "總收入",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "4,099,778",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/89089/000162828026007695/sci-20251231.htm",
      "sourceLabel": "Service Corporation International 2025 年報合併損益表",
      "note": "集團合併，包含美國及加拿大業務。"
    },
    {
      "label": "合併淨利潤",
      "period": "2023 財政年度（截至 2023-12-31）",
      "value": "537,661",
      "unit": "千美元",
      "sourceUrl": "https://www.sec.gov/Archives/edgar/data/89089/000162828026007695/sci-20251231.htm",
      "sourceLabel": "Service Corporation International 2025 年報合併損益表",
      "note": "集團合併，包含美國及加拿大業務。"
    }
  ]
};
  for (const [id, rows] of Object.entries(data)) {
    if (window.usIndustryCases?.[id]) window.usIndustryCases[id].financials = rows;
  }
})();
