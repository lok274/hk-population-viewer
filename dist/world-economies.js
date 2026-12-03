import {dataCheckedAt} from './world/catalog.js?v=20261203-modules';
import {mountWorldDirectory} from './world/directory.js?v=20261203-modules';
import {mountWorldIndicators} from './world/indicators.js?v=20261203-modules';

const main = document.querySelector('#main');
const snapshotDate = main.querySelector('#snapshot-date');
snapshotDate.textContent = dataCheckedAt
  ? '快照核對日期：' + dataCheckedAt + ' · 各指標統計期間各自不同'
  : '各指標按 WDI 實際發布期間顯示';

const selectComparisonContinent = mountWorldIndicators(main);
mountWorldDirectory(main, selectComparisonContinent);
