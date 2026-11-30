# 更新香港人口、經濟、教育、行業及科技

GitHub Actions 分別每日按香港時間 08:17 檢查人口、08:19 檢查常住及流動居民、08:27 檢查經濟、教育及科技、08:47 檢查行業；亦可從 Actions 手動執行。各工作流只在官方資料驗證成功而快照有變動時建立數據 PR；需審核並合併後，GitHub Pages 才會發布。已有同主題數據 PR 時，新的候選快照保存在該次執行的 artifact，不覆蓋待審 PR。排程時間可能延遲。

- 人口：`python scripts/update_hk_population.py --dry-run` 從統計處表 110-01001 檢查 2020 年起的年中總人口、性別及年齡。四個年齡大組由五歲組加總，來源數字已四捨五入；保留原表暫定狀態。`python scripts/update_hk_residents.py --dry-run` 另從人口公告檢查常住及流動居民的年中暫定及年終修訂數字；比例使用同一公告的總數作分母。
- 經濟：`python scripts/update_hk_population_economy.py --dry-run` 檢查 GDP、綜合消費物價指數、失業率、第一季就業收入中位數及商品貿易。使用統計處表 310-30001、310-31001、510-60001、210-06101、210-06319 及 410-50001，保留各自期間及原表狀態。
- 教育：安裝 `python -m pip install openpyxl==3.1.5`，分別執行 `python scripts/update_hk_education_industry.py`、`python scripts/update_hk_attainment.py` 及 `python scripts/update_hk_education_extra.py`，檢查教育局的學校數目、師生比例、人口教育程度、學生人數及教育開支活頁簿。財政預算案中未由教育局活頁簿提供的預算仍須人工核對；實際開支、修訂預算及預算分開處理。
- 行業：`python scripts/update_hk_industry.py` 檢查統計處表 610-72001、630-76001、635-74002、625-76101、640-75101、645-75001、615-73031、660-78001、615-73012 及 615-73051 的已映射組別，亦檢查 615-73001 和 615-73002 的最新摘要。建造業詳細數據取 615-73012 的建造業總計（工程總值組別為總計）；建築、測量及工程服務詳細數據取 615-73051。各表有其實際公布年份，最新摘要及詳細表不可混作同一年度。企業或機構案例仍需人工維護。任何一張來源失敗或格式異常時，整次行業更新停止並保留現有快照。
- 行業個案報告：獨立工作流每天約香港時間 09:07 執行 `python scripts/update_hk_listed_case_reports.py --write`，按港交所股票代號搜尋 15 個上市案例的新年度完整年報；並執行 `python scripts/update_hk_case_reports.py --write`，檢查嘉道理農場、政府權責發生制報表、理工大學、醫管局、海洋公園財務報告及國際結算銀行六個官方索引。上市公司年報的補充公告及重列未全面監測。報告候選有變動時會建立待審 PR；已有 PR 時保留候選 artifact。若找到利基控股新年報，安裝 `pypdf==6.7.5` 後的 `python scripts/extract_hk_buildking_report.py --candidate` 會嘗試擷取八項數值及頁碼供審閱。來源或格式失敗會保留舊候選並令工作流報錯；其他成功候選仍可提議。**報告候選及擷取數值不會直接更新網站個案**：須人工查證實際財政期間、報表、單位、審計、重列、來源頁碼和年度解說，然後另行更新案例。不能把機構的最新報告自動當成現有案例的同一口徑。
- 行業個案財務候選：同一工作流亦執行 `scripts/extract_hk_cases_a_g.py --candidate`、`scripts/extract_hk_cases_h_m.py --candidate` 和 `scripts/extract_hk_cases_n_u.py --candidate`。其餘 20 個企業及機構個案可從已辨識的官方新年度報告擷取部分或全部已核對指標，輸出到 `scripts/hk_financial_candidates/`；利基控股沿用獨立擷取器。候選列出原表名稱、單位、期間、PDF 頁碼及與現有數字的比較；未擷取或未披露指標保留在 `notExtracted`／`omittedMetrics`，不能當作零或聲稱全部指標已更新。每個案獨立處理，來源失敗、版面或口徑改變時保留原候選並報錯；醫管局入口可能拒絕存取。新年報及報表格式尚未發布前不能保證擷取成功。候選 PR 僅供人工核對，不更新網站個案、敘述或財務解釋。
- 同年度修訂及補充公告：`python scripts/update_hk_case_disclosures.py --write` 檢查港交所上市公司公告清單，按標題提出可能的更正、澄清、補充及修訂；並比較同一財年的官方年報 PDF 連結及內容雜湊。六個機構亦比較已辨識的官方財務報告 PDF；若未有成功建立基準，工作流報錯並須補核。公告可能與年報或財務無關，檔案雜湊改變亦可能只是格式調整，均須人工閱讀原文確認；不會自動替換同年度數值。`scripts/hk_case_disclosures.json` 的 `review` 是已發現事件歷史，用於避免重複提出，勿靠刪除項目標記完成。官方搜尋、索引及連線可能變動；結果截斷、來源失敗或舊連結消失時保留原紀錄並報錯。不同版本若無法經官方搜尋或原報告檔案察覺，未必能偵測。
- 醫管局 2024/25 年報的初始雜湊來自先前已核對的官方下載檔；本次本機即時下載出現 TLS 連線錯誤。定期檢查時仍須成功重新下載官方原檔，否則該來源報錯並保留舊基準；不能將連線失敗當作沒有變更。
- 科技：`python scripts/update_hk_technology.py --dry-run` 檢查統計處表 710-86001 的本地研發總開支及 710-86003 的全職當量研發人員。研究及應用案例的歷史結果仍需人工核對；這些案例不是可直接替換的年度統計。

上述命令預設或以 `--dry-run` 只下載及驗證；加 `--write` 才寫入快照。來源失敗、欄位／註記變更或期間倒退時停止並保留既有資料。人工審核應核對來源、統計期間、口徑、缺值與修訂狀態；官方來源格式改變時可能需要維護程式。

# 更新美國經濟快照

GitHub Actions 每日按香港時間上午 7:17 排程檢查。亦可以在 Actions 選擇 **Refresh U.S. economy data**，在預設分支按 **Run workflow**。有新數字或修訂才建立更新 PR。審查並合併 PR 後，原有 GitHub Pages 流程會發布新快照。

要在本機執行，先準備 Python 3.10 或以上和 Node.js 24，然後從專案根目錄執行：

1. `python scripts/update_us_economy.py --check` 檢查目前快照，無需上網。
2. `python scripts/update_us_economy.py --dry-run` 下載官方資料並驗證候選快照，不寫入檔案。
3. `python scripts/update_us_economy.py --write` 驗證成功且有改動時更新 `dist/us-economy-snapshot.js`。提交前檢查數值、統計期間及發布狀態。

來源下載失敗、回傳過時資料或格式不符，程式會報錯並保留目前快照。若已有更新 PR，新的候選檔仍會保留在該次 Actions 執行的 **Artifacts**，不會再開一個 PR。

若 GitHub 拒絕建立 PR，從該次執行的 **Artifacts** 下載 `us-economy-snapshot`，或到 **Settings → Actions → General → Workflow permissions** 檢查 GitHub Actions 是否獲准建立 PR。排程不需要額外的 API key 或個人存取權杖。

## 更新美國各州快照

GitHub Actions 的 **Refresh U.S. state data** 每日香港時間上午 7:37 執行，也可手動執行。有變化時建立 PR，經審核合併後發布。州份排程與全國及財政部來源分開，失敗時不改寫快照。

在專案根目錄執行 `python scripts/update_us_states.py --check` 檢查目前快照；`--dry-run` 下載及驗證候選資料但不寫檔；`--write` 在所有來源成功且資料改變時更新快照。BEA 和 Census 使用官方下載檔，BLS 使用公開 API；BLS 可能限制每日請求數，配額不足時重試排程，不可用舊數字冒充新數字。

## 更新環境、能源及人口家庭

GitHub Actions 每日香港時間早上 7:57 分別檢查香港及美國資料，有變動才建立地區 PR，審核合併後由 Pages 發布。香港涵蓋溫室氣體、天文台氣溫、非山火空氣污染、用電、住戶、出生時預期壽命、警方整體罪案及公共圖書館借出資料；美國涵蓋溫室氣體、本土 48 州全年平均氣溫、電力事業規模發電來源、全國人口、年齡分布、五年期住戶人數、公共交通、預期壽命、暴力罪案及國家公園系統休閒到訪人次。國家公園採 NPS 年度摘要的曆年休閒到訪估算及原有百萬人次精度，涵蓋歷史景點及紀念地，不是獨立訪客人數；檢查摘要標題年份與數值所屬年份一致。交通數字加總運輸部 NTD 同一報告年度的 `Annual Total` 登車人次，各機構使用自身財政年度；核對所有列都有數值，不能把平均日人次一併加總。香港交通及政府開支、美國史密森學會到訪人次仍為手動快照；美國政府財政卡另連至既有經濟數據排程。執行 `python scripts/update_society.py --region hk` 或 `--region us` 下載及核對候選資料；加 `--write` 才寫入該地頁面。來源故障、期間倒退、單位或欄位不符時失敗並保留原頁面。

美國排放、罪案及預期壽命由獨立工作檢查：`python -m pip install pypdf==6.1.0`，然後分別執行 `python scripts/update_us_ghg.py`、`python scripts/update_us_crime.py` 和 `python scripts/update_us_health.py`；加 `--write` 才更新頁面。排放讀取 EPA 最終清單表 ES-2 的總排放，保留最近五個實際年份並重新核對歷史修訂；不含土地使用及林業的排放與吸收。2025 年最終報告截至 2023 年，EPA 年度索引仍指向舊版時保留該報告。程式檢查 EPA 的 `1990-YYYY` 年度索引尋找較新的最終完整報告；罪案從 FBI 相同命名的年度報告擷取全國暴力罪案估計；預期壽命由 CDC FastStats 官方葡萄牙語網域讀取最終死亡統計及來源。若機構改變網址、表格或只在其他位置發布，需要人工更新程式。報告工作與其他資料分開，但共用美國頁面及 PR；已有美國資料 PR 時新候選檔保留為 Actions artifact，待現有 PR 合併後再檢查。

## 更新美國行業資料

**Refresh U.S. industry data** 每日香港時間上午 8:07 檢查，有變動才建立待審 PR，合併後由 Pages 發布。手動執行前先安裝 `python -m pip install openpyxl==3.1.5`。`python scripts/update_us_industry.py --check` 檢查現有快照；`--dry-run` 實際下載及核對候選資料；`--write` 在全部來源成功、候選資料通過驗證且有變動時以原子方式寫入 `dist/us-industry-snapshot.js`。來源失敗、格式不符或最新期間倒退時保留舊檔。已有行業更新 PR 時新候選檔留在執行記錄的 artifact，不覆蓋現有 PR。

BEA SAGDP2 使用 `00000` 的 United States 行而不是各州加總，保留十年現價增加值；比重以同年同表全國總值計算。按 [BEA 原表註解](https://apps.bea.gov/iTable/index.html?Area=XX&Drill=1&Major_Area=3&Rank=1&State=06000&Statistic=81&TableId=505&Unit_Of_Measure=levels&Year=2024&YearBegin=-1&Year_End=-1&appid=70&nRange=5&stepnum=40)，美國行的政府及全行業總額包含海外聯邦軍事及文職活動，與州份加總不同。各行業對照由表列行號和名稱雙重核對。BLS QCEW 使用全國私人僱主、NAICS 兩位數行業最近十年年度資料，分別保留年平均受保障職位數和每份職位平均年薪（名義美元）；不含自僱，私營教育及醫療與整個教育或醫療行業不同。政府資料使用 QCEW 政府僱主全行業合計及聯邦、州、地方各級原表，非逐州統計；涵蓋公立學校及醫院，不包括軍人及部分人員。BLS 全國數字不包括波多黎各及美屬維京群島。年薪是各組官方平均值，不能相加；QCEW 全國範圍及擁有權分類與 BEA 政府行業的範圍不同。NAICS 於 2017 及 2022 年更新，行業分類及僱主歸類可能隨時間改變，跨年比較應留意；參考 [BLS 說明](https://www.bls.gov/cew/questions-and-answers.htm)。保密數字保留缺值，不以零代替。

實質行業增長使用 [BEA 官方行業增加值活頁簿](https://apps.bea.gov/industry/Release/XLS/GDPxInd/ValueAdded.xlsx) 的 TVA101-A 年度表，直接讀取各行業鏈式數量指數的按年變動百分比，保留最近十年。每日排程下載最新活頁簿，從同一版本重新讀取整個窗口，涵蓋歷史修訂；更新器核對表標題、單位、年份、行業名稱及窗口不得倒退，來源失敗或格式不符時保留舊快照並報錯。不要用 BEA 表列的「對 GDP 增長貢獻（百分點）」冒充行業實質增長率，亦不要以四捨五入的鏈式美元重算。企業或機構案例另以原始來源人工維護，不由此排程更新。

## 更新中國內地年末人口

**Refresh mainland China population** 每日香港時間上午 8:37 檢查國家統計局 [NSDP 年度表](https://www.stats.gov.cn/english/Statisticaldata/nsdp/201508/t20150831_1238096.html)；十年快照有新數字或既有數值變動時建立待審 PR，合併後才由 Pages 發布。執行 `python scripts/update_china_population.py --dry-run` 可下載並檢查候選資料而不寫檔；`--write` 只有通過檢查且資料有變才更新 `dist/china-population-snapshot.js`。來源失敗、表頭及單位不符、年份不連續、數字缺失或最新期倒退均報錯並保留舊檔；數值沒有變化時不會僅因核對日期製造 PR。已有待審 PR 時，新候選檔保留為該次 Actions artifact。

NSDP 表中人口欄的地域與年末定義不在欄名完整列明，審核新 PR 時須以同年度的國家統計局官方公報核對人口範圍、單位、期間、數值及暫定或修訂狀態。新數值未由來源明示暫定或修訂時只列「官方表列」，不可擅自推斷；2011–2019 年按該表的第七次人口普查註腳標示。其他指標的獨立流程及人工維護例外見下節。官方網站可能拒絕 GitHub 伺服器存取或改版，失敗時需查看 Actions 記錄並處理，不能當作無更新。

## 更新中國內地其他指標

**Refresh mainland China indicators** 每日香港時間 08:42 檢查人口分項、經濟、收入、教育、健康、環境、能源、科技、文化及出行；年末人口總量仍由上面的獨立工作流負責。執行 `python scripts/refresh_china_snapshot.py --dry-run` 讀取官方來源但不寫檔，`--write` 則將通過核對的候選寫入 `dist/china-snapshot.js`；有變動才建立待審 PR，審核後合併才發布。已有同類 PR 時，候選存為 Actions artifact，需在現有 PR 合併後重新檢查。來源分組獨立處理，任何一組失敗會保留該組原值並令工作流報錯；其他成功組可提出 PR，審核時應同時查看執行紀錄。

人口分項、全年 GDP／就業及多項社會數字取自國家統計局最新年度公報。季度 GDP 使用當季現價及官方按年增長；收入使用各自的首季、上半年、前三季或全年累計；月度物價取官方 CPI 明細表，城鎮失業及貨物貿易取官方月報。月報只列一至二月累計而沒有明確單月貿易時，保留舊期進出口，不把累計數當二月數。教育、醫保及研發另核對教育部、醫保局及國家統計局較後正式公報；新一年的初步公報先發布時，不以仍屬上年的正式公報覆蓋。初步數字不覆蓋同年度已公布的正式數字。

國家衛生健康委的年度公報索引目前拒絕程式存取，預期壽命和衛健委正式公報的同年度修訂仍需人工更新；醫療人員、床位和診療人次的新年度初步數字可由國家統計局公報提議。研發正式公報及季度 GDP 分別檢查最近七頁及十六頁官方發布索引，未找到時重新核對上次來源；若排程長時間中斷，新公告在恢復前已移出索引窗口，可能漏掉，需人工核對。官方網頁格式、來源存取及統計定義均可能改變；PR 審核須核對數值、單位、範圍、期間、修訂及解說，不能把自動擷取當作官方認證。
