const sources = {
  inflation: { title: '政府統計處：表 510-60001', url: 'https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001' },
  unemployment: { title: '政府統計處：表 210-06101', url: 'https://www.censtatd.gov.hk/tc/web_table.html?id=210-06101' },
  earnings: { title: '政府統計處：表 210-06319', url: 'https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319' },
  trade: { title: '政府統計處：表 410-50001', url: 'https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001' },
};

const checkedOn = '2026-11-30';
const inflation = {
  "checkedOn": "2026-11-30",
  "annual": [
    {
      "period": {
        "year": 2020
      },
      "value": 0.3,
      "unit": "%",
      "status": "表列數字",
      "basis": "全年平均綜合消費物價指數較上年",
      "source": {
        "title": "政府統計處：表 510-60001",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001"
      }
    },
    {
      "period": {
        "year": 2021
      },
      "value": 1.6,
      "unit": "%",
      "status": "表列數字",
      "basis": "全年平均綜合消費物價指數較上年",
      "source": {
        "title": "政府統計處：表 510-60001",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001"
      }
    },
    {
      "period": {
        "year": 2022
      },
      "value": 1.9,
      "unit": "%",
      "status": "表列數字",
      "basis": "全年平均綜合消費物價指數較上年",
      "source": {
        "title": "政府統計處：表 510-60001",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001"
      }
    },
    {
      "period": {
        "year": 2023
      },
      "value": 2.1,
      "unit": "%",
      "status": "表列數字",
      "basis": "全年平均綜合消費物價指數較上年",
      "source": {
        "title": "政府統計處：表 510-60001",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001"
      }
    },
    {
      "period": {
        "year": 2024
      },
      "value": 1.7,
      "unit": "%",
      "status": "表列數字",
      "basis": "全年平均綜合消費物價指數較上年",
      "source": {
        "title": "政府統計處：表 510-60001",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001"
      }
    },
    {
      "period": {
        "year": 2025
      },
      "value": 1.4,
      "unit": "%",
      "status": "表列數字",
      "basis": "全年平均綜合消費物價指數較上年",
      "source": {
        "title": "政府統計處：表 510-60001",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001"
      }
    }
  ],
  "latestYoY": {
    "period": {
      "year": 2026,
      "month": 10
    },
    "value": 2.2,
    "unit": "%",
    "status": "表列數字",
    "basis": "綜合消費物價指數較2025年10月",
    "source": {
      "title": "政府統計處：表 510-60001",
      "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001"
    }
  },
  "latestIndex": {
    "period": {
      "year": 2026,
      "month": 10
    },
    "value": 111.8,
    "unit": "指數（2019年10月至2020年9月=100）",
    "status": "表列數字",
    "basis": "2026年10月綜合消費物價指數水平",
    "source": {
      "title": "政府統計處：表 510-60001",
      "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=510-60001"
    }
  }
};
const unemployment = {
  "checkedOn": "2026-11-30",
  "rolling": [
    {
      "period": {
        "year": 2026,
        "startYear": 2026,
        "startMonth": 3,
        "endMonth": 5
      },
      "value": 3.7,
      "unit": "%",
      "status": "表列數字",
      "basis": "經季節性調整；該三個月期間的失業人口佔勞動人口比例",
      "source": {
        "title": "政府統計處：表 210-06101",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06101"
      }
    },
    {
      "period": {
        "year": 2026,
        "startYear": 2026,
        "startMonth": 4,
        "endMonth": 6
      },
      "value": 3.7,
      "unit": "%",
      "status": "表列數字",
      "basis": "經季節性調整；該三個月期間的失業人口佔勞動人口比例",
      "source": {
        "title": "政府統計處：表 210-06101",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06101"
      }
    },
    {
      "period": {
        "year": 2026,
        "startYear": 2026,
        "startMonth": 5,
        "endMonth": 7
      },
      "value": 3.7,
      "unit": "%",
      "status": "表列數字",
      "basis": "經季節性調整；該三個月期間的失業人口佔勞動人口比例",
      "source": {
        "title": "政府統計處：表 210-06101",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06101"
      }
    },
    {
      "period": {
        "year": 2026,
        "startYear": 2026,
        "startMonth": 6,
        "endMonth": 8
      },
      "value": 3.8,
      "unit": "%",
      "status": "表列數字",
      "basis": "經季節性調整；該三個月期間的失業人口佔勞動人口比例",
      "source": {
        "title": "政府統計處：表 210-06101",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06101"
      }
    },
    {
      "period": {
        "year": 2026,
        "startYear": 2026,
        "startMonth": 7,
        "endMonth": 9
      },
      "value": 3.9,
      "unit": "%",
      "status": "表列數字",
      "basis": "經季節性調整；該三個月期間的失業人口佔勞動人口比例",
      "source": {
        "title": "政府統計處：表 210-06101",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06101"
      }
    },
    {
      "period": {
        "year": 2026,
        "startYear": 2026,
        "startMonth": 8,
        "endMonth": 10
      },
      "value": 3.8,
      "unit": "%",
      "status": "臨時數字",
      "basis": "經季節性調整；該三個月期間的失業人口佔勞動人口比例",
      "source": {
        "title": "政府統計處：表 210-06101",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06101"
      }
    }
  ]
};
const earnings = {
  "checkedOn": "2026-11-30",
  "total": [
    {
      "period": {
        "year": 2021,
        "quarter": 1
      },
      "value": 17700,
      "unit": "港元／月",
      "status": "表列數字",
      "basis": "第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）：合計",
      "source": {
        "title": "政府統計處：表 210-06319",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319"
      }
    },
    {
      "period": {
        "year": 2022,
        "quarter": 1
      },
      "value": 18000,
      "unit": "港元／月",
      "status": "表列數字",
      "basis": "第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）：合計",
      "source": {
        "title": "政府統計處：表 210-06319",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319"
      }
    },
    {
      "period": {
        "year": 2023,
        "quarter": 1
      },
      "value": 20000,
      "unit": "港元／月",
      "status": "表列數字",
      "basis": "第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）：合計",
      "source": {
        "title": "政府統計處：表 210-06319",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319"
      }
    },
    {
      "period": {
        "year": 2024,
        "quarter": 1
      },
      "value": 20000,
      "unit": "港元／月",
      "status": "表列數字",
      "basis": "第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）：合計",
      "source": {
        "title": "政府統計處：表 210-06319",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319"
      }
    },
    {
      "period": {
        "year": 2025,
        "quarter": 1
      },
      "value": 20000,
      "unit": "港元／月",
      "status": "表列數字",
      "basis": "第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）：合計",
      "source": {
        "title": "政府統計處：表 210-06319",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319"
      }
    },
    {
      "period": {
        "year": 2026,
        "quarter": 1
      },
      "value": 20900,
      "unit": "港元／月",
      "status": "表列數字",
      "basis": "第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）：合計",
      "source": {
        "title": "政府統計處：表 210-06319",
        "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319"
      }
    }
  ],
  "female": {
    "period": {
      "year": 2026,
      "quarter": 1
    },
    "value": 18000,
    "unit": "港元／月",
    "status": "表列數字",
    "basis": "第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）：女性",
    "source": {
      "title": "政府統計處：表 210-06319",
      "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319"
    }
  },
  "male": {
    "period": {
      "year": 2026,
      "quarter": 1
    },
    "value": 25000,
    "unit": "港元／月",
    "status": "表列數字",
    "basis": "第一季每月就業收入中位數（不包括農曆年花紅／雙糧，名義金額）：男性",
    "source": {
      "title": "政府統計處：表 210-06319",
      "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=210-06319"
    }
  }
};
const trade = {
  "checkedOn": "2026-11-30",
  "monthly": [
    {
      "imports": {
        "period": {
          "year": 2026,
          "month": 3
        },
        "value": 707484,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品進口貨值（到岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      },
      "exports": {
        "period": {
          "year": 2026,
          "month": 3
        },
        "value": 618401,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品整體出口貨值（離岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      }
    },
    {
      "imports": {
        "period": {
          "year": 2026,
          "month": 4
        },
        "value": 650368,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品進口貨值（到岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      },
      "exports": {
        "period": {
          "year": 2026,
          "month": 4
        },
        "value": 620884,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品整體出口貨值（離岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      }
    },
    {
      "imports": {
        "period": {
          "year": 2026,
          "month": 5
        },
        "value": 655377,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品進口貨值（到岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      },
      "exports": {
        "period": {
          "year": 2026,
          "month": 5
        },
        "value": 611198,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品整體出口貨值（離岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      }
    },
    {
      "imports": {
        "period": {
          "year": 2026,
          "month": 6
        },
        "value": 693037,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品進口貨值（到岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      },
      "exports": {
        "period": {
          "year": 2026,
          "month": 6
        },
        "value": 641085,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品整體出口貨值（離岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      }
    },
    {
      "imports": {
        "period": {
          "year": 2026,
          "month": 7
        },
        "value": 677405,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品進口貨值（到岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      },
      "exports": {
        "period": {
          "year": 2026,
          "month": 7
        },
        "value": 672518,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品整體出口貨值（離岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      }
    },
    {
      "imports": {
        "period": {
          "year": 2026,
          "month": 8
        },
        "value": 739093,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品進口貨值（到岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      },
      "exports": {
        "period": {
          "year": 2026,
          "month": 8
        },
        "value": 667851,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品整體出口貨值（離岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      }
    },
    {
      "imports": {
        "period": {
          "year": 2026,
          "month": 9
        },
        "value": 808903,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品進口貨值（到岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      },
      "exports": {
        "period": {
          "year": 2026,
          "month": 9
        },
        "value": 762570,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品整體出口貨值（離岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      }
    },
    {
      "imports": {
        "period": {
          "year": 2026,
          "month": 10
        },
        "value": 783838,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品進口貨值（到岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      },
      "exports": {
        "period": {
          "year": 2026,
          "month": 10
        },
        "value": 764545,
        "unit": "百萬港元",
        "status": "表列數字",
        "basis": "當月商品整體出口貨值（離岸價）",
        "source": {
          "title": "政府統計處：表 410-50001",
          "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
        }
      }
    }
  ],
  "importYoY": {
    "period": {
      "year": 2026,
      "month": 10
    },
    "value": 56.2,
    "unit": "%",
    "status": "表列數字",
    "basis": "與2025年10月比較",
    "source": {
      "title": "政府統計處：表 410-50001",
      "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
    }
  },
  "exportYoY": {
    "period": {
      "year": 2026,
      "month": 10
    },
    "value": 65.6,
    "unit": "%",
    "status": "表列數字",
    "basis": "與2025年10月比較",
    "source": {
      "title": "政府統計處：表 410-50001",
      "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
    }
  },
  "balance": {
    "period": {
      "year": 2026,
      "month": 10
    },
    "value": -19293,
    "unit": "百萬港元",
    "status": "表列數字",
    "basis": "2026年10月商品整體出口貨值減商品進口貨值（官方表列；分項四捨五入後相減可能不同）",
    "source": {
      "title": "政府統計處：表 410-50001",
      "url": "https://www.censtatd.gov.hk/tc/web_table.html?id=410-50001"
    }
  }
};

const domains = { inflation, unemployment, earnings, trade };
const validYear = year => Number.isInteger(year) && year > 0;
const validMonth = month => Number.isInteger(month) && month >= 1 && month <= 12;
function requirePeriod(period, kind, path) {
  if (!period || !validYear(period.year) ||
      (kind === 'month' && !validMonth(period.month)) ||
      (kind === 'quarter' && (!Number.isInteger(period.quarter) || period.quarter < 1 || period.quarter > 4)) ||
      (kind === 'rolling' && (!validMonth(period.startMonth) || !validMonth(period.endMonth) || !validYear(period.startYear ?? period.year) || period.year * 12 + period.endMonth - ((period.startYear ?? period.year) * 12 + period.startMonth) !== 2))) {
    throw new Error(`${path}: invalid calendar period`);
  }
}
function requireObservation(row, kind, unit, source, path) {
  requirePeriod(row?.period, kind, `${path}.period`);
  if (!Number.isFinite(row.value) || row.unit !== unit ||
      typeof row.status !== 'string' || !row.status.trim() ||
      typeof row.basis !== 'string' || !row.basis.trim() ||
      row.source?.url !== source.url || row.source?.title !== source.title) {
    throw new Error(`${path}: invalid value, unit, status, basis or official source`);
  }
}
function requireSeries(rows, kind, unit, source, path) {
  if (!Array.isArray(rows) || rows.length === 0) throw new Error(`${path}: empty series`);
  let previous = -1;
  rows.forEach((row, index) => {
    requireObservation(row, kind, unit, source, `${path}[${index}]`);
    const period = row.period;
    const order = period.year * 100 + (period.month ?? period.quarter ?? period.endMonth ?? 0);
    if (order <= previous) throw new Error(`${path}: periods must be unique and ascending`);
    previous = order;
  });
}
function validate(key, data) {
  if (data.checkedOn !== checkedOn) throw new Error(`${key}: source check date missing`);
  const source = sources[key];
  if (key === 'inflation') {
    requireSeries(data.annual, 'year', '%', source, 'inflation.annual');
    requireObservation(data.latestYoY, 'month', '%', source, 'inflation.latestYoY');
    requireObservation(data.latestIndex, 'month', '指數（2019年10月至2020年9月=100）', source, 'inflation.latestIndex');
    if (data.annual.length !== 6 || data.annual.some((row, index) => index && row.period.year !== data.annual[index - 1].period.year + 1) ||
        data.latestYoY.period.year !== data.latestIndex.period.year || data.latestYoY.period.month !== data.latestIndex.period.month) {
      throw new Error('inflation: incomplete annual or monthly series');
    }
  } else if (key === 'unemployment') {
    requireSeries(data.rolling, 'rolling', '%', source, 'unemployment.rolling');
    if (data.rolling.length !== 6 || data.rolling.some((row, index) => index &&
      row.period.year * 12 + row.period.endMonth !== data.rolling[index - 1].period.year * 12 + data.rolling[index - 1].period.endMonth + 1)) {
      throw new Error('unemployment: incomplete rolling series');
    }
  } else if (key === 'earnings') {
    requireSeries(data.total, 'quarter', '港元／月', source, 'earnings.total');
    requireObservation(data.female, 'quarter', '港元／月', source, 'earnings.female');
    requireObservation(data.male, 'quarter', '港元／月', source, 'earnings.male');
    if (data.total.length !== 6 || data.total.some((row, index) => (index && row.period.year !== data.total[index - 1].period.year + 1) || row.period.quarter !== 1) ||
        data.female.period.year !== data.total.at(-1).period.year || data.female.period.quarter !== 1 ||
        data.male.period.year !== data.total.at(-1).period.year || data.male.period.quarter !== 1) {
      throw new Error('earnings: incomplete first-quarter series');
    }
  } else if (key === 'trade') {
    requireSeries(data.monthly.map(row => row.imports), 'month', '百萬港元', source, 'trade.imports');
    requireSeries(data.monthly.map(row => row.exports), 'month', '百萬港元', source, 'trade.exports');
    requireObservation(data.importYoY, 'month', '%', source, 'trade.importYoY');
    requireObservation(data.exportYoY, 'month', '%', source, 'trade.exportYoY');
    requireObservation(data.balance, 'month', '百萬港元', source, 'trade.balance');
    data.monthly.forEach((row, index) => {
      if (row.imports.period.year !== row.exports.period.year || row.imports.period.month !== row.exports.period.month ||
          (index && row.imports.period.year * 12 + row.imports.period.month !== data.monthly[index - 1].imports.period.year * 12 + data.monthly[index - 1].imports.period.month + 1)) {
        throw new Error(`trade.monthly[${index}]: unmatched periods`);
      }
    });
    if (data.monthly.length !== 8 || [data.importYoY, data.exportYoY, data.balance].some(row =>
      row.period.year !== data.monthly.at(-1).imports.period.year || row.period.month !== data.monthly.at(-1).imports.period.month)) {
      throw new Error('trade: incomplete monthly observations');
    }
  }
  return data;
}

export function getIndicator(key) {
  if (!Object.hasOwn(domains, key)) throw new Error(`Unknown indicator: ${key}`);
  return validate(key, domains[key]);
}

