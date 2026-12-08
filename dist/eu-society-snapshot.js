export const euSociety = {
  "checkedAt": "2026-12-08",
  "topics": [
    {
      "id": "living",
      "label": "生活負擔",
      "items": [
        {
          "id": "income",
          "label": "等價可支配收入中位數",
          "unit": "購買力標準／人／年",
          "description": "按住戶規模調整的收入中位數；購買力標準是用以消除各地價格差異的共同單位，不是實際領取歐元。",
          "dataset": "ilc_di03",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/ilc_di03/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_di03?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&age=TOTAL&sex=T&statinfo=MED_EI&unit=PPS",
          "observations": [
            {
              "period": "2016",
              "value": 16462,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 16567,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 16938,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 17480,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 17917,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 18025,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 18714,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 19903,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 21245,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 22638,
              "flag": ""
            }
          ],
          "value": 22638,
          "period": "2025",
          "flag": ""
        },
        {
          "id": "gini",
          "label": "收入堅尼系數",
          "unit": "0–100",
          "description": "等價可支配收入分布；0 表示完全平均，100 表示最不平均。",
          "dataset": "ilc_di12",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/ilc_di12/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_di12?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&age=TOTAL&statinfo=GINI_HND",
          "observations": [
            {
              "period": "2016",
              "value": 30.6,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 30.3,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 30.4,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 30.1,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 30.0,
              "flag": "b"
            },
            {
              "period": "2021",
              "value": 30.2,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 29.6,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 29.6,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 29.4,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 29.2,
              "flag": ""
            }
          ],
          "value": 29.2,
          "period": "2025",
          "flag": ""
        },
        {
          "id": "poverty",
          "label": "貧窮或社會排斥風險",
          "unit": "%",
          "description": "包括處於貧窮風險、嚴重物質及社會匱乏或低工作強度住戶的人；重疊者只計一次，並非單純貧窮率。",
          "dataset": "ilc_peps01n",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/ilc_peps01n/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_peps01n?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=PC&age=TOTAL&sex=T",
          "observations": [
            {
              "period": "2016",
              "value": 23.7,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 22.4,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 21.7,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 21.1,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 21.5,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 21.7,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 21.6,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 21.3,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 21.0,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 20.9,
              "flag": ""
            }
          ],
          "value": 20.9,
          "period": "2025",
          "flag": ""
        },
        {
          "id": "overcrowding",
          "label": "擠迫居住人口比例",
          "unit": "%",
          "description": "按房間數及住戶組成計算的擠迫比例，反映居住人口而非住宅數量。",
          "dataset": "ilc_lvho05a",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho05a/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_lvho05a?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=PC&rskpovth=TOTAL&age=TOTAL&sex=T",
          "observations": [
            {
              "period": "2016",
              "value": 17.9,
              "flag": "e"
            },
            {
              "period": "2017",
              "value": 17.5,
              "flag": "e"
            },
            {
              "period": "2018",
              "value": 17.1,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 17.1,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 17.4,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 17.3,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 16.8,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 16.8,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 16.9,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 16.8,
              "flag": ""
            }
          ],
          "value": 16.8,
          "period": "2025",
          "flag": ""
        },
        {
          "id": "housing-cost",
          "label": "住屋成本過重人口比例",
          "unit": "%",
          "description": "住屋成本超過可支配收入 40% 的人口比例；成本及收入均扣除住屋津貼，不是租金中位數。",
          "dataset": "ilc_lvho07c",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/ilc_lvho07c/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ilc_lvho07c?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=PC&tenure=TOTAL",
          "observations": [
            {
              "period": "2016",
              "value": 10.9,
              "flag": "e"
            },
            {
              "period": "2017",
              "value": 10.1,
              "flag": "e"
            },
            {
              "period": "2018",
              "value": 9.6,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 9.4,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 7.8,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 8.7,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 8.7,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 8.8,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 8.2,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 7.6,
              "flag": ""
            }
          ],
          "value": 7.6,
          "period": "2025",
          "flag": ""
        }
      ]
    },
    {
      "id": "education",
      "label": "教育",
      "items": [
        {
          "id": "primary",
          "label": "小學在學人數",
          "unit": "人",
          "description": "按 ISCED 2011 第 1 級統計，涵蓋公立及私立、全日制及兼讀學生。",
          "dataset": "educ_uoe_enra01",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/educ_uoe_enra01/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/educ_uoe_enra01?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=NR&worktime=TOTAL&isced11=ED1&sector=TOT_SEC&sex=T",
          "observations": [
            {
              "period": "2016",
              "value": 24420195,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 24485811,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 24512837,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 24466752,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 23303771,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 23175464,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 23033249,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 23244993,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 23209840,
              "flag": ""
            },
            {
              "period": "2025",
              "value": null,
              "flag": ""
            }
          ],
          "value": 23209840,
          "period": "2024",
          "flag": ""
        },
        {
          "id": "secondary-lower",
          "label": "初中在學人數",
          "unit": "人",
          "description": "按 ISCED 2011 第 2 級統計，不等於各國本地學制名稱。",
          "dataset": "educ_uoe_enra01",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/educ_uoe_enra01/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/educ_uoe_enra01?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=NR&worktime=TOTAL&isced11=ED2&sector=TOT_SEC&sex=T",
          "observations": [
            {
              "period": "2016",
              "value": 18154284,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 18209695,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 18273248,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 18284020,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 19006199,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 18869433,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 18944724,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 19107686,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 19007010,
              "flag": ""
            },
            {
              "period": "2025",
              "value": null,
              "flag": ""
            }
          ],
          "value": 19007010,
          "period": "2024",
          "flag": ""
        },
        {
          "id": "secondary-upper",
          "label": "高中在學人數",
          "unit": "人",
          "description": "按 ISCED 2011 第 3 級統計，包含普通及職業教育。",
          "dataset": "educ_uoe_enra01",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/educ_uoe_enra01/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/educ_uoe_enra01?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=NR&worktime=TOTAL&isced11=ED3&sector=TOT_SEC&sex=T",
          "observations": [
            {
              "period": "2016",
              "value": 17637504,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 17641831,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 17651213,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 17572632,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 17856154,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 18068289,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 18229991,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 18278259,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 18529996,
              "flag": ""
            },
            {
              "period": "2025",
              "value": null,
              "flag": ""
            }
          ],
          "value": 18529996,
          "period": "2024",
          "flag": ""
        },
        {
          "id": "tertiary-attain",
          "label": "25–64 歲高等教育程度比例",
          "unit": "%",
          "description": "勞動力調查中 25–64 歲人口達高等教育程度的比例，並非在學率。",
          "dataset": "edat_lfse_03",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/edat_lfse_03/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/edat_lfse_03?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&sex=T&age=Y25-64&unit=PC&isced11=ED5-8",
          "observations": [
            {
              "period": "2016",
              "value": 29.1,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 29.9,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 30.7,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 31.7,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 32.8,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 33.6,
              "flag": "b"
            },
            {
              "period": "2022",
              "value": 34.2,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 35.1,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 35.9,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 36.9,
              "flag": ""
            }
          ],
          "value": 36.9,
          "period": "2025",
          "flag": ""
        }
      ]
    },
    {
      "id": "health",
      "label": "醫療與健康",
      "items": [
        {
          "id": "life",
          "label": "出生時預期壽命",
          "unit": "歲",
          "description": "按該年死亡率推算的平均壽命，並非對個人壽命的預測。",
          "dataset": "demo_mlexpec",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_mlexpec?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=YR&sex=T&age=Y_LT1",
          "observations": [
            {
              "period": "2015",
              "value": 80.5,
              "flag": "b"
            },
            {
              "period": "2016",
              "value": 80.7,
              "flag": "be"
            },
            {
              "period": "2017",
              "value": 80.7,
              "flag": "be"
            },
            {
              "period": "2018",
              "value": 80.8,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 81.1,
              "flag": "be"
            },
            {
              "period": "2020",
              "value": 80.3,
              "flag": "bep"
            },
            {
              "period": "2021",
              "value": 80.0,
              "flag": "bep"
            },
            {
              "period": "2022",
              "value": 80.6,
              "flag": "bep"
            },
            {
              "period": "2023",
              "value": 81.2,
              "flag": "bep"
            },
            {
              "period": "2024",
              "value": 81.5,
              "flag": "ep"
            }
          ],
          "value": 81.5,
          "period": "2024",
          "flag": "ep"
        },
        {
          "id": "life-female",
          "label": "女性出生時預期壽命",
          "unit": "歲",
          "description": "按該年女性死亡率推算的出生時預期壽命。",
          "dataset": "demo_mlexpec",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_mlexpec?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=YR&sex=F&age=Y_LT1",
          "observations": [
            {
              "period": "2015",
              "value": 83.3,
              "flag": "b"
            },
            {
              "period": "2016",
              "value": 83.5,
              "flag": "be"
            },
            {
              "period": "2017",
              "value": 83.4,
              "flag": "be"
            },
            {
              "period": "2018",
              "value": 83.5,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 83.8,
              "flag": "be"
            },
            {
              "period": "2020",
              "value": 83.1,
              "flag": "bep"
            },
            {
              "period": "2021",
              "value": 82.8,
              "flag": "bep"
            },
            {
              "period": "2022",
              "value": 83.2,
              "flag": "bep"
            },
            {
              "period": "2023",
              "value": 83.9,
              "flag": "bep"
            },
            {
              "period": "2024",
              "value": 84.1,
              "flag": "ep"
            }
          ],
          "value": 84.1,
          "period": "2024",
          "flag": "ep"
        },
        {
          "id": "life-male",
          "label": "男性出生時預期壽命",
          "unit": "歲",
          "description": "按該年男性死亡率推算的出生時預期壽命。",
          "dataset": "demo_mlexpec",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/demo_mlexpec/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_mlexpec?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=YR&sex=M&age=Y_LT1",
          "observations": [
            {
              "period": "2015",
              "value": 77.7,
              "flag": "b"
            },
            {
              "period": "2016",
              "value": 77.8,
              "flag": "be"
            },
            {
              "period": "2017",
              "value": 77.9,
              "flag": "be"
            },
            {
              "period": "2018",
              "value": 78.0,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 78.3,
              "flag": "be"
            },
            {
              "period": "2020",
              "value": 77.4,
              "flag": "bep"
            },
            {
              "period": "2021",
              "value": 77.1,
              "flag": "bep"
            },
            {
              "period": "2022",
              "value": 77.8,
              "flag": "bep"
            },
            {
              "period": "2023",
              "value": 78.6,
              "flag": "bep"
            },
            {
              "period": "2024",
              "value": 78.9,
              "flag": "ep"
            }
          ],
          "value": 78.9,
          "period": "2024",
          "flag": "ep"
        },
        {
          "id": "unmet-medical",
          "label": "因費用、距離或輪候未獲醫療檢查",
          "unit": "%",
          "description": "16 歲或以上人士自報因費用、路程或輪候而有未獲滿足的醫療檢查需要；不代表全部醫療需要。",
          "dataset": "hlth_silc_08",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/hlth_silc_08/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/hlth_silc_08?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=PC&quant_inc=TOTAL&reason=TXP_TFAR_WLIST&age=Y_GE16&sex=T",
          "observations": [
            {
              "period": "2016",
              "value": 2.8,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 1.6,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 1.8,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 1.7,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 1.9,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 2.0,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 2.2,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 2.4,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 2.5,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 2.4,
              "flag": ""
            }
          ],
          "value": 2.4,
          "period": "2025",
          "flag": ""
        }
      ]
    },
    {
      "id": "security",
      "label": "社會保障",
      "items": [
        {
          "id": "benefits",
          "label": "社會保障福利支出",
          "unit": "佔 GDP %",
          "description": "ESSPROS 社會保障福利支出佔 GDP，並非政府總開支；包括公共與私人機構。",
          "dataset": "spr_exp_func",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/spr_exp_func/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/spr_exp_func?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&spdeps=SPR&spfunc=TOTAL&unit=PC_GDP",
          "observations": [
            {
              "period": "2016",
              "value": 27.08,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 26.67,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 26.5,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 26.65,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 30.01,
              "flag": "p"
            },
            {
              "period": "2021",
              "value": 28.42,
              "flag": "p"
            },
            {
              "period": "2022",
              "value": 26.72,
              "flag": "p"
            },
            {
              "period": "2023",
              "value": 26.64,
              "flag": "p"
            },
            {
              "period": "2024",
              "value": 27.29,
              "flag": "p"
            },
            {
              "period": "2025",
              "value": 27.49,
              "flag": "e"
            }
          ],
          "value": 27.49,
          "period": "2025",
          "flag": "e"
        },
        {
          "id": "old-benefits",
          "label": "老年福利支出",
          "unit": "佔 GDP %",
          "description": "按社會保障功能分類的老年福利支出，不能直接當成某一種退休金。",
          "dataset": "spr_exp_func",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/spr_exp_func/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/spr_exp_func?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&spdeps=SPR&spfunc=OLD&unit=PC_GDP",
          "observations": [
            {
              "period": "2016",
              "value": 11.05,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 10.96,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 10.96,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 11.01,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 11.93,
              "flag": "p"
            },
            {
              "period": "2021",
              "value": 11.35,
              "flag": "p"
            },
            {
              "period": "2022",
              "value": 10.93,
              "flag": "p"
            },
            {
              "period": "2023",
              "value": 11.03,
              "flag": "p"
            },
            {
              "period": "2024",
              "value": 11.32,
              "flag": "p"
            },
            {
              "period": "2025",
              "value": 11.41,
              "flag": "e"
            }
          ],
          "value": 11.41,
          "period": "2025",
          "flag": "e"
        },
        {
          "id": "family-benefits",
          "label": "家庭及子女福利支出",
          "unit": "佔 GDP %",
          "description": "按社會保障功能分類的家庭及子女福利支出。",
          "dataset": "spr_exp_func",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/spr_exp_func/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/spr_exp_func?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&spdeps=SPR&spfunc=FAM&unit=PC_GDP",
          "observations": [
            {
              "period": "2016",
              "value": 2.22,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 2.22,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 2.21,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 2.24,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 2.5,
              "flag": "p"
            },
            {
              "period": "2021",
              "value": 2.36,
              "flag": "p"
            },
            {
              "period": "2022",
              "value": 2.29,
              "flag": "p"
            },
            {
              "period": "2023",
              "value": 2.31,
              "flag": "p"
            },
            {
              "period": "2024",
              "value": 2.4,
              "flag": "p"
            },
            {
              "period": "2025",
              "value": 2.39,
              "flag": "e"
            }
          ],
          "value": 2.39,
          "period": "2025",
          "flag": "e"
        }
      ]
    },
    {
      "id": "environment",
      "label": "環境",
      "items": [
        {
          "id": "ghg",
          "label": "溫室氣體排放",
          "unit": "百萬噸二氧化碳當量",
          "description": "排放不含土地使用、土地使用變化及林業（LULUCF）和備忘項目；不同氣體按二氧化碳當量計。",
          "dataset": "env_air_gge",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/env_air_gge/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/env_air_gge?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=MIO_T&airpol=GHG&src_crf=TOTX4_MEMO",
          "observations": [
            {
              "period": "2015",
              "value": 3794.26408,
              "flag": ""
            },
            {
              "period": "2016",
              "value": 3796.9214,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 3821.1727,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 3732.81091,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 3574.48357,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 3280.87575,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 3452.6816,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 3359.59802,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 3088.34664,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 3017.18798,
              "flag": ""
            }
          ],
          "value": 3017.18798,
          "period": "2024",
          "flag": ""
        }
      ]
    },
    {
      "id": "energy",
      "label": "能源",
      "items": [
        {
          "id": "renewables",
          "label": "可再生能源佔最終能源消耗",
          "unit": "%",
          "description": "可再生能源佔最終能源總消耗的比例，不等同發電比例。",
          "dataset": "nrg_ind_ren",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/nrg_ind_ren/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ind_ren?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&nrg_bal=REN&unit=PC",
          "observations": [
            {
              "period": "2016",
              "value": 17.978,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 18.411,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 19.096,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 19.887,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 22.038,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 21.897,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 23.003,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 24.579,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 25.241,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 26.2,
              "flag": "p"
            }
          ],
          "value": 26.2,
          "period": "2025",
          "flag": "p"
        },
        {
          "id": "renewables-electricity",
          "label": "可再生能源佔電力消耗",
          "unit": "%",
          "description": "可再生能源在電力消耗的比例，口徑與全部最終能源不同。",
          "dataset": "nrg_ind_ren",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/nrg_ind_ren/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_ind_ren?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&nrg_bal=REN_ELC&unit=PC",
          "observations": [
            {
              "period": "2016",
              "value": 30.172,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 31.104,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 32.134,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 34.086,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 37.408,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 37.793,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 41.239,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 45.397,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 47.503,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 49.9,
              "flag": "p"
            }
          ],
          "value": 49.9,
          "period": "2025",
          "flag": "p"
        }
      ]
    },
    {
      "id": "technology",
      "label": "科研與數碼",
      "items": [
        {
          "id": "rd",
          "label": "研發支出佔 GDP",
          "unit": "%",
          "description": "全社會內部研發支出佔 GDP，包含企業、政府、大學及非營利機構。",
          "dataset": "rd_e_gerdtot",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/rd_e_gerdtot/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/rd_e_gerdtot?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&sectperf=TOTAL&unit=PC_GDP",
          "observations": [
            {
              "period": "2016",
              "value": 2.1,
              "flag": "e"
            },
            {
              "period": "2017",
              "value": 2.14,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 2.17,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 2.2,
              "flag": "e"
            },
            {
              "period": "2020",
              "value": 2.28,
              "flag": "e"
            },
            {
              "period": "2021",
              "value": 2.23,
              "flag": "e"
            },
            {
              "period": "2022",
              "value": 2.22,
              "flag": "e"
            },
            {
              "period": "2023",
              "value": 2.25,
              "flag": "e"
            },
            {
              "period": "2024",
              "value": 2.25,
              "flag": "e"
            },
            {
              "period": "2025",
              "value": 2.23,
              "flag": "e"
            }
          ],
          "value": 2.23,
          "period": "2025",
          "flag": "e"
        },
        {
          "id": "rd-business",
          "label": "企業研發支出",
          "unit": "百萬歐元",
          "description": "企業部門內部研發支出，名義金額，未扣除物價。",
          "dataset": "rd_e_gerdtot",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/rd_e_gerdtot/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/rd_e_gerdtot?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&sectperf=BES&unit=MIO_EUR",
          "observations": [
            {
              "period": "2016",
              "value": 174106.975,
              "flag": "e"
            },
            {
              "period": "2017",
              "value": 186689.919,
              "flag": "e"
            },
            {
              "period": "2018",
              "value": 196586.944,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 207889.761,
              "flag": "e"
            },
            {
              "period": "2020",
              "value": 203519.198,
              "flag": "e"
            },
            {
              "period": "2021",
              "value": 218320.24,
              "flag": "e"
            },
            {
              "period": "2022",
              "value": 238964.475,
              "flag": "e"
            },
            {
              "period": "2023",
              "value": 259525.296,
              "flag": "e"
            },
            {
              "period": "2024",
              "value": 270598.916,
              "flag": "e"
            },
            {
              "period": "2025",
              "value": 277383.976,
              "flag": "e"
            }
          ],
          "value": 277383.976,
          "period": "2025",
          "flag": "e"
        },
        {
          "id": "rd-higher",
          "label": "高等教育研發支出",
          "unit": "百萬歐元",
          "description": "高等教育部門內部研發支出，名義金額。",
          "dataset": "rd_e_gerdtot",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/rd_e_gerdtot/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/rd_e_gerdtot?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&sectperf=HES&unit=MIO_EUR",
          "observations": [
            {
              "period": "2016",
              "value": 58939.938,
              "flag": "e"
            },
            {
              "period": "2017",
              "value": 61014.875,
              "flag": "e"
            },
            {
              "period": "2018",
              "value": 63696.321,
              "flag": "e"
            },
            {
              "period": "2019",
              "value": 66482.436,
              "flag": "e"
            },
            {
              "period": "2020",
              "value": 67889.423,
              "flag": "e"
            },
            {
              "period": "2021",
              "value": 72028.909,
              "flag": "e"
            },
            {
              "period": "2022",
              "value": 77197.754,
              "flag": "e"
            },
            {
              "period": "2023",
              "value": 83149.038,
              "flag": "e"
            },
            {
              "period": "2024",
              "value": 87714.797,
              "flag": "e"
            },
            {
              "period": "2025",
              "value": 92776.251,
              "flag": "e"
            }
          ],
          "value": 92776.251,
          "period": "2025",
          "flag": "e"
        },
        {
          "id": "internet",
          "label": "住戶家中可上網比例",
          "unit": "%",
          "description": "至少有一名 16–74 歲成員的受訪住戶中，家中可上網的比例；不代表網速或所有住戶。",
          "dataset": "isoc_ci_in_h",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/isoc_ci_in_h/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_ci_in_h?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=PC_HH&hhtyp=TOTAL",
          "observations": [
            {
              "period": "2016",
              "value": 84.21,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 85.81,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 87.94,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 89.68,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 91.3,
              "flag": "e"
            },
            {
              "period": "2021",
              "value": 92.3,
              "flag": "b"
            },
            {
              "period": "2022",
              "value": 92.44,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 93.09,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 94.19,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 94.76,
              "flag": ""
            }
          ],
          "value": 94.76,
          "period": "2025",
          "flag": ""
        }
      ]
    },
    {
      "id": "transport",
      "label": "交通",
      "items": [
        {
          "id": "aviation",
          "label": "航空乘客人次",
          "unit": "人次",
          "description": "Eurostat 對歐盟內及國內航線盡量排除重複計算；同一人搭乘不同航班可多次計，並非獨立旅客人數。",
          "dataset": "avia_paoc",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/avia_paoc/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/avia_paoc?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&unit=PAS&tra_meas=PAS_CRD&tra_cov=TOTAL&schedule=TOTAL",
          "observations": [
            {
              "period": "2016",
              "value": 871695782,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 938854476,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 998365956,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 1035119832,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 276738788,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 374782077,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 816699952,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 964172570,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 1042254691,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 1093605497,
              "flag": ""
            }
          ],
          "value": 1093605497,
          "period": "2025",
          "flag": ""
        }
      ]
    },
    {
      "id": "safety",
      "label": "公共安全",
      "items": [
        {
          "id": "road-deaths",
          "label": "道路意外死亡率",
          "unit": "每百萬居民",
          "description": "道路交通意外死亡人數按居民人口計算；並非所有意外或傷者數。",
          "dataset": "tran_sf_roadus",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/tran_sf_roadus/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/tran_sf_roadus?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&sex=T&age=TOTAL&unit=P_MHAB&pers_cat=TOTAL",
          "observations": [
            {
              "period": "2015",
              "value": 55,
              "flag": ""
            },
            {
              "period": "2016",
              "value": 54,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 53,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 52,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 51,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 42,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 45,
              "flag": ""
            },
            {
              "period": "2022",
              "value": 46,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 46,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 44,
              "flag": ""
            }
          ],
          "value": 44,
          "period": "2024",
          "flag": ""
        }
      ]
    },
    {
      "id": "culture",
      "label": "文化",
      "items": [
        {
          "id": "culture-employment",
          "label": "文化就業人數",
          "unit": "千人",
          "description": "文化就業包含文化行業及文化職業的就業人士，依歐盟勞動力調查統計；不是文化參與人次。",
          "dataset": "cult_emp_sex",
          "sourceUrl": "https://ec.europa.eu/eurostat/databrowser/view/cult_emp_sex/default/table?lang=en",
          "dataUrl": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/cult_emp_sex?lang=EN&geo=EU27_2020&sinceTimePeriod=2015&freq=A&sex=T&unit=THS_PER",
          "observations": [
            {
              "period": "2016",
              "value": 7732.4,
              "flag": ""
            },
            {
              "period": "2017",
              "value": 7959.0,
              "flag": ""
            },
            {
              "period": "2018",
              "value": 8040.6,
              "flag": ""
            },
            {
              "period": "2019",
              "value": 8176.5,
              "flag": ""
            },
            {
              "period": "2020",
              "value": 7976.2,
              "flag": ""
            },
            {
              "period": "2021",
              "value": 8212.3,
              "flag": "b"
            },
            {
              "period": "2022",
              "value": 8580.1,
              "flag": ""
            },
            {
              "period": "2023",
              "value": 8645.1,
              "flag": ""
            },
            {
              "period": "2024",
              "value": 8770.9,
              "flag": ""
            },
            {
              "period": "2025",
              "value": 8885.7,
              "flag": ""
            }
          ],
          "value": 8885.7,
          "period": "2025",
          "flag": ""
        }
      ]
    }
  ]
};
