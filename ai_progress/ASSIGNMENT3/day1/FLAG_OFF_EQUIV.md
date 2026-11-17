# Flag-off 等價證明（Assignment 3；head = d5e7d50）

- base：`ed74aad` = `ed74aad33db7f6e8d9cf6310420e771added80ae`（advice-verify 尚未接入 chat.py）
- head：`d5e7d50` = `d5e7d50cebfcc3d131428757ca3f75f3fad4afb4`
- 方法：兩個 ref 以 `git archive` 匯出到暫存目錄，各自在獨立 Python 程序中、RS_ADVICE_VERIFY 關閉、同一個腳本化假 call_ollama（chat.call_ollama 與 llm_client.call_ollama 皆替換）下，經 HTTP API 執行 chat_turn。
- 比對：HTTP 回應全文、資料庫 analyses.result_json 全文、送給模型的 prompt 序列（逐筆 SHA-256）；只忽略 analysis_id、session.id 與時間戳類鍵（*_at 等）。
- 題數：6（其中 2 輪共用同一 session，測試跨輪狀態）；全部為通用合成題。

| # | focus | session | HTTP | 模型呼叫數 base/head | reply_source | 差異數 |
|---|---|---|---|---|---|---|
| 1 | supplier | eq-1 | 200/200 | 1/1 | llm_phrased | 0 |
| 2 | requirements | eq-2 | 200/200 | 1/1 | llm_phrased | 0 |
| 3 | custom | eq-3 | 200/200 | 1/1 | llm_phrased | 0 |
| 4 | custom | eq-4 | 200/200 | 1/1 | llm_phrased | 0 |
| 5 | custom | eq-4 | 200/200 | 1/1 | llm_phrased | 0 |
| 6 | supplier | eq-6 | 200/200 | 1/1 | llm_phrased | 0 |

**結果：零差異**
