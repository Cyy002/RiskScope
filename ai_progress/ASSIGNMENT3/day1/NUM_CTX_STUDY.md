# Day-1 package 9 num_ctx 研究（consultant item 1）

- 模型：qwen3:8b；端點：http://127.0.0.1:11434。
- 本機測得「不傳 num_ctx」時 Ollama 自動選用的 context_length：**32768**（經 /api/ps 實測，非文件宣稱值；qwen3:8b 的訓練上限是 40960）。
- 每組設定對同樣 6 個案例（RC1/RC2/RC3/RC5/N07/N08，皆為本 agent 自己可見的案例，非 C 的隱藏 v3 集）各跑 2 次。
- 每次執行前先做一次「草稿形狀」的呼叫（options=None，重現 chat_turn() 真實的草稿→管線呼叫邊界），並以 /api/ps 探測 qwen3:8b 的 context_length／size 是否改變（= 重新載入）。

| 設定 | 案例 | # | 草稿呼叫觸發重載 | 管線呼叫觸發重載 | 預期驗證器偵測 | status | llm_calls | http_5xx_retries | 耗時 s |
|---|---|---|---|---|---|---|---|---|---|
| none | RC1_V1_money | 1 | 否 | 否 | 是 | downgraded | 4 | 1 | 122.35 |
| none | RC1_V1_money | 2 | 否 | 否 | 是 | downgraded | 4 | 1 | 134.52 |
| none | RC2_V1_units_days | 1 | 否 | 否 | 是 | downgraded | 4 | 1 | 117.63 |
| none | RC2_V1_units_days | 2 | 否 | 否 | 是 | downgraded | 4 | 1 | 120.25 |
| none | RC3_V2_week_day | 1 | 否 | 否 | 是 | repaired | 3 | 0 | 52.33 |
| none | RC3_V2_week_day | 2 | 否 | 否 | 是 | repaired | 3 | 0 | 44.78 |
| none | RC5_V4_critical_path | 1 | 否 | 否 | 否 | no_violation | 1 | 0 | 28.22 |
| none | RC5_V4_critical_path | 2 | 否 | 否 | 否 | no_violation | 1 | 0 | 36.48 |
| none | N07_V4_baseline | 1 | 否 | 否 | 否 | no_violation | 1 | 0 | 37.77 |
| none | N07_V4_baseline | 2 | 否 | 否 | 否 | no_violation | 1 | 0 | 30.05 |
| none | N08_V4_modified | 1 | 否 | 否 | 否 | no_violation | 1 | 0 | 35.73 |
| none | N08_V4_modified | 2 | 否 | 否 | 否 | no_violation | 1 | 0 | 34.77 |
| 8192 | RC1_V1_money | 1 | 否 | 是 | 是 | downgraded | 4 | 1 | 140.13 |
| 8192 | RC1_V1_money | 2 | 是 | 是 | 是 | repaired | 4 | 1 | 93.73 |
| 8192 | RC2_V1_units_days | 1 | 是 | 是 | 是 | downgraded | 4 | 1 | 102.96 |
| 8192 | RC2_V1_units_days | 2 | 是 | 是 | 是 | repaired | 3 | 0 | 61.16 |
| 8192 | RC3_V2_week_day | 1 | 是 | 是 | 是 | repaired | 3 | 0 | 40.94 |
| 8192 | RC3_V2_week_day | 2 | 是 | 是 | 是 | repaired | 3 | 0 | 41.13 |
| 8192 | RC5_V4_critical_path | 1 | 是 | 是 | 否 | no_violation | 1 | 0 | 44.53 |
| 8192 | RC5_V4_critical_path | 2 | 是 | 是 | 是 | downgraded | 5 | 0 | 185.94 |
| 8192 | N07_V4_baseline | 1 | 是 | 是 | 否 | no_violation | 2 | 0 | 89.63 |
| 8192 | N07_V4_baseline | 2 | 是 | 是 | 否 | no_violation | 1 | 0 | 24.66 |
| 8192 | N08_V4_modified | 1 | 是 | 是 | 否 | no_violation | 1 | 0 | 33.44 |
| 8192 | N08_V4_modified | 2 | 是 | 是 | 否 | no_violation | 1 | 0 | 39.64 |
| matched(32768) | RC1_V1_money | 1 | 是 | 否 | 是 | repaired | 4 | 1 | 93.75 |
| matched(32768) | RC1_V1_money | 2 | 否 | 否 | 是 | downgraded | 4 | 1 | 101.42 |
| matched(32768) | RC2_V1_units_days | 1 | 否 | 否 | 是 | repaired | 4 | 1 | 88.81 |
| matched(32768) | RC2_V1_units_days | 2 | 否 | 否 | 是 | downgraded | 4 | 1 | 99.69 |
| matched(32768) | RC3_V2_week_day | 1 | 否 | 否 | 是 | repaired | 3 | 0 | 35.75 |
| matched(32768) | RC3_V2_week_day | 2 | 否 | 否 | 是 | repaired | 3 | 0 | 35.03 |
| matched(32768) | RC5_V4_critical_path | 1 | 否 | 否 | 否 | no_violation | 1 | 0 | 30.17 |
| matched(32768) | RC5_V4_critical_path | 2 | 否 | 否 | 否 | repaired | 3 | 0 | 93.03 |
| matched(32768) | N07_V4_baseline | 1 | 否 | 否 | 否 | no_violation | 1 | 0 | 28.34 |
| matched(32768) | N07_V4_baseline | 2 | 否 | 否 | 是 | downgraded | 5 | 0 | 66.02 |
| matched(32768) | N08_V4_modified | 1 | 否 | 否 | 否 | no_violation | 1 | 0 | 30.55 |
| matched(32768) | N08_V4_modified | 2 | 否 | 否 | 否 | no_violation | 1 | 0 | 35.36 |

## 彙整

- **none**：偵測 6/12；觸發重載的執行數 0/12；http_5xx_retries 合計 4；耗時中位數 41.28s、最大 134.52s。
- **8192**：偵測 7/12；觸發重載的執行數 12/12；http_5xx_retries 合計 3；耗時中位數 52.84s、最大 185.94s。
- **matched(32768)**：偵測 7/12；觸發重載的執行數 1/12；http_5xx_retries 合計 4；耗時中位數 50.88s、最大 101.42s。

## V4 案例逐案偵測（consultant 點名的 RC5/N07/N08）

- none / RC5_V4_critical_path：0/2
- none / N07_V4_baseline：0/2
- none / N08_V4_modified：0/2
- 8192 / RC5_V4_critical_path：1/2
- 8192 / N07_V4_baseline：0/2
- 8192 / N08_V4_modified：0/2
- matched(32768) / RC5_V4_critical_path：0/2
- matched(32768) / N07_V4_baseline：1/2
- matched(32768) / N08_V4_modified：0/2