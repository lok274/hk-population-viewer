const trackerUrl = 'https://fastpayments.worldbank.org/global-tracker';
const checkedAt = '2026-12-08';

// Country code, World Bank FASTT system name, official profile ID.
const trackerSystems = [
  ['ARE', 'Aani', 475],
  ['BOL', 'ACCL Simple', 552],
  ['MNG', 'ACH+', 393],
  ['ARM', 'Arca Pay', 607],
  ['AUS', 'Australian Payments Plus (AP+)', 466],
  ['MDA', 'Automated Domestic Payments System (ADPS) / Credit Transfer Instant (MIA)', 489],
  ['IDN', 'Bank Indonesia Fast Payment (BI-Fast)', 565],
  ['BTN', 'Bhutan Financial Switch (BFS) / Bhutan Interbank Real Time (BIRT)', 394],
  ['SVN', 'BIPS / SCT Inst', 412],
  ['BGR', 'Blink / SCT Inst', 513],
  ['CUW', 'CBCS IP-CSM（庫拉索、荷屬聖馬丁及波奈共用）', 526],
  ['SXM', 'CBCS IP-CSM（庫拉索、荷屬聖馬丁及波奈共用）', 526],
  ['LTU', 'CENTROlink', 550],
  ['DNK', 'Clearinginfrastrukturen / Straksclearing', 401],
  ['JOR', 'CliQ', 476],
  ['LKA', 'Common Electronic Fund Transfer Switch', 400],
  ['BEL', 'CORE / SCT Inst', 514],
  ['LVA', 'EKS / SCT Inst', 512],
  ['KOR', 'Electronic Banking Network', 543],
  ['SWZ', 'Eswatini Payment Switch (EPS)', 557],
  ['ETH', 'EthSwitch', 457],
  ['HRV', 'EuroNKS Inst', 496],
  ['ITA', 'Express / Jiffy', 440],
  ['POL', 'Express Elixir', 398],
  ['TUR', 'FAST (Instant and Continuous Transfer of Funds)', 383],
  ['SGP', 'Fast And Secure Transfers (FAST)', 477],
  ['GBR', 'Faster Payment Service (FPS)', 485],
  ['BHR', 'Fawri+ / Electronic Fund Transfer System (EFTS)', 479],
  ['USA', 'FedNow Service', 402],
  ['FJI', 'FIJICLEAR', 544],
  ['GHA', 'GhIPSS Instant Pay GIP', 505],
  ['HUN', 'GIROInstant RT24/7', 528],
  ['ABW', 'I-Pago / Instant Payments Clearing and Settlement Mechanism', 527],
  ['PSE', 'iBURAQ', 560],
  ['IND', 'Immediate Payment Service (IMPS)', 399],
  ['EGY', 'Instant Payment Network (IPN)', 480],
  ['KWT', 'Instant Payment Service / WAMD', 611],
  ['AZE', 'Instant Payment System (IPS)', 500],
  ['NLD', 'Instant Payments CSM / SCT Instant', 499],
  ['PHL', 'InstaPay / National Retail Payment System (NRPS)', 481],
  ['KAZ', 'Interbank System Open API', 530],
  ['CHN', 'Internet Banking Payment System (IBPS)', 482],
  ['ALB', 'IPSA', 653],
  ['GRC', 'IRIS / SCT Inst', 498],
  ['BLR', 'KROK', 641],
  ['LAO', 'LAPNet', 639],
  ['MDV', 'Maldives Instant Payment System (MIPS)', 415],
  ['ISR', 'MASAV FP', 445],
  ['MUS', 'Mauritius Central Automated Switch MauCAS', 508],
  ['PRT', 'MB WAY', 597],
  ['ISL', 'MBK / EXP', 385],
  ['OMN', 'Mobile Payment Clearing and Switching System', 564],
  ['BOL', 'Módulo de Liquidación Diferida / QR BCB', 488],
  ['ZMB', 'National Financial Switch NFS', 511],
  ['SLE', 'National Payments Switch (NPS)', 523],
  ['MWI', 'Natswitch', 506],
  ['SRB', 'NBS IPS Payment System', 379],
  ['NGA', 'NIBSS Instant Payment (NIP)', 503],
  ['GIN', 'NimbaPay', 637],
  ['CZE', 'Okamžité Platby', 551],
  ['VEN', 'Pago Movil Interbancario', 649],
  ['ZAF', 'PayShap', 510],
  ['KEN', 'Pesalink', 417],
  ['IRN', 'Pol', 651],
  ['FIN', 'POPS', 493],
  ['THA', 'PromptPay', 483],
  ['PAK', 'Raast', 396],
  ['ZAF', 'Real-Time Clearing (RTC)', 567],
  ['USA', 'Real-Time Payments RTP (TCH)', 486],
  ['CAN', 'Real-Time Rail', 645],
  ['MYS', 'Real-time Retail Payments Platform (RPP) / DuitNow QR', 413],
  ['COL', 'Redeban / Entre Cuentas', 554],
  ['SWE', 'RIX-INST', 591],
  ['RWA', 'RSwitch / eKash RNDPS', 518],
  ['SAU', 'Sarie', 484],
  ['ROU', 'SENT / SCT Inst', 390],
  ['CHE', 'SIC IP-Service', 529],
  ['BRA', 'Pix（SPI 即時支付基建）', 387],
  ['AGO', 'Sistema de Transferências Instantâneas (STI) / Kwanza Instantâneo (KWiK)', 549],
  ['ARG', 'Sistema Nacional de Pagos', 392],
  ['ESP', 'SNCE / SCT Inst', 380],
  ['MOZ', 'Sociedade Interbancaria De Mocambique SIMO', 509],
  ['SLB', 'SOLATS', 644],
  ['SOM', 'Somalia Instant Payment System', 566],
  ['MEX', 'SPEI / Cobro Digital (CoDi) and Dinero Móvil (DiMo)', 467],
  ['PRY', 'SPI', 418],
  ['NOR', 'Straks / Vipps', 397],
  ['TZA', 'Tanzania Instant Payment System TIPS', 504],
  ['UKR', 'The System of Electronic Payments (SEP)', 588],
  ['MNE', 'TIPS Clone', 635],
  ['BIH', 'TIPS Clone', 642],
  ['MKD', 'TIPS Clone', 656],
  ['XKX', 'TIPS-K', 658],
  ['URY', 'Toke Sistema de Pagos Minoristas', 472],
  ['CHL', 'Transferencias en Línea (TEF)', 538],
  ['PER', 'CCE Transferencias Interbancarias Inmediatas', 468],
  ['COL', 'Transfiya ACH', 556],
  ['IND', 'Unified Payments Interface (UPI)', 547],
  ['BOL', 'UNILINK', 553],
  ['COL', 'Visionamos', 555],
  ['ZWE', 'ZIPIT (Zimswitch Instant Payment Interchange Technology)', 437],
  ['LBY', 'LYPAY', 563]
];

const systemsByEconomy = new Map();
for (const [code, name, id] of trackerSystems) {
  if (!systemsByEconomy.has(code)) systemsByEconomy.set(code, []);
  systemsByEconomy.get(code).push({name, url: `https://fastpayments.worldbank.org/node/${id}`, id});
}
systemsByEconomy.set('HKG', [{
  name: '轉數快（FPS）', url: 'https://www.hkma.gov.hk/eng/key-functions/international-financial-centre/financial-market-infrastructure/faster-payment-system-fps',
  verified: '香港金管局：2018 年啟用，跨銀行和電子錢包，港元及人民幣，24 小時運作。'
}]);

const verified = new Map([
  [387, {url: 'https://www.bcb.gov.br/en/financialstability/pix_en',
    description: '巴西中央銀行：Pix 於 2020 年啟用，讓個人、企業和政府在任何日子即時付款或收款。'}]
]);

function element(tag, text) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  return node;
}

function renderPayments(code) {
  const wrap = element('div');
  wrap.append(element('p', '即時零售支付可讓收款方較快取得款項。名錄同時列出支付安排及基建；列名本身不能證明已全面投入使用。'));
  const systems = systemsByEconomy.get(code) || [];
  if (!systems.length) {
    wrap.append(element('p', '世界銀行 FASTT 名錄未提供此地可核對的境內系統名稱；這不代表當地沒有即時支付服務。'));
  } else {
    const list = element('ul');
    list.className = 'world-payment-list';
    for (const system of systems) {
      const item = element('li'), link = element('a', system.name);
      link.href = system.url;
      item.append(link);
      const detail = system.verified || verified.get(system.id)?.description;
      if (detail) item.append(element('p', detail));
      else if (system.id === 645) item.append(element('p', '世界銀行條目標示資料尚未提供，不能據此判定已投入使用。'));
      else item.append(element('p', '世界銀行 FASTT 名錄列載；營運狀態及使用範圍請核對官方條目。'));
      if (verified.has(system.id)) {
        const authority = element('a', '主管機關說明 ↗');
        authority.href = verified.get(system.id).url;
        item.append(authority);
      }
      list.append(item);
    }
    wrap.append(list);
  }
  const source = element('p', `名錄核對：${checkedAt}。`);
  const link = element('a', '世界銀行 FASTT 全球名錄 ↗');
  link.href = trackerUrl;
  source.append(' ', link);
  wrap.append(source);
  return wrap;
}

export const paymentChapter = {id: 'fast-payments', label: '即時支付', render: renderPayments};
