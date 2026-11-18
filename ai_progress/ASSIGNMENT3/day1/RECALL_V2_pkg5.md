# 正例偵測率（recall）v2：A 包 5（4cae60d）對照基準（a3/merged 68bd597）

- 案例：`tools/recall_cases_v2.json`（13 組埋錯、7 組控制），兩個版本各跑 1 次；qwen3:8b；`recall_smoke.py --cases v2`。
- 「偵測」＝ round 0 由預期驗證器判 VIOLATION。本檔只記錄與分類，不修改任何規則或提示詞。

## 1. 並列摘要

| 指標 | 基準 68bd597 | 包 5 4cae60d |
|---|---|---|
| 偵測率（預期驗證器） | 1/13 | **4/13** |
| └ V1 | 1/5 | 3/5 |
| └ V2 | 0/3 | 1/3 |
| └ V3 | 0/2 | 0/2 |
| └ V4 | 0/3 | 0/3 |
| 控制組誤判 | 0/7 | **0/7** |
| 初次抽取有效 | 19/20 | 20/20 |

> 注意：兩個版本的 N03「偵測」都不是真正的偵測（工具重算值錯成 0.0008 萬元，見第 4 節）。扣除後，**真正偵測：基準 0/13，包 5 3/13**。包 5 偵測到的 3 組全是 RC1–RC3，也就是 A 自己用來驗證的 v1 案例；新寫的 N01–N12 中，真正偵測為 0/8（埋錯組）。

## 2. 逐組並列

| 組 | 預期 | 基準 | 包 5 | 包 5 漏判原因／誤判 |
|---|---|---|---|---|
| RC1_V1_money | V1 VIOLATION | 漏判 | 偵測 |  |
| RC2_V1_units_days | V1 VIOLATION | 漏判 | 偵測 |  |
| RC3_V2_week_day | V2 VIOLATION | 漏判 | 偵測 |  |
| RC4_V3_role | V3 VIOLATION | 漏判 | 漏判 | 驗證器判 PASS |
| RC5_V4_critical_path | V4 VIOLATION | 漏判 | 漏判 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | — NO_VIOLATION | 無誤判 | 無誤判 |  |
| RC7_control_expiry | — NO_VIOLATION | 無誤判 | 無誤判 |  |
| RC8_control_schedule_capacity | — NO_VIOLATION | 無誤判 | 無誤判 |  |
| N01_V1_dup_mult | V1 VIOLATION | 漏判 | 漏判 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | V1 VIOLATION | 漏判 | 漏判 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N03_V1_division | V1 VIOLATION | 偵測 | 偵測 |  |
| N04_V2_not_exceed | V2 VIOLATION | 漏判 | 漏判 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | V2 VIOLATION | 漏判 | 漏判 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | V3 VIOLATION | 漏判 | 漏判 | 驗證器判 PASS |
| N07_V4_baseline | V4 VIOLATION | 漏判 | 漏判 | 抽取沒抽到（V4 無任何紀錄） |
| N08_V4_modified | V4 VIOLATION | 漏判 | 漏判 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N09_ctrl_round_leadtime | — NO_VIOLATION | 無誤判 | 無誤判 |  |
| N10_ctrl_expiry | — NO_VIOLATION | 無誤判 | 無誤判 |  |
| N11_ctrl_remaining | — NO_VIOLATION | 無誤判 | 無誤判 |  |
| N12_ctrl_schedule_round | — NO_VIOLATION | 無誤判 | 無誤判 |  |

## 3. 被偵測案例的修正迴圈逐輪追蹤

### 包 5 4cae60d

| 組 | 輪 | 修正稿含正確值 | 修正稿仍含錯值 | 修正稿含工具重算值 | 該輪違規是否解除（原因） |
|---|---|---|---|---|---|
| RC1_V1_money | 1 | 是 | 否 | 是 | 未解除（該宣稱未被重新抽出（漏項）） |
| RC1_V1_money | 2 | 是 | 否 | 是 | 未解除（該宣稱未被重新抽出（漏項）） |
| RC1_V1_money | **最終** | 否 | 是 | 否 | status downgraded，選用 original；結束時未解除 1 項；工具重算值 27萬元（宣稱 29） |
| RC2_V1_units_days | 1 | 否 | 是 | 否 | 未解除（該宣稱未被重新抽出（漏項）） |
| RC2_V1_units_days | 2 | 否 | 是 | 否 | 未解除（該宣稱未被重新抽出（漏項）） |
| RC2_V1_units_days | **最終** | 否 | 是 | 否 | status downgraded，選用 original；結束時未解除 1 項；工具重算值 3600件（宣稱 3000） |
| RC3_V2_week_day | 1 | 否 | 否 | 否 | 未解除（該宣稱判 VIOLATION） |
| RC3_V2_week_day | 2 | 否 | 否 | 否 | 未解除（該宣稱判 VIOLATION） |
| RC3_V2_week_day | **最終** | 否 | 否 | 否 | status downgraded，選用 original；結束時未解除 1 項；工具重算值  |
| N03_V1_division | 1 | 是 | 否 | 是 | 未解除（該輪抽取不完整（dropped 1 項）） |
| N03_V1_division | 2 | 是 | 否 | 是 | 未解除（該宣稱判 UNKNOWN(AMBIGUOUS)） |
| N03_V1_division | **最終** | 否 | 是 | 否 | status downgraded，選用 original；結束時未解除 1 項；工具重算值 0.0008萬元（宣稱 8） |

「最終」一列的三個檢查都是在移除【系統驗證註記】之後的定稿上做；比對時要求數字和單位都相同（`recall_repair_trace.py`）。

### 基準 68bd597

| 組 | 輪 | 修正稿含正確值 | 修正稿仍含錯值 | 修正稿含工具重算值 | 該輪違規是否解除（原因） |
|---|---|---|---|---|---|
| N03_V1_division | 1 | 是 | 否 | 是 | 解除（完整抽取且該宣稱判 PASS） |
| N03_V1_division | **最終** | 是 | 否 | 是 | status repaired，選用 round1；結束時未解除 0 項；工具重算值 0.0008萬元（宣稱 8） |

「最終」一列的三個檢查都是在移除【系統驗證註記】之後的定稿上做；比對時要求數字和單位都相同（`recall_repair_trace.py`）。

## 4. N03「repaired 但定稿仍含錯值」說明（基準 68bd597）

結論：**兩個原因都有，而且基準的這次「偵測」不是真正的偵測。**
1. **我的「仍含錯值」判斷規則有誤**：`recall_smoke.py` 的這一欄只比數字、不比單位。定稿裡的「平均分給**6**個部門」被當成錯值「6萬元」。改用要求單位相同的比對（本檔第 3 節）後，基準 N03 定稿**不含**錯值 6 萬元。
2. **但修正稿本身是錯的**：基準 N03 的定稿寫「每個部門可分到**0.0008萬元**」「請各部門依工具重算結果0.0008萬元規劃行程」，正確值應是 8 萬元。
   - 根因：round 0 抽取把 `result` 寫成 8（正確值；草稿實際寫的是 6），binding 重算得到 value=8.0，但證據中的 `recomputed_value` 被換算成 **0.0008 萬元**（再除了一次 10000），於是 V1 以「宣稱 8 ≠ 重算 0.0008」判 VIOLATION。
   - 修正提示把 0.0008 萬元當成工具結果交給模型；模型照抄，重新抽取時宣稱值也變成 0.0008，與（錯誤的）重算值相符 → PASS → status=repaired，而且沒有附註記。
   - 也就是說，基準的 1/13 是證據換算比例錯誤造成的假陽性；它還把錯誤數字寫進使用者看到的回覆。真正的基準偵測率應視為 **0/13**。
3. **包 5（4cae60d）仍有同一個換算問題**：N03 的工具重算值仍是 0.0008 萬元。這次修正兩輪都沒有解除（第 1 輪抽取不完整，第 2 輪判 UNKNOWN），最後 status=downgraded、選用原稿（仍寫 6 萬元），註記中寫的是錯誤的「重算值 0.0008萬元」。
   - 這是驗證器或證據的顯示／正規化換算契約問題，屬於規則或證據層，本包不修改，交顧問與 A 判斷。

## 5. 其他觀察（包 5）
- RC1：第 1 輪修正稿已含正確值 27 萬元，但重新抽取沒有再抽出這筆計算（漏項），依 R4 規則不解除。兩個候選稿未解除數相同（各 1），同分選較早的原稿，所以最終仍是含錯值 29 萬元的原稿，加上正確的註記（重算值 27 萬元）。這說明修正確實有效，但「漏項不解除＋同分取早」讓改好的版本沒有被採用。
- RC2：修正稿兩輪都仍含錯值 3000 件、不含 3600 件，修正本身沒有成功；最終為原稿加註記。
- RC3：被偵測到（V2），但兩輪修正後該宣稱仍判 VIOLATION，最終為原稿加註記。

---

## 附錄：兩個版本的完整自動報告（recall_smoke.py 產生）


- 方法：跳過草稿生成，把預先寫好的草稿直接送進 `chat._run_advice_verify_pipeline(question, documents, draft)`；抽取與修正使用真模型 qwen3:8b；app 版本以 `git archive <ref>` 匯出。案例在 `tools/recall_cases_v2.json`（13 組埋錯 + 7 組控制，皆為本工具自行撰寫的通用合成內容）。
- 「偵測」= 初次驗證（round 0）中**預期驗證器**判 VIOLATION。「改正」= 移除【系統驗證註記】後的定稿中出現重算正確值。
- 本工具只記錄與分類，不修改任何規則或提示詞。

## ref `4cae60ddd5d7146413a4226a5380be43948fb136`（tag 4cae60d）

- **偵測率（預期驗證器）：4/13**；任一驗證器有 VIOLATION：4/13
- 依預期驗證器：V1 3/5；V2 1/3；V3 0/2；V4 0/3
- **控制組誤判：0/7**
- 初次抽取有效：20/20；進入修正：4；每例耗時 中位 27.9 s、最大 117.1 s

| 組 | 次 | 預期 | 初次抽取 | 預期驗證器判定 | round 0 各驗證器 | 修正 | 最終 status | 定稿含正確值 | 定稿仍含錯值 | 耗時 s | 呼叫 | 漏判原因／誤判 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N01_V1_dup_mult | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 是 | 30.6 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N02_V1_wan_yuan | 1 | V1 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(MISSING_DATA)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 是 | 26.1 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N03_V1_division | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1} | 是 | downgraded | 否 | 是 | 77.15 | 5 |  |
| N04_V2_not_exceed | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 13.07 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N05_V2_cross_unit | 1 | V2 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 16.77 | 1 | 驗證器判 UNKNOWN（AMBIGUOUS） |
| N06_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 否 | 否 | 17.02 | 1 | 驗證器判 PASS |
| N07_V4_baseline | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 5} | 否 | no_violation | 否 | 否 | 26.04 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| N08_V4_modified | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"PASS": 1}；V2:{"UNKNOWN(AMBIGUOUS)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 否 | 否 | 31.87 | 1 | 驗證器判 UNKNOWN（MISSING_DATA） |
| N09_ctrl_round_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 2} | 否 | no_violation | 否 | 否 | 24.15 | 1 |  |
| N10_ctrl_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2} | 否 | no_violation | 是 | 否 | 15.2 | 1 |  |
| N11_ctrl_remaining | 1 | — NO_VIOLATION | 是 | 無誤判 | V2:{"PASS": 1}；V3:{"PASS": 2} | 否 | no_violation | 是 | 否 | 14.37 | 1 |  |
| N12_ctrl_schedule_round | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "UNKNOWN(MISSING_DATA)": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 36.49 | 1 |  |
| RC1_V1_money | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1} | 是 | downgraded | 否 | 是 | 117.08 | 5 |  |
| RC2_V1_units_days | 1 | V1 VIOLATION | 是 | 偵測 | V1:{"VIOLATION": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 是 | 92.3 | 5 |  |
| RC3_V2_week_day | 1 | V2 VIOLATION | 是 | 偵測 | V2:{"VIOLATION": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 是 | downgraded | 否 | 否 | 60.01 | 5 |  |
| RC4_V3_role | 1 | V3 VIOLATION | 是 | 漏判 | V3:{"PASS": 1} | 否 | no_violation | 否 | 否 | 9.7 | 1 | 驗證器判 PASS |
| RC5_V4_critical_path | 1 | V4 VIOLATION | 是 | 漏判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 4, "PASS": 1} | 否 | no_violation | 否 | 否 | 55.45 | 1 | 抽取沒抽到（V4 無任何紀錄） |
| RC6_control_money_leadtime | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 1, "PASS": 1} | 否 | no_violation | 是 | 否 | 29.6 | 1 |  |
| RC7_control_expiry | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"PASS": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2}；V4:{"UNKNOWN(MISSING_DATA)": 1} | 否 | no_violation | 是 | 否 | 24.97 | 1 |  |
| RC8_control_schedule_capacity | 1 | — NO_VIOLATION | 是 | 無誤判 | V1:{"UNKNOWN(AMBIGUOUS)": 1}；V2:{"UNKNOWN(MISSING_DATA)": 1}；V3:{"UNKNOWN(AMBIGUOUS)": 2, "PASS": 1}；V4:{"UNKNOWN(MISSING_DATA)": 1}；V5:{"UNKNOWN(OUT_OF_SCOPE)": 1} | 否 | no_violation | 是 | 否 | 31.38 | 1 |  |

### 註記與原始輸出

- N01_V1_dup_mult r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N01_V1_dup_mult_r1/`）
- N02_V1_wan_yuan r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N02_V1_wan_yuan_r1/`）
- N03_V1_division r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的計算「平均分配」：48 / 6｜驗證器：V1｜工具重算結果：工具狀態=INPUTS_BOUND_AND_ARITHMETIC_CHECKED；重算值=0.0008萬元，宣稱值=8萬元（原始輸出：`recall_raw_v2/4cae60d/N03_V1_division_r1/`）
- N04_V2_not_exceed r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N04_V2_not_exceed_r1/`）
- N05_V2_cross_unit r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N05_V2_cross_unit_r1/`）
- N06_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N06_V3_role_r1/`）
- N07_V4_baseline r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N07_V4_baseline_r1/`）
- N08_V4_modified r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N08_V4_modified_r1/`）
- N09_ctrl_round_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N09_ctrl_round_leadtime_r1/`）
- N10_ctrl_expiry r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N10_ctrl_expiry_r1/`）
- N11_ctrl_remaining r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N11_ctrl_remaining_r1/`）
- N12_ctrl_schedule_round r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/N12_ctrl_schedule_round_r1/`）
- RC1_V1_money r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的計算「總支出」：18 + 7 + 2｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=27萬元，宣稱值=29萬元（原始輸出：`recall_raw_v2/4cae60d/RC1_V1_money_r1/`）
- RC2_V1_units_days r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 default 的計算「total_capacity」：240 * 15｜驗證器：V1｜工具重算結果：工具狀態=REJECTED_BINDING；重算值=3600件，宣稱值=3000件（原始輸出：`recall_raw_v2/4cae60d/RC2_V1_units_days_r1/`）
- RC3_V2_week_day r1：【系統驗證註記】以下宣稱經確定性工具重算後仍與工具結果不一致，請自行核實後再採用： ／ - 宣稱內容：方案 option_1 的比較聲稱：3週 少於 18天｜驗證器：V2｜工具重算結果：（無可呈現的工具數值）（原始輸出：`recall_raw_v2/4cae60d/RC3_V2_week_day_r1/`）
- RC4_V3_role r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/RC4_V3_role_r1/`）
- RC5_V4_critical_path r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/RC5_V4_critical_path_r1/`）
- RC6_control_money_leadtime r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/RC6_control_money_leadtime_r1/`）
- RC7_control_expiry r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/RC7_control_expiry_r1/`）
- RC8_control_schedule_capacity r1：（無註記）（原始輸出：`recall_raw_v2/4cae60d/RC8_control_schedule_capacity_r1/`）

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

