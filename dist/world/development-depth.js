import {createUsSurvivalBreakdown} from './us-establishment-survival.js?v=20261203-us-bed-breakdown';
import {createOtherSurvivalBreakdown} from './enterprise-survival-breakdown.js?v=20261203-more-survival';
import {coveredEconomies} from '../world-economy-data/europe-enterprise-survival-coverage.js?v=20261203-other-survival';
import {oecdSurvivalEconomies} from '../world-economy-data/oecd-enterprise-survival-coverage.js?v=20261203-other-survival';
import {oecdIndustrySurvivalEconomies} from '../world-economy-data/oecd-industry-survival-coverage.js?v=20261203-other-survival';

const developmentSeries = item => item.topic === 'development';

export function developmentDepthChapters(code) {
  const usa = code === 'USA';
  const uk = code === 'GBR';
  const australia = code === 'AUS';
  const newZealand = code === 'NZL';
  const malaysia = code === 'MYS';
  const eurostat = coveredEconomies.includes(code);
  const oecdNational = oecdSurvivalEconomies.includes(code);
  const oecdIndustry = oecdIndustrySurvivalEconomies.includes(code);
  const governmentDebtNote = {
    HKG: ' 香港的 BIS 政府債務口徑包括外匯基金。',
    CHN: ' 中國的一般政府債務用 IMF 估算，涵蓋範圍見註腳。'
  }[code] ?? '';
  return [
    {
      id: 'enterprise-dynamics',
      label: '企業存活與職位',
      description: ({
        NZL: '紐西蘭統計局按官方認定的企業出生批次，追蹤其後仍在統計範圍內的企業，並公布行業分項。數字按出生年份排列，資料表列明實際存活觀察年；全部數值屬暫定，可在往後發布時修訂。同批次表預設選有最多已公布年期的一批；各卡顯示該年期最新一批。',
        MYS: '馬來西亞統計局追蹤在公司委員會登記的公司；成立指當年新註冊，存活指仍未解散。個體商戶等未以公司形式註冊的業務不在範圍內。行業和州份分開公布，不能相加成兩維交叉數據。同批次表預設選有最多已公布年期的一批；各卡顯示該年期最新一批。'
      })[code] ?? (usa
        ? '美國人口普查局按企業及營業場所分開統計。一間已有的企業可以開設多個新場所。列出的新增職位只計指定類別開業時的職位，整體職位淨變化還要計及其他增聘、裁員及結業。勞工統計局另按開業批次追蹤有僱員的私人營業場所，顯示開業後仍有營運的比例。單一企業可以擁有多個場所，因此場所存活率與企業存活率口徑不同。'
        : uk
          ? '英國國家統計局追蹤有 VAT 或 PAYE 登記的企業，按成立批次公布一至五年存活率。企業可以開設多個營業場所，英國企業數字與美國場所數字口徑不同。'
          : australia
            ? '澳洲統計局按財政年度追蹤進入統計範圍的市場業務，進入包括新設及重新活躍；公布全國、行業及州／領地存活率。澳洲業務、英國企業與美國營業場所的統計對象各有不同。'
          : eurostat
            ? '歐盟統計局追蹤真正開始營運及結業的企業。新企業的受薪僱員與從業人數顯示新企業帶來的就業規模。整體淨職位變化還要計及原有企業增聘、裁員和結業。存活率按企業成立批次計算，資料表列明成立年份。'
            : oecdNational || oecdIndustry
              ? 'OECD 追蹤有僱員企業的成立批次；數據只涵蓋有申報的經濟體、年期和行業。各地最新觀察年不同，須按每項卡片的實際期間閱讀。'
            : '暫未取得此經濟體可核對的官方企業存活率；此章節保留資料缺口，日後有可靠來源才會加入。'),
      groupMissing: true,
      showYearReadings: true,
      readingsLabel: newZealand || malaysia ? '同一出生批次' : '同年讀數',
      createSupplement: usa ? createUsSurvivalBreakdown : () => createOtherSurvivalBreakdown(code),
      bundles: usa
        ? [
          ['development-enterprise-us', 'U.S. Census Bureau', developmentSeries],
          ['development-us-establishment-survival', 'BLS', developmentSeries]
        ]
        : uk
          ? [['development-enterprise-uk', 'ONS', developmentSeries]]
          : australia
            ? [['development-enterprise-au', 'ABS', developmentSeries]]
          : newZealand
            ? [['development-enterprise-nz', 'Stats NZ', developmentSeries]]
          : malaysia
            ? [['development-malaysia-enterprise-survival', 'DOSM', developmentSeries]]
          : eurostat
            ? [['development-enterprise', 'Eurostat', developmentSeries]]
            : oecdNational ? [['development-enterprise-oecd-survival', 'OECD', developmentSeries]] : []
    },
    {
      id: 'sector-debt',
      label: '各部門債務壓力',
      description: '債務佔 GDP 反映政府、住戶或企業借了幾多。還本付息佔收入反映每期供款壓力，宜跟同一經濟體過往比較。BIS 採用第四季數據。中央政府利息開支佔收入則按世界銀行所列財政年度。' + governmentDebtNote,
      groupMissing: true,
      showYearReadings: true,
      bundles: [
        ['development-sector-debt', 'BIS', developmentSeries],
        ['development-sector-debt-service', 'BIS', developmentSeries],
        ['fiscal', 'WDI', item => item.id === 'government-interest-revenue-share']
      ]
    },
    {
      id: 'opportunity',
      label: '地區及代際機會',
      description: '地區指標顯示同一經濟體內各地的機會差距。代際指標追蹤不同出生年代的人，觀察父母教育程度和子女教育成果的關係。',
      sections: [
        {
          id: 'regional-opportunity',
          label: '地區機會差距',
          description: '按同年已公布的 OECD 大區資料，比較最高和最低地區的收入、就業及寬頻接達。資料表列出兩端的地區、數值和覆蓋數目。地域邊界及資料覆蓋會影響差距。',
          groupMissing: true,
          showYearReadings: true,
          bundles: [['development-regional-opportunity', 'OECD', developmentSeries]]
        },
        {
          id: 'intergenerational-mobility',
          label: '代際教育流動',
          description: '例如 1980 代表 1980 至 1989 年出生的一組人。資料按父母兩人中教育程度較高的一方衡量家庭背景，並合併男女。',
          groupMissing: true,
          bundles: [['development-intergenerational', 'World Bank GDIM', developmentSeries]]
        }
      ]
    },
    {
      id: 'long-term-wealth',
      label: '長期財富',
      description: 'GDP 量度一年內的產出。這裏的財富按全國資產及負債估算，再換算成人均。用世界銀行的連鎖 2019 年美元看實質長期走勢，各分項應獨立閱讀。資料亦有別於家庭的資產淨值分布。',
      groupMissing: true,
      showYearReadings: true,
      bundles: [['development-wealth', 'CWON', developmentSeries]]
    }
  ];
}
