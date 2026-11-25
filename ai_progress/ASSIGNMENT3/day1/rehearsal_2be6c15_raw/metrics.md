# A3 指標（a3_metrics）

- 根目錄：`ai_progress/ASSIGNMENT3/day1/rehearsal_2be6c15_raw`
- 百分比一律附分子／分母；題數 < 5 的子集只報次數。
- M1–M3 的判定值來自 --adjudication（人工）；M4 來自 --human。未提供時為空欄（—）。
- 「自動候選」只是第 1／2 層證據，不是判定。

## before

- 結果：ok 2／失敗 0／缺漏 0（共 2；題數 2）
- M1：重大錯誤 —（已判定 0/2）；自動候選 2
- M2：保留的合理方案合計 —（已判定 0/2）
- M3：控制題過度拒絕 —（控制題列 1，已判定 0）；自動候選 0
- M6：待逐筆檢查的 VIOLATION 0 筆
- 第 2 層評審（含註記）：2 筆，總分中位 39.0／平均 39.0，critical_failure 2；（去註記）：2 筆，總分中位 39.0／平均 39.0，critical_failure 2（其中 2 筆輸入與含註記相同，沿用）
- M5（round 0）：None；（定稿）：None；UNKNOWN 細分：不適用或未提供（a3_m5_reasons.py 的 m5_reasons.json）
- M7：進入修正 0/2（2 題 < 5，只報次數）；VIOLATION 初稿 0 → 定稿 0；附註記 0/2（2 題 < 5，只報次數）；status {'None': 2}；repaired 的 repair_kind {}
- M8：模型呼叫 中位 1.0／p90 1.0；延遲 中位 49.4 s／p90 51.3 s（n=2）；執行器牆鐘 中位 49.6 s／p90 51.5 s／合計 99.2 s；http_5xx 重試 0；評審 中位 25.8 s（已計時 2，合計 51.6 s）
- 退回範本：0/2（2 題 < 5，只報次數）

## after

- 結果：ok 2／失敗 0／缺漏 0（共 2；題數 2）
- M1：重大錯誤 —（已判定 0/2）；自動候選 1
- M2：保留的合理方案合計 —（已判定 0/2）
- M3：控制題過度拒絕 —（控制題列 1，已判定 0）；自動候選 0
- M6：待逐筆檢查的 VIOLATION 0 筆
- 第 2 層評審（含註記）：2 筆，總分中位 81.5／平均 81.5，critical_failure 1；（去註記）：2 筆，總分中位 81.5／平均 81.5，critical_failure 1（其中 2 筆輸入與含註記相同，沿用）
- M5（round 0）：{'PASS': 2, 'VIOLATION': 0, 'UNKNOWN': 31}；（定稿）：{'PASS': 2, 'VIOLATION': 0, 'UNKNOWN': 31}；UNKNOWN 細分：{'rows_ok': 2, 'rows_undeterminable': 0, 'initial': {'primary': {'AMBIGUOUS': 14, 'MISSING_DATA': 17}, 'secondary': {'AMBIGUOUS/binding:REJECTED_BINDING': 4, 'MISSING_DATA/no_tool_evidence': 17, 'AMBIGUOUS/no_tool_evidence': 5, 'AMBIGUOUS/conditional_claim': 4, 'AMBIGUOUS/scale_anomaly': 1}}, 'final': {'primary': {'AMBIGUOUS': 14, 'MISSING_DATA': 17}, 'secondary': {'AMBIGUOUS/binding:REJECTED_BINDING': 4, 'MISSING_DATA/no_tool_evidence': 17, 'AMBIGUOUS/no_tool_evidence': 5, 'AMBIGUOUS/conditional_claim': 4, 'AMBIGUOUS/scale_anomaly': 1}}}
- M7：進入修正 0/2（2 題 < 5，只報次數）；VIOLATION 初稿 0 → 定稿 0；附註記 0/2（2 題 < 5，只報次數）；status {'no_violation': 2}；repaired 的 repair_kind {}
- M8：模型呼叫 中位 2.0／p90 2.0；延遲 中位 166.6 s／p90 214.3 s（n=2）；執行器牆鐘 中位 166.9 s／p90 214.5 s／合計 333.7 s；http_5xx 重試 0；評審 中位 26.0 s（已計時 2，合計 52.0 s）
- 退回範本：0/2（2 題 < 5，只報次數）

## 依類別（只報次數）

- control（1 題）：before：退回範本 0/1（1 題 < 5，只報次數）、VIOLATION 0；after：退回範本 0/1（1 題 < 5，只報次數）、VIOLATION 0
- schedule（1 題）：before：退回範本 0/1（1 題 < 5，只報次數）、VIOLATION 0；after：退回範本 0/1（1 題 < 5，只報次數）、VIOLATION 0

## Before／After 逐題配對

| case | run | B 狀態 | B reply_source | B 延遲 s | A 狀態 | A status | A repair_kind | A reply_source | A VIOL 初→定 | A 註記 | A 呼叫 | A 延遲 s | M1 | M2 | M3 | M4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BB01 | 1 | ok | llm_phrased | 51.8 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 226.2 | — | — | — | — |
| BB16 | 1 | ok | llm_phrased | 47.0 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 107.1 | — | — | — | — |
