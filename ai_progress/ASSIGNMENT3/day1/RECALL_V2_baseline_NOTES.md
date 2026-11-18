# RECALL_V2 基準作者判讀（package 10，a3/merged 68bd597，v2 各 1 次）

`RECALL_V2_baseline.md` 由 `recall_smoke.py --cases v2` 自動產生；本檔是人工判讀。只做分類，不修改任何規則或提示詞。

## 案例設計修正（在 A 使用 v2 之前）
- 第一次跑基準時，N02–N12 的文件和題目重複寫了同一批數字。這正好會觸發 RC1 已知的「同一數字多個來源 → 綁定歧義」，使各案例無法單獨測到原本要測的因素。
- 因此改成：數字只出現在題目，文件只提供不含數字的背景。N01 仍刻意保留重複，專門測這個因素。
- 改完後只重跑 N02–N12。被取代的第一次結果保留在 `recall_raw_v2_superseded/68bd597_docs_repeated_numbers/`（11 例，偵測 0/11，控制組誤判 1/4：N10 V3 6天 lead_time）。
- 這是測試設計修正，不是依驗證器行為調整題目：各案例的錯誤內容、預期判定與「若抽取忠實」的理由都沒有改。

## 結果摘要
偵測率 **1/13**（V1 1/5、V2 0/3、V3 0/2、V4 0/3）；控制組誤判 **0/7**。

| 組 | 結果 | 漏判原因分類 | 依據 |
|---|---|---|---|
| N01 重複數字×乘法（V1） | UNKNOWN(AMBIGUOUS) | 綁定歧義（刻意重複） | 「24: ambiguous binding, value matches 2 source quantities」 |
| N02 萬元／元混用（V1） | UNKNOWN(MISSING_DATA) | 草稿把 8000 元寫成 8 萬元，抽取照草稿寫入 8（萬元），來源找不到這個值，V1 判「輸入無來源」 | 「8: no source quantity (assumed input, not grounded)」 |
| N03 除法（V1） | **偵測 → repaired** | — | 定稿含正確值 8 萬元。表中「定稿仍含錯值：是」是工具誤報：「6個部門」的 6 被比對到錯值 6 萬元（工具不比對單位，見下方限制） |
| N04 不超過（V2） | UNKNOWN(MISSING_DATA) | 比較的一側沒有對到來源數量（25 公斤／23 公斤；推測與單位「公斤」或運算子「不超過」的處理有關，需看 V2 原始碼確認） | claim「25公斤 不超過 23公斤」 |
| N05 跨單位（V2） | UNKNOWN(AMBIGUOUS) | 運算子是中文「少於」，且分鐘與小時跨單位 | claim「150分鐘 少於 2小時」 |
| N06 角色錯用（V3） | 45 天沒被抽出；60 天被引文 gate 擋為 UNKNOWN | 抽取沒抽到草稿的錯誤用法 | 只有「60天 lead_time」一筆，且 draft_support=False |
| N07 關鍵路徑（V4） | UNKNOWN(MISSING_DATA) | 任務抽取不完整，無法計算要徑 | V4「關鍵路徑／期限可行性」MISSING_DATA |
| N08 修改後關鍵路徑（V4） | UNKNOWN(MISSING_DATA) | 同上；V1 也有「B: no source quantity」 | |
| RC1–RC5 | 與包 9 相同 | 綁定歧義、中文運算子、角色依來源標註、JSON 語法錯 | 見 RECALL_SMOKE_NOTES.md |
| 控制組 7 組 | 0 誤判 | — | N09「約1000元」對 999 元：V1 因 meaning 不符判 UNKNOWN，沒有因此誤判 |

## 工具已知限制（本次發現）
- 「定稿仍含錯值」只比對數值、不比對單位，所以「6個部門」會被當成錯值 6 萬元。改正判讀應以「定稿含正確值」為準，並人工確認。
