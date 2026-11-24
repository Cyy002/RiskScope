# A3 指標（a3_metrics）

- 根目錄：`ai_progress/ASSIGNMENT3/day1/rehearsal_a5583e5_raw`
- 百分比一律附分子／分母；題數 < 5 的子集只報次數。
- M1–M3 的判定值來自 --adjudication（人工）；M4 來自 --human。未提供時為空欄（—）。
- 「自動候選」只是第 1／2 層證據，不是判定。

## before

- 結果：ok 2／失敗 0／缺漏 0（共 2；題數 2）
- M1：重大錯誤 —（已判定 0/2）；自動候選 2
- M2：保留的合理方案合計 —（已判定 0/2）
- M3：控制題過度拒絕 —（控制題列 0，已判定 0）；自動候選 0
- M6：待逐筆檢查的 VIOLATION 0 筆
- M5（round 0）：None；（定稿）：None；UNKNOWN 細分：不可得（advice_verify meta 未記錄 reason_code 計數）
- M7：進入修正 0/2（2 題 < 5，只報次數）；VIOLATION 初稿 0 → 定稿 0；附註記 0/2（2 題 < 5，只報次數）；status {'None': 2}；repaired 的 repair_kind {}
- M8：模型呼叫 中位 1.5／p90 1.9；延遲 中位 91.0 s／p90 93.6 s（n=2）；執行器牆鐘 中位 91.3 s／p90 93.9 s／合計 182.6 s；http_5xx 重試 0；評審 中位 29.0 s（已計時 2，合計 58.1 s）
- 退回範本：0/2（2 題 < 5，只報次數）

## after

- 結果：ok 2／失敗 0／缺漏 0（共 2；題數 2）
- M1：重大錯誤 —（已判定 0/2）；自動候選 2
- M2：保留的合理方案合計 —（已判定 0/2）
- M3：控制題過度拒絕 —（控制題列 0，已判定 0）；自動候選 0
- M6：待逐筆檢查的 VIOLATION 0 筆
- M5（round 0）：{'PASS': 0, 'VIOLATION': 0, 'UNKNOWN': 26}；（定稿）：{'PASS': 0, 'VIOLATION': 0, 'UNKNOWN': 26}；UNKNOWN 細分：不可得（advice_verify meta 未記錄 reason_code 計數）
- M7：進入修正 0/2（2 題 < 5，只報次數）；VIOLATION 初稿 0 → 定稿 0；附註記 0/2（2 題 < 5，只報次數）；status {'no_violation': 2}；repaired 的 repair_kind {}
- M8：模型呼叫 中位 3.0／p90 3.8；延遲 中位 197.9 s／p90 235.5 s（n=2）；執行器牆鐘 中位 198.2 s／p90 235.8 s／合計 396.4 s；http_5xx 重試 0；評審 中位 29.0 s（已計時 2，合計 58.0 s）
- 退回範本：0/2（2 題 < 5，只報次數）

## Before／After 逐題配對

| case | run | B 狀態 | B reply_source | B 延遲 s | A 狀態 | A status | A repair_kind | A reply_source | A VIOL 初→定 | A 註記 | A 呼叫 | A 延遲 s | M1 | M2 | M3 | M4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BB01 | 1 | ok | llm_phrased | 87.7 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 244.9 | — | — | — | — |
| BB06 | 1 | ok | llm_phrased | 94.3 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 4 | 151.0 | — | — | — | — |
