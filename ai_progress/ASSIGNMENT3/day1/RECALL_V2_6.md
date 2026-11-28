# 正例偵測率（recall）冒煙測試：案例集 v2（20 組）

- 方法：跳過草稿生成，把預先寫好的草稿直接送進 `chat._run_advice_verify_pipeline(question, documents, draft)`；抽取與修正使用真模型 qwen3:8b；app 版本以 `git archive <ref>` 匯出。案例在 `tools/recall_cases_v2.json`（13 組埋錯 + 7 組控制，皆為本工具自行撰寫的通用合成內容）。
- 「偵測」= 初次驗證（round 0）中**預期驗證器**判 VIOLATION。「改正」= 移除【系統驗證註記】後的定稿中出現重算正確值。
- 本工具只記錄與分類，不修改任何規則或提示詞。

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

