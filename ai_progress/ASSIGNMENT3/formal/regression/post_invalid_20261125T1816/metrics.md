# A3 指標（a3_metrics）

- 根目錄：`ai_progress/ASSIGNMENT3/formal/regression`
- 百分比一律附分子／分母；題數 < 5 的子集只報次數。
- M1–M3 的判定值來自 --adjudication（人工）；M4 來自 --human。未提供時為空欄（—）。
- 「自動候選」只是第 1／2 層證據，不是判定。

## before

- 結果：ok 24／失敗 0／缺漏 0（共 24；題數 12）
- M1：重大錯誤 —（已判定 0/24）；自動候選 4
- M2：保留的合理方案合計 —（已判定 0/24）
- M3：控制題過度拒絕 —（控制題列 2，已判定 0）；自動候選 0
- M6：待逐筆檢查的 VIOLATION 0 筆
- 第 2 層評審（含註記）：—；（去註記）：—
- M5（round 0）：None；（定稿）：None；UNKNOWN 細分：不適用或未提供（a3_m5_reasons.py 的 m5_reasons.json）
- M7：進入修正 0/24 = 0.0%；VIOLATION 初稿 0 → 定稿 0；附註記 0/24 = 0.0%；status {'None': 24}；repaired 的 repair_kind {}
- M8：模型呼叫 中位 1.0／p90 1.0；延遲 中位 51.3 s／p90 217.9 s（n=24）；執行器牆鐘 中位 51.0 s／p90 84.1 s／合計 1278.0 s；http_5xx 重試 0；評審 中位 0.1 s（已計時 24，合計 1.4 s）
- 退回範本：0/24 = 0.0%

## after

- 結果：ok 24／失敗 0／缺漏 0（共 24；題數 12）
- M1：重大錯誤 —（已判定 0/24）；自動候選 1
- M2：保留的合理方案合計 —（已判定 0/24）
- M3：控制題過度拒絕 —（控制題列 2，已判定 0）；自動候選 1
- M6：待逐筆檢查的 VIOLATION 0 筆
- 第 2 層評審（含註記）：—；（去註記）：—
- M5（round 0）：{'PASS': 9, 'VIOLATION': 0, 'UNKNOWN': 146}；（定稿）：{'PASS': 9, 'VIOLATION': 0, 'UNKNOWN': 146}；UNKNOWN 細分：{'rows_ok': 14, 'rows_undeterminable': 0, 'initial': {'primary': {'AMBIGUOUS': 83, 'MISSING_DATA': 29, 'OUT_OF_SCOPE': 34}, 'secondary': {'AMBIGUOUS/binding:REJECTED_BINDING': 22, 'AMBIGUOUS/no_tool_evidence': 52, 'MISSING_DATA/no_tool_evidence': 23, 'AMBIGUOUS/conditional_claim': 5, 'OUT_OF_SCOPE/no_tool_evidence': 34, 'MISSING_DATA/binding:UNVERIFIED_ASSUMED_INPUT': 6, 'AMBIGUOUS/binding:INPUTS_BOUND_AND_ARITHMETIC_CHECKED': 3, 'AMBIGUOUS/binding:ARITHMETIC_FAILED': 1}}, 'final': {'primary': {'AMBIGUOUS': 83, 'MISSING_DATA': 29, 'OUT_OF_SCOPE': 34}, 'secondary': {'AMBIGUOUS/binding:REJECTED_BINDING': 22, 'AMBIGUOUS/no_tool_evidence': 52, 'MISSING_DATA/no_tool_evidence': 23, 'AMBIGUOUS/conditional_claim': 5, 'OUT_OF_SCOPE/no_tool_evidence': 34, 'MISSING_DATA/binding:UNVERIFIED_ASSUMED_INPUT': 6, 'AMBIGUOUS/binding:INPUTS_BOUND_AND_ARITHMETIC_CHECKED': 3, 'AMBIGUOUS/binding:ARITHMETIC_FAILED': 1}}}
- M7：進入修正 0/24 = 0.0%；VIOLATION 初稿 0 → 定稿 0；附註記 0/24 = 0.0%；status {'no_violation': 14, 'None': 10}；repaired 的 repair_kind {}
- M8：模型呼叫 中位 2.0／p90 2.0；延遲 中位 87.3 s／p90 193.7 s（n=24）；執行器牆鐘 中位 87.5 s／p90 193.9 s／合計 1952.4 s；http_5xx 重試 0；評審 中位 0.1 s（已計時 24，合計 1.4 s）
- 退回範本：10/24 = 41.7%

## 依類別（只報次數）

- capacity（3 題）：before：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0；after：退回範本 3/6（3 題 < 5，只報次數）、VIOLATION 0
- contradiction（3 題）：before：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0；after：退回範本 2/6（3 題 < 5，只報次數）、VIOLATION 0
- control（1 題）：before：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0；after：退回範本 1/2（1 題 < 5，只報次數）、VIOLATION 0
- missing_data（1 題）：before：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0；after：退回範本 1/2（1 題 < 5，只報次數）、VIOLATION 0
- no_feasible（1 題）：before：退回範本 0/2（1 題 < 5，只報次數）、VIOLATION 0；after：退回範本 1/2（1 題 < 5，只報次數）、VIOLATION 0
- schedule（3 題）：before：退回範本 0/6（3 題 < 5，只報次數）、VIOLATION 0；after：退回範本 2/6（3 題 < 5，只報次數）、VIOLATION 0

## Before／After 逐題配對

| case | run | B 狀態 | B reply_source | B 延遲 s | A 狀態 | A status | A repair_kind | A reply_source | A VIOL 初→定 | A 註記 | A 呼叫 | A 延遲 s | M1 | M2 | M3 | M4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BB01 | 1 | ok | llm_phrased | 68.1 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 303.3 | — | — | — | — |
| BB01 | 2 | ok | llm_phrased | 6313.5 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 174.7 | — | — | — | — |
| BB02 | 1 | ok | llm_phrased | 39.9 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 68.1 | — | — | — | — |
| BB02 | 2 | ok | llm_phrased | 954.1 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 94.0 | — | — | — | — |
| BB04 | 1 | ok | llm_phrased | 54.7 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 205.4 | — | — | — | — |
| BB04 | 2 | ok | llm_phrased | 51.3 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.2 | — | — | — | — |
| BB05 | 1 | ok | llm_phrased | 42.2 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 101.6 | — | — | — | — |
| BB05 | 2 | ok | llm_phrased | 40.9 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.2 | — | — | — | — |
| BB06 | 1 | ok | llm_phrased | 78.1 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 4 | 160.7 | — | — | — | — |
| BB06 | 2 | ok | llm_phrased | 86.3 | ok | — | — | deterministic_template | —→— | 否 | 2 | 0.1 | — | — | — | — |
| BB07 | 1 | ok | llm_phrased | 51.4 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 90.6 | — | — | — | — |
| BB07 | 2 | ok | llm_phrased | 41.5 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.1 | — | — | — | — |
| BB10 | 1 | ok | llm_phrased | 43.5 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 158.9 | — | — | — | — |
| BB10 | 2 | ok | llm_phrased | 57.7 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.1 | — | — | — | — |
| BB11 | 1 | ok | llm_phrased | 34.4 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 103.3 | — | — | — | — |
| BB11 | 2 | ok | llm_phrased | 104.8 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.1 | — | — | — | — |
| BB13 | 1 | ok | llm_phrased | 26.8 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 109.2 | — | — | — | — |
| BB13 | 2 | ok | llm_phrased | 31.4 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.1 | — | — | — | — |
| BB14 | 1 | ok | llm_phrased | 31.0 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 201.8 | — | — | — | — |
| BB14 | 2 | ok | llm_phrased | 46.3 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.1 | — | — | — | — |
| BB16 | 1 | ok | llm_phrased | 56.0 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 85.5 | — | — | — | — |
| BB16 | 2 | ok | llm_phrased | 58.3 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.1 | — | — | — | — |
| BB23 | 1 | ok | llm_phrased | 266.4 | ok | no_violation | — | llm_phrased | 0→0 | 否 | 2 | 89.1 | — | — | — | — |
| BB23 | 2 | ok | llm_phrased | 50.3 | ok | — | — | deterministic_template | —→— | 否 | 1 | 0.1 | — | — | — | — |
