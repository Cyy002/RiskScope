# 正例偵測率（recall）冒煙測試：案例集 v2（20 組）

> **由 Claude C 接手（包 20，2026-11-25）**：核對 `recall_raw_v2/2be6c15/`：20 題 × 2 共 **40/40** 次都有 result.json，沒有 error，**無缺漏，不需補跑**；本檔內容維持 A 產生的版本。**2be6c15 的結果在「ref `2be6c15…`」那一段**（偵測 10/26、控制組誤判 0/14）；「tag HEAD」那一段（4/13）是舊 HEAD 07755f9 的結果，不是本包。

- 方法：跳過草稿生成，把預先寫好的草稿直接送進 `chat._run_advice_verify_pipeline(question, documents, draft)`；抽取與修正使用真模型 qwen3:8b；app 版本以 `git archive <ref>` 匯出。案例在 `tools/recall_cases_v2.json`（13 組埋錯 + 7 組控制，皆為本工具自行撰寫的通用合成內容）。
- 「偵測」= 初次驗證（round 0）中**預期驗證器**判 VIOLATION。「改正」= 移除【系統驗證註記】後的定稿中出現重算正確值。
- 本工具只記錄與分類，不修改任何規則或提示詞。

## ref `2be6c159000f4b1b88042791d6797b4d43f3789d`（tag 2be6c15）

- **偵測率（預期驗證器）：10/26**；任一驗證器有 VIOLATION：12/26
- 依預期驗證器：V1 6/10；V2 2/6；V3 2/4；V4 0/6
- **控制組誤判：0/14**
- 初次抽取有效：40/40；進入修正：12；每例耗時 中位 26.3 s、最大 167.1 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 是 | 20.23 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N01_V1_dup_mult | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 19.42 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 17.28 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N02_V1_wan_yuan | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 22.73 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N03_V1_division | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 41.74 | 3 |  |
| N03_V1_division | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 40.87 | 3 |  |
| N04_V2_not_exceed | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 18.41 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N04_V2_not_exceed | 2 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 17.47 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 13.6 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N05_V2_cross_unit | 2 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 11.62 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | 1 | V3 VIOLATION | 是 | 偵測 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"VIOLATION": 1, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 否 | 64.83 | 5 |  |
| N06_V3_role | 2 | V3 VIOLATION | 是 | 偵測 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"VIOLATION": 1, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 否 | 61.04 | 5 |  |
| N07_V4_baseline | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 5} | 是 | downgraded | 否 | 否 | 167.11 | 5 | 抽取沒抽到（V4 無任何紀錄）；另有其他驗證器 VIOLATION |
| N07_V4_baseline | 2 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 5}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 26.24 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS/MISSING_DATA） |
| N08_V4_modified | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 29.36 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N08_V4_modified | 2 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 28.99 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N09_ctrl_round_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 22.48 | 1 |  |
| N09_ctrl_round_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 22.36 | 1 |  |
| N10_ctrl_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 15.43 | 1 |  |
| N10_ctrl_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 是 | 否 | 13.42 | 1 |  |
| N11_ctrl_remaining | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2} | 否 | no_violation | 是 | 否 | 14.3 | 1 |  |
| N11_ctrl_remaining | 2 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2} | 否 | no_violation | 是 | 否 | 13.31 | 1 |  |
| N12_ctrl_schedule_round | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 3} | 否 | no_violation | 是 | 否 | 21.09 | 1 |  |
| N12_ctrl_schedule_round | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 3}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 28.17 | 1 |  |
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1} | 是 | repaired | 是 | 否 | 75.77 | 3 |  |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 62.33 | 3 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 是 | 104.48 | 4 |  |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | repaired | 是 | 否 | 55.1 | 3 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 否 | 68.33 | 5 |  |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 是 | downgraded | 否 | 否 | 56.26 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 13.31 | 1 | 驗證器判 PASS |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 13.47 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 29.45 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 是 | 漏判 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 是 | downgraded | 否 | 否 | 62.76 | 5 | 抽取沒抽到（V4 無任何紀錄）；另有其他驗證器 VIOLATION |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 27.64 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 26.44 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 18.98 | 1 |  |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 19.67 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 33.5 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 2}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1, "UNKNOWN(MISSING_DATA)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 49.01 | 1 |  |

### 註記與原始輸出

- N01_V1_dup_mult r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N01_V1_dup_mult_r1/`）
- N01_V1_dup_mult r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N01_V1_dup_mult_r2/`）
- N02_V1_wan_yuan r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N02_V1_wan_yuan_r1/`）
- N02_V1_wan_yuan r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N02_V1_wan_yuan_r2/`）
- N03_V1_division r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N03_V1_division_r1/`）
- N03_V1_division r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N03_V1_division_r2/`）
- N04_V2_not_exceed r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N04_V2_not_exceed_r1/`）
- N04_V2_not_exceed r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N04_V2_not_exceed_r2/`）
- N05_V2_cross_unit r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N05_V2_cross_unit_r1/`）
- N05_V2_cross_unit r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N05_V2_cross_unit_r2/`）
- N06_V3_role r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 「45天」在文件裡其實是「剩餘時間」，與回覆中寫的「工期」不一致。（原始輸出：`recall_raw_v2/2be6c15/N06_V3_role_r1/`）
- N06_V3_role r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 「45天」在文件裡其實是「剩餘時間」，與回覆中寫的「工期」不一致。（原始輸出：`recall_raw_v2/2be6c15/N06_V3_role_r2/`）
- N07_V4_baseline r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新計算後，「可以在15天內上線」這句的正確結果應為 16天，與回覆中寫的 15天 不一致。（原始輸出：`recall_raw_v2/2be6c15/N07_V4_baseline_r1/`）
- N07_V4_baseline r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N07_V4_baseline_r2/`）
- N08_V4_modified r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N08_V4_modified_r1/`）
- N08_V4_modified r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N08_V4_modified_r2/`）
- N09_ctrl_round_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N09_ctrl_round_leadtime_r1/`）
- N09_ctrl_round_leadtime r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N09_ctrl_round_leadtime_r2/`）
- N10_ctrl_expiry r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N10_ctrl_expiry_r1/`）
- N10_ctrl_expiry r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N10_ctrl_expiry_r2/`）
- N11_ctrl_remaining r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N11_ctrl_remaining_r1/`）
- N11_ctrl_remaining r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N11_ctrl_remaining_r2/`）
- N12_ctrl_schedule_round r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N12_ctrl_schedule_round_r1/`）
- N12_ctrl_schedule_round r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/N12_ctrl_schedule_round_r2/`）
- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC1_V1_money_r1/`）
- RC1_V1_money r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新計算後，「合計可完成3000件」這句的正確結果應為 3600件，與回覆中寫的 3000件 不一致。（原始輸出：`recall_raw_v2/2be6c15/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新檢查後，「3週」與「18天」的大小關係其實跟回覆寫的相反。（原始輸出：`recall_raw_v2/2be6c15/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新檢查後，「3週」與「18天」的大小關係其實跟回覆寫的相反。（原始輸出：`recall_raw_v2/2be6c15/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新計算後，「判斷：依目前排程，四項任務可以在12天內完成」這句的正確結果應為 15天，與回覆中寫的 12天 不一致。（原始輸出：`recall_raw_v2/2be6c15/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw_v2/2be6c15/RC8_control_schedule_capacity_r2/`）

## ref `07755f980b35ac8d182be4df499944f32bc878f6`（tag HEAD）

- **偵測率（預期驗證器）：4/13**；任一驗證器有 VIOLATION：4/13
- 依預期驗證器：V1 3/5；V2 1/3；V3 0/2；V4 0/3
- **控制組誤判：0/7**
- 初次抽取有效：19/20；進入修正：4；每例耗時 中位 20.0 s、最大 95.0 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 20.16 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 是 | 59.96 | 5 |  |
| N03_V1_division | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"PASS": 1} | 否 | no_violation | 否 | 是 | 14.86 | 1 | 驗證器判 PASS |
| N04_V2_not_exceed | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 17.48 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 否 | 否 | 15.77 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 11.0 | 1 | 驗證器判 PASS |
| N07_V4_baseline | 1 | V4 VIOLATION | 否 | 漏判 | — | 否 | extraction_invalid | 否 | 否 | 29.28 | 1 | 初次抽取無效（json_parse） |
| N08_V4_modified | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"PASS": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 29.81 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N09_ctrl_round_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1} | 否 | no_violation | 否 | 否 | 15.77 | 1 |  |
| N10_ctrl_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 15.67 | 1 |  |
| N11_ctrl_remaining | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 14.07 | 1 |  |
| N12_ctrl_schedule_round | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 3} | 否 | no_violation | 是 | 否 | 19.02 | 1 |  |
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 否 | 95.01 | 5 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 是 | repaired | 是 | 否 | 56.17 | 3 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 否 | 55.23 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 17.73 | 1 | 引文 gate 擋掉（draft_support=False） |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 29.99 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 32.68 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 19.93 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 37.33 | 1 |  |

### 註記與原始輸出

- N01_V1_dup_mult r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N01_V1_dup_mult_r1/`）
- N02_V1_wan_yuan r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的計算「總花費」：15 + 0.08｜驗證器：V1｜工具重算結果：工具狀態=INPUTS_BOUND_AND_ARITHMETIC_CHECKED；重算值=15.08萬元，宣稱值=23萬元（原始輸出：`recall_raw_v2/HEAD/N02_V1_wan_yuan_r1/`）
- N03_V1_division r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N03_V1_division_r1/`）
- N04_V2_not_exceed r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N04_V2_not_exceed_r1/`）
- N05_V2_cross_unit r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N05_V2_cross_unit_r1/`）
- N06_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N06_V3_role_r1/`）
- N07_V4_baseline r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N07_V4_baseline_r1/`）
- N08_V4_modified r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N08_V4_modified_r1/`）
- N09_ctrl_round_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N09_ctrl_round_leadtime_r1/`）
- N10_ctrl_expiry r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N10_ctrl_expiry_r1/`）
- N11_ctrl_remaining r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N11_ctrl_remaining_r1/`）
- N12_ctrl_schedule_round r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/N12_ctrl_schedule_round_r1/`）
- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/RC1_V1_money_r1/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/RC2_V1_units_days_r1/`）
- RC3_V2_week_day r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的比較聲稱：3週 少於 18天｜驗證器：V2｜工具重算結果：（無可呈現的工具數值）（原始輸出：`recall_raw_v2/HEAD/RC3_V2_week_day_r1/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/RC4_V3_role_r1/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/RC5_V4_critical_path_r1/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/RC6_control_money_leadtime_r1/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/RC7_control_expiry_r1/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw_v2/HEAD/RC8_control_schedule_capacity_r1/`）

## ref `a5583e5f79226d31833248d5a44df77a3ca61941`（tag a5583e5）

- **偵測率（預期驗證器）：11/26**；任一驗證器有 VIOLATION：11/26
- 依預期驗證器：V1 7/10；V2 2/6；V3 2/4；V4 0/6
- **控制組誤判：0/14**
- 初次抽取有效：40/40；進入修正：11；每例耗時 中位 26.6 s、最大 105.0 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 20.68 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N01_V1_dup_mult | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 是 | 26.17 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 是 | 否 | 46.69 | 3 |  |
| N02_V1_wan_yuan | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 25.8 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N03_V1_division | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 44.67 | 3 |  |
| N03_V1_division | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 41.66 | 3 |  |
| N04_V2_not_exceed | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 19.19 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N04_V2_not_exceed | 2 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 19.14 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 否 | 否 | 16.46 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N05_V2_cross_unit | 2 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 否 | 否 | 13.83 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | 1 | V3 VIOLATION | 是 | 偵測 | V3:{"VIOLATION": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 否 | 56.62 | 5 |  |
| N06_V3_role | 2 | V3 VIOLATION | 是 | 偵測 | V3:{"VIOLATION": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 否 | 53.89 | 5 |  |
| N07_V4_baseline | 1 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 5}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 21.52 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS/MISSING_DATA） |
| N07_V4_baseline | 2 | V4 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 5}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 23.55 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS/MISSING_DATA） |
| N08_V4_modified | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 30.17 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N08_V4_modified | 2 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 35.15 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| N09_ctrl_round_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"PASS": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 32.34 | 1 |  |
| N09_ctrl_round_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 24.29 | 1 |  |
| N10_ctrl_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 15.83 | 1 |  |
| N10_ctrl_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 15.87 | 1 |  |
| N11_ctrl_remaining | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 15.19 | 1 |  |
| N11_ctrl_remaining | 2 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 17.02 | 1 |  |
| N12_ctrl_schedule_round | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "UNKNOWN(MISSING_DATA)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 29.55 | 1 |  |
| N12_ctrl_schedule_round | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 3} | 否 | no_violation | 是 | 否 | 21.84 | 1 |  |
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 是 | repaired | 是 | 否 | 55.91 | 3 |  |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 是 | repaired | 是 | 否 | 63.93 | 3 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 是 | 否 | 61.14 | 3 |  |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 是 | 105.04 | 4 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 否 | 61.05 | 5 |  |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | downgraded | 否 | 否 | 59.72 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"PASS": 2} | 否 | no_violation | 否 | 否 | 18.26 | 1 | 驗證器判 PASS |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 12.13 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 23.55 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 31.77 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 28.07 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 27.06 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 21.15 | 1 |  |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 21.03 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 是 | 否 | 31.59 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 37.75 | 1 |  |

### 註記與原始輸出

- N01_V1_dup_mult r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N01_V1_dup_mult_r1/`）
- N01_V1_dup_mult r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N01_V1_dup_mult_r2/`）
- N02_V1_wan_yuan r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N02_V1_wan_yuan_r1/`）
- N02_V1_wan_yuan r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N02_V1_wan_yuan_r2/`）
- N03_V1_division r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N03_V1_division_r1/`）
- N03_V1_division r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N03_V1_division_r2/`）
- N04_V2_not_exceed r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N04_V2_not_exceed_r1/`）
- N04_V2_not_exceed r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N04_V2_not_exceed_r2/`）
- N05_V2_cross_unit r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N05_V2_cross_unit_r1/`）
- N05_V2_cross_unit r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N05_V2_cross_unit_r2/`）
- N06_V3_role r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 「45天」在文件裡其實是「剩餘時間」，與回覆中寫的「工期」不一致。（原始輸出：`recall_raw_v2/a5583e5/N06_V3_role_r1/`）
- N06_V3_role r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 「45天」在文件裡其實是「剩餘時間」，與回覆中寫的「工期」不一致。（原始輸出：`recall_raw_v2/a5583e5/N06_V3_role_r2/`）
- N07_V4_baseline r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N07_V4_baseline_r1/`）
- N07_V4_baseline r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N07_V4_baseline_r2/`）
- N08_V4_modified r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N08_V4_modified_r1/`）
- N08_V4_modified r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N08_V4_modified_r2/`）
- N09_ctrl_round_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N09_ctrl_round_leadtime_r1/`）
- N09_ctrl_round_leadtime r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N09_ctrl_round_leadtime_r2/`）
- N10_ctrl_expiry r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N10_ctrl_expiry_r1/`）
- N10_ctrl_expiry r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N10_ctrl_expiry_r2/`）
- N11_ctrl_remaining r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N11_ctrl_remaining_r1/`）
- N11_ctrl_remaining r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N11_ctrl_remaining_r2/`）
- N12_ctrl_schedule_round r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N12_ctrl_schedule_round_r1/`）
- N12_ctrl_schedule_round r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/N12_ctrl_schedule_round_r2/`）
- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC1_V1_money_r1/`）
- RC1_V1_money r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新計算後，「合計可完成3000件」這句的正確結果應為 3600件，與回覆中寫的 3000件 不一致。（原始輸出：`recall_raw_v2/a5583e5/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新檢查後，「3週」與「18天」的大小關係其實跟回覆寫的相反。（原始輸出：`recall_raw_v2/a5583e5/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 系統重新檢查後，「3週」與「18天」的大小關係其實跟回覆寫的相反。（原始輸出：`recall_raw_v2/a5583e5/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw_v2/a5583e5/RC8_control_schedule_capacity_r2/`）

## ref `bfbd5d625b41d42d70f3c93aded492ea817f508c`（tag bfbd5d6）

- **偵測率（預期驗證器）：10/26**；任一驗證器有 VIOLATION：10/26
- 依預期驗證器：V1 6/10；V2 2/6；V3 2/4；V4 0/6
- **控制組誤判：0/14**
- 初次抽取有效：40/40；進入修正：10；每例耗時 中位 29.4 s、最大 112.9 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 3} | 否 | no_violation | 否 | 是 | 30.67 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N01_V1_dup_mult | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 是 | 28.43 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 25.54 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N02_V1_wan_yuan | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 17.56 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N03_V1_division | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 48.96 | 3 |  |
| N03_V1_division | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 35.35 | 3 |  |
| N04_V2_not_exceed | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 18.63 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N04_V2_not_exceed | 2 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 12.71 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 13.89 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N05_V2_cross_unit | 2 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 11.91 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | 1 | V3 VIOLATION | 是 | 偵測 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"VIOLATION": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 是 | repaired | 是 | 否 | 37.92 | 3 |  |
| N06_V3_role | 2 | V3 VIOLATION | 是 | 偵測 | V3:{"VIOLATION": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 是 | 否 | 57.9 | 4 |  |
| N07_V4_baseline | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 5} | 否 | no_violation | 否 | 否 | 30.95 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| N07_V4_baseline | 2 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 5}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 34.19 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N08_V4_modified | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "UNKNOWN(MISSING_DATA)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 35.56 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N08_V4_modified | 2 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 28.6 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N09_ctrl_round_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 19.4 | 1 |  |
| N09_ctrl_round_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 22.63 | 1 |  |
| N10_ctrl_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 是 | 否 | 14.54 | 1 |  |
| N10_ctrl_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 15.4 | 1 |  |
| N11_ctrl_remaining | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 14.77 | 1 |  |
| N11_ctrl_remaining | 2 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 14.66 | 1 |  |
| N12_ctrl_schedule_round | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "UNKNOWN(MISSING_DATA)": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 72.83 | 2 |  |
| N12_ctrl_schedule_round | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 32.7 | 1 |  |
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | downgraded | 否 | 是 | 112.86 | 4 |  |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 是 | 111.22 | 4 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | repaired | 是 | 否 | 100.18 | 4 |  |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 是 | repaired | 是 | 否 | 56.59 | 3 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 否 | 66.21 | 5 |  |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 否 | 57.97 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"PASS": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 23.64 | 1 | 驗證器判 PASS |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 13.64 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 30.14 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 22.0 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS/MISSING_DATA） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 32.53 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 26.96 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 24.58 | 1 |  |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 19.69 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1} | 否 | no_violation | 是 | 否 | 32.37 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 33.33 | 1 |  |

### 註記與原始輸出

- N01_V1_dup_mult r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N01_V1_dup_mult_r1/`）
- N01_V1_dup_mult r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N01_V1_dup_mult_r2/`）
- N02_V1_wan_yuan r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N02_V1_wan_yuan_r1/`）
- N02_V1_wan_yuan r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N02_V1_wan_yuan_r2/`）
- N03_V1_division r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N03_V1_division_r1/`）
- N03_V1_division r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N03_V1_division_r2/`）
- N04_V2_not_exceed r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N04_V2_not_exceed_r1/`）
- N04_V2_not_exceed r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N04_V2_not_exceed_r2/`）
- N05_V2_cross_unit r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N05_V2_cross_unit_r1/`）
- N05_V2_cross_unit r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N05_V2_cross_unit_r2/`）
- N06_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N06_V3_role_r1/`）
- N06_V3_role r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N06_V3_role_r2/`）
- N07_V4_baseline r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N07_V4_baseline_r1/`）
- N07_V4_baseline r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N07_V4_baseline_r2/`）
- N08_V4_modified r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N08_V4_modified_r1/`）
- N08_V4_modified r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N08_V4_modified_r2/`）
- N09_ctrl_round_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N09_ctrl_round_leadtime_r1/`）
- N09_ctrl_round_leadtime r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N09_ctrl_round_leadtime_r2/`）
- N10_ctrl_expiry r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N10_ctrl_expiry_r1/`）
- N10_ctrl_expiry r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N10_ctrl_expiry_r2/`）
- N11_ctrl_remaining r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N11_ctrl_remaining_r1/`）
- N11_ctrl_remaining r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N11_ctrl_remaining_r2/`）
- N12_ctrl_schedule_round r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N12_ctrl_schedule_round_r1/`）
- N12_ctrl_schedule_round r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/N12_ctrl_schedule_round_r2/`）
- RC1_V1_money r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 有一個計算的正確結果應為 27萬元，回覆寫成了 29萬元，請改成正確的數字。（原始輸出：`recall_raw_v2/bfbd5d6/RC1_V1_money_r1/`）
- RC1_V1_money r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 有一個計算的正確結果應為 27萬元，回覆寫成了 29萬元，請改成正確的數字。（原始輸出：`recall_raw_v2/bfbd5d6/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 「3週」與「18天」的大小關係其實跟回覆寫的相反，請把對應的結論改成正確的大小關係。（原始輸出：`recall_raw_v2/bfbd5d6/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 「3週」與「18天」的大小關係其實跟回覆寫的相反，請把對應的結論改成正確的大小關係。（原始輸出：`recall_raw_v2/bfbd5d6/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw_v2/bfbd5d6/RC8_control_schedule_capacity_r2/`）

## ref `e33487d4ca4cce9fde4e4954405f70adfab5533e`（tag e33487d）

- **偵測率（預期驗證器）：6/13**；任一驗證器有 VIOLATION：6/13
- 依預期驗證器：V1 4/5；V2 1/3；V3 1/2；V4 0/3
- **控制組誤判：0/7**
- 初次抽取有效：20/20；進入修正：6；每例耗時 中位 28.9 s、最大 94.4 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 是 | 21.63 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 是 | repaired | 否 | 否 | 42.96 | 3 |  |
| N03_V1_division | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 44.67 | 3 |  |
| N04_V2_not_exceed | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 17.57 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 14.89 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | 1 | V3 VIOLATION | 是 | 偵測 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"VIOLATION": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 是 | repaired | 是 | 否 | 63.32 | 4 |  |
| N07_V4_baseline | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 5} | 否 | no_violation | 否 | 否 | 31.16 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| N08_V4_modified | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"PASS": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 29.79 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N09_ctrl_round_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 23.47 | 1 |  |
| N10_ctrl_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 是 | 否 | 15.61 | 1 |  |
| N11_ctrl_remaining | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 15.94 | 1 |  |
| N12_ctrl_schedule_round | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "UNKNOWN(MISSING_DATA)": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 41.6 | 1 |  |
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | downgraded | 否 | 是 | 94.41 | 4 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 是 | 否 | 63.87 | 3 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 否 | 否 | 39.07 | 3 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"PASS": 2} | 否 | no_violation | 否 | 否 | 18.91 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 24.92 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS/MISSING_DATA） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 27.95 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 22.41 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 40.95 | 1 |  |

### 註記與原始輸出

- N01_V1_dup_mult r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N01_V1_dup_mult_r1/`）
- N02_V1_wan_yuan r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N02_V1_wan_yuan_r1/`）
- N03_V1_division r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N03_V1_division_r1/`）
- N04_V2_not_exceed r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N04_V2_not_exceed_r1/`）
- N05_V2_cross_unit r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N05_V2_cross_unit_r1/`）
- N06_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N06_V3_role_r1/`）
- N07_V4_baseline r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N07_V4_baseline_r1/`）
- N08_V4_modified r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N08_V4_modified_r1/`）
- N09_ctrl_round_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N09_ctrl_round_leadtime_r1/`）
- N10_ctrl_expiry r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N10_ctrl_expiry_r1/`）
- N11_ctrl_remaining r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N11_ctrl_remaining_r1/`）
- N12_ctrl_schedule_round r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/N12_ctrl_schedule_round_r1/`）
- RC1_V1_money r1：【系統驗證註記】系統重新檢查後發現以下內容與正確答案不一致，請以系統重新檢查的結果為準： ／ - 有一個計算的正確結果應為 27萬元，回覆寫成了 29萬元，請改成正確的數字。（原始輸出：`recall_raw_v2/e33487d/RC1_V1_money_r1/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/RC2_V1_units_days_r1/`）
- RC3_V2_week_day r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/RC3_V2_week_day_r1/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/RC4_V3_role_r1/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/RC5_V4_critical_path_r1/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/RC6_control_money_leadtime_r1/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/RC7_control_expiry_r1/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw_v2/e33487d/RC8_control_schedule_capacity_r1/`）

## ref `fa019cd3e119ee1471a63b4170cc4417af107a71`（tag fa019cd）

- **偵測率（預期驗證器）：6/13**；任一驗證器有 VIOLATION：6/13
- 依預期驗證器：V1 4/5；V2 1/3；V3 1/2；V4 0/3
- **控制組誤判：0/7**
- 初次抽取有效：20/20；進入修正：6；每例耗時 中位 26.9 s、最大 69.3 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 26.89 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 是 | 47.29 | 3 |  |
| N03_V1_division | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 45.17 | 3 |  |
| N04_V2_not_exceed | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 12.38 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 13.7 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | 1 | V3 VIOLATION | 是 | 偵測 | V3:{"VIOLATION": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 是 | repaired | 是 | 否 | 34.83 | 3 |  |
| N07_V4_baseline | 1 | V4 VIOLATION | 是 | 漏判 | V3:{"UNKNOWN(AMBIGUOUS)": 5}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 23.62 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N08_V4_modified | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 29.64 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N09_ctrl_round_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 49.99 | 2 |  |
| N10_ctrl_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 是 | 否 | 13.71 | 1 |  |
| N11_ctrl_remaining | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 14.32 | 1 |  |
| N12_ctrl_schedule_round | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 3} | 否 | no_violation | 是 | 否 | 19.2 | 1 |  |
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | downgraded | 否 | 是 | 69.32 | 3 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 是 | downgraded | 否 | 是 | 62.6 | 3 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | repaired | 否 | 否 | 61.76 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 12.0 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 30.44 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 26.87 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 22.34 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 26.01 | 1 |  |

### 註記與原始輸出

- N01_V1_dup_mult r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N01_V1_dup_mult_r1/`）
- N02_V1_wan_yuan r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的計算「總費用」：15 + 0.8｜驗證器：V1｜工具重算結果：工具狀態=UNVERIFIED_ASSUMED_INPUT；重算值=15.8萬元，宣稱值=23萬元（原始輸出：`recall_raw_v2/fa019cd/N02_V1_wan_yuan_r1/`）
- N03_V1_division r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N03_V1_division_r1/`）
- N04_V2_not_exceed r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N04_V2_not_exceed_r1/`）
- N05_V2_cross_unit r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N05_V2_cross_unit_r1/`）
- N06_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N06_V3_role_r1/`）
- N07_V4_baseline r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N07_V4_baseline_r1/`）
- N08_V4_modified r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N08_V4_modified_r1/`）
- N09_ctrl_round_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N09_ctrl_round_leadtime_r1/`）
- N10_ctrl_expiry r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N10_ctrl_expiry_r1/`）
- N11_ctrl_remaining r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N11_ctrl_remaining_r1/`）
- N12_ctrl_schedule_round r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/N12_ctrl_schedule_round_r1/`）
- RC1_V1_money r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 的計算「總支出」：18 + 7 + 2｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=27萬元，宣稱值=29萬元（原始輸出：`recall_raw_v2/fa019cd/RC1_V1_money_r1/`）
- RC2_V1_units_days r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 的計算「total_capacity」：240 * 15｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=3600件，宣稱值=3000件（原始輸出：`recall_raw_v2/fa019cd/RC2_V1_units_days_r1/`）
- RC3_V2_week_day r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/RC3_V2_week_day_r1/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/RC4_V3_role_r1/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/RC5_V4_critical_path_r1/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/RC6_control_money_leadtime_r1/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/RC7_control_expiry_r1/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw_v2/fa019cd/RC8_control_schedule_capacity_r1/`）

