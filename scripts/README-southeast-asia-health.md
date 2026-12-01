# 東南亞醫療服務與醫療財政負擔

`python scripts/update_southeast_asia_health.py --write` 透過 [聯合國 SDG API](https://unstats.un.org/SDGAPI/swagger/) 讀取 WHO 和世界銀行的最新可用資料，並寫入 `dist/southeast-asia-health-snapshot.js`；不帶 `--write` 只核對來源。使用各系列自身最近 10 個曆年，11 國缺失觀測留空，每筆保留原始資料性質、調查來源和官方腳註。核對日期不是每筆資料的發布日期。

- `SH_ACS_UNHC_25` 是 WHO 依 2025 年方法編製的 SDG 3.8.1 基本醫療服務覆蓋指數，固定全球呈報維度，單位為 0–100 指數；並非有醫療保險的人口比例。
- `SH_OOP_XPD_EARNNET40` 是 WHO 和世界銀行依 2025 年方法編製的 SDG 3.8.2：自付醫療開支大於住戶可支配預算 40% 的人口比例。分母預算是總住戶消費或收入扣除社會貧窮線，並非消費總額，也不是住戶人數比例；API 篩選全球呈報、全部年齡、兩性、全國所有地區、全住戶及整體收入組別。按原始註記標示調查收入或消費資料的差別；不能與以舊的總支出 10% 或 25% 門檻計算的 SDG 數據混用。
- 官方性質原碼包括 C 國家數據、CA 調整過的國家數據、E 估計、G 全球監測數據、M 模型數據；這些代碼不能自行推斷其他修訂狀態。初次核對時 3.8.1 在 11 國皆有數據，3.8.2 在十年窗口內為 9 國有數據，但不是相同年份。

更新器驗證 SDG 指標及系列代碼、完整分頁和 11 國地區代碼、官方維度、單位、年份、有限數值與性質、逐筆來源及註記。若既有資料消失或系列時間窗口倒退，保留整個該系列舊資料並報錯；其他成功系列仍可更新。來源或維度改變要人工核對，不補零或插值。

`.github/workflows/refresh-southeast-asia-health.yml` 每日讀取官方資料；有變動時保存候選 artifact 和建立待審 PR，已有待審 PR 時保留 artifact 而不重複建 PR。來源失敗會保留舊系列並使工作流報錯；所有變動都須人工核對後合併，網站才透過 GitHub Pages 更新。

資料定義：[WHO 全民健康覆蓋數據](https://www.who.int/data/gho/data/themes/universal-health-coverage)、[聯合國 SDG 3.8.2 元資料](https://unstats.un.org/sdgs/metadata/files/Metadata-03-08-02.pdf)。
