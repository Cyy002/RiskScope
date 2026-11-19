# 正例偵測率（recall）冒煙測試：案例集 v2（20 組）

- 方法：跳過草稿生成，把預先寫好的草稿直接送進 `chat._run_advice_verify_pipeline(question, documents, draft)`；抽取與修正使用真模型 qwen3:8b；app 版本以 `git archive <ref>` 匯出。案例在 `tools/recall_cases_v2.json`（13 組埋錯 + 7 組控制，皆為本工具自行撰寫的通用合成內容）。
- 「偵測」= 初次驗證（round 0）中**預期驗證器**判 VIOLATION。「改正」= 移除【系統驗證註記】後的定稿中出現重算正確值。
- 本工具只記錄與分類，不修改任何規則或提示詞。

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

