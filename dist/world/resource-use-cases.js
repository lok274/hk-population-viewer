export const resourceUseCases = {
  KOR: {
    title: '韓國由入口原油到煉油和石化',
    steps: [
      {
        label: '入口原油',
        text: '國際能源署的 2025 年報告指出，韓國自 2023 年起已無本地石油生產，原油靠油輪入口。',
        source: {
          label: '國際能源署《韓國能源政策評估 2025》',
          url: 'https://www.iea.org/files/b3a8a809-6cd0-4e12-bbc3-8069f4679d6a/Korea2025.pdf#page=42'
        }
      },
      {
        label: '煉油、供應本地及出口',
        text: '煉油廠將原油加工成汽油、柴油和航空燃油等產品。這些產品供本地使用，亦有出口。',
        source: {
          label: '國際能源署《韓國能源政策評估 2025》',
          url: 'https://www.iea.org/files/b3a8a809-6cd0-4e12-bbc3-8069f4679d6a/Korea2025.pdf#page=41'
        }
      },
      {
        label: '供應石化原料',
        text: '韓國亦入口石腦油和液化石油氣。化工及石化業會將石油產品用作製造原料，和運輸業將燃油用來推動車輛的用途有別。',
        source: {
          label: '國際能源署《韓國能源政策評估 2025》',
          url: 'https://www.iea.org/files/b3a8a809-6cd0-4e12-bbc3-8069f4679d6a/Korea2025.pdf#page=42'
        }
      }
    ]
  },
  BRA: {
    title: '巴西淡水用於灌溉、供水及工業',
    steps: [
      {
        label: '按用途取水',
        text: '巴西國家水務局統計了農業灌溉、居民供水及工業等用途。按該局估算，2024 年農業灌溉佔全國總取水量 50.3%。',
        source: {
          label: '巴西國家水務局《2025 年水資源報告》',
          url: 'https://conjuntura2025.ana.gov.br/usos-da-agua.html'
        }
      },
      {
        label: '灌溉稻田',
        text: '稻米是巴西灌溉用水最多的作物。常見做法是在種植期間維持田面水層。2022／23 年度，逾七成灌溉稻田面積位於南里奧格蘭德州。',
        source: {
          label: '巴西國家水務局《2025 年水資源報告》',
          url: 'https://conjuntura2025.ana.gov.br/usos-da-agua.html'
        }
      }
    ]
  },
  CHL: {
    title: '智利銅礦的本地加工與出口',
    steps: [
      {
        label: '開採及初步加工',
        text: '銅礦石可經選礦製成銅精礦，即提高含銅量的中間產品。智利 2025 年礦山產量按含銅量計為 538.82 萬公噸，包含精礦及直接從礦石提取的高純度陰極銅。',
        source: {
          label: '智利銅業委員會月報表 16',
          url: 'https://boletin.cochilco.cl/productos/boletin.asp?anio=2026&mes=08&tabla=tabla21'
        }
      },
      {
        label: '本地冶煉與精煉',
        text: '精礦可送到冶煉廠，之後再精煉成純度較高的銅。2025 年冶煉產量為 82.10 萬公噸，精煉銅總量為 167.12 萬公噸。兩項均按含銅量計，精煉總量也包括經浸出工序直接提取的陰極銅。',
        source: {
          label: '智利銅業委員會月報表 16',
          url: 'https://boletin.cochilco.cl/productos/boletin.asp?anio=2026&mes=08&tabla=tabla21'
        }
      },
      {
        label: '出口精礦及成品',
        text: '智利亦出口銅精礦，供買方進一步加工。2025 年出口表按產品分列含銅量，包括精礦在內的散裝銅產品，以及粗銅和精煉銅。',
        source: {
          label: '智利銅業委員會 2025 年銅出口表',
          url: 'https://boletin.cochilco.cl/productos/boletin.asp?anio=2026&mes=07&tabla=tabla29_1'
        }
      }
    ]
  },
  NOR: {
    title: '挪威沿岸養殖三文魚再出口',
    steps: [
      {
        label: '利用峽灣水域',
        text: '挪威北部有多個峽灣，沿岸海水溫度適合養殖。這些自然條件有利於當地發展水產養殖。',
        source: {
          label: '挪威統計局《北方經濟 2025》',
          url: 'https://www.ssb.no/natur-og-miljo/miljoregnskap/artikler/the-economy-of-the-north--econor-2025/_/attachment/inline/272dc674-b6ee-44ef-85d6-7900a445123d%3Aa2e5f3ad50def1799825100a4b86b1a167a41823/SA180_ECONOR2025_low.pdf#page=88'
        }
      },
      {
        label: '養殖三文魚銷量',
        text: '2025 年挪威養殖三文魚銷量約 175 萬公噸，按原條魚重量計。',
        source: {
          label: '挪威漁業局 2025 年養殖銷量',
          url: 'https://www.fiskeridir.no/nyheter/okt-salg-for-akvakulturnaeringen-i-2025'
        }
      },
      {
        label: '按鮮凍方式出口',
        text: '養殖三文魚可在新鮮或冷藏狀態出口，也可以冷凍後出口。挪威統計局按週分列兩類的出口重量和每公斤價格。',
        source: {
          label: '挪威統計局養殖三文魚出口表 03024',
          url: 'https://www.ssb.no/en/statbank1/table/03024'
        }
      }
    ]
  }
};
