# 東南亞企業歷史數據：人工維護

`dist/southeast-asia-company-history.js` 是各企業年報及業績頁的人工核對快照，**沒有自動更新**。公司不是行業總數，跨公司或地區數值也不能當作同一指標直接比較。本次核對日期為 2026-12-01。公開來源可能會更新，請在下一次修改時重新核對原始文件。

資料物件以 ISO 3 字母地區碼分組；每間公司記錄 `name`、`scope`、`fiscalEnd` 和 `series`。每個系列有名稱、單位、可公開查閱的官方來源、口徑說明及按財年遞增的 `{period, value}`。`null` 是缺失或不可比，不是零。損益表為期間數；資產為報告日存量。原始文件為整數單位、摘要為約數或財政年度有變化時，要在系列備註說明。

可選 `breakYears` 列出要與上一年斷線的年份，保留該年數值供表格查閱。Maybank 在 2022 年起按 MFRS 17 重列，而 2021 年未重列；Vingroup 資產在 2024 年集團合併範圍改變，故在這些位置斷線。

更新時查公司或交易所一手資料，記錄合併範圍、年度及報告日、幣別與單位、原始數或約數、重列和重大業務重組。優先使用同口徑重列的比較數；如果未能證明連續年度可比，保留缺值或明確提醒，不以其他定義填空。若補充公告或後續年報修訂舊年數字，先比較受影響整條序列，並寫清修訂內容。不可把稅前利潤、營業利潤、EBITDA、淨收入或母公司應佔利潤互當。僱員資料只在年度、涵蓋子公司和人員範圍均有可靠披露時加入；目前不強行補齊。

## 原始報告及特別口徑

- 汶萊 BIBD：公司[財務報表索引](https://www.bibd.com.bn/support/resource-center/financial-statements)；[2022 報表](https://www.bibd.com.bn/uploads/FS_full_statement_2022_0e3d490efa.pdf)、[2023 報表](https://www.bibd.com.bn/uploads/FS_full_statement_2023_928621ea29.pdf)、[2025 報表](https://www.bibd.com.bn/uploads/FS_full_statement_2025_a3247b6470.pdf)，按集團列。
- 柬埔寨 ACLEDA：[官方業績頁](https://www.acledabank.com.kh/kh/eng/bp_performance)以百萬美元取整。該頁與原始瑞爾報表使用不同單位，不把後者當作同一數列。
- 印尼 BCA：[2025 年報五年財務摘要](https://www.bca.co.id/-/media/Feature/Report/File/S8/Laporan-Tahunan/2026/20260212-BCA-AR-2025-EN.pdf#page=15)，為集團數值。其摘要列 2023 年淨利潤總額與母公司及非控股權益分項之和有差異，所以不引用該總額系列。
- 老撾 BCEL：[2025 年報五年資產表](https://www.bcel.com.la/bcel/bcelweb-datas/financial-info/annual-rpt/en/bcel_web_file_41_c6bc8ffc9660865511b263b8fa4f3acd.pdf#page=25)。
- 馬來西亞 Maybank：[2025 年報五年集團摘要，東京證交所保存](https://www.jpx.co.jp/equities/products/tpbm/announcement/detail/nlsgeu000002bk1b-att/t13vrt0000016tkj.pdf#page=5)。2022 因 MFRS 17 重列，摘要沒有將 2021 重列；跨該界線須謹慎。
- 緬甸 FMI：[2024 年報](https://fmi.com.mm/wp-content/uploads/2026/08/FMI-Annual-Report-2024.pdf#page=26)、[2024 年業績公告](https://fmi.com.mm/wp-content/uploads/2026/08/FMI-Annual-Report-2024.pdf#page=25)、[最新財務摘要](https://fmi.com.mm/investors/financial-highlights/)。2021 財年截至 9 月，2022 年僅六個月，2023 年起截至 3 月；2021 為年報圖表約數。六個月收入留空以免作全年比較。換算 `MMK '000` 至十億緬元除以一百萬。
- 菲律賓 SM Prime：[2025 年報五年摘要](https://www.smprime.com/wp-content/uploads/2026/04/SM-PRIME-Integrated-Report-2025-compressed.pdf#page=23)，摘要已四捨五入。EBITDA 並非營業利潤。
- 新加坡 DBS：[2025 年報五年摘要](https://www.dbs.com/annualreports/2025/i/pdf/dbs-ar-2025.pdf#page=89)，採用 reported net profit。撥備及攤銷前利潤並非一般營業利潤。
- 泰國 PTT：[官方財務摘要](https://investor.pttplc.com/en/performance-results/financial-highlights/financial-highlights)，已取整。EBITDA 並非營業利潤。
- 東帝汶 TIMOR GAP：[年報索引](https://www.timorgap.com/newsroom/annual-reports/)，[2021](https://www.timorgap.com/wp-content/uploads/2022/10/AR21_English_Final..pdf#page=124)、[2023](https://www.timorgap.com/wp-content/uploads/2024/11/AR23_English_Final_Webpost.pdf#page=109)、[2024](https://www.timorgap.com/wp-content/uploads/2025/07/TIMOR-GAP-Annual-Report-Accounts-2024_Final_ENG.pdf#page=105)年報集團資產；2023 年報的分部附註所列 2022 年總資產與財務狀況表不一致，本系列採用財務狀況表。2025 年報已上載，數據未逐項核對，先留空。
- 越南 Vingroup：[2025 年報五年摘要](https://ircdn.vingroup.net/storage/Uploads/0_Bao%20cao%20thuong%20nien/2025/ENG%20Vingroup%20AR25_Chap%201-6_260507.pdf#page=16)。淨收入圖表各年均排除投資物業租賃及相關服務；Vincom Retail 自 2024 年起不再為附屬公司。不要把該圖表與原先公布的總收入直接拼接。
