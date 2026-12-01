# 東南亞商品及貿易伙伴

`python scripts/update_southeast_asia_trade.py --write` 讀取 [世界銀行 WITS TradeStats 官方 API](https://wits.worldbank.org/witsapiintro.aspx)，更新 `dist/southeast-asia-trade-snapshot.js`；瀏覽器只讀取本地固定快照。來源為 WITS 整理的聯合國 Comtrade 商品貿易，單位為當年千美元，出口按離岸價 FOB、進口按到岸價 CIF；與 WDI 國民帳戶商品及服務貿易不是相同統計，不可直接相加。

按國家與進出口各保存兩組資料：世界伙伴的 16 個 HS 商品大類、所有可識別的個別貿易伙伴（全商品）。WITS 含多套互相重疊的分類，只取其官方 `H0` 的 `Sector`；各類資料不保證完整，不自製總額或聲稱完整排名。WITS 的伙伴名錄排除地區或經濟體群組，保留獨立申報的國家或地區及英文官方名稱；未申報的伙伴及分類不視作零。各組保留 WITS 的實際 API 查詢連結；最後十個年度有缺口用 null 保留，不以其他年份代替。原始 `OBS_STATUS`、其他觀測屬性及原始來源 WITS-CMT 保留；`checkedAt` 是核對日而非個別觀測發布日。東帝汶採 WITS 官方名錄的歷史代碼 TMP（country code 626），不以當代 ISO3 TLS 查詢。

更新器驗證 WITS 國家與商品分類元資料、年頻率、申報國、伙伴、產品、指標、有限值和 WITS-CMT 來源；若來源失敗、資料結構不符、HTTP 404、空結果或先前數值無故消失，保留舊系列並報錯。首次來源未能確認時，以 `source-unverified` 表示，而不是數據為零或官方確定缺數。其他來源正常的候選仍可保留。每日工作流在數據變動時保存候選 artifact 並建立待審 PR；已存在同類 PR 時只保留候選，來源失敗使工作流報錯。核對每項上游口徑、修訂及可用範圍後，才由人審核合併發布。
