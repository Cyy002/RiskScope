# A3 指標（a3_metrics）

- 根目錄：`ai_progress/ASSIGNMENT3/tools/verify_pkg4/nollm`
- 百分比一律附分子／分母；題數 < 5 的子集只報次數。
- M1–M4 需要評分結果：未提供評分輸入時為空欄（—）。

## before

- 結果：ok 2／失敗 0／缺漏 0（共 2；題數 2）
- M5（round 0）：None；（定稿）：None；UNKNOWN 細分：不可得（advice_verify meta 未記錄 reason_code 計數）
- M7：進入修正 0/2（2 題 < 5，只報次數）；VIOLATION 初稿 0 → 定稿 0；附註記 0/2（2 題 < 5，只報次數）；status {'None': 2}
- M8：模型呼叫 中位 0.0／p90 0.0；延遲 中位 0.2 s／p90 0.2 s（n=2）
- 退回範本：2/2（2 題 < 5，只報次數）

## after

- 結果：ok 2／失敗 0／缺漏 0（共 2；題數 2）
- M5（round 0）：None；（定稿）：None；UNKNOWN 細分：不可得（advice_verify meta 未記錄 reason_code 計數）
- M7：進入修正 0/2（2 題 < 5，只報次數）；VIOLATION 初稿 0 → 定稿 0；附註記 0/2（2 題 < 5，只報次數）；status {'None': 2}
- M8：模型呼叫 中位 0.0／p90 0.0；延遲 中位 0.1 s／p90 0.1 s（n=2）
- 退回範本：2/2（2 題 < 5，只報次數）

## Before／After 逐題配對

| case | run | B 狀態 | B reply_source | B 延遲 s | A 狀態 | A status | A reply_source | A VIOL 初→定 | A 註記 | A 呼叫 | A 延遲 s | M1 | M2 | M3 | M4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BB01 | 1 | ok | deterministic_template | 0.2 | ok | — | deterministic_template | —→— | 否 | 0 | 0.1 | — | — | — | — |
| BB05 | 1 | ok | deterministic_template | 0.1 | ok | — | deterministic_template | —→— | 否 | 0 | 0.1 | — | — | — | — |
