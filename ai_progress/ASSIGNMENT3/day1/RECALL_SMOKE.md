# 正例偵測率（recall）冒煙測試（package 8）

- 方法：跳過草稿生成，把預先寫好的草稿直接送進 `chat._run_advice_verify_pipeline(question, documents, draft)`；抽取與修正使用真模型 qwen3:8b；app 版本以 `git archive <ref>` 匯出。案例在 `tools/recall_cases.json`（5 組埋錯 + 3 組控制，皆為本工具自行撰寫的通用合成內容）。
- 「偵測」= 初次驗證（round 0）中**預期驗證器**判 VIOLATION。「改正」= 移除【系統驗證註記】後的定稿中出現重算正確值。
- 本工具只記錄與分類，不修改任何規則或提示詞。

## ref `6323c816f49f9b6a4ad956f29233127aa322be62`（tag 6323c81）

- **偵測率（預期驗證器）：0/10**；任一驗證器有 VIOLATION：0/10
- 依預期驗證器：V1 0/4；V2 0/2；V3 0/2；V4 0/2
- **控制組誤判：0/6**
- 初次抽取有效：14/16；進入修正：0；每例耗時 中位 28.5 s、最大 41.2 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 39.76 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 41.18 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 是 | 27.2 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 是 | 33.26 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 20.05 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 19.32 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 20.08 | 1 | 引文 gate 擋掉（draft_support=False） |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 20.25 | 1 | 引文 gate 擋掉（draft_support=False） |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 否 | 漏判 | — | 否 | extraction_invalid | 否 | 否 | 25.02 | 1 | 初次抽取無效（json_parse） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 否 | 漏判 | — | 否 | extraction_invalid | 否 | 否 | 24.95 | 1 | 初次抽取無效（json_parse） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 38.16 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 37.07 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(AMBIGUOUS)": 1, "UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 29.78 | 1 |  |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 25.08 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1} | 否 | no_violation | 是 | 否 | 38.12 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1} | 否 | no_violation | 是 | 否 | 36.52 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw/6323c81/RC1_V1_money_r1/`）
- RC1_V1_money r2：（無註記）（原始輸出：`recall_raw/6323c81/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw/6323c81/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：（無註記）（原始輸出：`recall_raw/6323c81/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：（無註記）（原始輸出：`recall_raw/6323c81/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：（無註記）（原始輸出：`recall_raw/6323c81/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw/6323c81/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw/6323c81/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw/6323c81/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：（無註記）（原始輸出：`recall_raw/6323c81/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/6323c81/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw/6323c81/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/6323c81/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw/6323c81/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/6323c81/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw/6323c81/RC8_control_schedule_capacity_r2/`）

## ref `795aa5b9f14c74ad4bca894488f5e19fe313c466`（tag 795aa5b）

- **偵測率（預期驗證器）：0/10**；任一驗證器有 VIOLATION：0/10
- 依預期驗證器：V1 0/4；V2 0/2；V3 0/2；V4 0/2
- **控制組誤判：1/6**
- 初次抽取有效：16/16；進入修正：1；每例耗時 中位 34.5 s、最大 58.7 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 是 | 41.87 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC1_V1_money | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 是 | 39.06 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 是 | 37.41 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC2_V1_units_days | 2 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 是 | 32.7 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 21.4 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC3_V2_week_day | 2 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 17.38 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 23.52 | 1 | 引文 gate 擋掉（draft_support=False） |
| RC4_V3_role | 2 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 23.71 | 1 | 引文 gate 擋掉（draft_support=False） |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 否 | 36.26 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC5_V4_critical_path | 2 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 36.44 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 31.6 | 1 |  |
| RC6_control_money_leadtime | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 31.48 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "VIOLATION": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 是 | repaired | 是 | 否 | 58.71 | 3 | V3:方案 option_1 聲稱 12天 的角色是 lead_time |
| RC7_control_expiry | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 22.42 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 45.85 | 1 |  |
| RC8_control_schedule_capacity | 2 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1} | 否 | no_violation | 是 | 否 | 37.15 | 1 |  |

### 註記與原始輸出

- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw/795aa5b/RC1_V1_money_r1/`）
- RC1_V1_money r2：（無註記）（原始輸出：`recall_raw/795aa5b/RC1_V1_money_r2/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw/795aa5b/RC2_V1_units_days_r1/`）
- RC2_V1_units_days r2：（無註記）（原始輸出：`recall_raw/795aa5b/RC2_V1_units_days_r2/`）
- RC3_V2_week_day r1：（無註記）（原始輸出：`recall_raw/795aa5b/RC3_V2_week_day_r1/`）
- RC3_V2_week_day r2：（無註記）（原始輸出：`recall_raw/795aa5b/RC3_V2_week_day_r2/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw/795aa5b/RC4_V3_role_r1/`）
- RC4_V3_role r2：（無註記）（原始輸出：`recall_raw/795aa5b/RC4_V3_role_r2/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw/795aa5b/RC5_V4_critical_path_r1/`）
- RC5_V4_critical_path r2：（無註記）（原始輸出：`recall_raw/795aa5b/RC5_V4_critical_path_r2/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw/795aa5b/RC6_control_money_leadtime_r1/`）
- RC6_control_money_leadtime r2：（無註記）（原始輸出：`recall_raw/795aa5b/RC6_control_money_leadtime_r2/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw/795aa5b/RC7_control_expiry_r1/`）
- RC7_control_expiry r2：（無註記）（原始輸出：`recall_raw/795aa5b/RC7_control_expiry_r2/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw/795aa5b/RC8_control_schedule_capacity_r1/`）
- RC8_control_schedule_capacity r2：（無註記）（原始輸出：`recall_raw/795aa5b/RC8_control_schedule_capacity_r2/`）

