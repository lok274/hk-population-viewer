# 東南亞數據與更新

`update_southeast_asia.py --write` 從世界銀行 World Development Indicators（WDI）公開 API 讀取汶萊、柬埔寨、印尼、老撾、馬來西亞、緬甸、菲律賓、新加坡、泰國、東帝汶及越南；不自行加總成東盟總量。東帝汶自 2025 年 10 月 26 日起是東盟第 11 個成員。東南亞資料的地理範圍是這 11 國，即使顯示較早年份，不表示東帝汶當時是東盟成員。

快照是 `dist/southeast-asia-snapshot.js`。每個指標保留 WDI 指標代碼、官方名稱所依據的中文說明、來源連結、國際資料來源組織、原始定義、單位、整庫更新日期及各國最近十年資料；每筆觀測亦保留 API 原始狀態與腳註（例如收入或消費調查口徑）。WDI 每次資料回應的 `lastupdated` 是整個資料庫的更新日期，不是每筆數據的公布日。讀取期間若回應的整庫版本不一致，更新器拒絕寫入，避免混用。每項十年期間以上述 11 國該系列最新非空年度為終點；國家缺值保持 null，不填零或插值。某國整個十年窗沒資料不代表歷來沒有數據。

WDI 是世界銀行發布的跨國統計資料庫，引用各國、聯合國、ILO、WHO 等資料及估算，並非全部為各國統計機構直接公布。必須保留各指標的原始 `sourceOrganization` 及 `sourceNote`：年中人口是國際估計；失業、勞動參與及行業就業比例為 ILO 模型估計；醫療支出是 WHO 經常開支估計；溫室氣體是歐盟 JRC EDGAR 估算，不含土地利用、土地利用變化及林業。各國統計調查口徑、更新時間及修訂方式不一樣；國際估計和各國統計公告不一定相同。WDI 空白 `obs_status` 不代表正式值或非估算。

更新器驗證指標 ID、WDI 來源、11 個 ISO 代碼、年份、完整 API 頁數、有限數值、來源定義及單一資料庫版本。每次重新讀取足夠長的歷史範圍以捕捉十年窗口內修訂。若原有非空值在仍覆蓋的期間內消失，原因不明，保留整個該系列舊資料並報錯；其他成功來源仍可提出候選。來源未回應、結構不符或序列缺失時，受影響系列保留舊值。不能把空白狀態推斷成保密或修訂批准。

`.github/workflows/refresh-southeast-asia.yml` 每天讀取來源；有變動時上傳候選並建立待審 PR。已有待審 PR 時不重複開 PR，候選仍存為 artifact；無變動不建立 PR。來源故障時工作流報錯；候選即使有部分成功也必須核對原始來源、期間、單位、修訂及估算說明後才合併，由既有 GitHub Pages 流程發布。

官方參考：

- [世界銀行 Indicators API 查詢格式](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581-api-basic-call-structures)
- [東帝汶成為東盟第 11 個成員](https://asean.org/forging-a-new-era-timor-leste-admitted-into-asean/)
- [ASEAN Key Figures 2025](https://www.aseanstats.org/publication/akf2025/)；東盟官方統計和 WDI 的口徑、估計及期間不一定相同。
- [ASEANStats API 文件](https://api.aseanstats.org/docs)；大部分資料 API 目前需要註冊和 bearer token，本更新器沒有使用。
