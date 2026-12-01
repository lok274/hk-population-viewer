export const japanFiscal = {
  "checkedAt": "2026-12-01",
  "topics": [
    {
      "id": "rates",
      "label": "金融及利率",
      "items": [
        {
          "id": "policy-rate",
          "label": "無抵押隔夜利率政策指引",
          "unit": "%（年率）",
          "value": 1.25,
          "period": "2026-12-01",
          "status": "截至核對日的政策指引",
          "observations": [
            {
              "period": "2026-12-01",
              "value": 1.25,
              "status": "截至核對日的政策指引",
              "note": "日期為首次核對到此數值的日期，並非政策生效日期。"
            }
          ],
          "sourceUrl": "https://www.boj.or.jp/en/index.htm",
          "dataUrl": "https://www.boj.or.jp/en/index.htm",
          "description": "日本銀行鼓勵市場利率維持於約此水平；不是市場實際拆息。顯示日期為本快照首次核對該數值，不是生效日。程式只監測數值變化，更新政策需人工核對正式聲明。",
          "statName": "日本銀行金融市場操作指引"
        },
        {
          "id": "overnight-rate",
          "label": "市場無抵押隔夜拆息",
          "value": 1.227,
          "unit": "%（年率）",
          "period": "2026-10",
          "status": "官方未標速報（可能修訂）",
          "sourceUrl": "https://www.boj.or.jp/en/statistics/market/short/mutan/index.htm",
          "dataUrl": "https://dashboard.e-stat.go.jp/api/1.0/Json/getData?Lang=EN&IndicatorCode=0702020300000010010&RegionCode=00000&Cycle=1&RegionalRank=2&IsSeasonalAdjustment=1&TimeFrom=20210100&MetaGetFlg=Y",
          "description": "市場利率按月顯示，與日本銀行政策指引目標不同。",
          "officialName": "Uncollateralized overnight call rate",
          "statCode": "20070201",
          "statName": "Call Rates <Bank of Japan>",
          "observations": [
            {
              "period": "2021-11",
              "value": -0.04,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2021-12",
              "value": -0.026,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-01",
              "value": -0.02,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-02",
              "value": -0.018,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-03",
              "value": -0.008,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-04",
              "value": -0.012,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-05",
              "value": -0.018,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-06",
              "value": -0.038,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-07",
              "value": -0.012,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-08",
              "value": -0.018,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-09",
              "value": -0.049,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-10",
              "value": -0.05,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-11",
              "value": -0.067,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-12",
              "value": -0.066,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-01",
              "value": -0.02,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-02",
              "value": -0.019,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-03",
              "value": -0.017,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-04",
              "value": -0.015,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-05",
              "value": -0.051,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-06",
              "value": -0.066,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-07",
              "value": -0.046,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-08",
              "value": -0.063,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-09",
              "value": -0.054,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-10",
              "value": -0.02,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-11",
              "value": -0.015,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-12",
              "value": -0.012,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-01",
              "value": -0.014,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-02",
              "value": -0.006,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-03",
              "value": 0.022,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-04",
              "value": 0.077,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-05",
              "value": 0.077,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-06",
              "value": 0.077,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-07",
              "value": 0.078,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-08",
              "value": 0.227,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-09",
              "value": 0.227,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-10",
              "value": 0.227,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-11",
              "value": 0.227,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-12",
              "value": 0.227,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-01",
              "value": 0.293,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-02",
              "value": 0.478,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-03",
              "value": 0.477,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-04",
              "value": 0.477,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-05",
              "value": 0.477,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-06",
              "value": 0.477,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-07",
              "value": 0.478,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-08",
              "value": 0.477,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-09",
              "value": 0.477,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-10",
              "value": 0.477,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-11",
              "value": 0.478,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-12",
              "value": 0.557,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-01",
              "value": 0.728,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-02",
              "value": 0.728,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-03",
              "value": 0.728,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-04",
              "value": 0.727,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-05",
              "value": 0.727,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-06",
              "value": 0.841,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-07",
              "value": 0.978,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-08",
              "value": 0.977,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-09",
              "value": 1.043,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-10",
              "value": 1.227,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            }
          ]
        }
      ]
    },
    {
      "id": "budget",
      "label": "中央政府一般會計",
      "items": [
        {
          "id": "budget-revenue",
          "label": "一般會計收入決算",
          "value": 135981.0,
          "unit": "十億日圓",
          "period": "2024-FY",
          "status": "官方未標速報（可能修訂）",
          "sourceUrl": "https://www.mof.go.jp/english/policy/budget/budget/index.html",
          "dataUrl": "https://dashboard.e-stat.go.jp/api/1.0/Json/getData?Lang=EN&IndicatorCode=1302010103000010000&RegionCode=00000&Cycle=4&RegionalRank=2&IsSeasonalAdjustment=1&TimeFrom=2016FY00&MetaGetFlg=Y",
          "description": "決算為政府一般會計收入；包含借款收入，不是全部一般政府收入。",
          "officialName": "Revenue (general accounts) (settlement)",
          "statCode": "20000001",
          "statName": "Japan Statistical Yearbook ",
          "observations": [
            {
              "period": "2016-FY",
              "value": 102774.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2017-FY",
              "value": 103644.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2018-FY",
              "value": 105697.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2019-FY",
              "value": 109162.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2020-FY",
              "value": 184579.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2021-FY",
              "value": 169403.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-FY",
              "value": 153729.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-FY",
              "value": 140202.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-FY",
              "value": 135981.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            }
          ]
        },
        {
          "id": "budget-spending",
          "label": "一般會計支出初始預算",
          "value": 122309.0,
          "unit": "十億日圓",
          "period": "2026-FY",
          "status": "官方未標速報（可能修訂）",
          "sourceUrl": "https://www.mof.go.jp/english/policy/budget/budget/index.html",
          "dataUrl": "https://dashboard.e-stat.go.jp/api/1.0/Json/getData?Lang=EN&IndicatorCode=1302010201000010000&RegionCode=00000&Cycle=4&RegionalRank=2&IsSeasonalAdjustment=1&TimeFrom=2016FY00&MetaGetFlg=Y",
          "description": "初始預算不包括其後補充預算；不是實際決算，不能用它減收入決算計算赤字。",
          "officialName": "Expenditure (general accounts) (original budget)",
          "statCode": "20000001",
          "statName": "Japan Statistical Yearbook ",
          "observations": [
            {
              "period": "2017-FY",
              "value": 97455.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2018-FY",
              "value": 97713.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2019-FY",
              "value": 101457.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2020-FY",
              "value": 102658.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2021-FY",
              "value": 106610.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2022-FY",
              "value": 107596.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2023-FY",
              "value": 114381.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2024-FY",
              "value": 112572.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2025-FY",
              "value": 115198.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            },
            {
              "period": "2026-FY",
              "value": 122309.0,
              "status": "官方未標速報（可能修訂）",
              "note": ""
            }
          ]
        }
      ]
    },
    {
      "id": "debt",
      "label": "中央政府債務",
      "items": [
        {
          "id": "bonds",
          "label": "國內發行國債",
          "unit": "億日圓",
          "value": 12148483,
          "period": "2026-09",
          "status": "季度末公布值",
          "observations": [
            {
              "period": "2024-12",
              "value": 11735559,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202412.html"
            },
            {
              "period": "2025-03",
              "value": 11828849,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202503.html"
            },
            {
              "period": "2025-06",
              "value": 11891047,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202506.html"
            },
            {
              "period": "2025-09",
              "value": 11919162,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202509.html"
            },
            {
              "period": "2025-12",
              "value": 11976396,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202512.html"
            },
            {
              "period": "2026-03",
              "value": 12072188,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202603.html"
            },
            {
              "period": "2026-06",
              "value": 12117466,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202606.html"
            },
            {
              "period": "2026-09",
              "value": 12148483,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html"
            }
          ],
          "sourceUrl": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html",
          "dataUrl": "https://www.mof.go.jp/jgbs/reference/gbb/data.htm",
          "description": "日本中央政府籌資餘額，包含政府內部持有；不是合併後政府債務或淨債務。",
          "statName": "財務省國債及借入金現在高"
        },
        {
          "id": "borrowings",
          "label": "中央政府借款",
          "unit": "億日圓",
          "value": 396155,
          "period": "2026-09",
          "status": "季度末公布值",
          "observations": [
            {
              "period": "2024-12",
              "value": 468812,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202412.html"
            },
            {
              "period": "2025-03",
              "value": 469310,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202503.html"
            },
            {
              "period": "2025-06",
              "value": 429830,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202506.html"
            },
            {
              "period": "2025-09",
              "value": 411758,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202509.html"
            },
            {
              "period": "2025-12",
              "value": 441328,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202512.html"
            },
            {
              "period": "2026-03",
              "value": 443243,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202603.html"
            },
            {
              "period": "2026-06",
              "value": 405374,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202606.html"
            },
            {
              "period": "2026-09",
              "value": 396155,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html"
            }
          ],
          "sourceUrl": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html",
          "dataUrl": "https://www.mof.go.jp/jgbs/reference/gbb/data.htm",
          "description": "日本中央政府籌資餘額，包含政府內部持有；不是合併後政府債務或淨債務。",
          "statName": "財務省國債及借入金現在高"
        },
        {
          "id": "bills",
          "label": "政府短期證券",
          "unit": "億日圓",
          "value": 688994,
          "period": "2026-09",
          "status": "季度末公布值",
          "observations": [
            {
              "period": "2024-12",
              "value": 971995,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202412.html"
            },
            {
              "period": "2025-03",
              "value": 938996,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202503.html"
            },
            {
              "period": "2025-06",
              "value": 1000996,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202506.html"
            },
            {
              "period": "2025-09",
              "value": 1004994,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202509.html"
            },
            {
              "period": "2025-12",
              "value": 1003996,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202512.html"
            },
            {
              "period": "2026-03",
              "value": 922995,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202603.html"
            },
            {
              "period": "2026-06",
              "value": 943994,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202606.html"
            },
            {
              "period": "2026-09",
              "value": 688994,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html"
            }
          ],
          "sourceUrl": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html",
          "dataUrl": "https://www.mof.go.jp/jgbs/reference/gbb/data.htm",
          "description": "日本中央政府籌資餘額，包含政府內部持有；不是合併後政府債務或淨債務。",
          "statName": "財務省國債及借入金現在高"
        },
        {
          "id": "debt-total",
          "label": "國債及借款合計",
          "unit": "億日圓",
          "value": 13233632,
          "period": "2026-09",
          "status": "季度末公布值",
          "observations": [
            {
              "period": "2024-12",
              "value": 13176365,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202412.html"
            },
            {
              "period": "2025-03",
              "value": 13237155,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202503.html"
            },
            {
              "period": "2025-06",
              "value": 13321872,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202506.html"
            },
            {
              "period": "2025-09",
              "value": 13335914,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202509.html"
            },
            {
              "period": "2025-12",
              "value": 13421720,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202512.html"
            },
            {
              "period": "2026-03",
              "value": 13438426,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202603.html"
            },
            {
              "period": "2026-06",
              "value": 13466833,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202606.html"
            },
            {
              "period": "2026-09",
              "value": 13233632,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html"
            }
          ],
          "sourceUrl": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html",
          "dataUrl": "https://www.mof.go.jp/jgbs/reference/gbb/data.htm",
          "description": "日本中央政府籌資餘額，包含政府內部持有；不是合併後政府債務或淨債務。",
          "statName": "財務省國債及借入金現在高"
        },
        {
          "id": "guarantees",
          "label": "政府擔保債務",
          "unit": "億日圓",
          "value": 262983,
          "period": "2026-09",
          "status": "季度末公布值",
          "observations": [
            {
              "period": "2024-12",
              "value": 294351,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202412.html"
            },
            {
              "period": "2025-03",
              "value": 286808,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202503.html"
            },
            {
              "period": "2025-06",
              "value": 279171,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202506.html"
            },
            {
              "period": "2025-09",
              "value": 272406,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202509.html"
            },
            {
              "period": "2025-12",
              "value": 275382,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202512.html"
            },
            {
              "period": "2026-03",
              "value": 272275,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202603.html"
            },
            {
              "period": "2026-06",
              "value": 274346,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202606.html"
            },
            {
              "period": "2026-09",
              "value": 262983,
              "status": "季度末公布值",
              "note": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html"
            }
          ],
          "sourceUrl": "https://www.mof.go.jp/jgbs/reference/gbb/202609.html",
          "dataUrl": "https://www.mof.go.jp/jgbs/reference/gbb/data.htm",
          "description": "政府擔保的其他債務，與中央政府國債及借款合計分開列示，不能當作同一合計的分項。",
          "statName": "財務省國債及借入金現在高"
        }
      ]
    }
  ]
};
