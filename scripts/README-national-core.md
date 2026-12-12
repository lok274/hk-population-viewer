# 各地政府官方核心數據

`dist/world-national-core-{gbr,can,aus,bra}.js` 分國保存人口、GDP、物價及失業的固定快照。`dist/world-national-core.js` 以 `getNationalCore(economyCode, topic)` 按需載入及驗證一個主題，回傳 `{checkedAt,economyCode,topic,series}`。主題鍵為 `population`、`economy`、`prices`、`labour`。這些是各地原表的**並列資料**，不覆寫全球 WDI 同年比較，也不把不同貨幣、基期、年率化方式或調查人口硬湊成一條可比數列。

各系列保留 `labelZh`、`geography`、`frequency`、`unit`、`seasonalAdjustment`、`priceBasis`、`annualization`、`definition`、`source` 與逐期 `observations`。空值為 `null`，另有 `missingReason`；數值為零才是真正的零。`checkedAt` 只在快照內容改變時更新。`status: unspecified` 指原表未給逐筆發布旗標，不代表最終數字。英國 ONS CSV 的單一發布日存於 `source.versionDate`，**不是**每一筆歷史觀測的初次發布日；加拿大 WDS 的 `releaseTime` 是該觀測在目前官方服務中的發布／更新時間，也不是初次發布日。澳洲 API 不給逐筆發布日，留 `null`。

| 經濟體 | 主題及原表 | 實際口徑 |
|---|---|---|
| 英國 GBR | [ONS UKPOP](https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/timeseries/ukpop/pop)、[YBHA](https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ybha/pn2)、[D7G7](https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7g7/mm23)、[MGSX](https://www.ons.gov.uk/employmentandlabourmarket/peoplenotinwork/unemployment/timeseries/mgsx/lms) | 6 月 30 日通常居住人口；季度現價 GDP 為季調百萬英鎊當季金額；CPI 是全項目十二個月變動率；失業率為 16 歲以上、季調、三個月移動期間。人口新近年度可能屬暫定估計，不能只看年份當成最終數字。 |
| 加拿大 CAN | [人口表 17-10-0005-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1710000501)、[GDP 表 36-10-0104-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3610010401)、[CPI 表 18-10-0004-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000401)、[勞動表 14-10-0287-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410028701) | 人口是 **7 月 1 日**估計，WDS 年度代碼的 `01-01` 不是實際估計日；GDP 為季調並按年率表示的季度現價百萬加元水平，不能當成當季實際支出；CPI 為未季調、2002＝100 的指數；失業率為 15 歲以上季調月度比例。 |
| 澳洲 AUS | [人口季報 Table 1](https://www.abs.gov.au/statistics/people/population/national-state-and-territory-population/latest-release)、[國民帳目](https://www.abs.gov.au/statistics/economy/national-accounts/australian-national-accounts-national-income-expenditure-and-product/latest-release)、[CPI](https://www.abs.gov.au/statistics/economy/price-indexes-and-inflation/consumer-price-index-australia/latest-release)、[勞動人口](https://www.abs.gov.au/statistics/labour/employment-and-unemployment/labour-force-australia/latest-release) | 人口官方工作簿 `310101.xlsx` 的 `A2133251W` 是季末澳洲估計常住人口，單位**千人、一位小數**，與新聞稿精確到個人的值不同；GDP 是當季現價百萬澳元季調水平，非年率化；新完整月度 CPI 是**八個首府城市加權平均**、原始指數、2025 年 9 月＝100；失業率為 15 歲以上月度季調值。 |
| 巴西 BRA | [IBGE 人口表 6579](https://sidra.ibge.gov.br/tabela/6579)、[GDP 量指數表 1621](https://sidra.ibge.gov.br/tabela/1621)、[IPCA 表 1737](https://sidra.ibge.gov.br/tabela/1737)、[PNAD 失業表 4099](https://sidra.ibge.gov.br/tabela/4099) | 年度估計常住人口；GDP 是經季節調整的**1995 年平均＝100 的量指數**，不是 GDP 金額或增長；IPCA 為過去十二個月變動率；PNAD 固定季度的 14 歲以上失業率不是移動三月調查。IBGE 人口原表未提供 2022、2023 年數值，快照明確留 `null`，不插值。 |

## 官方擷取與核對

- 英國 `scripts/national_core_gbr_can_aus.py` 使用 ONS 每條時間序列頁提供的公開 `generator?format=csv` 原表，核對 CDID、來源資料集、單位及發布版本；人口取最近 10 年、GDP 最近 40 季、CPI 與失業最近 60 個月。人口更新時再核對 ONS 最新暫定與正式年中人口公報的參照年份：只有暫定公報較新且與最新數值同年，該筆才標為 `provisional`；來源及參照年份不吻合時保留舊快照並要求覆核。公報連結記於 `source.statusUrl`。ONS 月度失業率沿用原表月份標籤，不解作單月調查數字。
- 加拿大同一程式使用 [Statistics Canada WDS](https://www.statcan.gc.ca/en/developers/wds/user-guide) 的 `getDataFromVectorsAndLatestNPeriods`。固定並核對向量 `466668`（人口）、`62305783`（GDP）、`41690973`（CPI）、`2062815`（失業），連同產品 ID、完整座標、頻率及比例因子。窗口依次為 10 年、40 季、60 月、60 月。WDS 的 `p`／`r` 旗標分別保留為 preliminary／revised；未標示的維持 unspecified。status/symbol/security 欄若令值缺失，保留 `null` 與來源碼；未知旗標使更新失敗並待人核對。
- 澳洲 GDP、CPI、失業使用 [ABS SDMX Data API](https://www.abs.gov.au/statistics/application-programming-interfaces-apis/data-api-user-guide/using-api) 的 CSV，固定並核對完整資料流版本、維度、單位、基期。人口改讀最新官方頁的 Table 1 XLSX，因 `ERP_Q` API 在 2026 年 12 月核對時只到 2025 年第三季，較 2026 年第一季官方發布落後。工作簿找不到、欄位 ID 改變或來源重新定義時會失敗並保留舊快照。澳洲新月度 CPI 自 2025 年開始，現有不足 60 期就只顯示實有期數。
- 巴西 `scripts/national_core_brazil.py` 使用 IBGE SIDRA 公開 API，核對表／變數／分類／期間及單位；人口缺的兩年明示。擷取時使用官方 `last N` 查詢，但寫入快照的 `source.dataUrl` 改成**固定首末期間**，日後來源新增年度時，仍可重開與該版快照對應的原始區間。四地的原始指標定義、最新期間和官方來源必須在每次 PR 審核時對照。

執行 `python scripts/national_core_gbr_can_aus.py --write` 與 `python scripts/national_core_brazil.py --write` 才會覆寫快照；不帶 `--write` 只核對候選。三地更新器各國獨立處理，某一官方來源失敗時保留該國上次審核快照，其他國家仍可產生候選。同一期間的數值或狀態變化會在日誌列出 `review:`；先前非空觀測被撤回、整條系列消失或最新期倒退時，保留舊快照並報錯，不自動改成缺數。窗口自然向前滾動而移除最舊一期，不算撤回。

三地更新器亦檢查最近有值期間的時間距離：年度最長 18 個月、季度 12 個月、月度 8 個月。若官方端點停止更新或改版後只留下舊系列，更新流程會報錯，避免「每日執行成功」卻一直顯示失效資料。

`.github/workflows/refresh-national-core.yml` 每日核對四地來源；有變動時保存候選與日誌，並用 `automation/national-core/` 開立或更新**待審草稿 PR**。來源失敗時，即使快照沒有變動，也會保存來源日誌；巴西同年修訂或疑似撤回另存 JSON 審核附件。若同一次執行有候選 PR，PR 內會連到巴西審核附件。PR 不會自行合併或部署。審核須確認首末期、舊期修訂、人口範圍、價格基期、季調和 GDP 年率化，以及缺值原因。來源失敗會使工作流報錯；已發布快照維持原值。合併後由既有 GitHub Pages 流程發布。
