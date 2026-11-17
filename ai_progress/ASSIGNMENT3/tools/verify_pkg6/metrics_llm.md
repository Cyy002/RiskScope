# A3 指標（a3_metrics）

- 根目錄：`ai_progress/ASSIGNMENT3/tools/verify_pkg4/llm`
- 百分比一律附分子／分母；題數 < 5 的子集只報次數。
- M1–M4 需要評分結果：未提供評分輸入時為空欄（—）。

## after

- 結果：ok 1／失敗 0／缺漏 0（共 1；題數 1）
- M5（round 0）：{'PASS': 1, 'VIOLATION': 1, 'UNKNOWN': 10}；（定稿）：{'PASS': 1, 'VIOLATION': 1, 'UNKNOWN': 10}；UNKNOWN 細分：不可得（advice_verify meta 未記錄 reason_code 計數）
- M7：進入修正 1/1（1 題 < 5，只報次數）；VIOLATION 初稿 1 → 定稿 1；附註記 1/1（1 題 < 5，只報次數）；status {'budget_exceeded': 1}
- M8：模型呼叫 中位 5.0／p90 5.0；延遲 中位 487.1 s／p90 487.1 s（n=1）
- 退回範本：0/1（1 題 < 5，只報次數）

## Before／After 逐題配對

| case | run | B 狀態 | B reply_source | B 延遲 s | A 狀態 | A status | A reply_source | A VIOL 初→定 | A 註記 | A 呼叫 | A 延遲 s | M1 | M2 | M3 | M4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BB01 | 1 | — | — | — | ok | budget_exceeded | llm_phrased | 1→1 | 是 | 5 | 487.1 | — | — | — | — |
