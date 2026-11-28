# Flag-off 等價證明（Assignment 3；head = HEAD）

- base：`822b9f9` = `822b9f96ca0681ec95a2300adc7337f6061f657f`（advice-verify 尚未接入 chat.py）
- head：`HEAD` = `a5583e5f79226d31833248d5a44df77a3ca61941`
- 方法：兩個 ref 以 `git archive` 匯出到暫存目錄，各自在獨立 Python 程序中、RS_ADVICE_VERIFY 關閉、同一個腳本化假 call_ollama（chat.call_ollama 與 llm_client.call_ollama 皆替換）下，經 HTTP API 執行 chat_turn。另外兩個情境（模型回 500／逾時，見下方第二個表）改用真實本機 HTTPServer，直接呼叫未替換的 `llm_client.call_ollama()`（package 10，review-b r2 B7）。
- 比對：HTTP 回應全文、資料庫 analyses.result_json 全文、送給模型的 prompt 序列（逐筆 SHA-256）；只忽略 analysis_id、session.id、時間戳類鍵（*_at 等）與 elapsed_seconds（真實計時，非決定性）。
- 題數：6（其中 2 輪共用同一 session，測試跨輪狀態）；全部為通用合成題。

| # | focus | session | HTTP | 模型呼叫數 base/head | reply_source | 差異數 |
|---|---|---|---|---|---|---|
| 1 | supplier | eq-1 | 200/200 | 1/1 | llm_phrased | 0 |
| 2 | requirements | eq-2 | 200/200 | 1/1 | llm_phrased | 0 |
| 3 | custom | eq-3 | 200/200 | 1/1 | llm_phrased | 0 |
| 4 | custom | eq-4 | 200/200 | 1/1 | llm_phrased | 0 |
| 5 | custom | eq-4 | 200/200 | 1/1 | llm_phrased | 0 |
| 6 | supplier | eq-6 | 200/200 | 1/1 | llm_phrased | 0 |

## llm_client.call_ollama() 原始診斷（未替換，真實本機伺服器）

| 情境 | base/head text | 差異數 |
|---|---|---|
| 模型回 500 | None/None | 0 |
| 逾時 | None/None | 0 |

**結果：零差異**

