# Before 基準延遲量測（822b9f9，5 題各 1 次）

量測方式：
```
OLLAMA_URL=http://127.0.0.1:11434 OLLAMA_MODEL=qwen3:8b .venv/bin/python \
  ai_progress/RISK_INTELLIGENCE_EVALUATION/tools/run_cases.py \
  --cases ai_progress/RISK_INTELLIGENCE_EVALUATION/BENCHMARK_CASES/dev \
  --out ai_progress/ASSIGNMENT3/day0/runs/before_822b9f9 \
  --llm --only BB03,BB08,BB09,BB12,BB15
```
原始輸出（含每題完整 reply、llm_calls、facts/options 等）：
`ai_progress/ASSIGNMENT3/day0/runs/before_822b9f9/<CASE>.result.json`
（stdout 摘要：`ai_progress/ASSIGNMENT3/day0/run_cases_before_stdout.txt`）

每題執行皆 1 次，無逾時、無重跑。

| 題目 | elapsed_s | M7 結果 (m7_verdict) | 回覆來源 (reply_source) | 來源檔案 |
|---|---|---|---|---|
| BB03 | 57.2 | accepted=True, reason=None | llm_phrased | runs/before_822b9f9/BB03.result.json → turns[0].elapsed_s / m7_verdict / reply_source |
| BB08 | 50.6 | accepted=True, reason=None | llm_phrased | runs/before_822b9f9/BB08.result.json → turns[0].elapsed_s / m7_verdict / reply_source |
| BB09 | 30.2 | accepted=True, reason=None | llm_phrased | runs/before_822b9f9/BB09.result.json → turns[0].elapsed_s / m7_verdict / reply_source |
| BB12 | 45.7 | accepted=True, reason=None | llm_phrased | runs/before_822b9f9/BB12.result.json → turns[0].elapsed_s / m7_verdict / reply_source |
| BB15 | 52.5 | accepted=True, reason=None | llm_phrased | runs/before_822b9f9/BB15.result.json → turns[0].elapsed_s / m7_verdict / reply_source |

統計（elapsed_s，單位：秒）：
- 中位數（median）：**50.6**（來源：上表 elapsed_s 欄，Python `statistics.median([57.2,50.6,30.2,45.7,52.5])`）
- 最大值（max）：**57.2**（BB03；來源：同上，`max(...)`）

備註：
- 5 題 llm_state 皆為 `ACCEPTED`，m7_verdict.accepted 皆為 `True`（即 `_reply_is_trustworthy()` / M7 未拒絕任何一題），reply_source 皆為 `llm_phrased`（非 `deterministic_template`）。
- elapsed_s 為該輪對話端到端耗時（含 LLM 呼叫與後續處理），詳見各 result.json 內 `turns[0].llm_calls[].diag.elapsed_seconds`（單次 LLM 呼叫耗時，略小於整輪 elapsed_s）。
