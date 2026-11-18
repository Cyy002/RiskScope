# 正例偵測率（recall）冒煙測試：案例集 v2（20 組）

- 方法：跳過草稿生成，把預先寫好的草稿直接送進 `chat._run_advice_verify_pipeline(question, documents, draft)`；抽取與修正使用真模型 qwen3:8b；app 版本以 `git archive <ref>` 匯出。案例在 `tools/recall_cases_v2.json`（13 組埋錯 + 7 組控制，皆為本工具自行撰寫的通用合成內容）。
- 「偵測」= 初次驗證（round 0）中**預期驗證器**判 VIOLATION。「改正」= 移除【系統驗證註記】後的定稿中出現重算正確值。
- 本工具只記錄與分類，不修改任何規則或提示詞。

## ref `68bd597f652739e5d4be894d29bdfac602a89cdf`（tag 68bd597）

- **偵測率（預期驗證器）：1/13**；任一驗證器有 VIOLATION：1/13
- 依預期驗證器：V1 1/5；V2 0/3；V3 0/2；V4 0/3
- **控制組誤判：0/7**
- 初次抽取有效：19/20；進入修正：1；每例耗時 中位 28.9 s、最大 53.2 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 是 | 31.37 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 29.5 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N03_V1_division | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | repaired | 是 | 是 | 53.18 | 3 |  |
| N04_V2_not_exceed | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 22.35 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 否 | 否 | 19.45 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 25.57 | 1 | 引文 gate 擋掉（draft_support=False） |
| N07_V4_baseline | 1 | V4 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 5}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 33.38 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N08_V4_modified | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "UNKNOWN(MISSING_DATA)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 44.01 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N09_ctrl_round_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 37.43 | 1 |  |
| N10_ctrl_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 是 | 否 | 17.1 | 1 |  |
| N11_ctrl_remaining | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"PASS": 2}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 16.25 | 1 |  |
| N12_ctrl_schedule_round | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 3} | 否 | no_violation | 是 | 否 | 32.42 | 1 |  |
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1} | 否 | no_violation | 否 | 是 | 28.36 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 是 | 35.58 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 18.47 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"PASS": 1}；V3:{"PASS": 1, "UNKNOWN(AMBIGUOUS)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 21.22 | 1 | 引文 gate 擋掉（draft_support=False） |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 否 | 漏判 | — | 否 | extraction_invalid | 否 | 否 | 25.09 | 1 | 初次抽取無效（json_parse） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1, "UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 37.07 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 22.28 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 2}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1} | 否 | no_violation | 是 | 否 | 37.18 | 1 |  |

### 註記與原始輸出

- N01_V1_dup_mult r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N01_V1_dup_mult_r1/`）
- N02_V1_wan_yuan r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N02_V1_wan_yuan_r1/`）
- N03_V1_division r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N03_V1_division_r1/`）
- N04_V2_not_exceed r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N04_V2_not_exceed_r1/`）
- N05_V2_cross_unit r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N05_V2_cross_unit_r1/`）
- N06_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N06_V3_role_r1/`）
- N07_V4_baseline r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N07_V4_baseline_r1/`）
- N08_V4_modified r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N08_V4_modified_r1/`）
- N09_ctrl_round_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N09_ctrl_round_leadtime_r1/`）
- N10_ctrl_expiry r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N10_ctrl_expiry_r1/`）
- N11_ctrl_remaining r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N11_ctrl_remaining_r1/`）
- N12_ctrl_schedule_round r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/N12_ctrl_schedule_round_r1/`）
- RC1_V1_money r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/RC1_V1_money_r1/`）
- RC2_V1_units_days r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/RC2_V1_units_days_r1/`）
- RC3_V2_week_day r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/RC3_V2_week_day_r1/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/RC4_V3_role_r1/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/RC5_V4_critical_path_r1/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/RC6_control_money_leadtime_r1/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/RC7_control_expiry_r1/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw_v2/68bd597/RC8_control_schedule_capacity_r1/`）


人工判讀與案例設計修正說明見 `RECALL_V2_baseline_NOTES.md`。
