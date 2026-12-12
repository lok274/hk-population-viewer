# 全球經濟體資料與更新

全球頁有 134 項世界銀行 World Development Indicators（WDI）系列。其中 104 項沿用 `update_southeast_asia.py` 的定義及中文說明，另有 30 項全球專用 WDI 系列。全球工作流直接核對專用系列的上游機構和原文定義。全球同年比較亦提供 14 項 UNdata 聯合國能源統計系列。逐經濟體頁另有聯合國 SDG、世界銀行 WGI、美國 EIA、USGS 及德國 BGR 資料。

## 程式結構

`dist/world-economies.js` 是全球總覽入口，`dist/world-economy.js` 是逐經濟體頁入口。兩個入口把畫面交給 `dist/world/` 的模組。地圖及目錄、同年比較及官方匯總、逐頁章節各自管理自己的畫面和操作。`catalog.js` 提供經濟體名稱、導覽網址和指標分類。`resource-sections.js` 集中定義自然資源章節的名稱、說明、資料來源及缺數顯示。`snapshots.js` 按需讀取本地快照。表格和官方來源卡片由 `dist/world-economy-ui.js` 繪製。`line-chart.js` 繪製全球數據頁的折線圖。產業背景及企業五年財務走勢由 `scripts/world_industry_studies.py` 直接寫入 HTML，在圖上標示年份和原始數值。

`python scripts/world_data_coverage.py` 會按每項 WDI 系列所列歷史窗口，列出全球 217 地及四個重點經濟體、歐盟 27 國、東南亞 11 國的有值覆蓋。每日全球更新亦把摘要寫入工作流頁。這只顯示覆蓋，不能把官方沒有公布的值當作程式漏收；是否漏收須用同一 WDI 版本的官方原表與快照核對。

香港、美國、中國內地、日本、歐盟 27 國及東南亞 11 國的本地總覽，只放一個通往對應逐經濟體頁的「全球可比資料」入口，不複製整套數據。歐盟及歐元區總覽連到 `index.html?aggregate=EUU|EMU#aggregates` 的世界銀行官方匯總；東南亞沒有在此自行製作區域總量。各地官方數據與全球共同系列繼續分開列來源、期間與定義。

逐經濟體主題先顯示最多四項有值指標，其餘有值及缺數項目分別放在可展開區塊；所有原始表格、期間與來源仍在指標卡內。全球比較的地球、排行、表格及最多四地的自選對照共用指標、年份和洲別。切換洲別時保留已選名單，範圍外的經濟體會標明「篩選範圍外」。`?view=selected&indicator=<id>&year=<YYYY>&compare=<ISO3,ISO3>` 可直接開啟同一組對照。

逐經濟體頁頂部的四張數據速覽卡由 `generate_world_economy_pages.py` 從現有 WDI 人口、實質 GDP 增長、物價及 ILO 模型失業率快照抽取，輸出 `dist/world-economy-highlights.js`。首頁地球及選區摘要使用同年比較的已選指標及年份；沒有輪廓的地區可用首頁搜尋欄選取。逐經濟體頁速覽沿用各系列自己的最新年份和核對日期；缺數保持缺數，折線在缺值處斷開。全球更新工作流重建頁面時會同步重建此檔，不能手改速覽數字。每張迷你圖使用自身縱軸，只可看該系列走勢，不能以線條高度比較不同指標。

逐經濟體頁的七個主要主題另有按需產生的「一同看」：使用同一 WDI 版本中最近的共同年份並列兩項原值；缺同年資料時各顯示自己的最近年份及不可直接比較的提醒。解讀只幫讀者按人口結構、產出與人均值、就業與參與、貧窮與分布、產業佔比、排放及健康等角度讀圖，不聲稱同時變動代表因果，亦不代替五地獨立頁的人手分析。實作與維護規則見 [數據解讀說明](README-analysis.md#其餘逐經濟體的共用解讀)。

## 各地政府原表與跨國彙編

逐經濟體頁按主題顯示來源類別。WDI 是世界銀行跨國彙編；快照中的上游機構清單屬整項指標，不能當作該經濟體某年的政府原表證明。香港、美國、中國內地及日本已有經核對的本地政府快照，`dist/world/national-official.js` 會按需讀取最多四項，在 WDI 圖表以外另列實際期間、單位、狀態和原始發布連結。美國由 ACS 原始計數計算的住屋比例會顯示計算依據；香港及美國社會頁的環境和健康數值則從同站靜態頁讀取。這些本地數值不會寫入 WDI 跨國排行或世界匯總。

其餘經濟體及未有核對同口徑原表的指標，保留 WDI／聯合國等原值，逐卡標明來源。各地原表可能使用不同人口範圍、統計期間、季調及修訂方法，不可僅憑指標名稱相近便替換。新增本地系列須記錄原表網址、發布機構、地理及統計範圍、期間、單位、調整方式、狀態和更新方法；候選變動由既有工作流建立待審 PR，來源異常時保留舊快照。此層目前並未涵蓋全部 217 個經濟體的每項政府原表。

各來源的 Python 更新程式負責各自的下載和驗證。`scripts/world_snapshot.py` 共用快照路徑、讀寫格式和十年期間計算。`scripts/generate_world_economy_pages.py` 讀取共用目錄，並組合地理、產業、事件和文化的各自輸出。世界銀行自然資源系列定義集中在 `scripts/world_resource_wdi.py`，由 WDI 更新器統一驗證及擷取。新增自然資源來源時，在對應更新程式加入定義，再在 `resource-sections.js` 登記快照。GitHub Pages 直接發布 `dist/`。

## 即時零售支付

逐經濟體頁的 `#fast-payments` 使用 `dist/world/fast-payments.js` 的 2026-12-08 人工核對名錄。主要來源是[世界銀行 FASTT 全球名錄](https://fastpayments.worldbank.org/global-tracker)及其逐系統條目；香港 FPS 另以[香港金管局](https://www.hkma.gov.hk/eng/key-functions/international-financial-centre/financial-market-infrastructure/faster-payment-system-fps)核對，巴西 Pix 另以[巴西中央銀行](https://www.bcb.gov.br/en/financialstability/pix_en)核對。FASTT 列出系統、安排及部分尚未公布資料的項目，列名不能直接當作已營運；名錄未列出名稱也不等於當地沒有服務。此章節沒有支付量、滲透率或跨境可用性指標。

FASTT 網站的資料下載端點在更新器環境回傳 403，現時不自動刷新此名錄。更新時從官方名錄和主管機關條目逐項核對經濟體代碼、系統名稱、營運狀態及連結，透過待審 PR 修改本地快照；不能憑名錄頁的新增項目自行標示已投入使用。

## 經濟體與洲別

世界銀行 /country 端點列出各經濟體和匯總類別。全球逐國頁只包括有官方區域分類的 217 個經濟體；不把匯總組別當作國家。洲別依聯合國 M49 地理區域表：非洲、亞洲、歐洲、大洋洲、北美洲、南美洲和南極洲。中美洲及加勒比地區歸入北美洲。世界銀行的 Channel Islands 及 Kosovo 代碼分別用 CHI、XKX；因 M49 沒有相同的合併代碼，在對照表內明確歸入歐洲。新增的世界銀行經濟體若沒有 M49 對照，更新會失敗並保留舊資料，須先核對官方地理分類。

洲別只用於地圖與目錄瀏覽，不代表世界銀行提供七大洲匯總數。世界、世銀地理區域和收入組別數值直接取自 WDI 官方匯總系列，不自行加總國家數據。世銀不同指標的匯總方法可能不同。

首頁是唯一的地區導覽地圖。全站頂部按七大洲進入 `world-economies.html?continent=<洲別>#countries`，並以同一洲別篩選經濟體目錄及同年比較；目錄內不再重複顯示洲別按鈕或地圖。舊 `#continents` 錨點仍指向經濟體目錄。南極洲在現有世界銀行經濟體名單內沒有條目，頁面顯示空結果。首頁同一地球兼作選區及同年比較，並與排行、表格共用同一份數據。

## 快照欄位與期間

dist/world-economies-catalog.js 保存經濟體、洲別、世界銀行地區／收入組別及座標。dist/world-economy-data/ 按主題保存 WDI 指標，讓頁面只載入目前選擇的主題。每項系列保留 WDI 指標碼、單位、中文說明、來源網址、上游資料機構、原文定義、資料庫更新日期，以及經濟體和官方匯總組別的觀測值。

每個系列顯示該系列最近可用年度起的十個曆年。更新時重讀最近 12 年；若某系列最新資料較舊，以該系列的小型補充查詢讀齊十年窗口並核對修訂。缺值保留 null，不補零、不插值；每筆觀測保留 WDI 狀態和腳註。lastupdated 是 WDI 資料庫版本日期，不是單筆觀測的發布日期。

## 更新與審核

執行 `python scripts/update_world_economies.py --write`，讀取 WDI 並寫入已驗證的候選快照。執行 `python scripts/generate_world_economy_pages.py --write`，按目錄及共用模板重建靜態經濟體頁面。每日 GitHub Actions 依次核對各官方來源再重建頁面。快照、頁面、M49 核對紀錄或 WDI 疑似撤回紀錄改變時會建立待審 PR。已存在同類 PR 時，工作流會保存新的候選檔案。

更新器核對 217 個經濟體、M49 洲別對照、官方區域及收入組別、WDI 指標身份、API 分頁、單一資料庫版本、年份、單位、數值、狀態和腳註。若舊快照中非空的觀測在新回應中消失，受影響系列沿用舊值並令工作流失敗；其他已核實變更仍可產生候選 PR。任何沒有舊快照的設定系列若無法取得有效來源，拒絕寫入不完整初始快照。

WDI 更新會為舊期間的數值或註記修訂，以及原本有值但新回應變成缺數的觀測，產生 `world-wdi-observation-review` 工作流核對檔。逐筆記錄來源、系列代碼、經濟體、期間、舊值、新值或缺數、狀態、註記及兩版 WDI 日期。疑似撤回時整條受影響系列保留舊快照並報錯；另在 `scripts/reviews/world-wdi-withdrawals.json` 保存不含每日核對日期的待審紀錄。同一疑似撤回若只更新 WDI 資料庫日期，紀錄保留首次偵測到該變動的版本，避免每日改寫。即使沒有其他數據變動，這份紀錄也能形成候選 PR。官方資料暫時失敗時保留尚未能重查的待審紀錄；成功重查後如數值恢復，會以待審 PR 移除紀錄。只有人工查明來源正式撤回後，才在待審 PR 把公開數值改成 `null`。請勿把 API 逾時或未完成分頁當作正式撤回。

聯合國 M49 的數字地區代碼另存於 `scripts/world-m49-areas.json`，列明來源及上次經 PR 核對的日期。全球工作流在更新 SDG、FAOSTAT、UNCTAD、UN DESA 及 UNdata 前，只核對一次官方 M49 表（連線中斷時最多重試一次），將同一份已驗證對照交給各更新器。成功核對且距上次記錄至少 60 日時，會以待審 PR 更新對照日期；官方表出現不屬本站經濟體的新代碼或刪除這類代碼時，也會警告並提出可審核的差異。如官方頁暫時無法連線，只可沿用 180 日內已核對的對照，並在工作流警告和候選 PR 內註明；新經濟體代碼或缺少對照時會拒絕更新。本站使用中的代碼身份若被移除／改配，或官方表格式無法驗證，則保留原對照並令工作流失敗，須人工覆核。單獨執行上述更新器時會自行核對 M49；工作流則透過 `WORLD_M49_SNAPSHOT` 共用當次核對結果。

合併 PR 前，對照各指標的發布版本、原始值和上游定義。GitHub Pages 在合併後發布。瀏覽器只讀取本地快照。

## 發展指標

- 全球同年比較新增實質人均 GDP、實質人均住戶及相關非牟利機構消費、就業人口比率及用水壓力。兩項實質金額採 2021 年不變購買力平價。收入分位只在逐經濟體頁顯示，保留調查的收入或消費口徑及原有註腳。
- 執行 `python scripts/world_development_sdg.py --write`。八項系列來自同一版聯合國 SDG 資料。初中完成率來自 UNESCO 統計研究所的 SDG 4.1.2 發布。保留符合經濟體範圍及指定人口組別的官方合計，逐年列出上游來源和註腳。未就業亦未接受教育或培訓的青年比率採 15 至 24 歲。非正式就業及青年指標採 ICLS 19。醫療覆蓋和醫療費財務困難採 2025 年修訂定義。災害系列保留官方比率。
- 安裝 `openpyxl==3.1.5` 後，執行 `python scripts/world_development_wgi.py --write`。更新器從世界銀行資料目錄找出最新的 WGI Excel。政府效能、法治與公民發聲及問責採同一版本的官方 0–100 分數和 90% 信賴區間。分數綜合調查及專家評估，小幅變動可能落在估計誤差內。
- 各來源分開驗證並保存版本。新資料須通過系列、年份、地區、維度、單位和缺值檢查。工作流列出首末期、經濟體覆蓋、觀測新增及修訂。來源異常時保留受影響的快照，並在工作流報告。

[聯合國 SDG API](https://unstats.un.org/SDGAPI/swagger/) · [世界銀行 WGI 資料目錄](https://datacatalog.worldbank.org/search/dataset/0038026/worldwide-governance-indicators)

## 增長與民生、對外依賴與價值鏈

- `#growth-living` 並排顯示實質人均 GDP、每名就業者實質 GDP、實質人均住戶消費、住戶實質可支配收入中位數及住屋負擔。各項有獨立單位及期間。實質中位收入以 2019 年或最早有收入與 CPI 配對值的年份為 100，供同一經濟體內比較。
- 執行 `python scripts/world_growth_households.py --provider income --write` 或 `--provider housing --write` 獨立更新 OECD 收入與住屋負擔。收入以相同經濟體和年份的官方消費物價調整。住屋數據保留原表的收入組、居住形式、定義與註腳。原表缺數或口徑中斷時保留空白及相關註記。[OECD 收入](https://www.oecd.org/en/data/datasets/income-and-wealth-distribution-database.html) · [OECD 住屋負擔](https://www.oecd.org/en/data/datasets/oecd-affordable-housing-database.html)
- `#trade-value-chain` 包含出口集中度、官方儲備相當於多少個月進口，以及本地及外地增加值各佔總出口比例。UNCTAD 商品集中度指數採 0 至 1，目的地集中度採按商品計算的 Theil 指數。增值按生產地歸屬；居民最終收入另有統計。執行 `python scripts/world_trade_exposure.py --write` 及 `python scripts/world_trade_value_chain.py --write` 分開驗證兩個來源。[UNCTAD 出口集中度](https://unctadstat.unctad.org/datacentre/dataviewer/metadata/dimension/US.ConcentDiversIndices/indicator) · [OECD TiVA](https://www.oecd.org/en/topics/sub-issues/trade-in-value-added.html)
- 同年讀數預設使用有較多項目的年份。各系列沿用原年份和單位，缺數保留空白。全球可比較系列使用現有比較選單。世界銀行官方匯總選單只採用 WDI 官方資料。

## 企業存活、債務、機會與財富

- `#enterprise-dynamics` 顯示 Eurostat 企業人口統計的成立、結業、新企業受薪僱員和從業人數，以及三年和五年存活率。表格以觀察年排列並標出成立批次。保留行業範圍和原表旗標。五年存活率覆蓋有限。執行 `python scripts/world_enterprise_dynamics.py --write`。[Eurostat 企業人口統計](https://ec.europa.eu/eurostat/cache/metadata/en/bd_sims.htm)
- 美國同一章節使用 Census BDS，按統計企業及營業場所分開列開業、結業及開業場所職位。逐表保留兩者統計單位和期別。執行 `python scripts/world_enterprise_us.py --write`。美國專用系列不進入 Eurostat 的跨國比較。[美國 Census BDS](https://www.census.gov/programs-surveys/bds/data/data-tables.html)
- 美國存活率另用 BLS Business Employment Dynamics 全國私人營業場所 Table 7。採同一開業批次自開業起累計的一、二、三、五及十年存活率。按觀察年（3 月）排列，表格列明開業批次，保留官方缺值及修訂。涵蓋有僱員的營業場所，企業可以有多個場所，美國數字只供美國國內走勢。執行 `python scripts/world_us_establishment_survival.py --write`，每日工作流重新核對整份原表，有候選變動時按既有程序開待審 PR。原表無法下載或驗證時會嘗試同一 BLS 網站的另一個 Table 7 網址。兩者均未能驗證時沿用現有快照。[BLS 全國原表](https://www.bls.gov/bdm/us_age_naics_00_table7.txt) · [BLS 口徑說明](https://www.bls.gov/bdm/bdagefaq.htm)
- 美國 `#us-survival-breakdown` 提供 BLS Table 7 全國 19 個私人行業分項，以及 50 州及華盛頓特區各自的全體私營場所。行業與州份的官方表各自獨立，沒有州內行業交叉資料。存活率沿用一、二、三、五及十年累計口徑，按各組實際觀察期與開業批次顯示。原表缺數或未達披露標準的觀測留空。展開細分後只載入所選分類的本地快照。[BLS 全國行業及州份原表索引](https://www.bls.gov/bdm/bdmage.htm)
- 執行 `python scripts/world_us_establishment_survival_detail.py --scope industry --write` 或把 `industry` 換成 `state`。每日全球更新從 BLS 原表逐組核對新增及修訂，受影響來源無法驗證時沿用該組上一版。新年度、歷史修訂及官方標記變化經核對後進入現有待審 PR。舊表、缺資料組或地區及行業不符須查閱工作流報告。
- `#sector-debt` 分開列 BIS 年末政府、住戶及非金融企業核心債務佔 GDP，住戶及企業還本付息佔收入，以及 WDI 中央政府利息開支佔收入。還本付息比率受貸款期限估計影響，宜用於同一經濟體的走勢。以 `python scripts/world_sector_debt.py --provider credit --write` 及 `--provider service --write` 獨立刷新 BIS 系列。WDI 財政系列沿用全球 WDI 更新器。[BIS 信貸](https://data.bis.org/topics/TOTAL_CREDIT) · [BIS 債務還本付息](https://data.bis.org/topics/DSR) · [世銀利息開支](https://data.worldbank.org/indicator/GC.XPN.INTP.RV.ZS)
- `#opportunity` 下有 `#regional-opportunity` 及 `#intergenerational-mobility`。地區指標按同年已公布的 OECD 大區數值列出兩端和覆蓋。世銀 GDIM 按出生年代讀取教育流動，使用男女合計及父母中較高教育程度，與曆年表和年度跨國比較分開。執行 `python scripts/world_opportunity.py --provider regional --write` 及 `--provider mobility --write`。[OECD 地區數據](https://www.oecd.org/en/data/datasets/oecd-regional-database.html) · [世銀 GDIM](https://datacatalog.worldbank.org/search/dataset/0050771/global-database-on-intergenerational-mobility)
- `#long-term-wealth` 使用世銀 Wealth Accounts（API source 59），列出人均綜合財富與生產、人力、可再生及不可再生自然資本。單位是連鎖 2019 年美元，分項不可直接相加。執行 `python scripts/world_long_term_wealth.py --write`；驗證價格基準、API 版本、分頁及覆蓋，保留 1995 年起的原有走勢。若官方更改價格基準，先人工核對新口徑。最新一版涵蓋 1995 至 2020 年，資產價值由世銀估算。[世銀財富帳戶](https://datacatalog.worldbank.org/search/dataset/0042066/wealth-accounting)
- 每個來源獨立更新，使用自己的版本、參考期及缺值規則。驗證失敗的來源沿用現有快照。每日工作流在有有效新候選資料時建立待審 PR。

## 企業存活細分

- 歐洲行業使用 Eurostat `bd_size` 的統計企業、全部僱員規模，分開列 NACE Rev. 2 的 18 個行業組別及三年／五年成立批次存活率。觀察年是存活年，成立年是觀察年減三或五。執行 `python scripts/world_europe_enterprise_survival_detail.py --write`；更新器同時重建輕量覆蓋清單，只在有官方數值的經濟體顯示細分入口。官方率高於 100% 的異常觀測保留原值於註記，數值留空待人工核對。[Eurostat 行業原表](https://ec.europa.eu/eurostat/databrowser/view/bd_size/default/table?lang=en)
- 歐洲地區使用 Eurostat `bd_size_r` 的三年存活率，按 NUTS 2 地區及各國分開呈現。執行 `python scripts/world_europe_enterprise_survival_regions.py --write`。目前多數地區只得 2024 年數值，不能當作多年走勢；保留官方地區名稱、`b` 統計斷點等旗標及成立批次。[Eurostat 地區原表](https://ec.europa.eu/eurostat/databrowser/view/bd_size_r/default/table?lang=en)
- 英國使用 ONS `Business demography` 參考工作簿的 Table 4.1 地區及 Table 4.2 行業，另從全國 Total 行建立頁面主系列。涵蓋有 VAT 或 PAYE 登記的企業，包含沒有僱員的企業。執行 `python scripts/world_uk_enterprise_survival_detail.py --scope industry --write` 和 `--scope region --write`；更新器從 ONS 官方目錄尋找現行工作簿並核對版次、發布日、兩表全國數字及舊觀測修訂。原表 `:` 表示未有觀測，留空。[ONS 原表](https://www.ons.gov.uk/businessindustryandtrade/business/activitysizeandlocation/datasets/businessdemographyreferencetable) · [ONS 方法](https://www.ons.gov.uk/businessindustryandtrade/business/activitysizeandlocation/methodologies/businessdemographyqmi)
- 澳洲使用 ABS `Counts of Australian Businesses, including Entries and Exits` Data cube 1 的 Table 3（全國按行業）及 Table 6（州／領地），連同兩表相同的澳洲全國數字。數字按 6 月結束的財年「進入統計範圍」批次追蹤一至三年，包含沒有僱員而有營運紀錄的市場業務。「進入」同時包括新設業務、重新活躍及重新符合統計範圍的業務，不能稱為純新創企業存活率。執行 `python scripts/world_australia_enterprise_survival.py --write`；更新器從官方最新發布頁找工作簿，並重讀最近三版的已公布觀測與歷史修訂。各年度表格只用其已公布年期，原表以後才公布的 Cube 5 不會被當成零。[ABS 最新發布](https://www.abs.gov.au/statistics/economy/business-indicators/counts-australian-businesses-including-entries-and-exits/latest-release) · [ABS 方法](https://www.abs.gov.au/methodologies/counts-australian-businesses-including-entries-and-exits-methodology)
- 紐西蘭使用 Stats NZ `Business demography` 工作簿 Table 11。按企業出生批次及 ANZSIC06 行業保存一、三、五及十年存活率；橫軸是出生年，觀察年另列於每筆註記。原表數值為暫定並可能修訂。只涵蓋符合經濟顯著門檻的企業，不代表所有公司登記；官方出生定義可能包括停業較久後重新活躍的企業。執行 `python scripts/world_new_zealand_enterprise_survival.py --write`，從 Stats NZ 最新發布頁重讀官方工作簿，核對新增批次及同批次修訂。舊批次滾出最新工作簿時保留其來源版次連結。[Stats NZ 2026 年版](https://www.stats.govt.nz/information-releases/new-zealand-business-demography-statistics-at-february-2026/) · [統計方法](https://datainfoplus.stats.govt.nz/item/nz.govt.stats/bdb02aa2-866e-418f-83e8-342234867a0f)
- 馬來西亞使用 DOSM `Business Demography` 官方工作簿，按企業出生批次保存全國、行業及州／聯邦直轄區一至五年存活率。原表的「成立」是向公司委員會新註冊，「存活」是未解散；未以公司形式註冊的商戶不在統計範圍。行業和州份是獨立表，不提供兩維交叉值。執行 `python scripts/world_malaysia_enterprise_survival.py --write`，從最新發布頁取得工作簿及同版完整報告，重新核對新批次、舊年修訂、單位、缺值及五年率公告；來源或表格結構變動時保留上一版快照並報錯。舊批次的原表版次連結保留於詳細資料。新年度候選 PR 會提示人工核對完整報告的方法定義。[DOSM 2025 年版](https://www.dosm.gov.my/portal-main/release-content/business-demography-2025) · [統計方法及定義](https://www.dosm.gov.my/uploads/release-content/file_20260929121110.pdf)
- 其他已公布經濟體使用 OECD `DF_BD_EMP_S` 的有僱員企業存活率。全國商業經濟總體（BTN）有巴西、加拿大、哥倫比亞、以色列及韓國的一／二／三／五年分項，但每地年期覆蓋不同；行業三年率另有瑞士、哥倫比亞、哥斯達黎加、英國、以色列及韓國。英國頁優先使用 ONS 全企業表，OECD 行業系列仍留在獨立快照以保留其口徑。加拿大最近觀察年只到 2017 年，哥斯達黎加行業最近只到 2010 年，頁面按原年顯示。執行 `python scripts/world_oecd_enterprise_survival.py --scope national --write` 及 `--scope industry --write`；更新器固定官方 SDMX 資料集與維度，重新核對完整窗口、狀態及修訂，超過 100% 或被抑制觀測留空並註明原表。[OECD 僱主企業存活原表](https://data-explorer.oecd.org/vis?df%5Bag%5D=OECD.SDD.TPS&df%5Bid%5D=DSD_SDBSBD_ISIC4%40DF_BD_EMP_S&df%5Bvs%5D=1.0&lc=en) · [OECD SDMX API 說明](https://www.oecd.org/en/data/insights/data-explainers/2024/09/api.html)
- 各來源對「企業／業務／營業場所」、是否需要僱員、行業分類、地區邊界及出生批次有不同定義。頁面分開展示，同一來源內觀察走勢；跨來源百分比不能視為同口徑排名。行業及地區是兩張獨立表，沒有相乘得出的交叉資料。每次更新重讀官方原表，核對系列、期間、首末期、缺值及修訂，只有有效候選才建立待審 PR。

## 自然資源

逐經濟體頁的 `#resources` 含資源用途及原有五組資料。各組只在展開時載入所需的快照。世銀自然資源系列可在全球同年比較選取。

- 土地、森林與淡水系列保留原始面積、比例或水量。可更新內部淡水是本地降水形成的長期平均資源量。跨境流入及實際年度降雨另有口徑。捕撈及水產養殖各用官方產量。[FAO AQUASTAT 水資源定義](https://www.fao.org/aquastat/en/overview/methodology/water-resources/index.html)
- 資源收益列整體、石油、天然氣、煤、礦產與森林租值，單位為 GDP 比例。資源耗減採國民總收入比例，保留自己的分母。[世銀資源租值](https://data.worldbank.org/indicator/NY.GDP.TOTL.RT.ZS)
- 執行 `python scripts/world_resource_fuels.py --write`，核對 EIA 國際能源資料的原油、乾天然氣及煤的產量，以及煤的已探明儲量。產量是統計期間的流量，儲量按該系列的參考期顯示。原始單位、估計狀態和缺值隨資料列保存。[EIA 國際能源數據](https://www.eia.gov/international/data/)
- 安裝 `openpyxl==3.1.5` 後，執行 `python scripts/world_resource_fuel_reserves.py --write`。德國 BGR《Energiedaten 2025》A-8 及 A-15 表分別列截至 2024 年末石油與天然氣儲量，保留常規及非常規資源的統計範圍。每版只提供該參考年的儲量，歷年舊版數字按原有參考年保存。工作簿連線中斷時，更新器會重試 BGR 的官方下載網址。[BGR 官方工作簿](https://doi.org/10.25928/es-2025-tab)
- 執行 `python scripts/world_resource_minerals.py --write`，核對 USGS 最新公開版礦產年報數據。逐項保留礦山產量、儲量參考年、原始單位及註記。保密、未報和下限按原狀態顯示。儲量是來源估計在當時技術和市場條件下可經濟開採的部分。[USGS 礦產報告](https://www.usgs.gov/centers/national-minerals-information-center/mineral-commodity-summaries/) · [官方數據發布](https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release)
- USGS ScienceBase 礦產 CSV 每週由 `.github/workflows/refresh-world-minerals.yml` 獨立核對；有變動時保存候選及來源日誌，建立草稿待審 PR。更新器核對年度資料發布身份、CSV 大小及 MD5，並檢查舊值修訂或消失。來源逾時或驗證失敗時保留原有礦產快照，該工作流明示失敗，來源日誌仍可下載；每日 WDI 及其他全球數據更新不受 ScienceBase 故障阻擋。WDI、EIA、BGR 及 USGS 仍按各自官方定義分開呈現，世界和地區匯總只採用來源直接公布的數值。

## 資源用途

- `#resources-use` 下有原油、天然氣、電力和取水分組。只有打開分組或選擇比較指標時才讀取相應快照。同年比較預設選擇覆蓋經濟體較多的年份。各地觀測年份、覆蓋及快照核對日期分開列明。
- 執行 `python scripts/world_resource_energy_use.py --write`，核對 UNdata 能源流量。常規原油使用千公噸，天然氣使用太焦耳，電力使用吉瓦時。保留官方估算標記及十年窗口內的缺值。入口、出口、煉油、發電供熱投入及最終用途各依原表定義。各流程按原表獨立呈現。比較只涵蓋可按 UN M49 核對的經濟體。`.github/workflows/refresh-world-energy-use.yml` 每週先核對官方 M49 對照，再獨立更新 `resource-energy-use.js` 及 `resource-energy-use-catalog.js`；有變動時保存兩檔候選、來源日誌並建立草稿待審 PR。此流程的 M49 對照只寫在執行器暫存檔；repo 內對照的定期複核仍由每日全球工作流提出 PR，避免能源候選漏掉對照變更。M49 或 UNdata API 失敗時保留已發布的兩檔並明示失敗，不阻擋每日 WDI 及其他全球數據更新。[UNdata 能源統計 API](https://unstats.un.org/unsd/energystats/api/)
- WDI 的農業、生活及工業取水是各類用途佔總淡水取用量的比率。保留原表的缺項、註腳及大於 100% 的數值，並標出原表異常。生活用途涵蓋住戶、市政及部分商業用水。只有 WDI 官方匯總可從世界銀行匯總選單查看。[FAO AQUASTAT 取水定義](https://www.fao.org/aquastat/en/overview/methodology/water-use/index.html)
- 文字案例在 `dist/world/resource-use-cases.js` 依經濟體代碼維護，逐段連到支持事實的第一手來源。統計數字與個案說明各自保留其年份、範圍及來源，經人工覆核再發佈。

## 特色產業及企業介紹

在 `scripts/world-industry-profiles/` 依洲維護繁體中文介紹，以目錄的三位經濟體代碼索引。選擇能由統計機關、公共機構或國際組織核對的本地產業。若引用 WITS 商品數字，保留報告年份、貨值單位及 HS 細項，清楚交代交易範圍。產業增加值、產量、貨物出口等數字各用自己的口徑。地區範圍小於該經濟體時須標明。

每個案例說明企業或機構在當地的角色。財務採最近可核實完整財年，優先使用經審計年報或監管申報，保留財年截至日、原幣與單位、公司或分部的報表範圍及修訂狀態，並直接連到原表。財報缺少時保留文字介紹。若同一數字亦在地區專頁刊出，核對兩處是否採相同年度和定義。產業及財務變更由人工核對後提交待審 PR。

企業案例的 `id` 是頁內 `#company-…` 連結的一部分，採用在該經濟體內唯一的英文小寫代碼，日後更改顯示名稱時保留原代碼。`details` 每段有內容類別、文字及直接支持內容的第一手來源。里程碑必須有年份或日期。資料只有歷史名錄、許可或特定活動時，說明該文件的期間及能證實的範圍。企業的全球營運、當地據點和財務報表各按原來源描述。

執行 `python scripts/generate_world_economy_pages.py --require-profiles --write` 檢查全目錄覆蓋並重建頁面。一般 WDI 排程會讀取現有介紹，新加入但尚未核對的經濟體保留 WDI 頁，候選 PR 會列出待補介紹的代碼。

## 地理與發展

`scripts/world-geography-profiles/` 以三位經濟體代碼保存地理解說、段落標題及第一手來源。解說連接可核實的地理條件與交通、土地、產業或基建，標明只涉及部分地區的例子及仍在規劃中的項目。發布完整地理專題前，以 `python scripts/generate_world_economy_pages.py --require-profiles --require-geography --write` 核對覆蓋。地理解說有修訂時須人工對照原文。

土地面積、人口密度及農業用地比例是全球快照的專用 WDI 指標，由全球更新器從 World Bank API 核對定義及更新。城市人口及森林面積比例沿用現有全球系列。土地面積扣除內陸水域。人口密度是全經濟體平均值。農業用地涵蓋耕地、永久作物用地及永久牧地。各指標按自身統計年份顯示。

## 產業專題與企業五年走勢

`scripts/world-industry-studies/` 保存各產業的五年背景指標、價值鏈案例及企業經審計的五個完整財年。資料表逐年列出財年結束日、原幣單位、核對狀態及報表來源。研發及固定資產購置採公司可單列的口徑。未能分辨固定資產與無形資產時，固定資產數值留空。若年報提供可比重列，以重列數據為準並標明來源；餘下的企業範圍變動標記斷點。

專題的企業收入變動使用原幣財報數字計算，同一列按財年截至日的曆年對齊，並保留各截止日。缺前期、範圍不連續、收入基數非正數或財年天數不可比時，留空。相關年報及產業數字由人工核實後提交 PR，全球 WDI 更新時同步重建靜態頁，保留人工維護資料。

## 發展事件選例

這組內容是人工挑選的發展事件例子。每地收錄數量有限，按事件日期閱讀。

`scripts/world-development-events/` 以經濟體代碼保存 2022 年起的發展事件。日期按原始文件保留至年、月或日。內文先列事件，再說明具體的經濟或社會影響。項目仍在批出、規劃或推行時，在同一欄清楚寫明其階段。跨境、部分領土或特定城市的事件須說明範圍。事件與政策由人工查閱政府、主管機關或項目執行方資料後提 PR。發布前加入 `--require-events` 核對整份經濟體清單。

## 文化與創意產業

`scripts/world-culture-profiles/` 保存各地選題、作品及藝人案例，逐年列原本單位、統計範圍、狀態及原始來源。市場消費、銷售、出口、增加值、總產出及受訪者偏好分開說明。抽樣調查須保留地區、期間與受訪對象。文化補充採人工核對及更新；全球 WDI 工作流重建經濟體頁時會讀取這些資料。各經濟體至少有一個可由第一手資料核對的在地案例。跨境傳統按來源交代參與地區及活動範圍。當地數字未有可核對資料時，頁面仍顯示有來源的案例。發布前用 `--require-culture` 核對文化資料與目錄的完整對應。

補充數據來自 [UNESCO 統計研究所 SDG 11.4.1](https://databrowser.uis.unesco.org/browser/CULTURE/UIS-SDG11Monitoring/global/t11.4) 2026 年 2 月發布，全球資料庫記錄為 2 月 26 日擷取。按聯合國 M49 數字代碼及 ISO 三位代碼對應經濟體，只取國際報告（`G`）和政府層級合計（`_T`）的觀測。只用官方合計，不把不同政府層級自行加總。採 2017 年購買力平價美元／人，保留原有期間、資料性質、數值和英文註腳。原表標明統計口徑中斷時，折線會在該期斷開。部分涵蓋、初步及可能高估等註腳另以簡明中文提示。只涵蓋自然遺產的觀測不納入文化章節。兩個系列涵蓋的用途及資金來源不同，按各自口徑閱讀。

- [文化及自然遺產人均公共開支 GB_XPD_CULNAT_PB](https://unstats.un.org/SDGAPI/v1/sdg/Series/Data?seriesCode=GB_XPD_CULNAT_PB&page=1&pageSize=500) 記錄公共資金。另有[第二頁原始記錄](https://unstats.un.org/SDGAPI/v1/sdg/Series/Data?seriesCode=GB_XPD_CULNAT_PB&page=2&pageSize=500)。
- [文化遺產人均開支 GB_XPD_CUL_PBPV](https://unstats.un.org/SDGAPI/v1/sdg/Series/Data?seriesCode=GB_XPD_CUL_PBPV&page=1&pageSize=500) 涵蓋文化遺產保育的公共和私人開支。
- [統計方法及來源註腳](https://download.uis.unesco.org/bdds/202602/UIS-CLT-Database-Background-Information%20SDG%2011.4.1-EN-Feb-2026.pdf) 說明各地調查範圍、預算分類差異及部分覆蓋的限制。

## 五項全球生活與物流補充

- `scripts/update_world_economies.py` 以 World Bank WDI 官方 API 更新糧食不足 `SN.ITK.MSFI.ZS` 和故意殺人受害率 `VC.IHR.PSRC.P5`，分別保留 FAO 與 UNODC 上游機構、原始定義及各地可用年份。故意殺人率單位是每十萬人，數據品質受登記制度影響；糧食不足是體驗量表估計，兩者都不是單一年度現場點算。[糧食不足](https://data.worldbank.org/indicator/SN.ITK.MSFI.ZS) · [故意殺人率](https://data.worldbank.org/indicator/VC.IHR.PSRC.P5)
- `scripts/world_findex.py` 從 [Global Findex 官方下載頁](https://www.worldbank.org/en/publication/globalfindex/download-data) 取得國別 CSV，保留帳戶、數碼付款與緊急資金三個問題的整體及男女分項。只顯示 2011、2014、2017、2021、2022、2024 等實際訪問年份；2011 年帳戶定義未涵蓋流動貨幣，越南 2022 年屬 2021 調查輪次。無調查或無該項估計時留空。更新器覆核版次及舊值消失，寫入 `development-findex-financial-access.js`。
- `scripts/world_migrant_partners.py` 從 [UN DESA International Migrant Stock](https://www.un.org/development/desa/pd/content/international-migrant-stock/) 下載「Destination and origin」工作簿。按 M49 代碼對應本站經濟體，列各地首五個移民來源及現居目的地，單位為人。這是年中存量估計，不是當年流量；來源在缺少出生地資料時可能使用國籍。只在經濟體頁 `#migration-partners` 顯示，不自行加總為全球遷移人次。
- `scripts/world_lpi_2.py` 從 [World Bank Data360 官方 LPI 2.0 CSV](https://data360files.worldbank.org/data360-data/data/WB_LPI_20/WB_LPI_20_WIDEF.csv) 取得六項[核心指標及方法](https://lpi.worldbank.org/en/about/methodology)：航空、海運、企業間郵遞各自的直連夥伴數與進口／派遞中位時間。2023 和 2024 年分開呈列，缺值留空；來源檔雜湊與既有觀測同時監測修訂。這套實測指標不能接上 2007–2023 年的舊版主觀調查分數。
- 每日 `refresh-world-economies.yml` 重新下載五項來源。有效變動只開待審 PR；官方欄位或來源異常時保留舊快照並在工作流標記失敗。新增系列按個別經濟體實際覆蓋展示，不能假設 217 個經濟體均有數值。

## 學習、健康、連線與企業障礙

- `world_development_sdg.py` 從聯合國 SDG 4.1.1 的 [UIS 學習能力系列](https://unstats.un.org/SDGAPI/v1/sdg/Series/Data?seriesCode=SE_TOT_PRFL&page=1&pageSize=1000)分別取初中結束時閱讀和數學最低能力，固定男女合計、全球報告類別，按實際評估年度顯示。不同評估方法及參與經濟體須留意原始註腳。
- `world_healthy_diet.py` 由 [FAOSTAT 健康飲食成本資料集](https://data.fao.org/catalog/dataset/b8f254c0-40a0-4911-90e5-0208c60917dd)的官方 bulk catalog 尋找最新 ZIP。成本採每人每日國際元（購買力平價），無力負擔率採人口百分比；保留估算、未收集、抑制及其他缺數旗標。不是本地貨幣的超市食品價格。
- `world_health_outcomes.py` 由 WHO [健康預期壽命 OData](https://ghoapi.azureedge.net/api/WHOSIS_000002)與 [Global Health Estimates 主要死因](https://www.who.int/data/gho/data/themes/mortality-and-global-health-estimates/ghe-leading-causes-of-death/)更新。健康預期壽命保留估計區間；前五死因按 WHO 標示可排名的原因，以全年齡男女合計粗死亡率排序，單位為每十萬人口，不是年齡標準化率。各版本方法可能修訂，不把不同版本拼接。
- `world_ict_prices.py` 讀取 [ITU ICT 價格籃子工作簿](https://www.itu.int/en/ITU-D/Statistics/Pages/ICTprices/default.aspx)。固定寬頻 5GB、流動數據 2GB（截至 2024 年）與流動數據 5GB（自 2025 年起）各自成系列，單位為月人均國民總收入百分比；2GB 與 5GB 不作連續變動比較。
- `world_enterprise_obstacles.py` 使用 [World Bank Enterprise Surveys](https://www.enterprisesurveys.org/en/data)在 World Bank Indicators API source 13 的融資、停電及員工技能三項企業調查比例。該 API 目前資料最後更新於 2022 年，系列只顯示實際較早調查年；不能當作現時企業障礙率。將來若改用較新的發布渠道，先核對抽樣對象及指標定義。
- 四個新來源各有自己的驗證與本地快照；資料異常保留舊檔，全球每日工作流對有效變動建立待審 PR。併入前核對原始單位、首末年度、覆蓋範圍、修訂及抽樣／模型口徑。

### 各地族裔分類

`dist/world-ethnicity-data.js` 保存香港 2021、中國內地 2020、美國 2020、巴西 2022、南非 2022 和新加坡 2026 年的官方分類。美國採拉丁裔與非拉丁裔種族的互斥組合，巴西採自我申報的膚色或種族，南非採人口組別，新加坡只涵蓋公民及永久居民。這些分類不能加總成全球族裔分佈。全球目錄的覆蓋率只用 WDI 同年人口評估有**全人口**分類的地區相當於全球人口多少，並非族裔份額；各地分類年份仍另列。族裔數值須人工對照官方普查或統計報告後修改，暫不以網站抓取數字覆寫。

官方參考：

- [World Bank Indicators API 基本查詢及批次指標限制](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581)
- [World Bank Country API](https://datahelpdesk.worldbank.org/knowledgebase/articles/898590-country-api-queries)
- [World Bank Aggregate API](https://datahelpdesk.worldbank.org/knowledgebase/articles/898614-aggregate-api-queries)
- [World Bank WDI 匯總方法](https://datahelpdesk.worldbank.org/knowledgebase/articles/198549-what-methods-are-used-to-calculate-aggregates-for)
- [UN Statistics Division M49 地理區域與經濟體清單](https://unstats.un.org/unsd/methodology/m49/overview/)
- [Natural Earth 1:110m cultural vectors](https://www.naturalearthdata.com/downloads/110m-cultural-vectors/)
