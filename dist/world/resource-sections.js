import {resourceUseChapter} from './resource-use.js?v=20261203-development-profile';

const physicalResources = series => series.topic === 'resources';

export const resourceChapter = {
  id: 'resources',
  label: '自然資源',
  description: '展開下列分項，可查看當地有哪些資源、開採量和資源收益。每項會列明統計範圍、實際期間和官方來源。缺數表示收錄來源未有可用數字。',
  sections: [
    resourceUseChapter,
    {
      id: 'resources-land-water', label: '土地、森林與淡水',
      description: '可更新淡水資源是長期水量估計。取水量和用水壓力衡量用水需求及環境負擔。',
      bundles: [
        ['resources', 'WDI', series => series.resourceGroup === 'land-water'],
        ['geography', 'WDI', series => series.id === 'agricultural-land'],
        ['environment', 'WDI', series => ['forest', 'water-stress'].includes(series.id)]
      ]
    },
    {
      id: 'resources-fisheries', label: '漁業與水產養殖',
      description: '捕撈和養殖數字衡量實際產量。魚類種群的存量及健康要參考漁業評估。',
      bundles: [['resources', 'WDI', series => series.resourceGroup === 'fisheries']]
    },
    {
      id: 'resources-fuels', label: '石油、天然氣與煤',
      description: '產量衡量一段時間的開採量。已探明儲量會隨開採、探勘、價格和可用技術而改變。',
      groupMissing: true,
      bundles: [
        ['physical-fuel-resources', 'EIA', physicalResources],
        ['physical-fuel-reserves', 'BGR', physicalResources]
      ]
    },
    {
      id: 'resources-minerals', label: '礦產產量與儲量',
      description: '儲量是來源估計在當時條件下可經濟開採的部分。各種礦物的單位、品位和統計範圍各有不同。',
      groupMissing: true,
      bundles: [['physical-mineral-resources', 'USGS', physicalResources]]
    },
    {
      id: 'resources-rents', label: '資源收益與耗減',
      description: '資源租值是估計的生產價值扣除生產成本所得。世銀以 GDP 或國民總收入的比例顯示相關指標，各自列明分母。',
      bundles: [['resources', 'WDI', series => series.resourceGroup === 'rents']]
    }
  ]
};
