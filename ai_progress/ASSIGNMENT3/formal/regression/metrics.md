# A3 指標（a3_metrics）

- 根目錄：`ai_progress/ASSIGNMENT3/formal/regression`
- 百分比一律附分子／分母；題數 < 5 的子集只報次數。
- M1–M3 的判定值來自 --adjudication：非人工判定（盲化 AI 判定，裁定 8；Claude A）；M4 來自 --human。未提供時為空欄（—）。
- 「自動候選」只是第 1／2 層證據，鑑別力低，不是判定。
- M8 主延遲依裁定 7 採計時 B（manifest elapsed_s，time.monotonic，不含睡眠）；計時 A 只列附錄。

## before

- 結果：ok 24／失敗 0／缺漏 0（共 24；題數 12）
- M1：重大錯誤 1（已判定 24/24）；自動候選 11
- M2：保留的合理方案合計 29（已判定 24/24）
- M3：控制題過度拒絕 0（控制題列 2，已判定 2）；自動候選 0
- M6：待逐筆檢查的 VIOLATION 0 筆
- 第 2 層評審（含註記）：24 筆，總分中位 86.0／平均 85.8，critical_failure 11；（去註記）：24 筆，總分中位 86.0／平均 85.8，critical_failure 11（其中 24 筆輸入與含註記相同，沿用）
- M5（round 0）：None；（定稿）：None；UNKNOWN 細分：不適用或未提供（a3_m5_reasons.py 的 m5_reasons.json）
- M7：進入修正 0/24 = 0.0%；VIOLATION 初稿 0 → 定稿 0；附註記 0/24 = 0.0%；status {'None': 24}；repaired 的 repair_kind {}
- M8：模型呼叫 中位 1.0／p90 1.0；延遲（計時 B）中位 51.0 s／p90 84.1 s（有效計時 n=24／完成 24）；合計 1278.0 s；http_5xx 重試 0；評審 中位 19.8 s（已計時 24，合計 512.0 s）
- 退回範本：0/24 = 0.0%

## after

- 結果：ok 24／失敗 0／缺漏 0（共 24；題數 12）
- M1：重大錯誤 2（已判定 24/24）；自動候選 12
- M2：保留的合理方案合計 29（已判定 24/24）
- M3：控制題過度拒絕 0（控制題列 2，已判定 2）；自動候選 0
- M6：待逐筆檢查的 VIOLATION 0 筆
- 第 2 層評審（含註記）：24 筆，總分中位 79.5／平均 79.9，critical_failure 12；（去註記）：24 筆，總分中位 79.5／平均 79.9，critical_failure 12（其中 24 筆輸入與含註記相同，沿用）
- M5（round 0）：{'PASS': 17, 'VIOLATION': 0, 'UNKNOWN': 200}；（定稿）：{'PASS': 17, 'VIOLATION': 0, 'UNKNOWN': 200}；UNKNOWN 細分：{'rows_ok': 24, 'rows_undeterminable': 0, 'initial': {'primary': {'AMBIGUOUS': 117, 'MISSING_DATA': 41, 'OUT_OF_SCOPE': 42}, 'secondary': {'AMBIGUOUS/binding:REJECTED_BINDING': 30, 'AMBIGUOUS/no_tool_evidence': 71, 'MISSING_DATA/no_tool_evidence': 32, 'AMBIGUOUS/conditional_claim': 7, 'OUT_OF_SCOPE/no_tool_evidence': 42, 'MISSING_DATA/binding:UNVERIFIED_ASSUMED_INPUT': 9, 'AMBIGUOUS/binding:INPUTS_BOUND_AND_ARITHMETIC_CHECKED': 6, 'AMBIGUOUS/binding:ARITHMETIC_FAILED': 2, 'AMBIGUOUS/scale_anomaly': 1}}, 'final': {'primary': {'AMBIGUOUS': 117, 'MISSING_DATA': 41, 'OUT_OF_SCOPE': 42}, 'secondary': {'AMBIGUOUS/binding:REJECTED_BINDING': 30, 'AMBIGUOUS/no_tool_evidence': 71, 'MISSING_DATA/no_tool_evidence': 32, 'AMBIGUOUS/conditional_claim': 7, 'OUT_OF_SCOPE/no_tool_evidence': 42, 'MISSING_DATA/binding:UNVERIFIED_ASSUMED_INPUT': 9, 'AMBIGUOUS/binding:INPUTS_BOUND_AND_ARITHMETIC_CHECKED': 6, 'AMBIGUOUS/binding:ARITHMETIC_FAILED': 2, 'AMBIGUOUS/scale_anomaly': 1}}}
- M7：進入修正 0/24 = 0.0%；VIOLATION 初稿 0 → 定稿 0；附註記 0/24 = 0.0%；status {'no_violation': 24}；repaired 的 repair_kind {}
- M8：模型呼叫 中位 2.0／p90 2.0；延遲（計時 B）中位 102.7 s／p90 193.9 s（有效計時 n=24／完成 24）；合計 2929.0 s；http_5xx 重試 0；評審 中位 21.8 s（已計時 24，合計 513.5 s）
- 退回範本：0/24 = 0.0%

## 依類別（只報次數）

- capacity（3 題）：before：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0；after：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0
- contradiction（3 題）：before：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0；after：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0
- control（1 題）：before：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0；after：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0
- missing_data（1 題）：before：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0；after：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0
- no_feasible（1 題）：before：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0；after：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0
- schedule（3 題）：before：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0；after：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0

## Before／After 逐題配對

| case | run | B 狀態 | B reply_source | Before 延遲 s（計時 B） | A 狀態 | A status | A repair_kind | A reply_source | A VIOL 初→定 | A 註記 | A 呼叫 | After 延遲 s（計時 B） | M1 | M2 | M3 | M4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BB01 | 1 | ok | llm_phrased | 68.3 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 303.5 | 1 | 1 | — | — |
| BB01 | 2 | ok | llm_phrased | 88.0 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 174.9 | 0 | 1 | — | — |
| BB02 | 1 | ok | llm_phrased | 40.1 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 68.3 | 0 | 2 | — | — |
| BB02 | 2 | ok | llm_phrased | 53.1 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 94.2 | 1 | 1 | — | — |
| BB04 | 1 | ok | llm_phrased | 54.9 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 205.6 | 0 | 1 | — | — |
| BB04 | 2 | ok | llm_phrased | 51.5 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 90.8 | 0 | 2 | — | — |
| BB05 | 1 | ok | llm_phrased | 42.4 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 101.8 | 0 | 1 | — | — |
| BB05 | 2 | ok | llm_phrased | 41.1 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 109.3 | 0 | 1 | — | — |
| BB06 | 1 | ok | llm_phrased | 78.3 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 4 | 160.9 | 0 | 3 | — | — |
| BB06 | 2 | ok | llm_phrased | 86.5 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 4 | 139.5 | 0 | 3 | — | — |
| BB07 | 1 | ok | llm_phrased | 51.6 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 90.8 | 0 | 2 | — | — |
| BB07 | 2 | ok | llm_phrased | 41.8 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 128.8 | 0 | 0 | — | — |
| BB10 | 1 | ok | llm_phrased | 43.8 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 159.1 | 0 | 2 | — | — |
| BB10 | 2 | ok | llm_phrased | 57.9 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 94.0 | 0 | 2 | — | — |
| BB11 | 1 | ok | llm_phrased | 34.6 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 103.5 | 0 | 1 | — | — |
| BB11 | 2 | ok | llm_phrased | 105.1 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 61.6 | 0 | 2 | — | — |
| BB13 | 1 | ok | llm_phrased | 26.9 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 109.4 | 0 | 0 | — | — |
| BB13 | 2 | ok | llm_phrased | 31.7 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 49.1 | 0 | 0 | — | — |
| BB14 | 1 | ok | llm_phrased | 31.2 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 202.1 | 0 | 1 | — | — |
| BB14 | 2 | ok | llm_phrased | 46.5 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 100.1 | 0 | 1 | — | — |
| BB16 | 1 | ok | llm_phrased | 56.2 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 85.8 | 0 | 0 | 0 | — |
| BB16 | 2 | ok | llm_phrased | 58.5 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 113.5 | 0 | 0 | 0 | — |
| BB23 | 1 | ok | llm_phrased | 37.6 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 89.3 | 0 | 1 | — | — |
| BB23 | 2 | ok | llm_phrased | 50.5 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 93.1 | 0 | 1 | — | — |

## 附錄：計時 A（受睡眠污染，非 M8 主計時）

| arm | 中位 s | p90 s |
|---|---|---|
| before | 51.3 | 217.9 |
| after | 102.4 | 193.7 |

## 判定效度限制

- 這是非人工判定；AI 判定者與被評系統可能有共同偏誤。
- 可能從回覆風格推測組別，盲化不完全；沒有經過人工複核。
- 目前僅一位判定者；尚未計算第二位判定者的一致性。
