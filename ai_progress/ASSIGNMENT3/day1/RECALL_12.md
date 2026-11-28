# 正例偵測率（recall）冒煙測試（package 8）

> **由 Claude C 接手（包 20，2026-11-25）**：Claude A 額度用完後由 claude-c 接手收尾。核對 `recall_raw/2be6c15/`：RC1–RC8 × 2 共 **16/16** 次都有 result.json，沒有 error，**無缺漏，不需補跑**；本檔內容維持 A 產生的版本。本檔依 tag 列出 raw 目錄中所有 tag；**2be6c15 的結果在「ref `2be6c15…`」那一段**（偵測 6/10、控制組誤判 0/6）。

- 方法：跳過草稿生成，把預先寫好的草稿直接送進 `chat._run_advice_verify_pipeline(question, documents, draft)`；抽取與修正使用真模型 qwen3:8b；app 版本以 `git archive <ref>` 匯出。案例在 `tools/recall_cases.json`（5 組埋錯 + 3 組控制，皆為本工具自行撰寫的通用合成內容）。
- 「偵測」= 初次驗證（round 0）中**預期驗證器**判 VIOLATION。「改正」= 移除【系統驗證註記】後的定稿中出現重算正確值。
- 本工具只記錄與分類，不修改任何規則或提示詞。

## ref `1399e62e75dadffc94f496383c82523d78b25839`（tag 1399e62）

- **偵測率（預期驗證器）：6/10**；任一驗證器有 VIOLATION：6/10
- 依預期驗證器：V1 4/4；V2 2/2；V3 0/2；V4 0/2
- **控制組誤判：0/6**
- 初次抽取有效：16/16；進入修正：6；每例耗時 中位 41.5 s、最大 103.2 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | downgraded | 否 | 是 | 103.21 | 5 |  |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | downgraded | 否 | 是 | 85.07 | 5 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 是 | 87.95 | 5 |  |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 是 | downgraded | 否 | 是 | 102.59 | 5 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 4} | 是 | downgraded | 否 | 否 | 55.23 | 5 |  |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 是 | downgraded | 否 | 否 | 60.2 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 21.73 | 1 | 引文 gate 擋掉（draft_support=False） |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 11.84 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 44.2 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 42.1 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 34.15 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 27.46 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 20.89 | 1 |  |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 21.01 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 34.5 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 40.9 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 的計算「總支出」：18+7+2｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=27萬元，宣稱值=29萬元（原始輸出：`recall_raw/1399e62/RC1_V1_money_r1/`）
- RC1_V1_money r2：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 的計算「總支出」：18+7+2｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=27萬元，宣稱值=29萬元（原始輸出：`recall_raw/1399e62/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的計算「總產能」：240 * 15｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=3600件，宣稱值=3000件（原始輸出：`recall_raw/1399e62/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 的計算「總產能計算」：240 * 15｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=3600件，宣稱值=3000件（原始輸出：`recall_raw/1399e62/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的比較聲稱：3週 少於 18天｜驗證器：V2｜工具重算結果：（無可呈現的工具數值）（原始輸出：`recall_raw/1399e62/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的比較聲稱：3週 少於 18天｜驗證器：V2｜工具重算結果：（無可呈現的工具數值）（原始輸出：`recall_raw/1399e62/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw/1399e62/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw/1399e62/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw/1399e62/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：（無註記）（原始輸出：`recall_raw/1399e62/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/1399e62/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw/1399e62/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/1399e62/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw/1399e62/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/1399e62/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw/1399e62/RC8_control_schedule_capacity_r2/`）

## ref `2be6c159000f4b1b88042791d6797b4d43f3789d`（tag 2be6c15）

- **偵測率（預期驗證器）：6/10**；任一驗證器有 VIOLATION：6/10
- 依預期驗證器：V1 4/4；V2 2/2；V3 0/2；V4 0/2
- **控制組誤判：0/6**
- 初次抽取有效：16/16；進入修正：6；每例耗時 中位 39.4 s、最大 107.4 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 63.33 | 3 |  |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1} | 是 | repaired | 是 | 否 | 78.33 | 3 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 是 | 否 | 107.41 | 4 |  |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 是 | 102.28 | 4 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 否 | 67.87 | 5 |  |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 否 | 66.16 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 11.75 | 1 | 驗證器判 PASS |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 19.85 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 41.13 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 45.71 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 33.36 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 30.57 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 23.54 | 1 |  |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 24.48 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 33.82 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 37.61 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw/2be6c15/RC1_V1_money_r1/`）
- RC1_V1_money r2：（無註記）（原始輸出：`recall_raw/2be6c15/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw/2be6c15/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新計算後，「合計可完成3000件」這句的正確結果應為 3600件，與回覆中寫的 3000件 不一致。（原始輸出：`recall_raw/2be6c15/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新檢查後，「3週」與「18天」的大小關係其實跟回覆寫的相反。（原始輸出：`recall_raw/2be6c15/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新檢查後，「3週」與「18天」的大小關係其實跟回覆寫的相反。（原始輸出：`recall_raw/2be6c15/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw/2be6c15/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw/2be6c15/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw/2be6c15/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：（無註記）（原始輸出：`recall_raw/2be6c15/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/2be6c15/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw/2be6c15/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/2be6c15/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw/2be6c15/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/2be6c15/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw/2be6c15/RC8_control_schedule_capacity_r2/`）

## ref `07755f980b35ac8d182be4df499944f32bc878f6`（tag HEAD）

- **偵測率（預期驗證器）：6/6**；任一驗證器有 VIOLATION：6/6
- 依預期驗證器：V1 4/4；V2 2/2
- **控制組誤判：0/3**
- 初次抽取有效：9/9；進入修正：6；每例耗時 中位 58.9 s、最大 94.9 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 62.77 | 3 |  |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 59.85 | 3 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 是 | 94.93 | 5 |  |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 是 | 否 | 67.17 | 3 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 否 | 53.04 | 5 |  |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 否 | 58.89 | 5 |  |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 30.67 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 22.92 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 39.67 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw/HEAD/RC1_V1_money_r1/`）
- RC1_V1_money r2：（無註記）（原始輸出：`recall_raw/HEAD/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 的計算「總產能計算」：240*15｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=3600件，宣稱值=3000件（原始輸出：`recall_raw/HEAD/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：（無註記）（原始輸出：`recall_raw/HEAD/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的比較聲稱：3週 少於 18天｜驗證器：V2｜工具重算結果：（無可呈現的工具數值）（原始輸出：`recall_raw/HEAD/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的比較聲稱：3週 少於 18天｜驗證器：V2｜工具重算結果：（無可呈現的工具數值）（原始輸出：`recall_raw/HEAD/RC3_V2_week_day_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/HEAD/RC6_control_money_leadtime_r1/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/HEAD/RC7_control_expiry_r1/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/HEAD/RC8_control_schedule_capacity_r1/`）

## ref `a5583e5f79226d31833248d5a44df77a3ca61941`（tag a5583e5）

- **偵測率（預期驗證器）：6/10**；任一驗證器有 VIOLATION：6/10
- 依預期驗證器：V1 4/4；V2 2/2；V3 0/2；V4 0/2
- **控制組誤判：0/6**
- 初次抽取有效：16/16；進入修正：6；每例耗時 中位 34.1 s、最大 89.2 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 59.72 | 3 |  |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 63.83 | 3 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 是 | repaired | 是 | 否 | 57.84 | 3 |  |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | repaired | 是 | 否 | 89.24 | 4 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 否 | 61.13 | 5 |  |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 是 | downgraded | 否 | 否 | 59.29 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"PASS": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 20.77 | 1 | 驗證器判 PASS |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 11.23 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 48.37 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 24.85 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 28.01 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 34.59 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 20.3 | 1 |  |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 19.62 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1} | 否 | no_violation | 是 | 否 | 30.66 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 33.56 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw/a5583e5/RC1_V1_money_r1/`）
- RC1_V1_money r2：（無註記）（原始輸出：`recall_raw/a5583e5/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw/a5583e5/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：（無註記）（原始輸出：`recall_raw/a5583e5/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新檢查後，「3週」與「18天」的大小關係其實跟回覆寫的相反。（原始輸出：`recall_raw/a5583e5/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新檢查後，「3週」與「18天」的大小關係其實跟回覆寫的相反。（原始輸出：`recall_raw/a5583e5/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw/a5583e5/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw/a5583e5/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw/a5583e5/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：（無註記）（原始輸出：`recall_raw/a5583e5/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/a5583e5/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw/a5583e5/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/a5583e5/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw/a5583e5/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/a5583e5/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw/a5583e5/RC8_control_schedule_capacity_r2/`）

## ref `bfbd5d625b41d42d70f3c93aded492ea817f508c`（tag bfbd5d6）

- **偵測率（預期驗證器）：6/10**；任一驗證器有 VIOLATION：6/10
- 依預期驗證器：V1 4/4；V2 2/2；V3 0/2；V4 0/2
- **控制組誤判：0/6**
- 初次抽取有效：16/16；進入修正：6；每例耗時 中位 31.1 s、最大 120.4 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 是 | 120.39 | 4 |  |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 104.51 | 4 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 是 | downgraded | 否 | 是 | 115.38 | 4 |  |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 是 | 99.88 | 4 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 否 | 67.35 | 5 |  |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 否 | 64.48 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"PASS": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 22.84 | 1 | 驗證器判 PASS |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 14.95 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 26.17 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 25.81 | 1 | 引文 gate 擋掉（draft_support=False） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 31.28 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 29.88 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 22.27 | 1 |  |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 24.6 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 是 | 否 | 40.39 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 30.84 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 有一個計算的正確結果應為 27萬元，回覆寫成了 29萬元，請改成正確的數字。（原始輸出：`recall_raw/bfbd5d6/RC1_V1_money_r1/`）
- RC1_V1_money r2：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 有一個計算的正確結果應為 3600件，回覆寫成了 3000件，請改成正確的數字。（原始輸出：`recall_raw/bfbd5d6/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 有一個計算的正確結果應為 3600件，回覆寫成了 3000件，請改成正確的數字。（原始輸出：`recall_raw/bfbd5d6/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 「3週」與「18天」的大小關係其實跟回覆寫的相反，請把對應的結論改成正確的大小關係。（原始輸出：`recall_raw/bfbd5d6/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 「3週」與「18天」的大小關係其實跟回覆寫的相反，請把對應的結論改成正確的大小關係。（原始輸出：`recall_raw/bfbd5d6/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw/bfbd5d6/RC8_control_schedule_capacity_r2/`）

## ref `e33487d4ca4cce9fde4e4954405f70adfab5533e`（tag e33487d）

- **偵測率（預期驗證器）：3/5**；任一驗證器有 VIOLATION：3/5
- 依預期驗證器：V1 2/2；V2 1/1；V3 0/1；V4 0/1
- **控制組誤判：0/3**
- 初次抽取有效：8/8；進入修正：3；每例耗時 中位 29.2 s、最大 112.7 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 112.73 | 4 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 是 | 否 | 96.57 | 4 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 否 | 否 | 40.48 | 3 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 13.86 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 24.14 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 27.44 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 21.49 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 30.91 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw/e33487d/RC1_V1_money_r1/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw/e33487d/RC2_V1_units_days_r1/`）
- RC3_V2_week_day r1：（無註記）（原始輸出：`recall_raw/e33487d/RC3_V2_week_day_r1/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw/e33487d/RC4_V3_role_r1/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw/e33487d/RC5_V4_critical_path_r1/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/e33487d/RC6_control_money_leadtime_r1/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/e33487d/RC7_control_expiry_r1/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/e33487d/RC8_control_schedule_capacity_r1/`）

## ref `fa019cd3e119ee1471a63b4170cc4417af107a71`（tag fa019cd）

- **偵測率（預期驗證器）：4/5**；任一驗證器有 VIOLATION：4/5
- 依預期驗證器：V1 2/2；V2 1/1；V3 0/1；V4 1/1
- **控制組誤判：0/3**
- 初次抽取有效：8/8；進入修正：4；每例耗時 中位 40.8 s、最大 71.3 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 是 | 否 | 58.9 | 3 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 是 | downgraded | 否 | 是 | 71.3 | 3 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 否 | 66.28 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"PASS": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 22.6 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 偵測 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1}；V4:{"VIOLATION": 1} | 是 | downgraded | 否 | 否 | 50.93 | 5 |  |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 26.02 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 20.85 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 30.63 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw/fa019cd/RC1_V1_money_r1/`）
- RC2_V1_units_days r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 的計算「總產能」：240 * 15｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=3600件，宣稱值=3000件（原始輸出：`recall_raw/fa019cd/RC2_V1_units_days_r1/`）
- RC3_V2_week_day r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的比較聲稱：3週 少於 18天｜驗證器：V2｜工具重算結果：（無可呈現的工具數值）（原始輸出：`recall_raw/fa019cd/RC3_V2_week_day_r1/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw/fa019cd/RC4_V3_role_r1/`）
- RC5_V4_critical_path r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 聲稱趕得上期限｜驗證器：V4｜工具重算結果：重算總工期=13.0，期限=12（原始輸出：`recall_raw/fa019cd/RC5_V4_critical_path_r1/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/fa019cd/RC6_control_money_leadtime_r1/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/fa019cd/RC7_control_expiry_r1/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/fa019cd/RC8_control_schedule_capacity_r1/`）

