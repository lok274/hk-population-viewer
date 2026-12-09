# 全球國際貿易資料

網站的 `world-trade.html` 分開呈現三套資料，不能把它們當作同一種貿易額：

- 世界銀行 WDI 的商品及服務出口、進口總額：沿用全球經濟體快照與既有每日更新流程，單位為現價美元，逐項顯示自己的年度。
- 世界銀行 WITS 整理的 UN Comtrade 商品貿易：每個申報經濟體以最新可用年度顯示出口目的地及進口來源地各十個主要伙伴，以及官方世界伙伴總額。原始單位是當年千美元。出口一般按離岸價 FOB，進口一般按到岸價 CIF，但個別申報者可能採不同估值。商品數據不包含服務，也不應與 WDI 總額相加。WITS 名單外、未申報及來源失敗均不是零。
- WITS 另按 HS 1988/92 的 16 個互不重疊商品大類呈現各經濟體對全世界的出口和進口金額。每個方向使用同一回應的官方 `Total` 作份額分母；分類缺數保留 `null`，不補成零或聲稱已涵蓋全部商品。這是商品大類，不是半導體等具體貨品，也不是重量。
- WTO 已通報並列於在生效清單的區域貿易協定，包括 FTA、關稅同盟、優惠貿易協定及服務經濟整合協定。從官方 `AllRTAs.xlsx` 讀取名稱、類型、涵蓋範圍、當前參與方、商品與服務生效日及最近變更日期。加入通知不是另一份獨立協定，已排除重複的 accession 行。`In force for at least one Party` 仍需查逐方生效日期。未向 WTO 通報的安排不在資料內；協定存在不代表所有貨品零關稅。
- UN Comtrade 商品細項按每個申報者最新五個可用年度的原始 HS 分類，保留進出口各自前 20 項 HS6、最新年度各方向前十夥伴，以及前五夥伴各自前十項 HS6。商品原值為美元，淨重為公斤；來源的 `isReported`、估算旗標和分類代碼逐項保留。不同 HS 版本的相同六位碼不能直接接成走勢，版本不一致的年份留空。
- OECD／WTO BaTiS 服務貿易使用 BPM6／EBOPS 2010 的平衡後數值，逐地保留最近三個可用年度的服務類別、最近年度的十大雙邊夥伴及 OECD 原始狀態旗標。官方原值是百萬美元。父類與子類會重複，圖表只比較十二個主要類別；部分數值為估算，不能當成申報者原始報告或與 WDI 總額相加。
- WITS／UNCTAD TRAINS 歷史關稅示例只列十種 HS6 貨品的最惠國（MFN）從價稅率。每個經濟體按官方最近可用年份及 HS 版本，保存國內稅目簡單平均、最低／最高和從價／非從價稅目數。零條從價稅目時，即使來源 `OBS_VALUE=0` 亦顯示缺少可比較百分比。這不是當日海關應繳稅率，亦不是 FTA 優惠稅率。
- 歐盟 27 成員國採共同對外關稅；其 TRAINS 示例統一使用 EUN 申報者，清楚標示「歐盟共同」及資料年份。部分成員國的獨立 TRAINS 檔只剩入盟前年度，例如奧地利 1990、保加利亞 2006，不能拿來代表現時制度。歐盟內部商品不徵收對外關稅。[歐盟關稅同盟說明](https://taxation-customs.ec.europa.eu/customs/eu-customs-union-facts-and-figures/eu-customs-union-major-trading-partner_en)

## 來源與範圍

[WITS API](https://wits.worldbank.org/witsapiintro.aspx) · [WITS 商品貿易定義](https://wits.worldbank.org/CountryProfile/Metadata/en/Indicator/Trade) · [UN Comtrade API](https://comtrade.un.org/en/api-docs) · [WITS TRAINS](https://wits.worldbank.org/data/public/WITSAPI_UserGuide.pdf) · [OECD／WTO BaTiS](https://data.wto.org/dataset/batis) · [WTO RTA 資料集](https://data.wto.org/dataset/ext_rta) · [WTO 官方 XLSX](https://rtais.wto.org/UI/ExportAllRTAList.aspx)

全球網站有 217 個經濟體。2026-12-08 的 WITS 官方申報者名單與資料可用性核對後，193 個有出口和進口夥伴快照；其餘經濟體仍可查 WDI 總額。WITS 沿用四個已核對的舊代碼：COD→ZAR、MNE→MNT、ROU→ROM、TLS→TMP。SER 同時含歷史塞爾維亞／黑山名稱，未自動當作現代塞爾維亞。每個經濟體的最新年不同，不能用較新國家的年份代替。2026-12-08 快照中委內瑞拉只到 2013 年。

WITS 取單一申報者、最新可用年度、所有夥伴、全商品及指定出口或進口指標；每次由官方 availability API 決定年度，不猜最新年份。只納入 WITS 名錄標為個別夥伴的地區，排除世界匯總、申報者自己、船舶燃料、未指定及其他亞洲未分類項。份額以同一 WITS 回應的官方世界總額為分母；橫條和十個主要夥伴只作同年同方向比較。保留每項原始狀態與其他觀測註記、查詢網址、申報年度、核對日及可識別夥伴數目。

商品大類另查 `partner/wld/product/all`，只取 WITS 官方 `H0`、`Sector` 的 16 個分類及 `Total`。驗證申報者、方向、年份、來源、分類名錄與總額；最多容許 16 個分項各自四捨五入造成的 0.01 千美元差異。新年度不能倒退，同年度已發布的類別不能無故消失。來源異常時保留舊值並報錯；即使已有夥伴資料，也不假設一定有商品分項。

## 更新

```powershell
python scripts/update_world_trade_partners.py --write
python scripts/update_world_trade_products.py --write
python scripts/update_world_trade_agreements.py --write
```

第三個命令需要 `openpyxl==3.1.5`。WITS 夥伴及商品分類分別按洲存入 `dist/world-trade-data/` 與 `dist/world-trade-products/`，頁面只按所選經濟體載入一洲；WTO 協定存於 `dist/world-trade-agreements.js`。瀏覽器不直接呼叫外部 API。

三個更新器每日由 `.github/workflows/refresh-world-trade.yml` 執行。只有官方數值、年份、協定狀態或參與方等欄位真的改變才建立待審 PR；核對日期本身不造成 PR。來源錯誤、WITS 世界總額失效、舊夥伴或商品大類無故消失、WTO 欄位變更或舊協定無法核實時，保留該來源的上次快照並讓工作流報錯。其他可核實的候選仍保存為 Actions artifact，可在人工核對後合併。審核時應對照來源頁、最新與舊年度、16 類分項與總額、FOB/CIF、WTO 生效狀態及個別參與方日期。

### UN Comtrade 商品細項

`UN_COMTRADE_API_KEY` 只存放在 GitHub Actions repository secret。`scripts/update_world_trade_detail.py --write` 用完整 Data API，不使用最多 500 筆的公開預覽資料作快照；金鑰只放在要求標頭，不寫入檔案或日誌。世界總額另取同年度的官方 `TOTAL`，商品及雙邊細項只取 `AG6` 六位碼；回應使用 gzip，解壓後設 180 MB 上限。每輪最多 140 次需金鑰的資料呼叫，每個新申報者最多七次，因此每輪最多 20 地；首次覆蓋 217 個經濟體會分批，先處理香港及主要貿易經濟體，其餘依代碼排序，沒有申報資料者保持缺數。工作流 `.github/workflows/refresh-world-trade-detail.yml` 每日排程及手動指定申報者時運行，避免同一天多次合併觸發而超出免費 API 日額；只把有改動的候選提交待審 PR，來源異常則保留舊值並報錯。

官方可用性表的 `datasetChecksum`、`lastReleased` 及原始 `classificationCode` 用來發現新年度和同年度修訂。再次擷取時核對申報者、年份、進出口、世界或夥伴、HS 分類、商品總額與分類表。不同年份和不同來源的數值分開顯示；不能把 Comtrade 商品原值與 WITS 或 WDI 總額直接相加。前列項目並非所有商品或所有夥伴；缺少的經濟體不代表沒有貿易。審查 PR 時，抽查各新增申報者的首末年、最大貨品與夥伴、淨重和旗標，並核對同年度修訂是否有數值改變。

### 服務與關稅

```powershell
python scripts/update_world_trade_services.py --write
python scripts/update_world_trade_tariffs.py --write
```

兩個命令讀取官方公開 API，不需新的金鑰。BaTiS 每次最多處理 40 個經濟體，分開查世界服務類別和雙邊總額；每次請求至少相隔三秒，遇 429 遵從 `Retry-After` 並退避重試。新經濟體先處理，全部建檔後按日輪流重新下載以偵測同年度修訂。正常 404 記錄為無資料，先前有資料的地區突然消失則報錯。TRAINS 先按官方可用性表找每地區最新年份，每次最多處理 20 個有新增、修訂或未建檔的地區；全部建檔後輪流重新下載。最新年份可很舊，2026-12-09 官方 API 的全球可用年份最高只到 2021 年，墨西哥示例只到 2018 年。對同一貨品只在官方 HS 版本內顯示百分比，非從價稅目另列。

首批各有 15 個經核對的 BaTiS 及 TRAINS 經濟體快照。新工作流 `.github/workflows/refresh-world-trade-deep.yml` 每日檢查，有數值或來源狀態變動時建立待審 PR；核對日期本身不造成 PR。來源或結構錯誤時保留受影響地區的舊快照並報錯，其他可核實候選保存為 Actions artifact。審查時核對服務類別、世界總額、主要夥伴、OECD 的 `I` 估算旗標，以及關稅年份、HS 版本、從價與非從價稅目。

國際貿易頁另連到各經濟體已發布的 `#trade-value-chain`，查看 UNCTAD 出口集中度與 OECD TiVA 的本地／外地出口增加值；其來源及自動更新由 [全球資料與更新規則](README-world-economies.md#增長與民生對外依賴與價值鏈) 維護。
