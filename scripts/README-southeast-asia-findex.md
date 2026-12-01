# 東南亞金融可及性

`python scripts/update_southeast_asia_findex.py` 查閱[世界銀行 Global Findex 國家資料下載頁](https://www.worldbank.org/en/publication/globalfindex/download-data)並核對最新公開 CSV。加 `--write` 才更新快照。快照保留官方原比例換算的百分比、來源下載網址、出版版本及實際調查年份。每週檢查新版本及歷史修訂，變動提出待審 PR。下載、欄位或期間異常，以及既有數值消失時，流程報錯並保留現有快照。

| 欄位 | 口徑 |
| --- | --- |
| `account_t_d` | 受訪者持有銀行或同類金融機構帳戶，或於過去 12 個月曾親自使用流動貨幣服務。2011 年只計金融機構帳戶，當時未問流動貨幣帳戶。[世界銀行 2014 年報告](https://pubdocs.worldbank.org/en/681361466184854434/2014-Global-Findex-Report-DKSV.pdf#page=12) |
| `g20_any` | 過去 12 個月曾作出或收到數碼付款，涵蓋帳戶、銀行卡、流動貨幣及部分網上或電話付款。 |
| `fin24aSD_ND` | 自報能在 30 日內籌到相當於本國人均國民總收入 5% 的資金，而且沒有困難或有些困難。這是受訪者對自身能力的估計。 |

三項各列整體、女性、男性、國內住戶收入最低四成及最高六成，共 15 項。百分比的分母是各組 15 歲或以上受訪者。收入組別按本國住戶收入分組，不是跨國共用金額門檻。2025 版的實際訪問年份包括 2024 年；越南的 2021 輪調查在 2022 年訪問。汶萊和東帝汶未列於這份下載檔，緬甸最新是 2021 年，新加坡 2024 年未公布本頁所用數碼付款及應急資金系列。保留各項缺數，不作插值。新加坡 2024 年採電話訪問，與 2021 年面談不同。

資料口徑見[官方詞彙表](https://thedocs.worldbank.org/en/doc/be6615202d1f08a25855c8ac2d615122-0050012025/related/GlobalFindex2025-glossary.xlsx)、[調查方法](https://thedocs.worldbank.org/en/doc/be6615202d1f08a25855c8ac2d615122-0050012025/related/Survey-methodology.pdf)、[應急資金問題](https://microdata.worldbank.org/catalog/7860/variable/V83)和[越南 2022 實際調查年份](https://microdata.worldbank.org/catalog/5861)。
