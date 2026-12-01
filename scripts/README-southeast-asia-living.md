# 東南亞住戶開支及工資購買力

用 `python scripts/update_southeast_asia_living.py --write` 讀取馬來西亞和新加坡官方資料。需要 `openpyxl==3.1.5` 讀取 OpenDOSM 的工作簿。數據檢查器按來源及主題獨立保留快照。來源失敗、格式改動或已公布紀錄消失時，保留該組舊資料並報錯。可用的新值或同年修訂照常提出待審 PR。新版快照需包含兩地四組資料，兩國保留各自原本的定義、年份和精度。

- [馬來西亞實質工資](https://open.dosm.gov.my/data-catalogue/wages_real_state_citizen)讀取 OpenDOSM CSV 的 `Malaysia` 全國列，中位及平均月薪為 2010 年價格。對象是 15–64 歲馬來西亞公民僱員的主職，故不能當作全部工作人士收入。
- [馬來西亞住戶開支](https://open.dosm.gov.my/publications/household_expenditure_2024)監測 OpenDOSM 的 `household_expenditure_YYYY` 發布頁並核對官方 XLSX 的表 1.5、全國百分比欄和 13 類。2022 年選用 [DOSM 2024 年報告 Exhibit 8](https://www.dosm.gov.my/uploads/release-content/file_20260312101549.pdf#page=114) 的歷史比較值，人工維護並列明來源。該表及原 2022 年報告均列餐飲住宿 16.1%，2024 年發布摘要寫 16.9%，快照採比較表。調查只在特定年份發布，查不到較新的年度發布頁不代表開支為零。
- [新加坡年度工資變動](https://stats.mom.gov.sg/statistics/income/annual-wage-changes/)核對年度表的實質總工資及基本工資按年變動，涵蓋至少有 10 名僱員的私營機構內連續受僱至少一年的全職居民僱員。已驗證過並移出官方移動時間窗口的觀測保留。新加坡人力部的[實質月入中位數](https://stats.mom.gov.sg/statistics/income/)取最新年中按年數值，包含全職自僱及僱員，保留暫定標誌。若某個暫定數值移出摘要，須以原報告核對其後的修訂。兩組統計的母體不同，分開呈現。
- [新加坡住戶開支](https://data.gov.sg/datasets/d_b019b2a59996e9c7dd926898e16a7412/view)採用 SingStat 約五年一輪的住戶調查。住房包括自住物業估算租金，食物和餐飲合計。只選同層大類，核對總和及原始列名，不加總父類與子類。

更新工作流只在快照變動時提出待審 PR。資料仍可能因原表移動、基期或分類修訂需要人工核對。每筆馬來西亞開支可追溯到指定年度的資料來源。
